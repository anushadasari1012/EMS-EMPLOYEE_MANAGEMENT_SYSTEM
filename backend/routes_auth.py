from datetime import datetime
from flask import Blueprint, request, jsonify, g
from extensions import db
from models import User
from security import verify_password, create_token, token_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = User.query.filter_by(username=username).first()
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        return jsonify({"error": "Invalid username or password"}), 401
    user.last_login = datetime.utcnow()
    db.session.commit()
    return jsonify({"access_token": create_token(user),
                    "user": {"id": user.id, "username": user.username, "role": user.role,
                             "employee": user.employee.to_dict() if user.employee else None}})

@auth_bp.get("/me")
@token_required()
def me():
    u = g.current_user
    return jsonify({"id": u.id, "username": u.username, "role": u.role,
                    "employee": u.employee.to_dict() if u.employee else None})
