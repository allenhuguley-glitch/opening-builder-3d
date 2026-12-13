use std::path::{Path, PathBuf};
use std::process::Command;
use tauri::Manager;

/// Find Blender: user setting first, then the standard install places for each OS, then PATH.
fn locate_blender(user: Option<String>) -> Result<PathBuf, String> {
  if let Some(p) = user.filter(|p| !p.trim().is_empty()) {
    let pb = PathBuf::from(p.trim());
    if pb.exists() { return Ok(pb); }
    return Err(format!("Blender not found at {}", pb.display()));
  }
  let mut candidates: Vec<PathBuf> = Vec::new();
  #[cfg(target_os = "macos")]
  {
    candidates.push(PathBuf::from("/Applications/Blender.app/Contents/MacOS/Blender"));
    if let Ok(home) = std::env::var("HOME") {
      candidates.push(PathBuf::from(home).join("Applications/Blender.app/Contents/MacOS/Blender"));
    }
  }
  #[cfg(target_os = "windows")]
  {
    for root in ["C:\\Program Files\\Blender Foundation", "C:\\Program Files (x86)\\Blender Foundation"] {
      if let Ok(rd) = std::fs::read_dir(root) {
        let mut dirs: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|e| e.path())).collect();
        dirs.sort();
        dirs.reverse(); // newest version first
        for d in dirs { candidates.push(d.join("blender.exe")); }
      }
    }
    if let Ok(local) = std::env::var("LOCALAPPDATA") {
      candidates.push(PathBuf::from(local).join("Programs\\Blender Foundation\\Blender\\blender.exe"));
    }
  }
  for c in &candidates { if c.exists() { return Ok(c.clone()); } }
  // PATH
  let exe = if cfg!(windows) { "blender.exe" } else { "blender" };
  if let Some(paths) = std::env::var_os("PATH") {
    for dir in std::env::split_paths(&paths) {
      let p = dir.join(exe);
      if p.exists() { return Ok(p); }
    }
  }
  Err("Blender was not found. Install it free from blender.org, or enter its path in Catalog > Blender.".into())
}

#[tauri::command]
fn find_blender(blender: Option<String>) -> Result<String, String> {
  locate_blender(blender).map(|p| p.display().to_string())
}

#[derive(serde::Serialize)]
struct Generated { glb_path: String, manifest: String }

/// Run Blender in the background with the bundled build scripts. Output is cached per model name in
/// <AppData>/models/<name>/ (.blend, .glb, .json); an existing model is returned without rebuilding.
#[tauri::command]
async fn generate_model(app: tauri::AppHandle, job: String, name: String, blender: Option<String>, force: Option<bool>) -> Result<Generated, String> {
  let safe: String = name.chars().map(|c| if c.is_ascii_alphanumeric() || "-_.".contains(c) { c } else { '_' }).collect();
  // finishes are materials only, but each finish keeps its own cached build: <AppData>/models/<name>/<finish>/
  let fin: String = serde_json::from_str::<serde_json::Value>(&job).ok()
    .and_then(|v| v.get("finish").and_then(|f| f.as_str()).map(|f| f.to_string()))
    .unwrap_or_else(|| "default".into()).chars().map(|c| if c.is_ascii_alphanumeric() || "-_.".contains(c) { c } else { '_' }).collect();
  let out_dir = app.path().app_data_dir().map_err(|e| e.to_string())?.join("models").join(&safe).join(&fin);
  let glb = out_dir.join(format!("{safe}.glb"));
  let man = out_dir.join(format!("{safe}.json"));
  if glb.exists() && man.exists() && !force.unwrap_or(false) {
    let manifest = std::fs::read_to_string(&man).map_err(|e| e.to_string())?;
    return Ok(Generated { glb_path: glb.display().to_string(), manifest });
  }
  let script = app.path().resource_dir().map_err(|e| e.to_string())?.join("blender").join("build_part.py");
  if !script.exists() { return Err(format!("Build scripts missing: {}", script.display())); }
  let exe = locate_blender(blender)?;
  std::fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
  let job_path = out_dir.join("job.json");
  // the job's "name" must match the cache name
  let mut v: serde_json::Value = serde_json::from_str(&job).map_err(|e| e.to_string())?;
  v["name"] = serde_json::Value::String(safe.clone());
  std::fs::write(&job_path, v.to_string()).map_err(|e| e.to_string())?;
  let (exe2, script2, job2, out2) = (exe.clone(), script.clone(), job_path.clone(), out_dir.clone());
  let output = tauri::async_runtime::spawn_blocking(move || run_blender(&exe2, &script2, &job2, &out2))
    .await.map_err(|e| e.to_string())??;
  if !glb.exists() {
    let tail: String = output.chars().rev().take(1500).collect::<String>().chars().rev().collect();
    return Err(format!("Blender did not produce a model.\n{tail}"));
  }
  let manifest = std::fs::read_to_string(&man).map_err(|e| e.to_string())?;
  Ok(Generated { glb_path: glb.display().to_string(), manifest })
}

fn run_blender(exe: &Path, script: &Path, job: &Path, out: &Path) -> Result<String, String> {
  let mut cmd = Command::new(exe);
  cmd.args(["-b", "--factory-startup", "--python-exit-code", "1", "-P"]).arg(script).arg("--").arg(job).arg(out);
  #[cfg(windows)]
  {
    use std::os::windows::process::CommandExt;
    cmd.creation_flags(0x08000000); // no console window
  }
  let o = cmd.output().map_err(|e| format!("Could not start Blender: {e}"))?;
  Ok(format!("{}\n{}", String::from_utf8_lossy(&o.stdout), String::from_utf8_lossy(&o.stderr)))
}

#[derive(serde::Serialize)]
struct LocalDoc { path: String, name: String, bytes: u64 }

/// List PDFs under a folder the user chose (their saved copies, e.g. Dropbox "_MDI Local Copies"). Read only.
#[tauri::command]
fn scan_pdfs(dir: String) -> Result<Vec<LocalDoc>, String> {
  fn walk(d: &Path, depth: u32, out: &mut Vec<LocalDoc>) {
    if depth > 5 || out.len() > 20000 { return; }
    let Ok(rd) = std::fs::read_dir(d) else { return };
    for e in rd.flatten() {
      let p = e.path();
      if p.is_dir() { walk(&p, depth + 1, out); continue; }
      let ext = p.extension().and_then(|x| x.to_str()).unwrap_or("").to_ascii_lowercase();
      if ext == "pdf" || ext == "html" || ext == "htm" {
        let bytes = e.metadata().map(|m| m.len()).unwrap_or(0);
        out.push(LocalDoc { path: p.display().to_string(), name: p.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default(), bytes });
      }
    }
  }
  let root = PathBuf::from(&dir);
  if !root.is_dir() { return Err(format!("Folder not found: {dir}")); }
  let mut out = Vec::new();
  walk(&root, 0, &mut out);
  Ok(out)
}

/// Read one document the user pointed at (PDF or their Master Document Index). Read only.
#[tauri::command]
fn read_doc(path: String) -> Result<tauri::ipc::Response, String> {
  let p = PathBuf::from(&path);
  let ext = p.extension().and_then(|x| x.to_str()).unwrap_or("").to_ascii_lowercase();
  if !["pdf", "html", "htm", "csv", "txt", "md"].contains(&ext.as_str()) { return Err("Only PDF, HTML, CSV, TXT and MD files are read.".into()); }
  std::fs::read(&p).map(tauri::ipc::Response::new).map_err(|e| format!("{path}: {e}"))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .plugin(tauri_plugin_http::init())
    .plugin(tauri_plugin_fs::init())
    .plugin(tauri_plugin_opener::init())
    .invoke_handler(tauri::generate_handler![generate_model, find_blender, scan_pdfs, read_doc])
    .setup(|app| {
      if cfg!(debug_assertions) {
        app.handle().plugin(
          tauri_plugin_log::Builder::default()
            .level(log::LevelFilter::Info)
            .build(),
        )?;
      }
      Ok(())
    })
    .run(tauri::generate_context!())
    .expect("error while running Opening Builder 3D");
}
