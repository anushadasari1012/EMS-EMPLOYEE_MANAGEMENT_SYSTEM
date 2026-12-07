import csv, io
from flask import Blueprint, Response
from models import Employee, LeaveRequest
from security import token_required

exports_bp=Blueprint("exports",__name__,url_prefix="/api/exports")

@exports_bp.get("/employees.csv")
@token_required(roles=["ADMIN"])
def employees_csv():
    output=io.StringIO();writer=csv.writer(output)
    writer.writerow(["Employee ID","Name","Email","Mobile","Department","Designation","Joining Date","Status","Salary"])
    for e in Employee.query.order_by(Employee.id).all():
        writer.writerow([e.employee_code,e.full_name,e.email,e.mobile,e.department,e.designation,
                         e.date_of_joining,e.status,e.current_salary])
    return Response(output.getvalue(),mimetype="text/csv",
        headers={"Content-Disposition":"attachment; filename=employees.csv"})

@exports_bp.get("/leaves.csv")
@token_required(roles=["ADMIN"])
def leaves_csv():
    output=io.StringIO();writer=csv.writer(output)
    writer.writerow(["Request ID","Employee","Leave Type","From","To","Days","Status","Reason"])
    for r in LeaveRequest.query.order_by(LeaveRequest.id).all():
        writer.writerow([r.id,r.employee.full_name,r.leave_type.name,r.from_date,r.to_date,
                         r.total_days,r.status,r.reason])
    return Response(output.getvalue(),mimetype="text/csv",
        headers={"Content-Disposition":"attachment; filename=leaves.csv"})
