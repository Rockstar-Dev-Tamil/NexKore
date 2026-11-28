use rusqlite::{params, Connection};
use serde::Serialize;
use std::{fs, io::Write, path::PathBuf, process::{Command, Stdio}};
use tauri::Manager;
use uuid::Uuid;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Employee { id:String, name:String, role:String, department:String, manager_id:Option<String>, status:String, specialty:String, color:String }
fn database_path(app: &tauri::AppHandle) -> Result<PathBuf,String> {
 let mut path=app.path().app_data_dir().map_err(|e|e.to_string())?;
 fs::create_dir_all(&path).map_err(|e|e.to_string())?; path.push("nexkore.sqlite3"); Ok(path)
}
fn open_db(app:&tauri::AppHandle)->Result<Connection,String>{
 let path=database_path(app)?; let db=Connection::open(path).map_err(|e|e.to_string())?;
 apply_migrations(&db)?;
 let now=chrono::Utc::now().to_rfc3339();
 db.execute("INSERT OR IGNORE INTO organizations(id,name,created_at) VALUES('org_nexkore','NexKore',?1)",[&now]).map_err(|e|e.to_string())?;
 db.execute("INSERT OR IGNORE INTO departments(id,organization_id,name,created_at) VALUES('dept_ops','org_nexkore','Operations',?1)",[&now]).map_err(|e|e.to_string())?;
 db.execute("INSERT OR IGNORE INTO departments(id,organization_id,name,created_at) VALUES('dept_product','org_nexkore','Product & Research',?1)",[&now]).map_err(|e|e.to_string())?;
 db.execute("INSERT OR IGNORE INTO departments(id,organization_id,name,created_at) VALUES('dept_engineering','org_nexkore','Engineering',?1)",[&now]).map_err(|e|e.to_string())?;
 let tx=db.unchecked_transaction().map_err(|e|e.to_string())?;
 for (id,department,manager,name,role,specialty,color) in [
  ("emp_alex","dept_ops",None,"Alex","Project Manager","Planning, assignments, deadlines & coordination","#a78bfa"),
  ("emp_mira","dept_product",Some("emp_alex"),"Mira","Research Analyst","Requirements, evidence, competitor analysis & risks","#f1b96c"),
  ("emp_cto","dept_engineering",Some("emp_alex"),"Rowan","Technical Lead","Architecture, API contracts, technical decisions & reviews","#89a7ff"),
  ("emp_web","dept_engineering",Some("emp_cto"),"June","Web Developer","Frontend, responsive UI, accessibility & web integration","#62d8e8"),
  ("emp_dev","dept_engineering",Some("emp_cto"),"Dev","Software Developer","Backend, APIs, business logic & database","#7ecbb3"),
  ("emp_kai","dept_engineering",Some("emp_cto"),"Kai","QA / Tester","Test plans, defects, regression checks & verification","#ef8aa8")
 ] {
  tx.execute("INSERT INTO employees(id,organization_id,department_id,manager_id,name,role,specialty,status,color,created_at) VALUES(?1,'org_nexkore',?2,?3,?4,?5,?6,'available',?7,?8) ON CONFLICT(id) DO UPDATE SET department_id=excluded.department_id,manager_id=excluded.manager_id,name=excluded.name,role=excluded.role,specialty=excluded.specialty,color=excluded.color",params![id,department,manager,name,role,specialty,color,now]).map_err(|e|e.to_string())?;
 }
 tx.commit().map_err(|e|e.to_string())?; Ok(db)
}
fn apply_migrations(db: &Connection) -> Result<(),String> {
 db.pragma_update(None, "foreign_keys", "ON").map_err(|e|e.to_string())?;
 db.execute_batch("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);").map_err(|e|e.to_string())?;
 let has_legacy: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE type='table' AND name='tasks')", [], |r| r.get(0)).map_err(|e|e.to_string())?;
 let has_v1: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM schema_migrations WHERE version=1)", [], |r| r.get(0)).map_err(|e|e.to_string())?;
 if has_legacy && !has_v1 { db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(1,?1)",[chrono::Utc::now().to_rfc3339()]).map_err(|e|e.to_string())?; }
 if !has_legacy { db.execute_batch("BEGIN IMMEDIATE;").map_err(|e|e.to_string())?; db.execute_batch(include_str!("../../../../migrations/0001_initial.sql")).map_err(|e|e.to_string())?; db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(1,?1)",[chrono::Utc::now().to_rfc3339()]).map_err(|e|e.to_string())?; db.execute_batch("COMMIT;").map_err(|e|e.to_string())?; }
 let has_v2: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM schema_migrations WHERE version=2)", [], |r| r.get(0)).map_err(|e|e.to_string())?;
 if !has_v2 { db.execute_batch("BEGIN IMMEDIATE;").map_err(|e|e.to_string())?; db.execute_batch(include_str!("../../../../migrations/0002_workflows.sql")).map_err(|e|e.to_string())?; db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(2,?1)",[chrono::Utc::now().to_rfc3339()]).map_err(|e|e.to_string())?; db.execute_batch("COMMIT;").map_err(|e|e.to_string())?; }
 let has_v3: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM schema_migrations WHERE version=3)", [], |r| r.get(0)).map_err(|e|e.to_string())?;
 if !has_v3 { db.execute_batch("BEGIN IMMEDIATE;").map_err(|e|e.to_string())?; db.execute_batch(include_str!("../../../../migrations/0003_workforce.sql")).map_err(|e|e.to_string())?; db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(3,?1)",[chrono::Utc::now().to_rfc3339()]).map_err(|e|e.to_string())?; db.execute_batch("COMMIT;").map_err(|e|e.to_string())?; }
 let has_v4: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM schema_migrations WHERE version=4)", [], |r| r.get(0)).map_err(|e|e.to_string())?;
 if !has_v4 { db.execute_batch("BEGIN IMMEDIATE;").map_err(|e|e.to_string())?; db.execute_batch(include_str!("../../../../migrations/0004_multi_provider_delivery.sql")).map_err(|e|e.to_string())?; db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(4,?1)",[chrono::Utc::now().to_rfc3339()]).map_err(|e|e.to_string())?; db.execute_batch("COMMIT;").map_err(|e|e.to_string())?; }
 Ok(())
}
#[tauri::command]
fn list_employees(app:tauri::AppHandle)->Result<Vec<Employee>,String>{
 let db=open_db(&app)?; let mut q=db.prepare("SELECT e.id,e.name,e.role,d.name,e.manager_id,e.status,e.specialty,e.color FROM employees e JOIN departments d ON d.id=e.department_id ORDER BY e.id").map_err(|e|e.to_string())?;
 let rows=q.query_map([],|r|Ok(Employee{id:r.get(0)?,name:r.get(1)?,role:r.get(2)?,department:r.get(3)?,manager_id:r.get(4)?,status:r.get(5)?,specialty:r.get(6)?,color:r.get(7)?})).map_err(|e|e.to_string())?;
 rows.collect::<Result<Vec<_>,_>>().map_err(|e|e.to_string())
}
#[tauri::command]
fn list_tasks(app:tauri::AppHandle)->Result<Vec<serde_json::Value>,String>{
 let db=open_db(&app)?; let mut q=db.prepare("SELECT id,title,description,acceptance_criteria,due_at,milestone,estimate_hours,workspace_files_json,status,priority,assignee_id,parent_task_id,created_at,updated_at,EXISTS(SELECT 1 FROM task_dependencies d JOIN tasks dependency ON dependency.id=d.depends_on_task_id WHERE d.task_id=tasks.id AND dependency.status!='completed'),(SELECT COUNT(*) FROM agent_runs r WHERE r.task_id=tasks.id),worker_ids_json,is_final_deliverable FROM tasks ORDER BY created_at DESC").map_err(|e|e.to_string())?;
 let rows=q.query_map([],|r|Ok(serde_json::json!({"id":r.get::<_,String>(0)?,"title":r.get::<_,String>(1)?,"description":r.get::<_,String>(2)?,"acceptanceCriteria":r.get::<_,String>(3)?,"dueAt":r.get::<_,Option<String>>(4)?,"milestone":r.get::<_,String>(5)?,"estimateHours":r.get::<_,Option<f64>>(6)?,"workspaceFiles":serde_json::from_str::<serde_json::Value>(&r.get::<_,String>(7)?).unwrap_or(serde_json::json!([])),"status":r.get::<_,String>(8)?,"priority":r.get::<_,String>(9)?,"assigneeId":r.get::<_,Option<String>>(10)?,"parentTaskId":r.get::<_,Option<String>>(11)?,"createdAt":r.get::<_,String>(12)?,"updatedAt":r.get::<_,String>(13)?,"hasIncompleteDependency":r.get::<_,bool>(14)?,"retryAvailable":r.get::<_,String>(8)?=="failed" && r.get::<_,i64>(15)?<2,"workerIds":serde_json::from_str::<serde_json::Value>(&r.get::<_,String>(16)?).unwrap_or(serde_json::json!([])),"isFinalDeliverable":r.get::<_,bool>(17)?}))).map_err(|e|e.to_string())?;
 rows.collect::<Result<Vec<_>,_>>().map_err(|e|e.to_string())
}
#[tauri::command]
fn create_task(app:tauri::AppHandle,title:String,description:String,acceptance_criteria:String,due_at:Option<String>,milestone:String,priority:String)->Result<serde_json::Value,String>{
 if title.trim().is_empty(){return Err("Task title is required".into())} if acceptance_criteria.trim().is_empty(){return Err("Add measurable acceptance criteria before planning this work.".into())} if !["low","medium","high"].contains(&priority.as_str()){return Err("Invalid priority".into())}
 let db=open_db(&app)?; let id=format!("task_{}",uuid_simple()); let now=chrono::Utc::now().to_rfc3339();
 db.execute("INSERT INTO tasks(id,title,description,acceptance_criteria,due_at,milestone,status,priority,created_at,updated_at) VALUES(?1,?2,?3,?4,?5,?6,'draft',?7,?8,?8)",params![id,title.trim(),description,acceptance_criteria.trim(),due_at.clone().filter(|value|!value.trim().is_empty()),milestone.trim(),priority,now]).map_err(|e|e.to_string())?;
 db.execute("INSERT INTO audit_events(id,task_id,actor_id,event_type,payload_json,created_at) VALUES(?1,?2,NULL,'task_created',?3,?4)",params![format!("evt_{}",Uuid::new_v4()),id,serde_json::json!({"created":true}).to_string(),now]).map_err(|e|e.to_string())?;
 Ok(serde_json::json!({"id":id,"title":title.trim(),"description":description,"acceptanceCriteria":acceptance_criteria.trim(),"dueAt":due_at,"milestone":milestone.trim(),"estimateHours":null,"workspaceFiles":[],"status":"draft","priority":priority,"assigneeId":null,"parentTaskId":null,"createdAt":now,"updatedAt":now,"hasIncompleteDependency":false,"retryAvailable":false,"workerIds":[],"isFinalDeliverable":false}))
}
fn uuid_simple()->String { Uuid::new_v4().to_string() }
#[tauri::command]
fn runtime_log_path(app:tauri::AppHandle)->Result<String,String>{let mut path=app.path().app_data_dir().map_err(|e|e.to_string())?;path.push("logs");fs::create_dir_all(&path).map_err(|e|e.to_string())?;path.push("nexkore-runtime.log");Ok(path.display().to_string())}
#[tauri::command]
fn list_artifacts(app:tauri::AppHandle)->Result<Vec<serde_json::Value>,String>{
 let db=open_db(&app)?; let mut q=db.prepare("SELECT id,name,mime_type,path,task_id,created_at FROM artifacts ORDER BY created_at DESC").map_err(|e|e.to_string())?;
 let rows=q.query_map([],|r|Ok(serde_json::json!({"id":r.get::<_,String>(0)?,"name":r.get::<_,String>(1)?,"mimeType":r.get::<_,String>(2)?,"path":r.get::<_,String>(3)?,"taskId":r.get::<_,Option<String>>(4)?,"createdAt":r.get::<_,String>(5)?}))).map_err(|e|e.to_string())?; rows.collect::<Result<Vec<_>,_>>().map_err(|e|e.to_string())
}
#[tauri::command]
async fn runtime_request(app:tauri::AppHandle,method:String,payload:serde_json::Value)->Result<serde_json::Value,String>{
 tauri::async_runtime::spawn_blocking(move || runtime_request_blocking(app,method,payload)).await.map_err(|e|format!("Runtime worker thread failed: {e}"))?
}
fn runtime_request_blocking(app:tauri::AppHandle,method:String,payload:serde_json::Value)->Result<serde_json::Value,String>{
 let app_data=app.path().app_data_dir().map_err(|e|e.to_string())?; fs::create_dir_all(&app_data).map_err(|e|e.to_string())?;
 let log_dir=app_data.join("logs"); fs::create_dir_all(&log_dir).map_err(|e|e.to_string())?; let log_path=log_dir.join("nexkore-runtime.log");
 let resources=app.path().resource_dir().ok();
 let source=PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../../").canonicalize().ok();
 // Development must use the live checkout so Python changes match the UI and
 // Rust command surface. Packaged builds use bundled resources first.
 let root=if cfg!(debug_assertions){source.filter(|p|p.join("backend/runtime/worker.py").exists()).or_else(||resources.filter(|p|p.join("backend/runtime/worker.py").exists()))}else{resources.filter(|p|p.join("backend/runtime/worker.py").exists()).or_else(||source.filter(|p|p.join("backend/runtime/worker.py").exists()))}.ok_or("Python runtime files are not available.")?;
 let mut child=Command::new("python").args(["-m","backend.runtime.worker"]).current_dir(&root).env("NEXKORE_DB_PATH",app_data.join("nexkore.sqlite3")).env("NEXKORE_OUTPUT_DIR",app_data.join("artifacts")).env("NEXKORE_LOG_PATH",&log_path).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().map_err(|_|"Python 3.11+ and the optional runtime dependencies are required for AI workflows.".to_string())?;
 let request=serde_json::json!({"id":Uuid::new_v4().to_string(),"method":method,"payload":payload});
 { let mut input=child.stdin.take().ok_or("Could not open the Python worker input.")?; serde_json::to_writer(&mut input,&request).map_err(|e|e.to_string())?; input.write_all(b"\n").map_err(|e|e.to_string())?; }
 let output=child.wait_with_output().map_err(|_|"Python worker did not return a response.".to_string())?;
 if !output.status.success(){let detail=String::from_utf8_lossy(&output.stderr);let last=detail.lines().rev().find(|line|!line.trim().is_empty()).unwrap_or("");let short:String=last.chars().take(240).collect();let code=output.status.code().map(|n|n.to_string()).unwrap_or_else(||"unknown".into());return Err(if short.is_empty(){format!("Python worker exited with status {code}. Runtime log: {}",log_path.display())}else{format!("Python worker exited with status {code}: {short} Runtime log: {}",log_path.display())})}
 let response:serde_json::Value=serde_json::from_slice(&output.stdout).map_err(|_|"Python worker returned an invalid response.".to_string())?;
 if response.get("ok").and_then(|v|v.as_bool())!=Some(true){return Err(format!("{} (Runtime log: {})",response.pointer("/error/message").and_then(|v|v.as_str()).unwrap_or("Python worker request failed."),log_path.display()))}
 Ok(response.get("result").cloned().unwrap_or(serde_json::Value::Null))
}
#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run(){tauri::Builder::default().invoke_handler(tauri::generate_handler![list_employees,list_tasks,create_task,list_artifacts,runtime_request,runtime_log_path]).run(tauri::generate_context!()).expect("error while running NexKore");}


