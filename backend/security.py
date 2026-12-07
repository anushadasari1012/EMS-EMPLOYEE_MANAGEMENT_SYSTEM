from functools import wraps
from datetime import datetime, timedelta, timezone
import jwt
from flask import current_app, request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from models import User, AuditLog

def hash_password(password):
    return generate_password_hash(password)

def verify_password(password, password_hash):
    return check_password_hash(password_hash, password)

def create_token(user):
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user.id), "role": user.role, "iat": now,
               "exp": now + timedelta(minutes=current_app.config["JWT_ACCESS_TOKEN_EXPIRES_MINUTES"])}
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")

def token_required(roles=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return jsonify({"error": "Authentication token is required"}), 401
            try:
                payload = jwt.decode(header.split(" ", 1)[1], current_app.config["JWT_SECRET_KEY"],
                                     algorithms=["HS256"])
                user = db.session.get(User, int(payload["sub"]))
            except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
                return jsonify({"error": "Invalid or expired token"}), 401
            if not user or not user.is_active:
                return jsonify({"error": "Account is inactive or unavailable"}), 401
            if roles and user.role not in roles:
                return jsonify({"error": "You do not have permission"}), 403
            g.current_user = user
            return view(*args, **kwargs)
        return wrapped
    return decorator

def audit(action, details=""):
    row = AuditLog(user_id=getattr(g, "current_user", None).id if getattr(g, "current_user", None) else None,
                   action=action, details=details)
    db.session.add(row)
