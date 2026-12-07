from flask import Blueprint, request, jsonify
from extensions import db
from models import Employee, AttendanceSummary
from security import token_required, audit

attendance_bp=Blueprint("attendance",__name__,url_prefix="/api/attendance")

@attendance_bp.get("")
@token_required(roles=["ADMIN"])
def list_attendance():
    q=AttendanceSummary.query
    if request.args.get("month"):q=q.filter_by(report_month=int(request.args["month"]))
    if request.args.get("year"):q=q.filter_by(report_year=int(request.args["year"]))
    return jsonify([x.to_dict() for x in q.all()])

@attendance_bp.post("")
@token_required(roles=["ADMIN"])
def save_attendance():
    d=request.get_json(silent=True) or {}
    emp=db.session.get(Employee,d.get("employee_id"))
    if not emp:return jsonify({"error":"Employee not found"}),404
    try:
        month=int(d["month"]);year=int(d["year"]);total=int(d["total_days"])
        weekly=int(d.get("weekly_offs",0));holidays=int(d.get("holidays",0))
        leave=float(d.get("approved_leave_days",0))
    except (KeyError,ValueError,TypeError):return jsonify({"error":"Invalid attendance values"}),400
    if not 1<=month<=12 or total<0 or weekly<0 or holidays<0 or leave<0:
        return jsonify({"error":"Attendance values are outside allowed ranges"}),400
    working=total-weekly-holidays-leave
    if working<0:return jsonify({"error":"Calculated working days cannot be negative"}),400
    row=AttendanceSummary.query.filter_by(employee_id=emp.id,report_month=month,report_year=year).first()
    if not row:
        row=AttendanceSummary(employee_id=emp.id,report_month=month,report_year=year,
            total_days=total,working_days=working);db.session.add(row)
    row.total_days=total;row.weekly_offs=weekly;row.holidays=holidays
    row.approved_leave_days=leave;row.working_days=working
    audit("ATTENDANCE_SAVED",f"{emp.employee_code}: {month}/{year}")
    db.session.commit()
    return jsonify({"message":"Attendance summary saved","attendance":row.to_dict()})
