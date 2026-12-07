from flask import Blueprint, jsonify, request
from extensions import db
from models import Employee, LeaveRequest, AttendanceSummary
from security import token_required

reports_bp=Blueprint("reports",__name__,url_prefix="/api/reports")

@reports_bp.get("/employees")
@token_required(roles=["ADMIN"])
def employee_report():
    q=Employee.query
    if request.args.get("department"):q=q.filter_by(department=request.args["department"])
    if request.args.get("status"):q=q.filter_by(status=request.args["status"])
    return jsonify([e.to_dict() for e in q.order_by(Employee.department,Employee.full_name).all()])

@reports_bp.get("/leaves")
@token_required(roles=["ADMIN"])
def leave_report():
    q=LeaveRequest.query
    if request.args.get("status"):q=q.filter_by(status=request.args["status"])
    return jsonify([x.to_dict() for x in q.order_by(LeaveRequest.applied_at.desc()).all()])

@reports_bp.get("/attendance")
@token_required(roles=["ADMIN"])
def attendance_report():
    q=AttendanceSummary.query
    if request.args.get("month"):q=q.filter_by(report_month=int(request.args["month"]))
    if request.args.get("year"):q=q.filter_by(report_year=int(request.args["year"]))
    return jsonify([x.to_dict() for x in q.all()])
