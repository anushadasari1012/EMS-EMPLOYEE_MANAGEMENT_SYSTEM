IF DB_ID('EMS') IS NULL
    CREATE DATABASE EMS;
GO
USE EMS;
GO

IF OBJECT_ID('dbo.AuditLogs', 'U') IS NOT NULL DROP TABLE dbo.AuditLogs;
IF OBJECT_ID('dbo.SalaryRevisions', 'U') IS NOT NULL DROP TABLE dbo.SalaryRevisions;
IF OBJECT_ID('dbo.AttendanceSummaries', 'U') IS NOT NULL DROP TABLE dbo.AttendanceSummaries;
IF OBJECT_ID('dbo.LeaveRequests', 'U') IS NOT NULL DROP TABLE dbo.LeaveRequests;
IF OBJECT_ID('dbo.LeaveBalances', 'U') IS NOT NULL DROP TABLE dbo.LeaveBalances;
IF OBJECT_ID('dbo.Holidays', 'U') IS NOT NULL DROP TABLE dbo.Holidays;
IF OBJECT_ID('dbo.LeaveTypes', 'U') IS NOT NULL DROP TABLE dbo.LeaveTypes;
IF OBJECT_ID('dbo.Employees', 'U') IS NOT NULL DROP TABLE dbo.Employees;
IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL DROP TABLE dbo.Users;
GO

CREATE TABLE dbo.Users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    username NVARCHAR(80) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    role NVARCHAR(20) NOT NULL CHECK (role IN ('ADMIN','EMPLOYEE')),
    is_active BIT NOT NULL DEFAULT 1,
    last_login DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.Employees (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_code NVARCHAR(20) NOT NULL UNIQUE,
    full_name NVARCHAR(120) NOT NULL,
    gender NVARCHAR(30) NULL,
    date_of_birth DATE NULL,
    mobile NVARCHAR(20) NULL,
    email NVARCHAR(150) NOT NULL UNIQUE,
    address NVARCHAR(500) NULL,
    date_of_joining DATE NOT NULL,
    department NVARCHAR(100) NOT NULL,
    designation NVARCHAR(100) NOT NULL,
    reporting_manager NVARCHAR(120) NULL,
    employment_type NVARCHAR(20) NOT NULL DEFAULT 'Permanent'
        CHECK (employment_type IN ('Permanent','Contract','Intern')),
    status NVARCHAR(20) NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active','Inactive')),
    current_salary DECIMAL(12,2) NOT NULL DEFAULT 0,
    user_id INT NOT NULL UNIQUE REFERENCES dbo.Users(id),
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.LeaveTypes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL UNIQUE,
    annual_limit DECIMAL(7,2) NOT NULL DEFAULT 0,
    is_paid BIT NOT NULL DEFAULT 1,
    is_active BIT NOT NULL DEFAULT 1
);

CREATE TABLE dbo.LeaveBalances (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES dbo.Employees(id),
    leave_type_id INT NOT NULL REFERENCES dbo.LeaveTypes(id),
    opening_balance DECIMAL(7,2) NOT NULL DEFAULT 0,
    credits DECIMAL(7,2) NOT NULL DEFAULT 0,
    UNIQUE(employee_id, leave_type_id)
);

CREATE TABLE dbo.LeaveRequests (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES dbo.Employees(id),
    leave_type_id INT NOT NULL REFERENCES dbo.LeaveTypes(id),
    from_date DATE NOT NULL,
    to_date DATE NOT NULL,
    total_days DECIMAL(7,2) NOT NULL,
    reason NVARCHAR(1000) NOT NULL,
    status NVARCHAR(20) NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending','Approved','Rejected')),
    applied_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    reviewed_by INT NULL REFERENCES dbo.Users(id),
    reviewed_at DATETIME2 NULL,
    admin_remarks NVARCHAR(1000) NULL,
    CHECK (to_date >= from_date)
);

CREATE TABLE dbo.Holidays (
    id INT IDENTITY(1,1) PRIMARY KEY,
    holiday_name NVARCHAR(150) NOT NULL,
    holiday_date DATE NOT NULL UNIQUE
);

CREATE TABLE dbo.AttendanceSummaries (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES dbo.Employees(id),
    report_month INT NOT NULL CHECK (report_month BETWEEN 1 AND 12),
    report_year INT NOT NULL,
    total_days INT NOT NULL,
    weekly_offs INT NOT NULL DEFAULT 0,
    holidays INT NOT NULL DEFAULT 0,
    approved_leave_days DECIMAL(7,2) NOT NULL DEFAULT 0,
    working_days DECIMAL(7,2) NOT NULL,
    UNIQUE(employee_id, report_month, report_year)
);

CREATE TABLE dbo.SalaryRevisions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES dbo.Employees(id),
    effective_date DATE NOT NULL,
    previous_salary DECIMAL(12,2) NOT NULL,
    revised_salary DECIMAL(12,2) NOT NULL,
    revision_amount DECIMAL(12,2) NOT NULL,
    revision_percentage DECIMAL(8,2) NULL,
    remarks NVARCHAR(1000) NULL,
    revised_by INT NOT NULL REFERENCES dbo.Users(id),
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.AuditLogs (
    id BIGINT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NULL REFERENCES dbo.Users(id),
    action NVARCHAR(150) NOT NULL,
    details NVARCHAR(2000) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

INSERT INTO dbo.LeaveTypes(name, annual_limit, is_paid)
VALUES ('CL',12,1), ('SL',12,1), ('PL',15,1), ('LOP',0,0);
GO
