from datetime import date, datetime
from decimal import Decimal
from flask import Blueprint, request, jsonify, g
from sqlalchemy import func
from extensions import db
from models import Employee, LeaveType, LeaveBalance, LeaveRequest, Holiday
from security import token_required, audit

leaves_bp=Blueprint("leaves",__name__,url_prefix="/api/leaves")

def count_days(start,end):
    return Decimal((end-start).days+1)

def used_days(employee_id, leave_type_id):
    value=db.session.query(func.coalesce(func.sum(LeaveRequest.total_days),0)).filter_by(
        employee_id=employee_id,leave_type_id=leave_type_id,status="Approved").scalar()
    return Decimal(str(value or 0))

@leaves_bp.get("/types")
@token_required()
def list_types():
    return jsonify([x.to_dict() for x in LeaveType.query.order_by(LeaveType.id).all()])

@leaves_bp.post("/types")
@token_required(roles=["ADMIN"])
def create_type():
    d=request.get_json(silent=True) or {}
    name=(d.get("name") or "").strip().upper()
    if not name:return jsonify({"error":"Leave name is required"}),400
    if LeaveType.query.filter_by(name=name).first():return jsonify({"error":"Leave type already exists"}),409
    item=LeaveType(name=name,annual_limit=d.get("annual_limit",0),is_paid=bool(d.get("is_paid",True)))
    db.session.add(item);audit("LEAVE_TYPE_CREATED",name);db.session.commit()
    return jsonify(item.to_dict()),201

@leaves_bp.get("/balances")
@token_required()
def balances():
    q=LeaveBalance.query
    if g.current_user.role!="ADMIN":
        if not g.current_user.employee:return jsonify([])
        q=q.filter_by(employee_id=g.current_user.employee.id)
    result=[]
    for b in q.all():
        result.append(b.to_dict(used=used_days(b.employee_id,b.leave_type_id)))
    return jsonify(result)

@leaves_bp.post("/balances")
@token_required(roles=["ADMIN"])
def assign_balance():
    d=request.get_json(silent=True) or {}
    emp=db.session.get(Employee,d.get("employee_id"))
    typ=db.session.get(LeaveType,d.get("leave_type_id"))
    if not emp or not typ:return jsonify({"error":"Valid employee and leave type are required"}),400
    b=LeaveBalance.query.filter_by(employee_id=emp.id,leave_type_id=typ.id).first()
    if not b:
        b=LeaveBalance(employee_id=emp.id,leave_type_id=typ.id);db.session.add(b)
    b.opening_balance=Decimal(str(d.get("opening_balance",0)))
    b.credits=Decimal(str(d.get("credits",0)))
    audit("LEAVE_BALANCE_ASSIGNED",f"{emp.employee_code} / {typ.name}")
    db.session.commit()
    return jsonify({"message":"Leave balance saved"})

@leaves_bp.get("/requests")
@token_required()
def list_requests():
    q=LeaveRequest.query
    if g.current_user.role!="ADMIN":
        if not g.current_user.employee:return jsonify([])
        q=q.filter_by(employee_id=g.current_user.employee.id)
    return jsonify([x.to_dict() for x in q.order_by(LeaveRequest.applied_at.desc()).all()])

@leaves_bp.post("/requests")
@token_required(roles=["EMPLOYEE"])
def apply_leave():
    d=request.get_json(silent=True) or {}
    emp=g.current_user.employee
    if not emp:return jsonify({"error":"Employee profile not linked"}),400
    try:
        start=date.fromisoformat(d.get("from_date",""));end=date.fromisoformat(d.get("to_date",""))
    except ValueError:return jsonify({"error":"Dates must use YYYY-MM-DD"}),400
    if end<start:return jsonify({"error":"End date cannot be before start date"}),400
    if start<date.today():return jsonify({"error":"Past leave applications are not allowed"}),400
    typ=db.session.get(LeaveType,d.get("leave_type_id"))
    if not typ or not typ.is_active:return jsonify({"error":"Select an active leave type"}),400
    days=count_days(start,end)
    balance=LeaveBalance.query.filter_by(employee_id=emp.id,leave_type_id=typ.id).first()
    available=Decimal("0")
    if balance:
        available=Decimal(balance.opening_balance or 0)+Decimal(balance.credits or 0)-used_days(emp.id,typ.id)
    if typ.name!="LOP" and days>available:return jsonify({"error":f"Insufficient balance. Available: {available} days"}),400
    if not (d.get("reason") or "").strip():return jsonify({"error":"Reason is required"}),400
    overlap=LeaveRequest.query.filter(LeaveRequest.employee_id==emp.id,
        LeaveRequest.status.in_(["Pending","Approved"]),
        LeaveRequest.from_date<=end,LeaveRequest.to_date>=start).first()
    if overlap:return jsonify({"error":"Overlapping pending/approved leave already exists"}),409
    item=LeaveRequest(employee_id=emp.id,leave_type_id=typ.id,from_date=start,to_date=end,
        total_days=days,reason=d["reason"].strip())
    db.session.add(item);audit("LEAVE_APPLIED",f"{emp.employee_code}: {start} to {end}")
    db.session.commit()
    return jsonify({"message":"Leave application submitted","request":item.to_dict()}),201

@leaves_bp.patch("/requests/<int:request_id>/review")
@token_required(roles=["ADMIN"])
def review_leave(request_id):
    item=db.session.get(LeaveRequest,request_id)
    if not item:return jsonify({"error":"Leave request not found"}),404
    d=request.get_json(silent=True) or {}
    status=d.get("status")
    if status not in ("Approved","Rejected"):return jsonify({"error":"Status must be Approved or Rejected"}),400
    if item.status!="Pending":return jsonify({"error":"Only pending requests can be reviewed"}),409
    if status=="Approved" and item.leave_type.name!="LOP":
        bal=LeaveBalance.query.filter_by(employee_id=item.employee_id,leave_type_id=item.leave_type_id).first()
        available=(Decimal(bal.opening_balance or 0)+Decimal(bal.credits or 0)-used_days(item.employee_id,item.leave_type_id)) if bal else Decimal("0")
        if item.total_days>available:return jsonify({"error":"Insufficient leave balance at approval time"}),400
    item.status=status;item.admin_remarks=d.get("remarks","").strip()
    item.reviewed_by=g.current_user.id;item.reviewed_at=datetime.utcnow()
    audit("LEAVE_"+status.upper(),f"Request {item.id}")
    db.session.commit()
    return jsonify({"message":f"Leave {status.lower()}","request":item.to_dict()})

@leaves_bp.get("/holidays")
@token_required()
def list_holidays():
    return jsonify([x.to_dict() for x in Holiday.query.order_by(Holiday.holiday_date).all()])

@leaves_bp.post("/holidays")
@token_required(roles=["ADMIN"])
def add_holiday():
    d=request.get_json(silent=True) or {}
    try:day=date.fromisoformat(d.get("holiday_date",""))
    except ValueError:return jsonify({"error":"Holiday date must use YYYY-MM-DD"}),400
    if not (d.get("holiday_name") or "").strip():return jsonify({"error":"Holiday name is required"}),400
    h=Holiday(holiday_name=d["holiday_name"].strip(),holiday_date=day)
    db.session.add(h);audit("HOLIDAY_ADDED",h.holiday_name);db.session.commit()
    return jsonify(h.to_dict()),201
