from datetime import date
from flask import Blueprint, jsonify, g
from sqlalchemy import func
from extensions import db
from models import Employee, LeaveRequest, LeaveBalance, LeaveType, Holiday, AttendanceSummary
from security import token_required

dashboard_bp=Blueprint("dashboard",__name__,url_prefix="/api/dashboard")

@dashboard_bp.get("")
@token_required()
def dashboard():
    today=date.today()
    if g.current_user.role=="ADMIN":
        return jsonify({
            "role":"ADMIN",
            "total_employees":Employee.query.count(),
            "active_employees":Employee.query.filter_by(status="Active").count(),
            "inactive_employees":Employee.query.filter_by(status="Inactive").count(),
            "pending_leave_requests":LeaveRequest.query.filter_by(status="Pending").count(),
            "employees_on_leave_today":db.session.query(func.count(func.distinct(LeaveRequest.employee_id))).filter(
                LeaveRequest.status=="Approved",LeaveRequest.from_date<=today,LeaveRequest.to_date>=today).scalar(),
            "upcoming_holidays":[h.to_dict() for h in Holiday.query.filter(Holiday.holiday_date>=today).order_by(Holiday.holiday_date).limit(5).all()]
        })
    emp=g.current_user.employee
    if not emp:return jsonify({"error":"Employee profile missing"}),404
    return jsonify({
        "role":"EMPLOYEE","employee":emp.to_dict(),
        "pending_leave_requests":LeaveRequest.query.filter_by(employee_id=emp.id,status="Pending").count(),
        "leave_balances":[b.to_dict() for b in LeaveBalance.query.filter_by(employee_id=emp.id).all()],
        "upcoming_holidays":[h.to_dict() for h in Holiday.query.filter(Holiday.holiday_date>=today).order_by(Holiday.holiday_date).limit(5).all()],
        "this_month_attendance":[a.to_dict() for a in AttendanceSummary.query.filter_by(
            employee_id=emp.id,report_month=today.month,report_year=today.year).all()]
    })
