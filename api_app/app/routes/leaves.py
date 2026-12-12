from datetime import datetime

from flask import Blueprint, current_app, g, jsonify, request

from ..extensions import cache, db
from ..models import Employee, LeaveRequest
from .auth import require_auth

leaves_bp = Blueprint("leaves", __name__, url_prefix="/api/leaves")

VALID_LEAVE_TYPES = {"Casual", "Sick", "Annual", "Unpaid"}
VALID_STATUSES = {"Pending", "Approved", "Rejected"}


def parse_date(value, field_name):
    if not value:
        raise ValueError(f"{field_name} is required")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must use YYYY-MM-DD format")


def validate_leave_payload(data, require_reason=True):
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")

    leave_type = (data.get("leave_type") or "").strip()
    reason = (data.get("reason") or "").strip()
    if not leave_type:
        raise ValueError("leave_type is required")
    if leave_type not in VALID_LEAVE_TYPES:
        raise ValueError("leave_type is invalid")
    if require_reason and not reason:
        raise ValueError("reason is required")

    start_date = parse_date(data.get("start_date"), "start_date")
    end_date = parse_date(data.get("end_date"), "end_date")
    if end_date < start_date:
        raise ValueError("end_date must not precede start_date")

    return leave_type, start_date, end_date, reason


def invalidate_leave_cache():
    cache.clear()


@leaves_bp.get("")
@require_auth
def list_leaves():
    user = g.current_user
    status = request.args.get("status")
    employee_id = request.args.get("employee_id", type=int)

    if status and status not in VALID_STATUSES:
        return jsonify({"error": "Invalid status filter"}), 400

    cache_key = f"leave-list:{user.role}:{user.id}:{status or 'all'}:{employee_id or 'all'}"
    cached = cache.get(cache_key)
    if cached is not None:
        return jsonify({"items": cached, "count": len(cached), "cache_hit": True}), 200

    query = LeaveRequest.query
    if user.role == "Employee":
        query = query.filter_by(employee_id=user.id)
    elif employee_id:
        query = query.filter_by(employee_id=employee_id)

    if status:
        query = query.filter_by(status=status)

    items = [item.to_dict() for item in query.order_by(LeaveRequest.created_at.desc()).all()]
    cache.set(cache_key, items, timeout=current_app.config["CACHE_DEFAULT_TIMEOUT"])
    return jsonify({"items": items, "count": len(items), "cache_hit": False}), 200


@leaves_bp.post("")
@require_auth
def create_leave():
    user = g.current_user
    if user.role != "Employee":
        current_app.logger.warning("Authorization denied create_leave user_id=%s role=%s", user.id, user.role)
        return jsonify({"error": "Only employees can create leave requests"}), 403

    data = request.get_json(silent=True)
    try:
        leave_type, start_date, end_date, reason = validate_leave_payload(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    leave = LeaveRequest(
        employee_id=user.id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        reason=reason,
        status="Pending",
    )
    db.session.add(leave)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave request created request_id=%s actor_id=%s", leave.id, user.id)
    return jsonify({"leave": leave.to_dict()}), 201


@leaves_bp.get("/<int:leave_id>")
@require_auth
def get_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    user = g.current_user
    if not leave or (user.role != "Admin" and leave.employee_id != user.id):
        return jsonify({"error": "Leave request not found"}), 404
    return jsonify({"leave": leave.to_dict()}), 200


@leaves_bp.route("/<int:leave_id>", methods=["PUT", "PATCH"])
@require_auth
def update_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    user = g.current_user
    if not leave or leave.employee_id != user.id:
        return jsonify({"error": "Leave request not found"}), 404
    if user.role != "Employee":
        return jsonify({"error": "Only the employee owner can update a request"}), 403
    if leave.status != "Pending":
        return jsonify({"error": "Only pending leave requests can be updated"}), 400

    data = request.get_json(silent=True)
    try:
        leave_type, start_date, end_date, reason = validate_leave_payload(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    leave.leave_type = leave_type
    leave.start_date = start_date
    leave.end_date = end_date
    leave.reason = reason
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave request updated request_id=%s actor_id=%s", leave.id, user.id)
    return jsonify({"leave": leave.to_dict()}), 200


@leaves_bp.delete("/<int:leave_id>")
@require_auth
def delete_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    user = g.current_user
    if user.role != "Employee":
        return jsonify({"error": "Only employees can cancel leave requests"}), 403
    if not leave or leave.employee_id != user.id:
        return jsonify({"error": "Leave request not found"}), 404
    if leave.status != "Pending":
        return jsonify({"error": "Only pending leave requests can be cancelled"}), 400

    db.session.delete(leave)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave request cancelled request_id=%s actor_id=%s", leave_id, user.id)
    return jsonify({"message": "Leave request cancelled"}), 200


@leaves_bp.patch("/<int:leave_id>/decision")
@require_auth
def decide_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    user = g.current_user
    if not leave:
        return jsonify({"error": "Leave request not found"}), 404
    if user.role != "Admin":
        current_app.logger.warning("Authorization denied decision request_id=%s user_id=%s", leave_id, user.id)
        return jsonify({"error": "Administrator permission required"}), 403
    if leave.status != "Pending":
        return jsonify({"error": "Only pending leave requests can be decided"}), 400

    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in {"Approved", "Rejected"}:
        return jsonify({"error": "status must be Approved or Rejected"}), 400

    leave.status = status
    leave.admin_comment = (data.get("admin_comment") or "").strip() or None
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave request decided request_id=%s actor_id=%s status=%s", leave.id, user.id, status)
    return jsonify({"leave": leave.to_dict()}), 200
