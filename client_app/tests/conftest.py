import pytest

from client_app.app import create_app


class ClientTestingConfig:
    TESTING = True
    SECRET_KEY = "test-client-secret"
    API_BASE_URL = "http://127.0.0.1:5999"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


@pytest.fixture
def app():
    application = create_app(ClientTestingConfig)
    return application


@pytest.fixture
def client(app):
    return app.test_client()
