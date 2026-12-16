use tauri::Manager;

#[cfg(desktop)]
fn focus_main_window(app: &tauri::AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

// Optional AppImage workaround: enabled only by APP_USE_SYSTEM_WAYLAND=1
// after reproducing a bundled Wayland/host-library conflict (gotcha #12).
#[cfg(target_os = "linux")]
fn ensure_system_libwayland() {
    use std::os::unix::process::CommandExt;
    use std::path::Path;

    if std::env::var("APP_USE_SYSTEM_WAYLAND").ok().as_deref() != Some("1")
        || std::env::var_os("APPIMAGE").is_none()
    {
        return; // explicit opt-in, only inside an AppImage
    }
    if std::env::var_os("APP_LIBWAYLAND_REEXEC").is_some() {
        return; // already re-exec'd — avoid an infinite loop
    }

    let candidates: &[&str] = match std::env::consts::ARCH {
        "x86_64" => &[
            "/usr/lib/x86_64-linux-gnu/libwayland-client.so.0",
            "/lib/x86_64-linux-gnu/libwayland-client.so.0",
            "/usr/lib64/libwayland-client.so.0",
        ],
        "aarch64" => &[
            "/usr/lib/aarch64-linux-gnu/libwayland-client.so.0",
            "/lib/aarch64-linux-gnu/libwayland-client.so.0",
            "/usr/lib64/libwayland-client.so.0",
        ],
        _ => return,
    };
    let Some(sys_lib) = candidates.iter().copied().find(|p| Path::new(p).exists()) else {
        return; // no host libwayland to preload; run as-is
    };

    let preload = match std::env::var_os("LD_PRELOAD") {
        Some(existing) if !existing.is_empty() => {
            format!("{}:{}", sys_lib, existing.to_string_lossy())
        }
        _ => sys_lib.to_string(),
    };
    let exe = match std::env::current_exe() {
        Ok(p) => p,
        Err(_) => return,
    };
    // exec() replaces the process on success; only returns on failure.
    let err = std::process::Command::new(exe)
        .args(std::env::args_os().skip(1))
        .env("LD_PRELOAD", preload)
        .env("APP_LIBWAYLAND_REEXEC", "1")
        .exec();
    eprintln!("libwayland re-exec failed: {err}");
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    // Must run before any GTK/WebView init so LD_PRELOAD is in place post-re-exec.
    #[cfg(target_os = "linux")]
    ensure_system_libwayland();

    // Leave WebKit renderer settings unchanged by default. Diagnose Linux failures
    // before setting WEBKIT_DISABLE_DMABUF_RENDERER in the launch environment.

    let mut builder = tauri::Builder::default();

    #[cfg(desktop)]
    {
        builder = builder.plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            focus_main_window(app);
        }));
    }

    builder
        .plugin(tauri_plugin_window_state::Builder::default().build())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_opener::init())
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            #[cfg(desktop)]
            {
                use tauri::menu::{MenuBuilder, MenuItemBuilder};
                use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};

                let show = MenuItemBuilder::with_id("show", "Show").build(app)?;
                let quit = MenuItemBuilder::with_id("quit", "Quit").build(app)?;
                let menu = MenuBuilder::new(app).items(&[&show, &quit]).build()?;

                TrayIconBuilder::with_id("main-tray")
                    .icon(app.default_window_icon().unwrap().clone())
                    .tooltip("<App Title>")
                    .menu(&menu)
                    .show_menu_on_left_click(false)
                    .on_menu_event(|app, event| match event.id().as_ref() {
                        "show" => focus_main_window(app),
                        "quit" => app.exit(0),
                        _ => {}
                    })
                    .on_tray_icon_event(|tray, event| {
                        if let TrayIconEvent::Click {
                            button: MouseButton::Left,
                            button_state: MouseButtonState::Up,
                            ..
                        } = event
                        {
                            focus_main_window(tray.app_handle());
                        }
                    })
                    .build(app)?;
            }

            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
