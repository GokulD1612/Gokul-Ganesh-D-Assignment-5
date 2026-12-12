import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get("API_SECRET_KEY", "development-api-secret-change-me-32-chars")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "development-jwt-secret-change-me-32-chars")
    JWT_EXPIRATION = timedelta(hours=8)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///leave_management.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 60


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_SECRET_KEY = "test-jwt-secret-key-at-least-32-chars"
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 60
