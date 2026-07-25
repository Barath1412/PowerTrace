# PowerTrace Software Architecture & System Review

## 1. System Overview & Architecture

PowerTrace is an IoT-enabled electrical anomaly detection platform combining embedded microcontrollers (ESP32), high-frequency current feature extraction, unsupervised machine learning (Isolation Forest), and a REST API backend service.

```
[ ESP32 Sensor Node ]  ---> (HTTP POST /predict) ---> [ FastAPI Server (api.py) ]
  - Current Sampling (1Hz)                              - Data Validation (Pydantic)
  - 120s Window Buffer                                  - Central Config (config.py)
  - LCD Feedback Display                                - ML Inference Engine
                                                        - Telegram Alert Dispatcher
```

---

## 2. Component Architecture Breakdown

### 2.1 Configuration Layer (`config.py` & `config/config.yaml`)
- **`config.py`**: Single source of truth for runtime environment variables (`HOST`, `PORT`, `CORS_ORIGINS`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ANOMALY_SCORE_THRESHOLD`).
- **`config/config.yaml`**: Domain-specific hyper-parameters for feature windowing (30s, 60s, 120s), Isolation Forest parameters (`n_estimators: 200`, `contamination: 0.1`), and dataset paths.

### 2.2 Inference Pipeline (`modules/inference.py` & `modules/features.py`)
- **Feature Extractor**: Computes 20-dimensional feature vectors per window (Mean, Standard Deviation, Range, Percentiles, Zero Crossing Rate, Cyclical Hour Encoding).
- **Anomaly Scoring**: Normalizes feature vectors using `StandardScaler` and calculates Isolation Forest decision scores.
- **Aggregation Thresholding**: Applies decision score threshold (`< 0.08`) and aggregates window anomaly counts over hourly periods (`>= 3` windows triggers alert status) to reduce transient false positives.

### 2.3 Firmware & Embedded Engine (`powertrace.ino`)
- **Sampling Engine**: Reads AC current at 1Hz via EmonLib on ESP32 analog pins.
- **Buffers**: Accumulates 120 float samples in SRAM before firing HTTP POST payload to API.
- **EEPROM Storage**: Persists cumulative energy consumption (kWh) across power cycles.

---

## 3. Performance & Bottleneck Evaluation

| Aspect | Analysis | Assessment | Caching / Optimization Opportunity |
|---|---|---|---|
| **Inference Latency** | Processing 120s window takes ~25ms - 45ms per batch on CPU. | Excellent (<100ms requirement met). | Pre-compile feature transformation functions if batch size increases. |
| **Memory Footprint** | API process consumes ~85MB RAM. | Suitable for edge gateways (Raspberry Pi 3/4). | Pre-load scikit-learn model once on startup. |
| **Firmware Blocking** | `calcVI(40, 2000)` blocks loop execution for 2.0s every 5.0s. | Minor display update lag. | Separate current sampling timer from full VI calculation loop. |
| **Network Overhead** | Payload size ~1.2 KB per 120s post request. | Highly efficient. | Keep JSON payload size compact. |

---

## 4. Software Quality & Maintainability Index

- **Layer Separation**: Clear decoupling between REST presentation layer (`api.py`), business logic (`modules/`), embedded firmware (`powertrace.ino`), and static web assets (`static/`).
- **Configuration Management**: Refactored from scattered constants to centralized `config.py` singleton.
- **Error Propagation**: Standardized HTTP 400 Bad Request responses for bad array length or unparseable timestamps.
