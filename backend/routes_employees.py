from datetime import date
from flask import Blueprint, request, jsonify, g
from sqlalchemy import or_
from extensions import db
from models import Employee, User
from security import hash_password, token_required, audit

employees_bp = Blueprint("employees", __name__, url_prefix="/api/employees")

def parse_date(value, label, required=False):
    if not value:
        if required: raise ValueError(f"{label} is required")
        return None
    try: return date.fromisoformat(value)
    except (TypeError, ValueError): raise ValueError(f"{label} must be YYYY-MM-DD")

@employees_bp.get("")
@token_required()
def list_employees():
    q = Employee.query
    if g.current_user.role != "ADMIN":
        q = q.filter_by(user_id=g.current_user.id)
    else:
        search = request.args.get("search", "").strip()
        dept = request.args.get("department", "").strip()
        status = request.args.get("status", "").strip()
        if search:
            q = q.filter(or_(Employee.full_name.ilike(f"%{search}%"),
                             Employee.employee_code.ilike(f"%{search}%"),
                             Employee.email.ilike(f"%{search}%")))
        if dept: q = q.filter_by(department=dept)
        if status: q = q.filter_by(status=status)
    return jsonify([x.to_dict() for x in q.order_by(Employee.id.desc()).all()])

@employees_bp.get("/<int:employee_id>")
@token_required()
def get_employee(employee_id):
    e = db.session.get(Employee, employee_id)
    if not e: return jsonify({"error":"Employee not found"}),404
    if g.current_user.role != "ADMIN" and e.user_id != g.current_user.id:
        return jsonify({"error":"Access denied"}),403
    return jsonify(e.to_dict())

@employees_bp.post("")
@token_required(roles=["ADMIN"])
def create_employee():
    d = request.get_json(silent=True) or {}
    required = ["full_name","email","department","designation","username","password","date_of_joining"]
    missing = [k for k in required if not str(d.get(k,"")).strip()]
    if missing: return jsonify({"error":"Missing: "+", ".join(missing)}),400
    if len(d["password"]) < 8: return jsonify({"error":"Password must be at least 8 characters"}),400
    email = d["email"].strip().lower()
    username = d["username"].strip()
    if User.query.filter_by(username=username).first(): return jsonify({"error":"Username already exists"}),409
    if Employee.query.filter_by(email=email).first(): return jsonify({"error":"Email already exists"}),409
    try:
        doj = parse_date(d["date_of_joining"],"Date of joining",True)
        dob = parse_date(d.get("date_of_birth"),"Date of birth")
        if dob and dob >= date.today(): raise ValueError("Date of birth must be in the past")
        if doj > date.today(): raise ValueError("Date of joining cannot be in the future")
    except ValueError as ex: return jsonify({"error":str(ex)}),400
    try:
        u = User(username=username,password_hash=hash_password(d["password"]),role="EMPLOYEE",is_active=True)
        db.session.add(u); db.session.flush()
        e = Employee(employee_code=f"EMP{u.id:05d}",full_name=d["full_name"].strip(),
            gender=d.get("gender"),date_of_birth=dob,mobile=d.get("mobile"),email=email,
            address=d.get("address"),date_of_joining=doj,department=d["department"].strip(),
            designation=d["designation"].strip(),reporting_manager=d.get("reporting_manager"),
            employment_type=d.get("employment_type","Permanent"),status="Active",
            current_salary=float(d.get("current_salary") or 0),user_id=u.id)
        db.session.add(e); audit("EMPLOYEE_CREATED",f"Created {e.employee_code}")
        db.session.commit()
        return jsonify({"message":"Employee created","employee":e.to_dict()}),201
    except Exception:
        db.session.rollback()
        return jsonify({"error":"Could not create employee. Check unique values and database connection."}),500

@employees_bp.put("/<int:employee_id>")
@token_required(roles=["ADMIN"])
def update_employee(employee_id):
    e = db.session.get(Employee,employee_id)
    if not e: return jsonify({"error":"Employee not found"}),404
    d = request.get_json(silent=True) or {}
    try:
        if "email" in d:
            email=d["email"].strip().lower()
            if Employee.query.filter(Employee.email==email,Employee.id!=e.id).first():
                return jsonify({"error":"Email already exists"}),409
            e.email=email
        for key in ["full_name","gender","mobile","address","department","designation",
                    "reporting_manager","employment_type","status"]:
            if key in d: setattr(e,key,d[key])
        if "date_of_birth" in d: e.date_of_birth=parse_date(d["date_of_birth"],"Date of birth")
        if "date_of_joining" in d: e.date_of_joining=parse_date(d["date_of_joining"],"Date of joining",True)
        if not e.full_name.strip(): raise ValueError("Name is required")
        if e.status not in ("Active","Inactive"): raise ValueError("Invalid status")
        if e.employment_type not in ("Permanent","Contract","Intern"): raise ValueError("Invalid employment type")
        e.user.is_active = e.status == "Active"
        audit("EMPLOYEE_UPDATED",f"Updated {e.employee_code}")
        db.session.commit()
        return jsonify({"message":"Employee updated","employee":e.to_dict()})
    except ValueError as ex:
        db.session.rollback(); return jsonify({"error":str(ex)}),400
    except Exception:
        db.session.rollback(); return jsonify({"error":"Could not update employee"}),500

@employees_bp.patch("/<int:employee_id>/status")
@token_required(roles=["ADMIN"])
def employee_status(employee_id):
    e=db.session.get(Employee,employee_id)
    if not e:return jsonify({"error":"Employee not found"}),404
    status=(request.get_json(silent=True) or {}).get("status")
    if status not in ("Active","Inactive"):return jsonify({"error":"Status must be Active or Inactive"}),400
    e.status=status;e.user.is_active=(status=="Active")
    audit("EMPLOYEE_STATUS_CHANGED",f"{e.employee_code}: {status}")
    db.session.commit()
    return jsonify({"message":f"Employee {status.lower()} successfully"})

@employees_bp.patch("/<int:employee_id>/reset-password")
@token_required(roles=["ADMIN"])
def reset_password(employee_id):
    e=db.session.get(Employee,employee_id)
    if not e:return jsonify({"error":"Employee not found"}),404
    password=(request.get_json(silent=True) or {}).get("new_password","")
    if len(password)<8:return jsonify({"error":"Password must be at least 8 characters"}),400
    e.user.password_hash=hash_password(password)
    audit("PASSWORD_RESET",f"Password reset for {e.employee_code}")
    db.session.commit()
    return jsonify({"message":"Password reset successfully"})
