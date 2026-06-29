use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;

use tauri::{Manager, RunEvent};
use tauri_plugin_shell::ShellExt;

struct BackendState(Mutex<Option<BackendChild>>);

enum BackendChild {
    Sidecar(tauri_plugin_shell::process::CommandChild),
    Process(Child),
}

impl BackendChild {
    fn kill(self) {
        match self {
            BackendChild::Sidecar(child) => {
                let _ = child.kill();
            }
            BackendChild::Process(mut child) => {
                let _ = child.kill();
            }
        }
    }
}

fn backend_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("backend")
}

fn python_executable(backend: &PathBuf) -> PathBuf {
    if cfg!(windows) {
        backend.join(".venv").join("Scripts").join("python.exe")
    } else {
        backend.join(".venv").join("bin").join("python")
    }
}

fn start_dev_backend(backend: &PathBuf) -> Option<Child> {
    let python = python_executable(backend);
    if !python.exists() {
        log::warn!(
            "Dev backend not found at {} — start uvicorn manually",
            python.display()
        );
        return None;
    }

    log::info!("Starting dev backend via {}", python.display());

    Command::new(python)
        .args([
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ])
        .current_dir(backend)
        .env("DESKTOP_MODE", "true")
        .env(
            "CORS_ORIGINS",
            "tauri://localhost,https://tauri.localhost,http://tauri.localhost,http://localhost:5173,http://127.0.0.1:5173",
        )
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .ok()
}

fn start_sidecar(app: &tauri::App) -> Option<tauri_plugin_shell::process::CommandChild> {
    let sidecar_command = app.shell().sidecar("nordic-osint-api").ok()?;
    let (_rx, child) = sidecar_command.spawn().ok()?;
    log::info!("Started nordic-osint-api sidecar");
    Some(child)
}

fn start_backend(app: &tauri::App) -> Result<(), Box<dyn std::error::Error>> {
    let state = app.state::<BackendState>();

    if let Some(child) = start_sidecar(app) {
        state.0.lock().unwrap().replace(BackendChild::Sidecar(child));
        return Ok(());
    }

    if let Some(child) = start_dev_backend(&backend_dir()) {
        state.0.lock().unwrap().replace(BackendChild::Process(child));
        return Ok(());
    }

  log::warn!("No backend started — API calls will fail until uvicorn runs on :8000");
    Ok(())
}

fn stop_backend(handle: &tauri::AppHandle) {
    if let Some(state) = handle.try_state::<BackendState>() {
        if let Some(child) = state.0.lock().unwrap().take() {
            child.kill();
            log::info!("Backend process stopped");
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .manage(BackendState(Mutex::new(None)))
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }
            start_backend(app)?;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|handle, event| {
            if matches!(event, RunEvent::Exit) {
                stop_backend(handle);
            }
        });
}
