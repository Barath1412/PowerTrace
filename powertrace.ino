/*
 * PowerTrace - IoT Electricity Monitoring System
 * ESP32 Firmware
 * Security Hardened Edition
 */

// ==================== INCLUDES ====================
#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiManager.h>
#include <LiquidCrystal_I2C.h>
#include <EEPROM.h>
#include <time.h>
#include "EmonLib.h"

// ==================== CONFIGURATION ====================
// SECURITY NOTE: Replace SERVER_URL with your production PowerTrace API endpoint URL.
// Do NOT commit production credentials or specific tunnel domain names to source control.
#ifndef SERVER_URL
#define SERVER_URL "http://192.168.1.100:8000/predict"
#endif

#define DEVICE_ID "esp32_home_01"

// Calibration values - CONFIRMED WORKING
const float vCalibration = 76;
const float currCalibration = 55;
const float IRMS_NOISE_FLOOR = 0.05;
const float POWER_MIN_DISPLAY = 5.0;

// EEPROM configuration
#define EEPROM_SIZE 64
#define KWH_ADDRESS 12

// Timing intervals
#define SAMPLE_INTERVAL 1000
#define DISPLAY_INTERVAL 5000

// ==================== GLOBALS ====================
LiquidCrystal_I2C lcd(0x27, 20, 4);
EnergyMonitor emon;

float currentBuffer[120];
int bufferIndex = 0;
float lastVrms = 228.0;
float kWh = 0.0;

unsigned long lastEnergyMillis = 0;
unsigned long lastSampleMillis = 0;
unsigned long lastDisplayMillis = 0;

// ==================== FUNCTIONS ====================

String getTimestamp() {
  time_t now = time(nullptr);

  if (now < 1000000000) {
    return "2026-01-01T00:00:00Z";
  }

  struct tm* timeinfo = gmtime(&now);
  char buffer[25];
  strftime(buffer, sizeof(buffer), "%Y-%m-%dT%H:%M:%SZ", timeinfo);

  return String(buffer);
}

void sendToAPI() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected, skipping API send");
    return;
  }

  // Build JSON string manually
  String json = "{\"device_id\":\"" + String(DEVICE_ID) + "\",";
  json += "\"timestamp\":\"" + getTimestamp() + "\",";
  json += "\"avg_voltage\":" + String(lastVrms, 2) + ",";
  json += "\"readings\":[";

  for (int i = 0; i < 120; i++) {
    json += String(currentBuffer[i], 4);
    if (i < 119) {
      json += ",";
    }
  }
  json += "]}";

  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000); // 5-second connection timeout

  int httpCode = http.POST(json);
  http.end();

  // LCD feedback on row 3
  lcd.setCursor(0, 3);
  if (httpCode == 200) {
    lcd.print("API: Sent OK        ");
  } else {
    lcd.print("API:Err ");
    lcd.print(httpCode);
    lcd.print("        ");
  }

  Serial.println("API Response: " + String(httpCode));
}

// ==================== SETUP ====================
void setup() {
  Serial.begin(115200);

  // Initialize EEPROM and load kWh
  EEPROM.begin(EEPROM_SIZE);
  EEPROM.get(KWH_ADDRESS, kWh);
  if (isnan(kWh) || kWh < 0) {
    kWh = 0;
  }

  // Initialize LCD
  lcd.init();
  lcd.backlight();
  lcd.clear();
  lcd.setCursor(3, 0);
  lcd.print("PowerTrace");
  lcd.setCursor(2, 1);
  lcd.print("Setting up...");

  // WiFiManager setup
  WiFiManager wm;
  wm.setConfigPortalTimeout(180);

  wm.setAPCallback([](WiFiManager* wm) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("WiFi Setup Mode");
    lcd.setCursor(0, 2);
    lcd.print("Connect to:");
    lcd.setCursor(0, 3);
    lcd.print("PowerTrace-Setup");
  });

  bool connected = wm.autoConnect("PowerTrace-Setup");

  if (!connected) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("WiFi Failed!");
    lcd.setCursor(0, 1);
    lcd.print("Restarting...");
    delay(3000);
    ESP.restart();
  }

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("WiFi Connected!");
  lcd.setCursor(0, 1);
  lcd.print(WiFi.localIP().toString());

  // Configure NTP time sync
  configTime(19800, 0, "pool.ntp.org");
  lcd.setCursor(0, 2);
  lcd.print("Syncing time...");

  int attempts = 0;
  while (time(nullptr) < 1000000000 && attempts < 20) {
    delay(500);
    attempts++;
  }

  lcd.setCursor(0, 2);
  lcd.print("Time OK         ");

  // Initialize EmonLib
  emon.voltage(35, vCalibration, 1.7);
  emon.current(34, currCalibration);

  // Initialize timing variables
  lastEnergyMillis = millis();
  lastSampleMillis = millis();
  lastDisplayMillis = millis();
  bufferIndex = 0;

  delay(2000);
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("PowerTrace Ready");
  lcd.setCursor(0, 1);
  lcd.print("Monitoring...");

  Serial.println("Setup complete");
}

// ==================== LOOP ====================
void loop() {
  unsigned long now = millis();

  // Sample current every SAMPLE_INTERVAL (1000ms)
  if (now - lastSampleMillis >= SAMPLE_INTERVAL) {
    lastSampleMillis = now;

    float irms = emon.calcIrms(1480);
    if (irms < IRMS_NOISE_FLOOR) {
      irms = 0.0;
    }

    if (bufferIndex < 120) {
      currentBuffer[bufferIndex] = irms;
      bufferIndex++;
    }

    if (bufferIndex >= 120) {
      sendToAPI();
      bufferIndex = 0;
    }
  }

  // Update display every DISPLAY_INTERVAL (5000ms)
  if (now - lastDisplayMillis >= DISPLAY_INTERVAL) {
    lastDisplayMillis = now;

    // Full VI calculation
    emon.calcVI(40, 2000);

    float displayIrms = emon.Irms;
    float displayPower = emon.apparentPower;

    if (displayIrms < IRMS_NOISE_FLOOR) {
      displayIrms = 0.0;
      displayPower = 0.0;
    }

    lastVrms = emon.Vrms;

    // Accumulate energy if power is above threshold
    if (displayPower > POWER_MIN_DISPLAY) {
      kWh += displayPower * (millis() - lastEnergyMillis) / 3600000000.0;
    }
    lastEnergyMillis = millis();

    // Save kWh to EEPROM
    EEPROM.put(KWH_ADDRESS, kWh);
    EEPROM.commit();

    // Serial output
    Serial.print("Vrms: ");
    Serial.print(emon.Vrms, 2);
    Serial.print("V | ");
    Serial.print("Irms: ");
    Serial.print(displayIrms, 4);
    Serial.print("A | ");
    Serial.print("Power: ");
    Serial.print(displayPower, 2);
    Serial.print("W | ");
    Serial.print("kWh: ");
    Serial.println(kWh, 6);
    Serial.print("Buffer: ");
    Serial.print(bufferIndex);
    Serial.println("/120");

    // LCD display update
    lcd.setCursor(0, 0);
    lcd.print("Vrms: ");
    lcd.print(emon.Vrms, 1);
    lcd.print("V   ");

    lcd.setCursor(0, 1);
    lcd.print("Irms: ");
    lcd.print(displayIrms, 3);
    lcd.print("A   ");

    lcd.setCursor(0, 2);
    lcd.print("Pwr:  ");
    lcd.print(displayPower, 1);
    lcd.print("W   ");

    lcd.setCursor(0, 3);
    lcd.print("kWh:  ");
    lcd.print(kWh, 4);
    lcd.print("    ");
  }
}
