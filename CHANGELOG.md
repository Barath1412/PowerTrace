# PowerTrace Changelog

All notable changes to this project are documented in this file. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.1.0] - 2026-07-25 (Security Hardening & Enterprise Architecture Release)

### Added
- **Centralized Settings Module (`config.py`)**: Created centralized configuration loader using `python-dotenv` with regex validation for Telegram tokens, chat IDs, server ports, hosts, and CORS origins.
- **Secret Masking Log Filter (`SecretMaskingFilter`)**: Integrated logging filter to automatically intercept and mask sensitive credentials from application log streams.
- **Environment Template (`.env.example`)**: Added sanitized configuration template file for development and production deployments.
- **Security Policy (`SECURITY.md`)**: Created public vulnerability disclosure policy and secret rotation guidelines.
- **Documentation Package**: Generated `SECURITY_REPORT.md`, `ARCHITECTURE_REVIEW.md`, `DEPENDENCY_AUDIT.md`, `MIGRATION_GUIDE.md`, `ENVIRONMENT_SETUP.md`, and `LICENSE`.
- **Dependencies**: Added missing runtime packages to `requirements.txt` (`fastapi`, `uvicorn`, `httpx`, `python-dotenv`, `pydantic`).

### Changed
- **`api.py`**: Refactored to eliminate hardcoded Telegram credentials (`TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`), restricted CORS origins via `CORS_ORIGINS`, added input payload validation, ISO timestamp parsing error handling, and structured logging.
- **`powertrace.ino`**: Sanitized hardcoded Ngrok tunnel URL in ESP32 firmware, added configurable macro fallback, and set 5000ms HTTP request timeout.
- **`deployment/edge_inference.py`**: Refactored to import centralized threshold settings (`ANOMALY_SCORE_THRESHOLD`) and logging framework.
- **`deployment/live_dashboard.py`**: Updated threshold logic to reference central settings.
- **`modules/inference.py`**: Replaced hardcoded anomaly threshold (`0.08`) with centralized `settings.ANOMALY_SCORE_THRESHOLD`.
- **`.gitignore`**: Hardened git ignore rules to strictly exclude `.env`, `.env.local`, `.idea/`, `.vscode/`, `*.log`, and compiled Python binaries. Verified untracked status via `git check-ignore`.

### Fixed
- **Exposed Telegram Bot Token (`SEC-01`)**: Removed plaintext bot token from `api.py#L15`.
- **Exposed Telegram Chat ID (`SEC-02`)**: Removed plaintext chat ID from `api.py#L16`.
- **Silent Exception Swallowing (`SEC-05`)**: Replaced bare `except Exception: pass` in Telegram alert dispatcher with structured error logging.

---

## [1.0.0] - 2026-01-15 (Initial Release)
- Initial release of PowerTrace Anomaly Detection System with synthetic data generation, Isolation Forest pipeline, and basic REST endpoints.
