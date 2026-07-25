import sys, os
sys.path.insert(0, os.getcwd())
import uvicorn
import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from datetime import datetime, timedelta
from modules.inference import AnomalyDetector
import httpx
from fastapi.responses import HTMLResponse

TELEGRAM_TOKEN = "8347620481:AAEV4fYgKNgmcJD_KjkQUc0y_OplaP0oAdw"
TELEGRAM_CHAT_ID = "7756604805"


def send_telegram_alert(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        httpx.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": message},
            timeout=5
        )
    except Exception:
        pass


# App initialization
app = FastAPI(title="PowerTrace API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

detector = AnomalyDetector("config/config.yaml")

last_result = {
    "status": "UNKNOWN",
    "current_A": 0.0,
    "voltage_V": 0.0,
    "power_W": 0.0,
    "anomaly_score": 0.0,
    "device_id": "none",
    "timestamp": "none"
}

history = []


# Pydantic model
class SensorReading(BaseModel):
    device_id: str
    timestamp: str
    readings: List[float]
    avg_voltage: float


# Endpoints
@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": True}


@app.post("/predict")
def predict(data: SensorReading):
    global last_result, history

    # Step 1: Validate readings length
    if len(data.readings) != 120:
        raise HTTPException(status_code=400, detail="readings must contain exactly 120 values")

    # Safety Check 1: Sensor disconnected
    if np.mean(data.readings) < 0.01:
        current_avg = 0.0
        power = 0.0
        last_result = {
            "status": "CRITICAL",
            "current_A": current_avg,
            "voltage_V": data.avg_voltage,
            "power_W": power,
            "anomaly_score": 0.0,
            "device_id": data.device_id,
            "timestamp": data.timestamp
        }
        history.append(last_result.copy())
        if len(history) > 20:
            history.pop(0)
        send_telegram_alert(
            f"⚠️ POWERTRACE CRITICAL\nDevice: {data.device_id}\nReason: Sensor disconnected\nTime: {data.timestamp}"
        )
        return {"status": "CRITICAL", "reason": "sensor_disconnected", "device_id": data.device_id}

    # Safety Check 2: Sensor stuck
    if np.std(data.readings) == 0.0 and np.mean(data.readings) > 0.1:
        current_avg = round(float(np.mean(data.readings)), 4)
        power = round(float(data.avg_voltage * current_avg), 2)
        last_result = {
            "status": "CRITICAL",
            "current_A": current_avg,
            "voltage_V": data.avg_voltage,
            "power_W": power,
            "anomaly_score": 0.0,
            "device_id": data.device_id,
            "timestamp": data.timestamp
        }
        history.append(last_result.copy())
        if len(history) > 20:
            history.pop(0)
        send_telegram_alert(
            f"⚠️ POWERTRACE CRITICAL\nDevice: {data.device_id}\nReason: Sensor stuck/frozen\nTime: {data.timestamp}"
        )
        return {"status": "CRITICAL", "reason": "sensor_stuck", "device_id": data.device_id}

    # Safety Check 3: Overcurrent
    if any(val > 15.0 for val in data.readings):
        current_avg = round(float(np.mean(data.readings)), 4)
        power = round(float(data.avg_voltage * current_avg), 2)
        last_result = {
            "status": "CRITICAL",
            "current_A": current_avg,
            "voltage_V": data.avg_voltage,
            "power_W": power,
            "anomaly_score": 0.0,
            "device_id": data.device_id,
            "timestamp": data.timestamp
        }
        history.append(last_result.copy())
        if len(history) > 20:
            history.pop(0)
        send_telegram_alert(
            f"⚠️ POWERTRACE CRITICAL\nDevice: {data.device_id}\nReason: Overcurrent detected\nCurrent: {current_avg}A | Voltage: {data.avg_voltage}V\nTime: {data.timestamp}"
        )
        return {"status": "CRITICAL", "reason": "overcurrent", "device_id": data.device_id}

    # Safety Check 4: Large negative readings
    if any(val < -0.5 for val in data.readings):
        current_avg = round(float(np.mean(data.readings)), 4)
        power = 0.0
        last_result = {
            "status": "CRITICAL",
            "current_A": current_avg,
            "voltage_V": data.avg_voltage,
            "power_W": power,
            "anomaly_score": 0.0,
            "device_id": data.device_id,
            "timestamp": data.timestamp
        }
        history.append(last_result.copy())
        if len(history) > 20:
            history.pop(0)
        send_telegram_alert(
            f"⚠️ POWERTRACE CRITICAL\nDevice: {data.device_id}\nReason: Invalid sensor readings\nTime: {data.timestamp}"
        )
        return {"status": "CRITICAL", "reason": "invalid_readings", "device_id": data.device_id}

    # Safety Check 5: Sustained high load
    if np.mean(data.readings) > 10.0:
        current_avg = round(float(np.mean(data.readings)), 4)
        power = round(float(data.avg_voltage * current_avg), 2)
        last_result = {
            "status": "ANOMALY",
            "current_A": current_avg,
            "voltage_V": data.avg_voltage,
            "power_W": power,
            "anomaly_score": 0.0,
            "device_id": data.device_id,
            "timestamp": data.timestamp
        }
        history.append(last_result.copy())
        if len(history) > 20:
            history.pop(0)
        send_telegram_alert(
            f"🔴 POWERTRACE ANOMALY\nDevice: {data.device_id}\nReason: Sustained high load\nCurrent: {current_avg}A | Power: {power}W\nTime: {data.timestamp}"
        )
        return {"status": "ANOMALY", "reason": "sustained_high_load", "device_id": data.device_id}

    # Step 3: Build DataFrame
    parsed_timestamp = datetime.fromisoformat(data.timestamp.replace("Z", "+00:00"))
    timestamps = [parsed_timestamp - timedelta(seconds=(119 - i)) for i in range(120)]
    df = pd.DataFrame({
        "timestamp": timestamps,
        "current_A": data.readings
    })

    # Step 4: Run detection
    result, score, details = detector.detect_hourly(df)

    # Step 5: Calculate averages
    current_avg = round(float(np.mean(data.readings)), 4)
    power = round(float(data.avg_voltage * current_avg), 2)

    # Step 6: Update last_result
    last_result = {
        "status": result,
        "current_A": current_avg,
        "voltage_V": data.avg_voltage,
        "power_W": power,
        "anomaly_score": float(score),
        "device_id": data.device_id,
        "timestamp": data.timestamp
    }

    # Step 7: Append to history
    history.append(last_result.copy())
    if len(history) > 20:
        history.pop(0)

    # Step 8: Send alert if anomaly detected
    if result == "ANOMALY":
        send_telegram_alert(
            f"🔴 POWERTRACE ANOMALY DETECTED\n"
            f"Device: {data.device_id}\n"
            f"Current: {current_avg}A | Voltage: {data.avg_voltage}V\n"
            f"Power: {power}W\n"
            f"Anomaly Score: {round(score, 4)}\n"
            f"Time: {data.timestamp}"
        )

    # Step 9: Return result
    return last_result


@app.get("/status")
def status():
    return last_result


@app.get("/history")
def get_history():
    return {"history": history}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=False)
