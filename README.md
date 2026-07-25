# PowerTrace: Household Electricity Anomaly Detection System

PowerTrace is a production-grade, unsupervised machine learning anomaly detection system for high-frequency electrical current data (1-second resolution). Designed for real-time edge monitoring (ESP32 microcontrollers and Raspberry Pi edge gateways) and REST API integration.

---

## Key Features

- **Unsupervised Anomaly Detection**: Built on Isolation Forest, Local Outlier Factor (LOF), and One-Class SVM.
- **Hardware Integration**: ESP32 C++ firmware (`powertrace.ino`) with real-time EmonLib AC current sampling.
- **FastAPI REST Service**: Production API (`api.py`) for receiving sensor batches, running ML inference, and serving live dashboards.
- **Automated Alerts**: Real-time Telegram alert integration for critical hardware faults (sensor disconnects, sensor lockup, overcurrent, sustained high loads).
- **Hardened Configuration**: Zero-hardcoded-secrets policy using `.env` environment loading and strict Pydantic validation.

---

## Project Structure

```
PowerTrace/
├── config.py             # Centralized settings loader, regex validator & secret-masking logger
├── api.py                # FastAPI REST server & Telegram notification engine
├── main.py               # CLI entrypoint for data generation, training, and evaluation
├── powertrace.ino        # ESP32 firmware for hardware sampling & LCD feedback
├── config/
│   └── config.yaml       # ML pipeline hyperparameters & dataset settings
├── data/                 # Raw and processed datasets (git-ignored)
├── models/               # Serialized ML models and scalers (git-ignored)
├── modules/              # Preprocessing, feature engineering, training, inference
├── deployment/           # Edge inference & live dashboard animation scripts
├── static/               # HTML5/JS live monitoring dashboard
├── .env.example          # Environment variable template with placeholders
├── requirements.txt      # Python dependencies
├── SECURITY.md           # Vulnerability disclosure & secret management policy
└── README.md             # Project documentation
```

---

## Installation & Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/Barath1412/PowerTrace.git
   cd PowerTrace
   ```

2. **Set Up Python Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` to configure your server port, CORS origins, and Telegram Bot credentials:
   ```ini
   APP_ENV=development
   HOST=0.0.0.0
   PORT=8000
   CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
   TELEGRAM_BOT_TOKEN=your_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ```

---

## Running the Application

### 1. Launch the REST API Server
```bash
python api.py
```
The server will start at `http://localhost:8000`. You can view:
- **API Health Check**: `GET /health`
- **Live Monitoring Dashboard**: `GET /dashboard`
- **Current System Status**: `GET /status`
- **Recent Alarm History**: `GET /history`

### 2. Machine Learning CLI Operations
- **Generate Synthetic Training Data**:
  ```bash
  python main.py --action generate_data
  ```
- **Train Anomaly Detection Models**:
  ```bash
  python main.py --action train
  ```
- **Evaluate Model Performance**:
  ```bash
  python main.py --action evaluate
  ```

---

## Security Notes

- **Never Commit `.env`**: Local `.env` files are strictly excluded in `.gitignore`.
- **Secret Scanning Guidance**: If a secret was previously committed to git history, revoking the token at the provider (Telegram `@BotFather`) is required immediately. See `SECURITY_REPORT.md` for instructions on scrubbing git commit history using `git-filter-repo`.
- **Log Masking**: Sensitive tokens and credentials are automatically masked in log outputs.

---

## License

MIT License. See [LICENSE](file:///c:/Users/latha/OneDrive/Desktop/PowerTrace-main/PowerTrace-main/LICENSE) for details.
