from datetime import datetime, timedelta

import jwt
from flask import Blueprint, current_app, g, jsonify, request

from ..extensions import db
from ..models import Employee

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def issue_token(employee):
    now = datetime.utcnow()
    payload = {
        "sub": str(employee.id),
        "role": employee.role,
        "iat": now,
        "exp": now + current_app.config["JWT_EXPIRATION"],
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def require_auth(view):
    from functools import wraps

    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Authentication required"}), 401

        token = header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
        except jwt.InvalidTokenError:
            current_app.logger.warning("Invalid API token")
            return jsonify({"error": "Invalid or expired authentication token"}), 401

        employee = db.session.get(Employee, int(payload["sub"]))
        if not employee or not employee.is_active:
            return jsonify({"error": "Invalid or expired authentication token"}), 401
        g.current_user = employee
        return view(*args, **kwargs)

    return wrapped


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    employee = Employee.query.filter_by(email=email).first()
    if not employee or not employee.is_active or not employee.check_password(password):
        current_app.logger.warning("Authentication failed for identifier=%s", email)
        return jsonify({"error": "Invalid email or password"}), 401

    token = issue_token(employee)
    current_app.logger.info("Authentication success user_id=%s role=%s", employee.id, employee.role)
    return jsonify({"access_token": token, "user": employee.to_dict()}), 200


@auth_bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200
