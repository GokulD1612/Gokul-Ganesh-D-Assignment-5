import os

from flask import Flask, jsonify

from .config import Config, TestingConfig
from .extensions import cache, db
from .logging_config import configure_logging


def create_app(config_object=None):
    app = Flask(__name__)
    if config_object:
        app.config.from_object(config_object)
    elif os.environ.get("FLASK_ENV") == "testing":
        app.config.from_object(TestingConfig)
    else:
        app.config.from_object(Config)

    db.init_app(app)
    cache.init_app(app)
    configure_logging(app)

    from .routes.auth import auth_bp
    from .routes.leaves import leaves_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(leaves_bp)

    @app.get("/")
    def api_root():
        return jsonify({
            "name": "Employee Leave Management API",
            "status": "running",
            "login_endpoint": "/api/auth/login",
        }), 200

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unexpected server error")
        return jsonify({"error": "An unexpected error occurred"}), 500

    with app.app_context():
        db.create_all()
        seed_database(app)

    app.logger.info("API application startup completed")
    return app


def seed_database(app):
    from .models import Employee

    admin = Employee.query.filter_by(email="admin@example.com").first()
    if not admin:
        admin = Employee(full_name="System Administrator", email="admin@example.com", role="Admin", is_active=True)
        admin.set_password("Admin123!")
        db.session.add(admin)

    employee = Employee.query.filter_by(email="employee@example.com").first()
    if not employee:
        employee = Employee(full_name="Test Employee", email="employee@example.com", role="Employee", is_active=True)
        employee.set_password("Employee123!")
        db.session.add(employee)

    db.session.commit()
