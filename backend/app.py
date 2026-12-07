
import os
from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from extensions import db
from models import User, LeaveType
from security import hash_password

from routes_auth import auth_bp
from routes_employees import employees_bp
from routes_leaves import leaves_bp
from routes_reports import reports_bp
from routes_attendance import attendance_bp
from routes_salary import salary_bp
from routes_exports import exports_bp
from routes_dashboard import dashboard_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": [
                    os.getenv(
                        "FRONTEND_ORIGIN",
                        "http://localhost:5173"
                    )
                ]
            }
        }
    )

    db.init_app(app)

    # Register all application routes
    blueprints = [
        auth_bp,
        employees_bp,
        leaves_bp,
        reports_bp,
        attendance_bp,
        salary_bp,
        exports_bp,
        dashboard_bp
    ]

    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    # Homepage
    @app.get("/")
    def home():
        return jsonify({
            "status": "ok",
            "message": "Welcome to Employee Management System API"
        })

    # Backend health check
    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "message": "EMS API is running"
        })

    # Create database tables and default records
    with app.app_context():
        db.create_all()

        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "ChangeThis@123")

        if not User.query.filter_by(username=username).first():
            admin = User(
                username=username,
                password_hash=hash_password(password),
                role="ADMIN",
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()

        defaults = [
            ("CL", 12, True),
            ("SL", 12, True),
            ("PL", 15, True),
            ("LOP", 0, False)
        ]

        for name, limit, paid in defaults:
            if not LeaveType.query.filter_by(name=name).first():
                leave_type = LeaveType(
                    name=name,
                    annual_limit=limit,
                    is_paid=paid,
                    is_active=True
                )
                db.session.add(leave_type)

        db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
