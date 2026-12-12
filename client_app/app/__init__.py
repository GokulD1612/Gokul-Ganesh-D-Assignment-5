import os

from flask import Flask


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("CLIENT_SECRET_KEY", "development-client-secret-change-me"),
        API_BASE_URL=os.environ.get("API_BASE_URL", "http://127.0.0.1:5001"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    )
    if config_object:
        app.config.from_object(config_object)

    from .logging_config import configure_logging
    configure_logging(app)

    from .routes import client_bp
    app.register_blueprint(client_bp)

    return app
