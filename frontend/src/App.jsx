import { useEffect, useMemo, useState } from 'react'
import api from './api'

const today = new Date().toISOString().slice(0,10)
const blankEmployee = {full_name:'',email:'',mobile:'',department:'',designation:'',
  username:'',password:'',gender:'',date_of_birth:'',date_of_joining:today,
  employment_type:'Permanent',reporting_manager:'',address:'',current_salary:0}
const blankLeave = {leave_type_id:'',from_date:today,to_date:today,reason:''}

export default function App() {
  const [token,setToken] = useState(localStorage.getItem('ems_token'))
  const [user,setUser] = useState(null)
  const [username,setUsername] = useState('admin')
  const [password,setPassword] = useState('')
  const [employees,setEmployees] = useState([])
  const [leaveTypes,setLeaveTypes] = useState([])
  const [balances,setBalances] = useState([])
  const [requests,setRequests] = useState([])
  const [salary,setSalary] = useState([])
  const [dashboard,setDashboard] = useState(null)
  const [tab,setTab] = useState('Dashboard')
  const [message,setMessage] = useState('')
  const [error,setError] = useState('')
  const [search,setSearch] = useState('')
  const [department,setDepartment] = useState('')
  const [status,setStatus] = useState('')
  const [employeeForm,setEmployeeForm] = useState(blankEmployee)
  const [editing,setEditing] = useState(null)
  const [leaveForm,setLeaveForm] = useState(blankLeave)
  const [reviewRemarks,setReviewRemarks] = useState({})
  const [balanceForm,setBalanceForm] = useState({employee_id:'',leave_type_id:'',opening_balance:0,credits:0})
  const [salaryForm,setSalaryForm] = useState({employee_id:'',effective_date:today,revised_salary:'',remarks:''})
  const [attendanceForm,setAttendanceForm] = useState({employee_id:'',month:new Date().getMonth()+1,year:new Date().getFullYear(),total_days:30,weekly_offs:8,holidays:0,approved_leave_days:0})

  const admin = user?.role === 'ADMIN'
  const visibleEmployees = useMemo(() => employees.filter(e =>
    (!search || `${e.full_name} ${e.employee_code} ${e.email}`.toLowerCase().includes(search.toLowerCase())) &&
    (!department || e.department===department) && (!status || e.status===status)
  ),[employees,search,department,status])

  function notify(msg='') { setMessage(msg); setError('') }
  function fail(err) { setError(err.response?.data?.error || err.message || 'Request failed'); setMessage('') }

  async function login(e) {
    e.preventDefault(); notify()
    try {
      const r=await api.post('/auth/login',{username,password})
      localStorage.setItem('ems_token',r.data.access_token)
      setToken(r.data.access_token); setUser(r.data.user); setPassword('')
    } catch(err){fail(err)}
  }
  function logout(){localStorage.removeItem('ems_token');setToken(null);setUser(null);setEmployees([])}
  async function load() {
    try {
      const [me,emp,types,bal,req,sal,dash]=await Promise.all([
        api.get('/auth/me'),api.get('/employees'),api.get('/leaves/types'),
        api.get('/leaves/balances'),api.get('/leaves/requests'),
        api.get('/salary/revisions'),api.get('/dashboard')
      ])
      setUser(me.data);setEmployees(emp.data);setLeaveTypes(types.data)
      setBalances(bal.data);setRequests(req.data);setSalary(sal.data);setDashboard(dash.data)
    } catch(err){fail(err)}
  }
  useEffect(()=>{if(token)load()},[token])

  async function saveEmployee(e) {
    e.preventDefault();notify()
    try {
      if(editing) await api.put(`/employees/${editing}`,employeeForm)
      else await api.post('/employees',employeeForm)
      setEmployeeForm(blankEmployee);setEditing(null);notify(editing?'Employee updated':'Employee created');await load()
    } catch(err){fail(err)}
  }
  function editEmployee(emp) {
    setEditing(emp.id)
    setEmployeeForm({...blankEmployee,...emp,username:emp.username||'',password:''})
    setTab('Employees')
    window.scrollTo({top:0,behavior:'smooth'})
  }
  async function changeStatus(emp) {
    const next=emp.status==='Active'?'Inactive':'Active'
    if(!confirm(`${next} ${emp.full_name}?`))return
    try{await api.patch(`/employees/${emp.id}/status`,{status:next});notify(`Employee ${next.toLowerCase()}`);await load()}catch(err){fail(err)}
  }
  async function resetPassword(emp) {
    const p=prompt(`Enter new password for ${emp.full_name} (minimum 8 characters):`)
    if(!p)return
    try{await api.patch(`/employees/${emp.id}/reset-password`,{new_password:p});notify('Password reset successfully')}catch(err){fail(err)}
  }
  async function applyLeave(e) {
    e.preventDefault()
    try{await api.post('/leaves/requests',leaveForm);setLeaveForm(blankLeave);notify('Leave application submitted');await load()}catch(err){fail(err)}
  }
  async function review(id,status) {
    try{await api.patch(`/leaves/requests/${id}/review`,{status,remarks:reviewRemarks[id]||''});notify(`Leave ${status.toLowerCase()}`);await load()}catch(err){fail(err)}
  }
  async function saveBalance(e) {
    e.preventDefault()
    try{await api.post('/leaves/balances',balanceForm);notify('Leave balance saved');await load()}catch(err){fail(err)}
  }
  async function saveSalary(e) {
    e.preventDefault()
    try{await api.post('/salary/revisions',salaryForm);notify('Salary revision saved');setSalaryForm({...salaryForm,revised_salary:'',remarks:''});await load()}catch(err){fail(err)}
  }
  async function saveAttendance(e) {
    e.preventDefault()
    try{await api.post('/attendance',attendanceForm);notify('Attendance summary saved')}catch(err){fail(err)}
  }
  async function addLeaveType(e) {
    e.preventDefault()
    const f=e.currentTarget
    try{await api.post('/leaves/types',{name:f.name.value,annual_limit:Number(f.annual_limit.value),is_paid:f.is_paid.checked});f.reset();notify('Leave type added');await load()}catch(err){fail(err)}
  }
  async function addHoliday(e) {
    e.preventDefault()
    const f=e.currentTarget
    try{await api.post('/leaves/holidays',{holiday_name:f.holiday_name.value,holiday_date:f.holiday_date.value});f.reset();notify('Holiday added');await load()}catch(err){fail(err)}
  }
  async function downloadCsv(path,name) {
    try{const r=await api.get(path,{responseType:'blob'});const url=URL.createObjectURL(r.data);const a=document.createElement('a');a.href=url;a.download=name;a.click();URL.revokeObjectURL(url)}catch(err){fail(err)}
  }

  if(!token) return <div className="login-page"><form className="login-card" onSubmit={login}>
    <div className="logo">EMS</div><h1>Employee Management System</h1><p>Sign in to your workspace</p>
    {error&&<div className="alert error">{error}</div>}
    <label>Username<input value={username} onChange={e=>setUsername(e.target.value)} required/></label>
    <label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label>
    <button className="primary">Sign in</button>
    <small>Use the Admin credentials configured in backend/.env</small>
  </form></div>

  const nav = admin ? ['Dashboard','Employees','Leave Management','Attendance','Salary','Reports'] : ['Dashboard','My Profile','Apply Leave','My Leaves','My Salary']
  const departments=[...new Set(employees.map(e=>e.department).filter(Boolean))]
  return <div className="shell">
    <aside className="sidebar"><div className="brand"><span className="logo small-logo">E</span><div><b>EMS</b><small>People operations</small></div></div>
      <nav>{nav.map(n=><button key={n} className={tab===n?'active':''} onClick={()=>setTab(n)}>{n}</button>)}</nav>
      <div className="side-user"><b>{user?.username}</b><small>{user?.role}</small><button className="logout" onClick={logout}>Sign out</button></div>
    </aside>
    <main className="main">
      <header className="top"><div><span className="eyebrow">WORKSPACE</span><h1>{tab}</h1></div><div className="top-user">{user?.username}<span>{user?.role}</span></div></header>
      {message&&<div className="alert success">{message}</div>}{error&&<div className="alert error">{error}</div>}

      {tab==='Dashboard'&&<><div className="cards">
        {(admin?[
          ['Total employees',dashboard?.total_employees??0],['Active employees',dashboard?.active_employees??0],
          ['On leave today',dashboard?.employees_on_leave_today??0],['Pending requests',dashboard?.pending_leave_requests??0]
        ]:[
          ['Pending leave requests',dashboard?.pending_leave_requests??0],['Leave balances',balances.length],
          ['My leave requests',requests.length],['Salary revisions',salary.length]
        ]).map(([k,v])=><div className="stat" key={k}><small>{k}</small><strong>{v}</strong></div>)}
      </div><section className="panel"><h2>{admin?'Upcoming holidays':'My profile'}</h2>
        {admin?(dashboard?.upcoming_holidays||[]).map(h=><p key={h.id}>{h.holiday_date} · {h.holiday_name}</p>):
          <p>{user?.employee?.full_name} · {user?.employee?.department} · {user?.employee?.designation}</p>}
      </section></>}

      {(tab==='Employees'||tab==='My Profile')&&<>{admin&&<section className="panel"><h2>{editing?'Edit employee':'Add employee'}</h2>
        <form className="form-grid" onSubmit={saveEmployee}>
          {[
            ['full_name','Full name','text'],['email','Email','email'],['mobile','Mobile','tel'],
            ['department','Department','text'],['designation','Designation','text'],
            ['username','Login username','text'],['password',editing?'New password (leave blank)':'Temporary password','password'],
            ['gender','Gender','text'],['date_of_birth','Date of birth','date'],['date_of_joining','Date of joining','date'],
            ['reporting_manager','Reporting manager','text'],['current_salary','Current salary','number']
          ].map(([k,label,type])=><label key={k}>{label}<input type={type} value={employeeForm[k]??''}
            required={['full_name','email','department','designation','username'].includes(k)||(!editing&&k==='password')}
            onChange={e=>setEmployeeForm({...employeeForm,[k]:type==='number'?Number(e.target.value):e.target.value})}/></label>)}
          <label>Employment type<select value={employeeForm.employment_type} onChange={e=>setEmployeeForm({...employeeForm,employment_type:e.target.value})}><option>Permanent</option><option>Contract</option><option>Intern</option></select></label>
          <label>Address<textarea value={employeeForm.address||''} onChange={e=>setEmployeeForm({...employeeForm,address:e.target.value})}/></label>
          <div className="actions"><button className="primary">{editing?'Update employee':'Create employee'}</button>{editing&&<button type="button" className="light" onClick={()=>{setEditing(null);setEmployeeForm(blankEmployee)}}>Cancel edit</button>}</div>
        </form></section>}
        <section className="panel"><div className="panel-head"><h2>{admin?'Employee directory':'My details'}</h2>{admin&&<span>{visibleEmployees.length} records</span>}</div>
          {admin&&<div className="filters"><input placeholder="Search name, ID or email" value={search} onChange={e=>setSearch(e.target.value)}/>
            <select value={department} onChange={e=>setDepartment(e.target.value)}><option value="">All departments</option>{departments.map(d=><option key={d}>{d}</option>)}</select>
            <select value={status} onChange={e=>setStatus(e.target.value)}><option value="">All statuses</option><option>Active</option><option>Inactive</option></select></div>}
          <div className="table-wrap"><table><thead><tr><th>ID</th><th>Name</th><th>Department</th><th>Designation</th><th>Email</th><th>Status</th>{admin&&<th>Actions</th>}</tr></thead>
            <tbody>{(admin?visibleEmployees:employees).map(e=><tr key={e.id}><td>{e.employee_code}</td><td>{e.full_name}</td><td>{e.department}</td><td>{e.designation}</td><td>{e.email}</td><td><span className={`pill ${e.status==='Active'?'green':'grey'}`}>{e.status}</span></td>
              {admin&&<td className="row-actions"><button onClick={()=>editEmployee(e)}>Edit</button><button onClick={()=>changeStatus(e)}>{e.status==='Active'?'Deactivate':'Activate'}</button><button onClick={()=>resetPassword(e)}>Reset password</button></td>}</tr>)}</tbody></table></div>
        </section></>}

      {tab==='Leave Management'&&admin&&<><section className="panel"><h2>Pending leave requests</h2><div className="table-wrap"><table><thead><tr><th>Employee</th><th>Type</th><th>Dates</th><th>Days</th><th>Reason</th><th>Review</th></tr></thead><tbody>
        {requests.map(r=><tr key={r.id}><td>{r.employee_name}</td><td>{r.leave_type}</td><td>{r.from_date} – {r.to_date}</td><td>{r.total_days}</td><td>{r.reason}</td><td>{r.status==='Pending'?<><input placeholder="Remarks" value={reviewRemarks[r.id]||''} onChange={e=>setReviewRemarks({...reviewRemarks,[r.id]:e.target.value})}/><button onClick={()=>review(r.id,'Approved')}>Approve</button><button className="danger" onClick={()=>review(r.id,'Rejected')}>Reject</button></>:<span className="pill grey">{r.status}</span>}</td></tr>)}
      </tbody></table></div></section>
      <section className="panel"><h2>Assign leave balance</h2><form className="form-grid" onSubmit={saveBalance}>
        <label>Employee<select required value={balanceForm.employee_id} onChange={e=>setBalanceForm({...balanceForm,employee_id:e.target.value})}><option value="">Select</option>{employees.map(e=><option value={e.id} key={e.id}>{e.employee_code} · {e.full_name}</option>)}</select></label>
        <label>Leave type<select required value={balanceForm.leave_type_id} onChange={e=>setBalanceForm({...balanceForm,leave_type_id:e.target.value})}><option value="">Select</option>{leaveTypes.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label>
        <label>Opening balance<input type="number" min="0" step=".5" value={balanceForm.opening_balance} onChange={e=>setBalanceForm({...balanceForm,opening_balance:e.target.value})}/></label>
        <label>Additional credits<input type="number" min="0" step=".5" value={balanceForm.credits} onChange={e=>setBalanceForm({...balanceForm,credits:e.target.value})}/></label><button className="primary">Save balance</button>
      </form></section>
      <section className="panel"><h2>Leave types</h2><form className="inline-form" onSubmit={addLeaveType}><input name="name" placeholder="Type e.g. Maternity" required/><input name="annual_limit" type="number" min="0" step=".5" placeholder="Annual limit" required/><label className="check"><input name="is_paid" type="checkbox" defaultChecked/> Paid</label><button className="primary">Add type</button></form><p>{leaveTypes.map(t=><span className="tag" key={t.id}>{t.name}: {t.annual_limit} days</span>)}</p></section>
      <section className="panel"><h2>Public holidays</h2><form className="inline-form" onSubmit={addHoliday}><input name="holiday_name" placeholder="Holiday name" required/><input name="holiday_date" type="date" required/><button className="primary">Add holiday</button></form></section></>}

      {tab==='Apply Leave'&&<section className="panel"><h2>Apply for leave</h2><form className="form-grid" onSubmit={applyLeave}>
        <label>Leave type<select required value={leaveForm.leave_type_id} onChange={e=>setLeaveForm({...leaveForm,leave_type_id:e.target.value})}><option value="">Select type</option>{leaveTypes.filter(t=>t.is_active).map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label>
        <label>From date<input type="date" min={today} required value={leaveForm.from_date} onChange={e=>setLeaveForm({...leaveForm,from_date:e.target.value})}/></label>
        <label>To date<input type="date" min={leaveForm.from_date} required value={leaveForm.to_date} onChange={e=>setLeaveForm({...leaveForm,to_date:e.target.value})}/></label>
        <label className="wide">Reason<textarea required value={leaveForm.reason} onChange={e=>setLeaveForm({...leaveForm,reason:e.target.value})}/></label><button className="primary">Submit application</button>
      </form><h3>Available balances</h3>{balances.map(b=><span className="tag" key={b.id}>{b.leave_type}: {b.available} days</span>)}</section>}

      {(tab==='My Leaves'||tab==='Leave Management')&&<section className="panel"><h2>Leave history</h2><div className="table-wrap"><table><thead><tr><th>Type</th><th>From</th><th>To</th><th>Days</th><th>Status</th><th>Remarks</th></tr></thead><tbody>{requests.map(r=><tr key={r.id}><td>{r.leave_type}</td><td>{r.from_date}</td><td>{r.to_date}</td><td>{r.total_days}</td><td>{r.status}</td><td>{r.admin_remarks}</td></tr>)}</tbody></table></div></section>}

      {tab==='Attendance'&&admin&&<><section className="panel"><h2>Monthly attendance summary</h2><form className="form-grid" onSubmit={saveAttendance}>
        <label>Employee<select required value={attendanceForm.employee_id} onChange={e=>setAttendanceForm({...attendanceForm,employee_id:e.target.value})}><option value="">Select</option>{employees.map(e=><option value={e.id} key={e.id}>{e.employee_code} · {e.full_name}</option>)}</select></label>
        {['month','year','total_days','weekly_offs','holidays','approved_leave_days'].map(k=><label key={k}>{k.replaceAll('_',' ')}<input type="number" min="0" value={attendanceForm[k]} onChange={e=>setAttendanceForm({...attendanceForm,[k]:Number(e.target.value)})}/></label>)}
        <button className="primary">Save attendance</button></form><p className="hint">Working days = total days − weekly offs − holidays − approved leave days.</p></section>
        <section className="panel"><h2>Attendance report</h2><ReportTable endpoint="/reports/attendance" columns={['employee_name','month','year','total_days','weekly_offs','holidays','approved_leave_days','working_days']}/></section></>}

      {(tab==='Salary'||tab==='My Salary')&&<>{admin&&<section className="panel"><h2>Record salary revision</h2><form className="form-grid" onSubmit={saveSalary}>
        <label>Employee<select required value={salaryForm.employee_id} onChange={e=>setSalaryForm({...salaryForm,employee_id:e.target.value})}><option value="">Select</option>{employees.map(e=><option value={e.id} key={e.id}>{e.employee_code} · {e.full_name}</option>)}</select></label>
        <label>Effective date<input type="date" required value={salaryForm.effective_date} onChange={e=>setSalaryForm({...salaryForm,effective_date:e.target.value})}/></label>
        <label>Revised salary<input type="number" min="0" step=".01" required value={salaryForm.revised_salary} onChange={e=>setSalaryForm({...salaryForm,revised_salary:e.target.value})}/></label>
        <label>Remarks<input value={salaryForm.remarks} onChange={e=>setSalaryForm({...salaryForm,remarks:e.target.value})}/></label><button className="primary">Save revision</button></form></section>}
        <section className="panel"><h2>Salary revision history</h2><div className="table-wrap"><table><thead><tr><th>Employee</th><th>Effective date</th><th>Previous</th><th>Revised</th><th>Amount</th><th>%</th><th>Remarks</th></tr></thead><tbody>{salary.map(s=><tr key={s.id}><td>{s.employee_name}</td><td>{s.effective_date}</td><td>{s.previous_salary}</td><td>{s.revised_salary}</td><td>{s.revision_amount}</td><td>{s.revision_percentage}</td><td>{s.remarks}</td></tr>)}</tbody></table></div></section></>}

      {tab==='Reports'&&admin&&<><section className="panel"><h2>Export reports</h2><div className="actions"><button onClick={()=>downloadCsv('/exports/employees.csv','employees.csv')}>Download employee CSV</button><button onClick={()=>downloadCsv('/exports/leaves.csv','leaves.csv')}>Download leave CSV</button></div></section>
        <section className="panel"><h2>Employee report</h2><ReportTable endpoint="/reports/employees" columns={['employee_code','full_name','department','designation','email','date_of_joining','status','current_salary']}/></section>
        <section className="panel"><h2>Leave report</h2><ReportTable endpoint="/reports/leaves" columns={['employee_name','leave_type','from_date','to_date','total_days','status','reason']}/></section></>}
    </main>
  </div>
}

function ReportTable({endpoint,columns}) {
  const [rows,setRows]=useState([])
  useEffect(()=>{api.get(endpoint).then(r=>setRows(r.data)).catch(()=>setRows([]))},[endpoint])
  return <div className="table-wrap"><table><thead><tr>{columns.map(c=><th key={c}>{c.replaceAll('_',' ')}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{columns.map(c=><td key={c}>{r[c]??'—'}</td>)}</tr>)}</tbody></table></div>
}
