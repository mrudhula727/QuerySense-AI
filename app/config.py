"""Application configuration loaded from environment variables (SRS NFR-5, NFR-15)."""

import os
from dotenv import load_dotenv

load_dotenv()
load_dotenv(".env.local", override=True)


class Config:
    """Base configuration class."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-change-me")
    APP_PORT = int(os.getenv("APP_PORT", "5000"))
    DEBUG = os.getenv("FLASK_ENV", "production") == "development"

    # PostgreSQL / Neon DB settings
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "querysense_ai")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_SSLMODE = os.getenv("DB_SSLMODE", "require")

    # SMTP settings (SRS FR-5.9)
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_DEFAULT_SENDER = os.getenv("SMTP_DEFAULT_SENDER", "noreply@querysense.local")

    # ML configuration
    ML_MODEL_PATH = os.getenv("ML_MODEL_PATH", "ml/artifacts/complaint_classifier.joblib")
    ML_CONFIDENCE_THRESHOLD = float(os.getenv("ML_CONFIDENCE_THRESHOLD", "0.55"))

    # Worker settings
    EMAIL_MAX_RETRIES = int(os.getenv("EMAIL_MAX_RETRIES", "3"))
    EMAIL_WORKER_POLL_SECONDS = int(os.getenv("EMAIL_WORKER_POLL_SECONDS", "10"))
    SLA_WORKER_POLL_SECONDS = int(os.getenv("SLA_WORKER_POLL_SECONDS", "60"))

    # Upload restrictions (SRS FR-2.5, NFR-6)
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024
    ALLOWED_UPLOAD_EXTENSIONS = set(
        ext.strip().lower()
        for ext in os.getenv("ALLOWED_UPLOAD_EXTENSIONS", "pdf,png,jpg,jpeg,txt").split(",")
        if ext.strip()
    )


class TestingConfig(Config):
    """Testing configuration."""

    TESTING = True
    DEBUG = True
