mod device;
mod iir_analysis;
mod profile;

use device::{Device, Port, Status};
use profile::{Curve, Profile, SelectedBand};
use serde_json::json;
use std::{
    fs,
    io::ErrorKind,
    sync::{Arc, Mutex},
};
use tauri::{AppHandle, Manager, State};

type CurrentDevice = Arc<Mutex<Option<Device>>>;

#[tauri::command]
fn devices() -> Result<Vec<Port>, String> {
    device::ports()
}

#[tauri::command]
async fn connect(path: String, session: State<'_, CurrentDevice>) -> Result<Status, String> {
    let session = Arc::clone(session.inner());
    tauri::async_runtime::spawn_blocking(move || {
        let mut guard = session.lock().map_err(|e| e.to_string())?;
        *guard = None;
        let (device, status) = Device::open(&path)?;
        *guard = Some(device);
        Ok(status)
    })
    .await
    .map_err(|e| e.to_string())?
}

async fn on_device(session: &CurrentDevice, command: serde_json::Value) -> Result<Status, String> {
    let session = Arc::clone(session);
    tauri::async_runtime::spawn_blocking(move || {
        let mut device = session.lock().map_err(|e| e.to_string())?;
        device
            .as_mut()
            .ok_or("Connect Fornaxxshriker first.")?
            .request(command)
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn status(session: State<'_, CurrentDevice>) -> Result<Status, String> {
    on_device(session.inner(), json!({"op":"status"})).await
}

#[tauri::command]
async fn apply(profile: Profile, session: State<'_, CurrentDevice>) -> Result<Status, String> {
    profile.validate()?;
    on_device(session.inner(), json!({"op":"apply", "profile":profile})).await
}

#[tauri::command]
async fn save_to_device(
    revision: u32,
    session: State<'_, CurrentDevice>,
) -> Result<Status, String> {
    on_device(session.inner(), json!({"op":"save", "revision":revision})).await
}

#[tauri::command]
fn preview(
    profile: Profile,
    sample_rate: u32,
    selected: Option<SelectedBand>,
) -> Result<Curve, String> {
    profile.response(sample_rate, selected)
}

#[tauri::command]
fn analyze_iir(
    profile: Profile,
    sample_rate: u32,
    channel: usize,
    selected: Option<SelectedBand>,
) -> Result<iir_analysis::Analysis, String> {
    profile.analysis(sample_rate, channel, selected)
}

#[tauri::command]
fn import_profile(contents: String) -> Result<Profile, String> {
    Profile::import(&contents)
}

fn preset_file(app: &AppHandle) -> Result<std::path::PathBuf, String> {
    let path = app.path().app_data_dir().map_err(|e| e.to_string())?;
    fs::create_dir_all(&path).map_err(|e| e.to_string())?;
    Ok(path.join("profiles.json"))
}

#[tauri::command]
fn list_presets(app: AppHandle) -> Result<Vec<Profile>, String> {
    match fs::read_to_string(preset_file(&app)?) {
        Ok(json) => serde_json::from_str(&json).map_err(|e| e.to_string()),
        Err(error) if error.kind() == ErrorKind::NotFound => Ok(Vec::new()),
        Err(error) => Err(error.to_string()),
    }
}

#[tauri::command]
fn store_preset(
    app: AppHandle,
    profile: Profile,
    library: State<'_, Mutex<()>>,
) -> Result<Vec<Profile>, String> {
    profile.validate()?;
    let _guard = library.lock().map_err(|e| e.to_string())?;
    let path = preset_file(&app)?;
    let mut presets = list_presets(app)?;
    if let Some(previous) = presets.iter_mut().find(|entry| entry.name == profile.name) {
        *previous = profile;
    } else {
        presets.push(profile);
    }
    let temporary = path.with_extension("tmp");
    fs::write(
        &temporary,
        serde_json::to_vec_pretty(&presets).map_err(|e| e.to_string())?,
    )
    .and_then(|_| fs::rename(&temporary, path))
    .map_err(|e| e.to_string())?;
    Ok(presets)
}

fn main() {
    tauri::Builder::default()
        .manage(CurrentDevice::default())
        .manage(Mutex::new(()))
        .invoke_handler(tauri::generate_handler![
            devices,
            connect,
            status,
            apply,
            save_to_device,
            preview,
            analyze_iir,
            import_profile,
            list_presets,
            store_preset,
        ])
        .run(tauri::generate_context!())
        .expect("could not start Fornaxxshriker");
}
