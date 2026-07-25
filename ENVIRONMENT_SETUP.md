# PowerTrace Environment Setup & Operations Manual

This guide provides setup instructions for local development, edge gateway deployments, and production server hosting.

---

## 1. Environment Variables Reference Table

| Variable Name | Required | Default Value | Format / Regex | Description |
|---|---|---|---|---|
| `APP_ENV` | No | `development` | `development` \| `staging` \| `production` | Deployment environment mode |
| `HOST` | No | `0.0.0.0` | IP string / hostname | Binding IP address for uvicorn server |
| `PORT` | No | `8000` | Integer (`1` - `65535`) | TCP port for uvicorn server |
| `CORS_ORIGINS` | No | `http://localhost:8000...` | Comma-separated URIs | Allowed HTTP origins for web clients |
| `TELEGRAM_BOT_TOKEN` | Yes* | None | `^\d+:[A-Za-z0-9_-]{35,}$` | Telegram BotFather API token |
| `TELEGRAM_CHAT_ID` | Yes* | None | `^-?\d+$` | Target Telegram Chat / Group ID |
| `MODEL_CONFIG_PATH` | No | `config/config.yaml` | Relative file path | Path to ML pipeline YAML config |
| `ANOMALY_SCORE_THRESHOLD` | No | `0.08` | Float (`0.0` - `1.0`) | Isolation Forest anomaly decision boundary |
| `LOG_LEVEL` | No | `INFO` | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` | Logging verbosity |

*\*Optional for local ML testing, required for Telegram alert notifications.*

---

## 2. Developer Quick Start

### 2.1 Clone & Dependencies
```bash
git clone https://github.com/Barath1412/PowerTrace.git
cd PowerTrace
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2.2 Environment File
```bash
cp .env.example .env
# Edit .env with your local credentials
```

### 2.3 Verification Command
Verify configuration validation:
```bash
python -c "import config; print('Config status:', bool(config.settings))"
```

---

## 3. Running Services

### 3.1 REST API & Live Dashboard Engine
```bash
python api.py
```
- Web Dashboard: `http://localhost:8000/dashboard`
- API Health Check: `http://localhost:8000/health`

### 3.2 Machine Learning CLI Operations
```bash
# Generate synthetic dataset
python main.py --action generate_data

# Train ML models
python main.py --action train

# Run model evaluation against anomaly scenarios
python main.py --action evaluate
```

### 3.3 Headless Edge Daemon (Raspberry Pi)
```bash
python deployment/edge_inference.py
```
Logs anomalies continuously to `anomalies.log`.
