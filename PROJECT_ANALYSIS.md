# PowerTrace: Comprehensive Project Structural & Functional Analysis

**Generated Date**: August 11, 2026  
**Target Repository**: `PowerTrace` (`c:\Users\Sudharsan\Documents\Projects\PowerTrace-main`)  
**Analysis Scope**: Full Codebase, Architecture, Security, Dependencies, Testing, and Infrastructure

---

## 1. Project Overview

### Application Purpose
**PowerTrace** is an IoT-enabled, unsupervised machine learning system designed for real-time electrical anomaly detection in household current consumption (sampled at 1-second / 1Hz resolution). The platform combines embedded hardware monitoring (ESP32 microcontrollers), high-frequency feature engineering, unsupervised machine learning algorithms (Isolation Forest, Local Outlier Factor, One-Class SVM), a FastAPI REST backend service, real-time alert dispatches via Telegram Bot API, and interactive dashboards (both a single-page web UI and a desktop Matplotlib GUI).

### Tech Stack Summary
- **Languages**: Python 3.8+, C++ (Arduino / ESP32 framework), HTML5, JavaScript (Vanilla ES6+), CSS3.
- **Backend Service Framework**: FastAPI, Uvicorn (ASGI server), Pydantic v2 (data validation & settings), HTTPX (HTTP client).
- **Machine Learning & Data Science**: scikit-learn (`IsolationForest`, `LocalOutlierFactor`, `OneClassSVM`, `StandardScaler`), Pandas, NumPy, SciPy, Joblib (model serialization).
- **Visualization & Frontend**: Chart.js (CDN-based web charts), Matplotlib & Seaborn (static & animated desktop rendering).
- **Configuration & Infrastructure**: PyYAML (`config.yaml`), `python-dotenv` (`.env` management).
- **Firmware & IoT Libraries**: EmonLib (AC energy sampling), WiFiManager (AP configuration portal), `LiquidCrystal_I2C` (LCD display), `EEPROM` (non-volatile kWh persistence), `HTTPClient` / `WiFi` (network stack).
- **Build Tools & Package Managers**: `pip` via `requirements.txt` (Python), Arduino IDE / Arduino CLI / PlatformIO (C++ ESP32).

### Application Type
Hybrid IoT Ecosystem comprising:
1. **Embedded IoT Edge Node** (`powertrace.ino`): Hardware current/voltage sensor node.
2. **REST API & Telemetry Backend** (`api.py`): Containerizable FastAPI server handling batch predictions, safety checks, state history, and Telegram alert dispatches.
3. **Machine Learning Pipeline CLI** (`main.py`): Command-line tool for synthetic data generation, model training, evaluation, thresholding, and hyperparameter tuning.
4. **Monitoring Interfaces**: Web Dashboard (`static/index.html`), Headless Edge Inference Daemon (`deployment/edge_inference.py`), and Desktop Animated Dashboard (`deployment/live_dashboard.py`).

---

## 2. Folder & File Structure

### Clean Repository Tree View
```
PowerTrace/
├── .env.example                # Template file for environment variable configuration
├── .gitignore                  # Git ignore rules for virtual environments, secrets, & logs
├── ARCHITECTURE_REVIEW.md      # Documentation: Software architecture & bottleneck evaluation
├── CHANGELOG.md                # Documentation: Project release notes & version history
├── DEPENDENCY_AUDIT.md         # Documentation: Package dependency security audit
├── ENVIRONMENT_SETUP.md        # Documentation: Operations manual & environment variables guide
├── LICENSE                     # MIT License file
├── MIGRATION_GUIDE.md          # Documentation: Migration guide for security refactoring
├── README.md                   # Primary project overview and quickstart guide
├── SECURITY.md                 # Security vulnerability disclosure & secrets handling policy
├── SECURITY_REPORT.md          # Documentation: Detailed security audit & git scrubbing guide
├── api.py                      # FastAPI REST server & Telegram notification engine
├── config.py                   # Centralized Pydantic/dotenv configuration loader & secret-masking logger
├── main.py                     # CLI entrypoint for data generation, training, evaluation, & tuning
├── powertrace.ino              # ESP32 C++ firmware for AC current sampling, LCD output, & API telemetry
├── project_documentation.md    # System technical architecture and pipeline overview
├── requirements.txt            # Python runtime package dependencies
├── config/                     # Configuration directory
│   └── config.yaml             # YAML configuration for ML hyperparameters, features, and paths
├── deployment/                 # Deployment scripts directory
│   ├── edge_inference.py       # Headless Raspberry Pi/Linux edge anomaly detection daemon
│   ├── live_dashboard.py       # Matplotlib desktop live animation dashboard
│   └── retrain.py              # Concept drift monitoring and model retraining manager
├── modules/                    # Core Python machine learning & data processing pipeline
│   ├── data_generator.py       # Synthetic normal data generator and anomaly injector
│   ├── evaluation.py           # Model evaluator and F1/Recall threshold optimizer
│   ├── features.py             # 20-dimensional statistical, temporal, and signal feature extractor
│   ├── inference.py            # Hourly batch anomaly detection & feature attribution engine
│   ├── preprocessing.py        # Data loading, validation, and sliding window generator
│   ├── thresholding.py         # Score threshold optimization & hourly window aggregator
│   ├── train.py                # Model training pipeline (Isolation Forest, LOF, OCSVM)
│   ├── tuning.py               # Grid search hyperparameter tuner
│   └── visualization.py        # Static chart generation utilities for evaluation reports
├── notebooks/                  # Jupyter notebooks directory
│   └── demo.ipynb              # Interactive demonstration notebook covering full ML pipeline
└── static/                     # Web dashboard asset directory
    └── index.html              # Vanilla HTML5/JS/CSS real-time web monitoring dashboard
```

### Folder Purpose Summary
| Folder Path | Primary Purpose |
|---|---|
| `config/` | Stores domain-specific ML hyperparameters, window sizes, feature lists, and dataset file paths in YAML format. |
| `deployment/` | Houses execution daemons for edge gateways (Raspberry Pi), desktop visualizers, and automated model retrainers. |
| `modules/` | Encapsulates the core Python business logic for preprocessing, feature engineering, model training, evaluation, and inference. |
| `notebooks/` | Contains interactive Jupyter notebooks for demoing pipeline steps and analyzing model performance. |
| `static/` | Holds front-end web client assets (HTML/CSS/JS) served directly by FastAPI for real-time system visualization. |

### Structural Inconsistencies & Organization Flags
1. **Documentation Clutter at Workspace Root**: There are 8 separate Markdown documentation files located in the root directory (`ARCHITECTURE_REVIEW.md`, `DEPENDENCY_AUDIT.md`, `ENVIRONMENT_SETUP.md`, `MIGRATION_GUIDE.md`, `README.md`, `SECURITY.md`, `SECURITY_REPORT.md`, `project_documentation.md`). These create noise and should be consolidated into a structured `docs/` directory.
2. **Missing Initial Data & Model Directories**: `config.yaml` references `data/raw/`, `data/processed/`, and `models/saved/`. While scripts attempt `os.makedirs()` at runtime, these folders are ignored in `.gitignore` without `.gitkeep` placeholders, causing potential path resolution errors on fresh clones.
3. **Hardcoded Relative Paths in `deployment/` Scripts**: `deployment/retrain.py` references `"../config/config.yaml"` and `"../models/saved/isolation_forest.joblib"`, while `deployment/edge_inference.py` constructs absolute paths relative to `__file__`. Executing `python deployment/retrain.py` from the project root fails with `FileNotFoundError`.
4. **Split Configuration Singletons**: System settings are divided between environment variables parsed in `config.py` (e.g. `ANOMALY_SCORE_THRESHOLD`) and YAML parameters in `config/config.yaml` (e.g. `window_sizes`, `n_estimators`).

---

## 3. Architecture Summary

### Data Flow & Component Connectivity Diagram

```
[ ESP32 Sensor Node (powertrace.ino) ]
  ├── 1Hz AC Current Sampling (EmonLib)
  ├── 120-sample Ring Buffer (2-minute window)
  └── HTTP POST (JSON Payload: device_id, timestamp, avg_voltage, readings[120])
         │
         ▼
[ FastAPI Server (api.py) ]
  ├── 1. Pydantic Payload Validation (SensorReading)
  ├── 2. Deterministic Safety Checks (Disconnected, Stuck, Overcurrent, Negative, High Load)
  ├── 3. Telegram Alert Dispatcher (send_telegram_alert via httpx)
  └── 4. ML Inference Engine (modules/inference.py)
         │
         ├── Feature Extractor (modules/features.py) ──> 20D Feature Vector
         ├── Normalizer (StandardScaler joblib)
         ├── Model Scoring (IsolationForest decision_function)
         └── Aggregation Check (thresholding.py)
         │
         ▼
[ Real-Time Monitoring Interfaces ]
  ├── FastAPI Web Dashboard (static/index.html - Polling /status & /history)
  ├── Desktop Live GUI (deployment/live_dashboard.py)
  └── Edge Daemon (deployment/edge_inference.py - anomalies.log)
```

### System Component Connections
1. **Telemetry Ingestion**: The ESP32 node (`powertrace.ino`) samples current at 1Hz, fills a 120-element float array, and posts to `POST /predict`.
2. **Deterministic Rules Engine**: `api.py` evaluates 5 hardcoded hardware safety conditions before invoking machine learning inference:
   - **Sensor Disconnected**: `mean(readings) < 0.01A` -> Returns `CRITICAL`
   - **Sensor Stuck/Frozen**: `std(readings) == 0.0` and `mean(readings) > 0.1A` -> Returns `CRITICAL`
   - **Overcurrent**: `any(reading > 15.0A)` -> Returns `CRITICAL`
   - **Invalid/Negative Readings**: `any(reading < -0.5A)` -> Returns `CRITICAL`
   - **Sustained High Load**: `mean(readings) > 10.0A` -> Returns `ANOMALY`
3. **ML Inference Pipeline**: If safety checks pass, `AnomalyDetector.detect_hourly()` in `modules/inference.py` constructs a Pandas DataFrame, extracts 20 statistical/temporal/signal features via `FeatureEngineer` (`modules/features.py`), normalizes using `StandardScaler`, and computes Isolation Forest decision scores.
4. **Alert & Event Distribution**: Scores below `ANOMALY_SCORE_THRESHOLD` (default `0.08`) trigger an anomaly. If aggregated counts exceed the threshold (default 3 windows/hour), `send_telegram_alert()` sends HTTP POST requests to Telegram Bot API.
5. **Visualization Flow**: The web frontend (`static/index.html`) issues HTTP GET requests to `/status` and `/history` every 10 seconds to update Chart.js line charts and gauge UI indicators.

### Design Patterns in Use
- **Singleton Pattern**: Instantiated as `settings = Settings()` in `config.py`.
- **Service Layer Pattern**: `AnomalyDetector` (`modules/inference.py`) encapsulates model initialization, feature transformations, scoring, and explanation generation.
- **Daemon / Worker Pattern**: `edge_inference.py` runs an un-buffered headless monitoring loop for edge gateways.
- **Pipeline Pattern**: `main.py` orchestrates Data Generation -> Preprocessing -> Feature Extraction -> Training -> Evaluation.

### Database & Storage Layer
- **No Relational / NoSQL Database**: State is maintained in-memory within `api.py` (`last_result` dictionary and `history` array capped at 20 elements). Data is volatile and resets when the API process restarts.
- **Firmware Non-Volatile Persistence**: `powertrace.ino` uses ESP32 `EEPROM` (address 12) to store cumulative energy (`kWh`) across reboots.
- **Model Storage**: Binary serialized models (`isolation_forest.joblib`, `scaler.joblib`) stored directly on disk in `models/saved/`.
- **Flat Log Storage**: Edge anomaly logs written to `anomalies.log` and tuning results to `features_tuning_results.csv`.

---

## 4. Dependencies

### Key Dependencies Inventory

| Package Name | Version Constraint | Current Purpose in Project | Risk & Health Assessment |
|---|---|---|---|
| `pandas` | `>=1.3.0` | DataFrame construction, sliding window transformations, timestamp parsing. | Healthy. Essential core dependency. |
| `numpy` | `>=1.21.0` | Numerical calculations, signal noise floor checks, vector operations. | Healthy. Essential core dependency. |
| `scikit-learn` | `>=1.0.0` | Machine learning models (`IsolationForest`, `LocalOutlierFactor`, `OneClassSVM`), `StandardScaler`. | Healthy. |
| `matplotlib` | `>=3.4.0` | Plot generation in `modules/visualization.py` and live animation in `deployment/live_dashboard.py`. | Healthy. |
| `seaborn` | `>=0.11.0` | Heatmaps and distribution charts in `modules/visualization.py`. | Healthy. |
| `joblib` | `>=1.1.0` | Model and scaler binary serialization (`.joblib`). | Healthy. |
| `pyyaml` | `>=5.4.0` | Parsing `config/config.yaml`. | Requires explicit use of `yaml.safe_load()` (verified in codebase). |
| `jupyter` | `>=1.0.0` | Notebook execution environment for `notebooks/demo.ipynb`. | Development dependency. |
| `tqdm` | `>=4.60.0` | Listed in `requirements.txt` for progress bar rendering. | **UNUSED**: Never imported or called anywhere in the codebase. |
| `fastapi` | `>=0.100.0` | ASGI Web framework serving REST API endpoints and dashboard HTML. | Healthy. Essential core dependency. |
| `uvicorn` | `>=0.20.0` | ASGI HTTP server running `api.py`. | Healthy. |
| `httpx` | `>=0.24.0` | Synchronous HTTP client dispatching Telegram alert messages. | Healthy. |
| `python-dotenv` | `>=1.0.0` | Loading `.env` file variables into Python runtime. | Healthy. |
| `pydantic` | `>=2.0.0` | Request body validation (`SensorReading`) and settings parsing. | Healthy. |

### Lockfile & Version-Pinning Assessment
- **Missing Lockfile**: The repository uses open-ended minimum constraints (`pandas>=1.3.0`, `fastapi>=0.100.0`) in `requirements.txt`. There is no `requirements.lock`, `Pipfile.lock`, or `poetry.lock`.
- **Risk**: Deployments are non-deterministic. A minor/major release update in underlying libraries (e.g. Pydantic or scikit-learn) could cause breaking changes in production.
- **Unused Dependency**: `tqdm` should be removed from `requirements.txt` to minimize footprint on edge gateways.

---

## 5. Code Quality Observations

### Inconsistent Naming & Threshold Configuration Discrepancies
1. **Conflicting Anomaly Score Thresholds**:
   - `config.py` sets `ANOMALY_SCORE_THRESHOLD = float(os.getenv("ANOMALY_SCORE_THRESHOLD", "0.08"))`.
   - `modules/inference.py` references `settings.ANOMALY_SCORE_THRESHOLD` (`0.08`).
   - `deployment/live_dashboard.py#L119` hardcodes threshold `0.08` in text label but checks `score < threshold`.
   - `notebooks/demo.ipynb#L129` uses hardcoded threshold `-0.15`.
   - `config/config.yaml#L54-57` specifies `percentile_rank: 1` and `std_dev_multiplier: 3` which are ignored during live API inference.
2. **State Leakage in Feature Extraction**:
   - `FeatureEngineer` (`modules/features.py`) maintains stateful instance variables (`self.prev_mean`, `self.rolling_means`). Reusing a single `FeatureEngineer` singleton across multiple concurrent sensor streams or non-sequential window batches will produce corrupted `delta_mean` and `rolling_mean_3` values.

### Dead Logic & Path Defects
1. **Broken Paths in `deployment/retrain.py`**:
   - Lines 56 & 58 reference `"../models/saved/isolation_forest.joblib"`. If executed from project root (`python deployment/retrain.py`), path resolution fails.
2. **Dead Code / Unused Imports**:
   - `tqdm` in `requirements.txt`.
   - `deployment/live_dashboard.py#L131-L136` contains commented-out figure text logic.

### Missing Error Handling, Type Annotations, & Concurrency Issues
1. **Lack of Type Hints**: Python modules (`modules/*.py`) lack systematic `typing` annotations on function parameters and return values.
2. **Thread Safety & Volatile State**:
   - `api.py` uses un-synchronized `global last_result, history`. In multi-worker Uvicorn configurations, incoming requests will write to isolated worker memory space, resulting in inconsistent `/status` responses.
   - History is capped in memory (`if len(history) > 20: history.pop(0)`). On API crash or restart, all metrics and telemetry history are lost.
3. **Firmware Execution Blocking**:
   - In `powertrace.ino#L224`, `emon.calcVI(40, 2000)` blocks execution for ~2 seconds during display refresh, delaying the 1-second sample interval timer loop.

### Security Observations
1. **Historical Secret Exposure in Git Logs**:
   - As documented in `SECURITY_REPORT.md`, Telegram Bot Tokens were previously committed in plaintext (e.g. `api.py#L15` in commit history). Although currently loaded from `.env`, historical git commit history retains the secret until scrubbed via `git-filter-repo` and revoked at Telegram `@BotFather`.
2. **Static Asset File Delivery Security**:
   - `api.py#L290-L298` opens `static/index.html` directly without configuring HTTP security headers (`Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`).

---

## 6. Configuration & Environment

### Config Files Overview
1. **`.env.example` / `.env`**: Controls server port, binding host, CORS allowed origins, Telegram bot credentials (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`), log levels, and anomaly thresholds.
2. **`config.py`**: Pydantic/dotenv initialization script that parses `.env`, validates formats via regular expressions, masks sensitive credentials in log streams via `SecretMaskingFilter`, and exposes a `settings` singleton.
3. **`config/config.yaml`**: Stores machine learning hyperparameters (`n_estimators`, `contamination`, `kernel`), feature selection lists, sliding window sizes (`[30, 60, 120]`), evaluation synthetic anomaly parameters, and file path locations.

### Environment Setup Vulnerabilities & Fragilities
- **Split Configuration Scheme**: Having runtime operational settings in `.env`/`config.py` and ML hyperparameters in `config/config.yaml` creates friction. Developers must update two separate configuration sources.
- **Hardcoded C++ Firmware Parameters**:
  - ESP32 server endpoint (`SERVER_URL`), WiFi SSID default (`PowerTrace-Setup`), voltage calibration (`vCalibration = 76`), and current calibration (`currCalibration = 55`) are hardcoded macro constants in `powertrace.ino`. Changing server IPs requires re-compiling and re-flashing ESP32 hardware.

---

## 7. Testing & CI/CD

### Test Coverage Assessment
- **Automated Unit Tests**: **0% Coverage**. The repository contains **no `tests/` directory** and no unit tests (`pytest` / `unittest`) for checking preprocessing functions, feature engineering math, Pydantic schemas, or endpoint handlers.
- **Integration & E2E Tests**: Missing. Verification currently relies on manual CLI execution (`python main.py --action evaluate`) or interactive execution in `demo.ipynb`.

### CI/CD Pipeline Assessment
- **Continuous Integration**: **None present**. No `.github/workflows/`, GitLab CI `.gitlab-ci.yml`, or Jenkinsfile configuration exists.
- **Build / Lint Verification**: Automated code formatting (e.g., `black`, `flake8`, `ruff`) and static type checking (`mypy`) are not enforced.

---

## 8. Documentation Gaps

### Documentation Organization & Completeness
1. **Documentation Over-saturation at Root**: 8 separate Markdown files at root cause clutter. Related operational guides (`ENVIRONMENT_SETUP.md`, `MIGRATION_GUIDE.md`, `SECURITY_REPORT.md`, `DEPENDENCY_AUDIT.md`, `ARCHITECTURE_REVIEW.md`) should be grouped under `docs/`.
2. **Missing Firmware Circuit & Wiring Diagrams**:
   - `README.md` and `powertrace.ino` provide pin numbers (GPIO 34 for current, GPIO 35 for voltage, I2C LCD address `0x27`) but lack circuit schematics, resistor divider values, CT sensor model specifications (e.g. SCT-013-000), or safety warnings for AC high-voltage monitoring.
3. **Undocumented API Endpoints & Payload Formats**:
   - `api.py` endpoint response structures (e.g., hardware safety check early returns vs standard predictions) are missing explicit Pydantic response models and OpenAPI schema docstrings.

---

## 9. Recommendations for Next Steps

### Prioritized Action Items (High / Medium / Low)

| Priority | Category | Recommendation / Action Item | Quick Win vs. Structural Change |
|---|---|---|---|
| **HIGH** | Testing | Add a comprehensive `tests/` suite using `pytest` to test `modules/features.py`, `config.py`, and `api.py` endpoints. | Quick Win |
| **HIGH** | Security / History | Revoke Telegram Bot Token via `@BotFather` and scrub historical git commit history using `git-filter-repo`. | Quick Win |
| **HIGH** | Architecture | Replace in-memory status dictionary in `api.py` with SQLite or Redis persistent storage to survive server restarts. | Structural Change |
| **MEDIUM** | Code Quality | Fix path resolution bugs in `deployment/retrain.py` by using absolute path building relative to script directory. | Quick Win |
| **MEDIUM** | State Safety | Refactor `FeatureEngineer` (`modules/features.py`) to eliminate stateful instance attributes or reset state explicitly per stream. | Structural Change |
| **MEDIUM** | CI/CD | Add GitHub Actions workflow (`.github/workflows/ci.yml`) for automated linting (`ruff`), type checks (`mypy`), and test execution. | Quick Win |
| **MEDIUM** | Documentation | Reorganize root documentation files into a clean `docs/` directory (`docs/security/`, `docs/architecture/`). | Quick Win |
| **LOW** | Dependencies | Create pinned `requirements.lock` file and remove unused `tqdm` package from `requirements.txt`. | Quick Win |
| **LOW** | Hardware Firmware | Add web portal configuration for ESP32 calibration values and API server target URL via `WiFiManager` custom parameters. | Structural Change |

### Recommended Refactored Folder Structure
To support scaling and maintainability, the codebase should evolve toward the following structure:

```
PowerTrace/
├── .github/
│   └── workflows/
│       └── ci.yml              # GitHub Actions CI pipeline for tests & linting
├── config/
│   └── config.yaml             # Hyperparameters & data paths
├── docs/                       # Consolidated documentation
│   ├── architecture.md
│   ├── dependency_audit.md
│   ├── environment_setup.md
│   ├── migration_guide.md
│   └── security_report.md
├── firmware/                   # Microcontroller C++ projects
│   └── powertrace_esp32/
│       └── powertrace_esp32.ino
├── src/                        # Main Python package source
│   ├── powertrace/
│   │   ├── __init__.py
│   │   ├── api/                # FastAPI routes, schemas, dependencies
│   │   │   ├── app.py
│   │   │   └── routes.py
│   │   ├── core/               # Centralized configuration & logging
│   │   │   └── config.py
│   │   ├── pipeline/           # ML processing modules
│   │   │   ├── data_generator.py
│   │   │   ├── evaluation.py
│   │   │   ├── features.py
│   │   │   ├── inference.py
│   │   │   ├── preprocessing.py
│   │   │   ├── thresholding.py
│   │   │   └── train.py
│   │   └── services/           # Alerting & background services
│   │       └── alerts.py
├── static/                     # Web dashboard frontend assets
│   └── index.html
├── tests/                      # Automated test suite
│   ├── test_api.py
│   ├── test_features.py
│   └── test_inference.py
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```
