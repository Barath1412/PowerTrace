"""
PowerTrace Centralized Configuration & Security Validation Module
Handles environment variable loading, strict validation, logging filters, and secret masking.
"""

import os
import re
import logging
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()


def mask_secret(value: Optional[str]) -> str:
    """Masks secret values for safe logging and diagnostics."""
    if not value:
        return "[NOT SET]"
    if len(value) <= 8:
        return "***MASKED***"
    return f"{value[:4]}...{value[-4:]}"


class SecretMaskingFilter(logging.Filter):
    """
    Logging filter to prevent sensitive information (tokens, keys, headers, secrets)
    from appearing in application logs.
    """

    def __init__(self, secrets_to_mask: Optional[List[str]] = None):
        super().__init__()
        self.secrets = [s for s in (secrets_to_mask or []) if s]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for secret in self.secrets:
                if secret and secret in record.msg:
                    record.msg = record.msg.replace(secret, mask_secret(secret))
        return True


class Settings:
    """
    Centralized Settings class with strict validation for environment variables.
    """

    def __init__(self):
        self.APP_ENV: str = os.getenv("APP_ENV", "development").lower()
        self.HOST: str = os.getenv("HOST", "0.0.0.0")
        self.PORT: int = self._validate_port(os.getenv("PORT", "8000"))
        self.CORS_ORIGINS: List[str] = self._validate_cors_origins(
            os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
        )
        self.TELEGRAM_BOT_TOKEN: Optional[str] = self._validate_telegram_token(
            os.getenv("TELEGRAM_BOT_TOKEN")
        )
        self.TELEGRAM_CHAT_ID: Optional[str] = self._validate_telegram_chat_id(
            os.getenv("TELEGRAM_CHAT_ID")
        )
        self.MODEL_CONFIG_PATH: str = os.getenv("MODEL_CONFIG_PATH", "config/config.yaml")
        self.ANOMALY_SCORE_THRESHOLD: float = float(os.getenv("ANOMALY_SCORE_THRESHOLD", "0.08"))
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

    @staticmethod
    def _validate_port(port_val: str) -> int:
        try:
            port = int(port_val)
            if not (1 <= port <= 65535):
                raise ValueError
            return port
        except ValueError:
            raise ValueError(f"Invalid PORT configuration: '{port_val}'. Must be an integer between 1 and 65535.")

    @staticmethod
    def _validate_cors_origins(origins_val: str) -> List[str]:
        origins = [o.strip() for o in origins_val.split(",") if o.strip()]
        if not origins:
            raise ValueError("CORS_ORIGINS configuration cannot be empty.")
        for origin in origins:
            if origin != "*" and not (origin.startswith("http://") or origin.startswith("https://")):
                raise ValueError(f"Invalid CORS origin '{origin}'. Must begin with 'http://', 'https://', or be '*'.")
        return origins

    @staticmethod
    def _validate_telegram_token(token: Optional[str]) -> Optional[str]:
        if not token or token == "your_telegram_bot_token_here":
            return None
        # Telegram bot token format: <bot_id>:<hash>
        pattern = r"^\d+:[A-Za-z0-9_-]{35,}$"
        if not re.match(pattern, token):
            raise ValueError(
                f"Invalid TELEGRAM_BOT_TOKEN format: '{mask_secret(token)}'. "
                "Expected format '<bot_id>:<alphanumeric_hash>' (e.g. 123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ)."
            )
        return token

    @staticmethod
    def _validate_telegram_chat_id(chat_id: Optional[str]) -> Optional[str]:
        if not chat_id or chat_id == "your_telegram_chat_id_here":
            return None
        pattern = r"^-?\d+$"
        if not re.match(pattern, chat_id):
            raise ValueError(
                f"Invalid TELEGRAM_CHAT_ID format: '{chat_id}'. Must be a numeric string or negative numeric string."
            )
        return chat_id


# Single instance singleton for system-wide consumption
settings = Settings()

# Configure logging system-wide
logger = logging.getLogger("PowerTrace")
log_level = getattr(logging, settings.LOG_LEVEL, logging.INFO)
logger.setLevel(log_level)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Add secret masking filter
sensitive_items = [settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID]
logger.addFilter(SecretMaskingFilter(sensitive_items))
