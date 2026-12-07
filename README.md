# Employee Management System (EMS)

A three-phase internship project built with React, Flask, SQLAlchemy, JWT and Microsoft SQL Server.

## Modules
- Phase 1: Admin/employee login, employee CRUD, deactivate/reactivate, employee search and filters, password reset.
- Phase 2: Leave types, employee leave balances, leave applications, approval/rejection, holidays, attendance summaries and reports.
- Phase 3: Salary revision history, dashboard summaries, CSV exports and audit logging.

## Requirements
- Python 3.10+
- Node.js 18+
- Microsoft SQL Server and ODBC Driver 18 for SQL Server
- SQL Server instance reachable from your computer

## Setup

### 1. Database
In SSMS, open `database/schema.sql` and execute it. It creates the `EMS` database and tables.

### 2. Backend
Open a terminal:
```powershell
cd backend
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Edit `.env`. Set `SQL_SERVER` to your instance name, e.g. `localhost\SQLEXPRESS`.
For Windows Authentication, keep `DB_TRUSTED_CONNECTION=yes`.
For SQL Authentication, set `DB_TRUSTED_CONNECTION=no`, `DB_USERNAME`, and `DB_PASSWORD`.

Start:
```powershell
python app.py
```
API: http://127.0.0.1:5000/api/health

The first run creates an Admin login from `.env` if it does not exist.
Default username/password in `.env.example` are for local development only. Change them before use.

### 3. Frontend
Open another terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL, usually http://localhost:5173.

## Important
- Passwords are stored as one-way hashes, not reversible encryption.
- JWTs expire after the configured number of minutes.
- Admin-only routes enforce the ADMIN role on the server.
- Salary and leave records are transactional.
- This is an internship/demo application, not a certified payroll or HR compliance product.
- Before production use, configure HTTPS, secrets management, backups, stricter rate limits, audit retention, and organization-specific leave/attendance policies.

## API overview
All protected routes use `Authorization: Bearer <access_token>`.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Current user |
| POST | `/api/employees` | Create employee (Admin) |
| GET | `/api/employees` | List/search/filter employees |
| GET | `/api/employees/<id>` | Employee details |
| PUT | `/api/employees/<id>` | Update employee (Admin) |
| PATCH | `/api/employees/<id>/status` | Activate/deactivate (Admin) |
| PATCH | `/api/employees/<id>/reset-password` | Reset password (Admin) |
| GET/POST | `/api/leaves/types` | List/create leave types |
| GET/POST | `/api/leaves/balances` | List/assign leave balances |
| GET/POST | `/api/leaves/requests` | List/apply for leave |
| PATCH | `/api/leaves/requests/<id>/review` | Approve/reject (Admin) |
| GET/POST | `/api/leaves/holidays` | List/create holidays |
| GET/POST | `/api/attendance` | List/create monthly attendance summary |
| GET | `/api/reports/employees` | Employee report |
| GET | `/api/reports/leaves` | Leave report |
| GET | `/api/reports/attendance` | Attendance report |
| GET/POST | `/api/salary/revisions` | Salary history / add revision |
| GET | `/api/dashboard` | Role-based dashboard |
| GET | `/api/exports/employees.csv` | Employee CSV (Admin) |
| GET | `/api/exports/leaves.csv` | Leave CSV (Admin) |
