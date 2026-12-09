// Songtronome is the web version (web/Songtronome.html) running in the system web view.
// The dialog and fs plugins let it save songs files, tune files and exported audio.
#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .run(tauri::generate_context!())
        .expect("error while running Songtronome");
}
