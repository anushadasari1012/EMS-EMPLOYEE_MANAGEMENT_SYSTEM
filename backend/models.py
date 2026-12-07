from datetime import datetime, date
from extensions import db

class User(db.Model):
    __tablename__ = "Users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    employee = db.relationship("Employee", back_populates="user", uselist=False)

class Employee(db.Model):
    __tablename__ = "Employees"
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    gender = db.Column(db.String(30))
    date_of_birth = db.Column(db.Date)
    mobile = db.Column(db.String(20))
    email = db.Column(db.String(150), unique=True, nullable=False)
    address = db.Column(db.String(500))
    date_of_joining = db.Column(db.Date, nullable=False, default=date.today)
    department = db.Column(db.String(100), nullable=False)
    designation = db.Column(db.String(100), nullable=False)
    reporting_manager = db.Column(db.String(120))
    employment_type = db.Column(db.String(20), nullable=False, default="Permanent")
    status = db.Column(db.String(20), nullable=False, default="Active")
    current_salary = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    user_id = db.Column(db.Integer, db.ForeignKey("Users.id"), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User", back_populates="employee")

    def to_dict(self):
        return {
            "id": self.id, "employee_code": self.employee_code,
            "full_name": self.full_name, "gender": self.gender,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "mobile": self.mobile, "email": self.email, "address": self.address,
            "date_of_joining": self.date_of_joining.isoformat() if self.date_of_joining else None,
            "department": self.department, "designation": self.designation,
            "reporting_manager": self.reporting_manager,
            "employment_type": self.employment_type, "status": self.status,
            "current_salary": float(self.current_salary or 0),
            "username": self.user.username if self.user else None
        }

class LeaveType(db.Model):
    __tablename__ = "LeaveTypes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    annual_limit = db.Column(db.Numeric(7,2), nullable=False, default=0)
    is_paid = db.Column(db.Boolean, default=True)
    is_active = db.Column(db.Boolean, default=True)
    def to_dict(self):
        return {"id": self.id, "name": self.name, "annual_limit": float(self.annual_limit),
                "is_paid": self.is_paid, "is_active": self.is_active}

class LeaveBalance(db.Model):
    __tablename__ = "LeaveBalances"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("Employees.id"), nullable=False)
    leave_type_id = db.Column(db.Integer, db.ForeignKey("LeaveTypes.id"), nullable=False)
    opening_balance = db.Column(db.Numeric(7,2), default=0, nullable=False)
    credits = db.Column(db.Numeric(7,2), default=0, nullable=False)
    employee = db.relationship("Employee")
    leave_type = db.relationship("LeaveType")
    __table_args__ = (db.UniqueConstraint("employee_id", "leave_type_id"),)
    def to_dict(self, used=0):
        return {"id": self.id, "employee_id": self.employee_id,
                "employee_name": self.employee.full_name,
                "leave_type_id": self.leave_type_id, "leave_type": self.leave_type.name,
                "opening_balance": float(self.opening_balance),
                "credits": float(self.credits), "used": float(used),
                "available": float(self.opening_balance + self.credits) - float(used)}

class LeaveRequest(db.Model):
    __tablename__ = "LeaveRequests"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("Employees.id"), nullable=False)
    leave_type_id = db.Column(db.Integer, db.ForeignKey("LeaveTypes.id"), nullable=False)
    from_date = db.Column(db.Date, nullable=False)
    to_date = db.Column(db.Date, nullable=False)
    total_days = db.Column(db.Numeric(7,2), nullable=False)
    reason = db.Column(db.String(1000), nullable=False)
    status = db.Column(db.String(20), default="Pending", nullable=False)
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("Users.id"))
    reviewed_at = db.Column(db.DateTime)
    admin_remarks = db.Column(db.String(1000))
    employee = db.relationship("Employee")
    leave_type = db.relationship("LeaveType")
    def to_dict(self):
        return {"id": self.id, "employee_id": self.employee_id,
                "employee_name": self.employee.full_name,
                "leave_type_id": self.leave_type_id, "leave_type": self.leave_type.name,
                "from_date": self.from_date.isoformat(), "to_date": self.to_date.isoformat(),
                "total_days": float(self.total_days), "reason": self.reason,
                "status": self.status, "applied_at": self.applied_at.isoformat() if self.applied_at else None,
                "admin_remarks": self.admin_remarks}

class Holiday(db.Model):
    __tablename__ = "Holidays"
    id = db.Column(db.Integer, primary_key=True)
    holiday_name = db.Column(db.String(150), nullable=False)
    holiday_date = db.Column(db.Date, unique=True, nullable=False)
    def to_dict(self):
        return {"id": self.id, "holiday_name": self.holiday_name,
                "holiday_date": self.holiday_date.isoformat()}

class AttendanceSummary(db.Model):
    __tablename__ = "AttendanceSummaries"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("Employees.id"), nullable=False)
    report_month = db.Column(db.Integer, nullable=False)
    report_year = db.Column(db.Integer, nullable=False)
    total_days = db.Column(db.Integer, nullable=False)
    weekly_offs = db.Column(db.Integer, default=0)
    holidays = db.Column(db.Integer, default=0)
    approved_leave_days = db.Column(db.Numeric(7,2), default=0)
    working_days = db.Column(db.Numeric(7,2), nullable=False)
    employee = db.relationship("Employee")
    __table_args__ = (db.UniqueConstraint("employee_id", "report_month", "report_year"),)
    def to_dict(self):
        return {"id": self.id, "employee_id": self.employee_id,
                "employee_name": self.employee.full_name, "month": self.report_month,
                "year": self.report_year, "total_days": self.total_days,
                "weekly_offs": self.weekly_offs, "holidays": self.holidays,
                "approved_leave_days": float(self.approved_leave_days),
                "working_days": float(self.working_days)}

class SalaryRevision(db.Model):
    __tablename__ = "SalaryRevisions"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("Employees.id"), nullable=False)
    effective_date = db.Column(db.Date, nullable=False)
    previous_salary = db.Column(db.Numeric(12,2), nullable=False)
    revised_salary = db.Column(db.Numeric(12,2), nullable=False)
    revision_amount = db.Column(db.Numeric(12,2), nullable=False)
    revision_percentage = db.Column(db.Numeric(8,2))
    remarks = db.Column(db.String(1000))
    revised_by = db.Column(db.Integer, db.ForeignKey("Users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    employee = db.relationship("Employee")
    def to_dict(self):
        return {"id": self.id, "employee_id": self.employee_id,
                "employee_name": self.employee.full_name,
                "effective_date": self.effective_date.isoformat(),
                "previous_salary": float(self.previous_salary),
                "revised_salary": float(self.revised_salary),
                "revision_amount": float(self.revision_amount),
                "revision_percentage": float(self.revision_percentage or 0),
                "remarks": self.remarks}

class AuditLog(db.Model):
    __tablename__ = "AuditLogs"
    id = db.Column(db.BigInteger, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("Users.id"))
    action = db.Column(db.String(150), nullable=False)
    details = db.Column(db.String(2000))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
