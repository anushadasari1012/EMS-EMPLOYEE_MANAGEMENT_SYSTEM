from datetime import date
from decimal import Decimal
from flask import Blueprint, request, jsonify, g
from extensions import db
from models import Employee, SalaryRevision
from security import token_required, audit

salary_bp=Blueprint("salary",__name__,url_prefix="/api/salary")

@salary_bp.get("/revisions")
@token_required()
def list_revisions():
    q=SalaryRevision.query
    if g.current_user.role!="ADMIN":
        if not g.current_user.employee:return jsonify([])
        q=q.filter_by(employee_id=g.current_user.employee.id)
    elif request.args.get("employee_id"):
        q=q.filter_by(employee_id=int(request.args["employee_id"]))
    return jsonify([x.to_dict() for x in q.order_by(SalaryRevision.effective_date.desc()).all()])

@salary_bp.post("/revisions")
@token_required(roles=["ADMIN"])
def add_revision():
    d=request.get_json(silent=True) or {}
    emp=db.session.get(Employee,d.get("employee_id"))
    if not emp:return jsonify({"error":"Employee not found"}),404
    try:
        effective=date.fromisoformat(d.get("effective_date",""))
        revised=Decimal(str(d.get("revised_salary")))
        previous=Decimal(str(emp.current_salary or 0))
        if revised<0:raise ValueError()
    except Exception:return jsonify({"error":"Enter a valid effective date and non-negative salary"}),400
    amount=revised-previous
    pct=(amount/previous*100) if previous else Decimal("0")
    row=SalaryRevision(employee_id=emp.id,effective_date=effective,
        previous_salary=previous,revised_salary=revised,revision_amount=amount,
        revision_percentage=pct,remarks=d.get("remarks",""),revised_by=g.current_user.id)
    emp.current_salary=revised
    db.session.add(row);audit("SALARY_REVISED",f"{emp.employee_code}: {previous} -> {revised}")
    db.session.commit()
    return jsonify({"message":"Salary revision saved","revision":row.to_dict()}),201
