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
  let mut v: serde_json::Value = serde_json::from_str(&job).map_err(|e| e.to_string())?;
  v["name"] = serde_json::Value::String(safe.clone());
  let job_path = out_dir.join("job.json");
  // reuse a cached build only if it was made from exactly this job (same values, same definition version)
  let same_job = std::fs::read_to_string(&job_path).ok()
    .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
    .map_or(false, |old| old == v);
  if glb.exists() && man.exists() && same_job && !force.unwrap_or(false) {
    let manifest = std::fs::read_to_string(&man).map_err(|e| e.to_string())?;
    return Ok(Generated { glb_path: glb.display().to_string(), manifest });
  }
  let script = app.path().resource_dir().map_err(|e| e.to_string())?.join("blender").join("build_part.py");
  if !script.exists() { return Err(format!("Build scripts missing: {}", script.display())); }
  let exe = locate_blender(blender)?;
  std::fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
  // the job's "name" must match the cache name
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

#[derive(serde::Serialize)]
struct FoundDocs { index: Option<String>, local: Option<String>, looked: Vec<String> }

/// Where Dropbox keeps files on this computer: Dropbox's own info.json first, then the usual places.
fn dropbox_roots() -> Vec<PathBuf> {
  let home = std::env::var("HOME").or_else(|_| std::env::var("USERPROFILE")).unwrap_or_default();
  let h = PathBuf::from(&home);
  let mut roots: Vec<PathBuf> = Vec::new();
  let mut infos = vec![h.join(".dropbox").join("info.json")];
  for v in ["APPDATA", "LOCALAPPDATA"] { if let Ok(d) = std::env::var(v) { infos.push(PathBuf::from(d).join("Dropbox").join("info.json")); } }
  for f in infos {
    if let Ok(t) = std::fs::read_to_string(&f) {
      if let Ok(j) = serde_json::from_str::<serde_json::Value>(&t) {
        if let Some(o) = j.as_object() { for v in o.values() { if let Some(p) = v.get("path").and_then(|p| p.as_str()) { roots.push(PathBuf::from(p)); } } }
      }
    }
  }
  roots.push(h.join("Dropbox"));
  roots.push(h.join("Dropbox (Personal)"));
  if let Ok(rd) = std::fs::read_dir(h.join("Library").join("CloudStorage")) {
    for e in rd.flatten() { if e.file_name().to_string_lossy().starts_with("Dropbox") { roots.push(e.path()); } }
  }
  roots
}

/// Find the user's Master Document Index and saved-copies folder in their local Dropbox "Claude Master" folder.
/// Dropbox roots come from Dropbox's own info.json (where Dropbox says it keeps files), then the usual places
/// (~/Dropbox, ~/Library/CloudStorage/Dropbox*, ~/Dropbox (Personal)). Read only.
#[tauri::command]
fn find_documents() -> FoundDocs {
  let roots = dropbox_roots();
  let mut out = FoundDocs { index: None, local: None, looked: Vec::new() };
  for r in roots {
    let cm = r.join("Claude Master");
    out.looked.push(cm.display().to_string());
    if !cm.is_dir() { continue; }
    let exact = cm.join("Master Document Index.html");
    if out.index.is_none() {
      if exact.is_file() { out.index = Some(exact.display().to_string()); }
      else if let Ok(rd) = std::fs::read_dir(&cm) {
        for e in rd.flatten() {
          let n = e.file_name().to_string_lossy().to_lowercase();
          if n.contains("document index") && (n.ends_with(".html") || n.ends_with(".htm")) { out.index = Some(e.path().display().to_string()); break; }
        }
      }
    }
    if out.local.is_none() {
      if let Ok(rd) = std::fs::read_dir(&cm) {
        for e in rd.flatten() {
          let n = e.file_name().to_string_lossy().to_lowercase();
          if e.path().is_dir() && n.contains("mdi") && n.contains("cop") { out.local = Some(e.path().display().to_string()); break; }
        }
      }
    }
    if out.index.is_some() && out.local.is_some() { break; }
  }
  out
}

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
    .invoke_handler(tauri::generate_handler![generate_model, find_blender, scan_pdfs, read_doc, find_documents, find_claude_code, run_claude_code, check_folder, save_check_request, read_check_result])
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


// ---------------------------------------------------------------- Check this part
fn home() -> PathBuf { PathBuf::from(std::env::var("HOME").or_else(|_| std::env::var("USERPROFILE")).unwrap_or_default()) }

/// Claude Code's command line on this computer, if installed ("" when not found).
#[tauri::command]
fn find_claude_code() -> String {
  let h = home();
  let mut c: Vec<PathBuf> = vec![h.join(".claude").join("local").join("claude"), h.join(".local").join("bin").join("claude"),
    PathBuf::from("/opt/homebrew/bin/claude"), PathBuf::from("/usr/local/bin/claude")];
  if let Ok(a) = std::env::var("APPDATA") { c.push(PathBuf::from(&a).join("npm").join("claude.cmd")); }
  if let Ok(l) = std::env::var("LOCALAPPDATA") { c.push(PathBuf::from(&l).join("Programs").join("claude").join("claude.exe")); }
  c.push(h.join(".local").join("bin").join("claude.exe"));
  if let Ok(path) = std::env::var("PATH") {
    for d in std::env::split_paths(&path) { for n in ["claude", "claude.exe", "claude.cmd"] { c.push(d.join(n)); } }
  }
  c.into_iter().find(|p| p.is_file()).map(|p| p.display().to_string()).unwrap_or_default()
}

fn write_files(dir: &Path, files: &std::collections::HashMap<String, String>) -> Result<(), String> {
  use base64::Engine;
  std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
  for (name, text) in files {
    let safe: String = name.chars().filter(|c| c.is_ascii_alphanumeric() || "-_.".contains(*c)).collect();
    if let Some(png) = safe.strip_suffix(".b64") {
      let bytes = base64::engine::general_purpose::STANDARD.decode(text).map_err(|e| e.to_string())?;
      std::fs::write(dir.join(png), bytes).map_err(|e| e.to_string())?;
    } else {
      std::fs::write(dir.join(&safe), text).map_err(|e| e.to_string())?;
    }
  }
  Ok(())
}

/// Run Claude Code on this computer in a work folder holding the check request; return its result.json.
#[tauri::command]
async fn run_claude_code(app: tauri::AppHandle, id: String, files: std::collections::HashMap<String, String>, prompt: String) -> Result<String, String> {
  let exe = find_claude_code();
  if exe.is_empty() { return Err("Claude Code is not installed on this computer.".into()); }
  let safe: String = id.chars().filter(|c| c.is_ascii_alphanumeric() || *c == '-').collect();
  let dir = app.path().app_data_dir().map_err(|e| e.to_string())?.join("checks").join(&safe);
  write_files(&dir, &files)?;
  let scripts = app.path().resource_dir().map_err(|e| e.to_string())?.join("blender");
  let d2 = dir.clone();
  let out = tauri::async_runtime::spawn_blocking(move || {
    let mut cmd = if exe.to_lowercase().ends_with(".cmd") { let mut c = Command::new("cmd"); c.arg("/C").arg(&exe); c } else { Command::new(&exe) };
    cmd.current_dir(&d2).arg("-p").arg(&prompt)
      .args(["--permission-mode", "acceptEdits", "--allowedTools", "Read,Write,Edit,Glob,Grep,WebSearch,WebFetch", "--add-dir"]).arg(&scripts);
    #[cfg(windows)]
    {
      use std::os::windows::process::CommandExt;
      cmd.creation_flags(0x08000000);
    }
    cmd.output()
  }).await.map_err(|e| e.to_string())?.map_err(|e| format!("Could not start Claude Code: {e}"))?;
  let res = dir.join("result.json");
  std::fs::read_to_string(&res).map_err(|_| {
    let tail: String = String::from_utf8_lossy(&out.stdout).chars().rev().take(1200).collect::<String>().chars().rev().collect();
    format!("Claude Code finished without writing result.json.\n{tail}")
  })
}

fn checks_dir(id: &str) -> Result<PathBuf, String> {
  let safe: String = id.chars().filter(|c| c.is_ascii_alphanumeric() || *c == '-').collect();
  for r in dropbox_roots() {
    let cm = r.join("Claude Master");
    if cm.is_dir() { return Ok(cm.join("Opening Builder Models").join("_library").join("checks").join(safe)); }
  }
  Err("No Dropbox \"Claude Master\" folder on this computer.".into())
}

/// Where a check request for a Claude chat goes in Dropbox (not created).
#[tauri::command]
fn check_folder(id: String) -> Result<String, String> { checks_dir(&id).map(|p| p.display().to_string()) }

/// Save a check request to Dropbox for a Claude chat to pick up; returns the folder.
#[tauri::command]
fn save_check_request(id: String, files: std::collections::HashMap<String, String>) -> Result<String, String> {
  let d = checks_dir(&id)?;
  write_files(&d, &files)?;
  Ok(d.display().to_string())
}

/// The result.json a Claude chat left in the Dropbox checks folder ("" while not there yet).
#[tauri::command]
fn read_check_result(id: String) -> Result<String, String> {
  let p = checks_dir(&id)?.join("result.json");
  Ok(std::fs::read_to_string(p).unwrap_or_default())
}
