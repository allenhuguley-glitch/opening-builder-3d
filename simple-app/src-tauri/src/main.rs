// Opening Builder Viewer: a window that shows the web page in ../dist (no other native code).
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
  tauri::Builder::default()
    .run(tauri::generate_context!())
    .expect("error while running Opening Builder Viewer");
}
