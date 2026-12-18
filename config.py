"""
config.py
------------------------------------------------------------------------
Central configuration for the AI Resume Screening and Smart Candidate
Ranking System. Keeps all environment-driven settings, upload limits
and third-party API keys in one place so routes/services never touch
os.environ directly.
------------------------------------------------------------------------
"""

import os
from datetime import timedelta

# Base directory of the project (folder that contains this file)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by every environment."""

    # -------------------------------------------------------------
    # Flask core
    # -------------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # -------------------------------------------------------------
    # Database (SQLite)
    # -------------------------------------------------------------
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'resume.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False}
    }

    # -------------------------------------------------------------
    # Session
    # -------------------------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # -------------------------------------------------------------
    # File uploads
    # -------------------------------------------------------------
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "backend", "static", "uploads")
    RESUME_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "resumes")
    JD_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "job_descriptions")
    ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx"}
    ALLOWED_JD_EXTENSIONS = {"pdf", "txt"}
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB per upload

    # -------------------------------------------------------------
    # Google Gemini API
    # -------------------------------------------------------------
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

    # -------------------------------------------------------------
    # Scoring weights (used by services/scoring.py & algorithms/*)
    # -------------------------------------------------------------
    RANKING_WEIGHTS = {
        "resume_score": 0.30,
        "job_match": 0.35,
        "skills": 0.15,
        "experience": 0.10,
        "projects": 0.05,
        "education": 0.05,
    }

    @staticmethod
    def init_app(app):
        """Create required folders on startup."""
        os.makedirs(Config.RESUME_UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.JD_UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
