import logging
import os
import secrets

import requests
from flask import (Blueprint, current_app, jsonify, redirect, render_template,
                   request, session, url_for)

client_bp = Blueprint("client", __name__)

logger = logging.getLogger("client_app")


def ensure_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def require_login():
    return bool(session.get("access_token") and session.get("user"))


def csrf_valid():
    supplied = request.headers.get("X-CSRF-Token")
    if not supplied:
        data = request.get_json(silent=True)
        if isinstance(data, dict):
            supplied = data.get("csrf_token")
        if not supplied:
            supplied = request.form.get("csrf_token")
    return bool(supplied and supplied == session.get("csrf_token"))


def api_headers():
    return {"Authorization": f"Bearer {session['access_token']}"}


def api_request(method, path, **kwargs):
    url = current_app.config["API_BASE_URL"].rstrip("/") + path
    try:
        response = requests.request(method, url, timeout=10, **kwargs)
        try:
            payload = response.json()
        except ValueError:
            payload = {"error": "The API returned an invalid response"}
        return response.status_code, payload
    except requests.RequestException:
        logger.exception("API request failed")
        return 502, {"error": "The API service is unavailable"}


@client_bp.before_app_request
def protect_state_changes():
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.endpoint == "client.login":
            return None
        if require_login() and not csrf_valid():
            return jsonify({"error": "Invalid CSRF token"}), 403


@client_bp.get("/")
def index():
    ensure_csrf_token()
    if require_login():
        return redirect(url_for("client.dashboard"))
    return redirect(url_for("client.login_page"))


@client_bp.get("/login")
def login_page():
    ensure_csrf_token()
    if require_login():
        return redirect(url_for("client.dashboard"))
    return render_template("login.html", csrf_token=session["csrf_token"])


@client_bp.post("/login")
def login():
    ensure_csrf_token()
    data = request.get_json(silent=True)
    if not data:
        data = request.form.to_dict()
    if not csrf_valid():
        return jsonify({"error": "Invalid CSRF token"}), 403

    status, payload = api_request("POST", "/api/auth/login", json=data)
    if status != 200:
        logger.warning("Client login rejected status=%s", status)
        return jsonify(payload), status

    session.clear()
    session["access_token"] = payload["access_token"]
    session["user"] = payload["user"]
    ensure_csrf_token()
    logger.info("Client login success user_id=%s", payload["user"].get("id"))
    return jsonify({"user": payload["user"]}), 200


@client_bp.post("/logout")
def logout():
    session.clear()
    ensure_csrf_token()
    logger.info("Client logout completed")
    return jsonify({"message": "Logged out"}), 200


@client_bp.get("/dashboard")
def dashboard():
    ensure_csrf_token()
    if not require_login():
        return redirect(url_for("client.login_page"))
    return render_template("dashboard.html", user=session["user"], csrf_token=session["csrf_token"])


@client_bp.get("/api/leaves")
def proxy_leaves():
    if not require_login():
        return jsonify({"error": "Authentication required"}), 401
    status, payload = api_request("GET", "/api/leaves", headers=api_headers(), params=request.args)
    if status == 401:
        session.clear()
        return jsonify({"error": "Session expired", "login_required": True}), 401
    return jsonify(payload), status


@client_bp.post("/api/leaves")
def proxy_create_leave():
    if not require_login():
        return jsonify({"error": "Authentication required"}), 401
    status, payload = api_request("POST", "/api/leaves", headers=api_headers(), json=request.get_json(silent=True) or {})
    if status == 401:
        session.clear()
        return jsonify({"error": "Session expired", "login_required": True}), 401
    return jsonify(payload), status


@client_bp.route("/api/leaves/<int:leave_id>", methods=["PUT", "PATCH", "DELETE"])
def proxy_leave(leave_id):
    if not require_login():
        return jsonify({"error": "Authentication required"}), 401
    kwargs = {"headers": api_headers()}
    if request.method != "DELETE":
        kwargs["json"] = request.get_json(silent=True) or {}
    status, payload = api_request(request.method, f"/api/leaves/{leave_id}", **kwargs)
    if status == 401:
        session.clear()
        return jsonify({"error": "Session expired", "login_required": True}), 401
    return jsonify(payload), status


@client_bp.patch("/api/leaves/<int:leave_id>/decision")
def proxy_decision(leave_id):
    if not require_login():
        return jsonify({"error": "Authentication required"}), 401
    status, payload = api_request(
        "PATCH",
        f"/api/leaves/{leave_id}/decision",
        headers=api_headers(),
        json=request.get_json(silent=True) or {},
    )
    if status == 401:
        session.clear()
        return jsonify({"error": "Session expired", "login_required": True}), 401
    return jsonify(payload), status
