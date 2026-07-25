import sys
import os
from typing import List
from datetime import datetime, timedelta

import pandas as pd
import numpy as np
import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

# Ensure project root is in import path
sys.path.insert(0, os.getcwd())

from config import settings, logger, mask_secret
from modules.inference import AnomalyDetector


def send_telegram_alert(message: str) -> bool:
    """
    Transmits an alert message via Telegram Bot API.
    Uses environment credentials safely from settings with structured logging and secret masking.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        logger.debug("Telegram credentials not configured. Skipping alert dispatch.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        response = httpx.post(
            url,
            json={"chat_id": chat_id, "text": message},
            timeout=5.0
        )
        if response.status_code == 200:
            logger.info("Telegram alert dispatched successfully.")
            return True
        else:
            logger.warning(
                f"Telegram alert API returned non-200 response: {response.status_code}"
            )
            return False
    except Exception as exc:
        logger.error(f"Failed to send Telegram alert: {str(exc)}")
        return False


# App initialization
app = FastAPI(
    title="PowerTrace API",
    description="Production-grade electricity anomaly detection REST API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True if "*" not in settings.CORS_ORIGINS else False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

detector = AnomalyDetector(settings.MODEL_CONFIG_PATH)

last_result = {
    "status": "UNKNOWN",
    "current_A": 0.0,
    "voltage_V": 0.0,
    "power_W": 0.0,
    "anomaly_score": 0.0,
    "device_id": "none",
    "timestamp": "none"
}

history: List[dict] = []


# Pydantic model for input validation
class SensorReading(BaseModel):
    device_id: str = Field(..., description="Unique hardware identifier of sensor node")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")
    readings: List[float] = Field(..., description="List of exactly 120 1-second current readings in Amperes")
    avg_voltage: float = Field(..., description="Average RMS voltage over sampling window")


# Endpoints
@app.get("/health", status_code=status.HTTP_200_OK)
def health():
    """Health check endpoint for container and deployment orchestrators."""
    return {"status": "ok", "model_loaded": detector.model is not None}


@app.post("/predict", status_code=status.HTTP_200_OK)
def predict(data: SensorReading):
    """
    Main prediction endpoint. Validates sensor payload, checks hardware safety criteria,
    and runs machine learning inference against historical sliding windows.
    """
    global last_result, history

    # Step 1: Validate payload bounds and array length
    if len(data.readings) != 120:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sensor readings array must contain exactly 120 float values."
        )

    if not all(np.isfinite(val) for val in data.readings):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sensor readings contain non-finite numbers (NaN or Infinity)."
        )

    # Step 2: Parse ISO timestamp safely
    try:
        parsed_timestamp = datetime.fromisoformat(data.timestamp.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ISO 8601 timestamp format. Expected YYYY-MM-DDTHH:MM:SSZ."
        )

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


@app.get("/status", status_code=status.HTTP_200_OK)
def status_endpoint():
    return last_result


@app.get("/history", status_code=status.HTTP_200_OK)
def get_history():
    return {"history": history}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    static_file = os.path.join(os.getcwd(), "static", "index.html")
    if not os.path.exists(static_file):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dashboard frontend asset static/index.html not found."
        )
    with open(static_file, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


if __name__ == "__main__":
    logger.info(f"Starting PowerTrace API on {settings.HOST}:{settings.PORT}...")
    uvicorn.run("api:app", host=settings.HOST, port=settings.PORT, reload=False)
