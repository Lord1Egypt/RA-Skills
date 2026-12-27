# `src-tauri/build.rs`

`CARGO_CFG_TARGET_OS` is the target OS. `cfg!(target_os)` in a build script is the host, which is wrong when cross-compiling.

```rust
fn main() {
    tauri_build::build();

    let target_os = std::env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();

    match target_os.as_str() {
        "macos" => {
            // Frameworks commonly needed for system integration:
            //   - Accelerate, Metal: GPU/ML acceleration
            //   - CoreGraphics, ApplicationServices: window placement, accessibility
            //   - Foundation: NS* types
            println!("cargo:rustc-link-lib=framework=Foundation");
            println!("cargo:rustc-link-lib=framework=ApplicationServices");
            // Enable the others on demand — keep build.rs to what the code uses:
            // println!("cargo:rustc-link-lib=framework=Accelerate");
            // println!("cargo:rustc-link-lib=framework=Metal");
            // println!("cargo:rustc-link-lib=framework=CoreGraphics");
        }
        "windows" => {
            // Most Windows APIs come in via `windows-sys` features. Only declare libs
            // here for low-level needs not covered by a `windows-sys` feature.
            // println!("cargo:rustc-link-lib=user32");
        }
        "linux" => {
            // pthread + libm are usually pulled in by the system, but be explicit.
            println!("cargo:rustc-link-lib=pthread");
            println!("cargo:rustc-link-lib=m");
        }
        _ => {}
    }
}
```

Start with this minimum and add a framework or library when a linker error asks for it. Don't call `make`, `cmake` or `python` from here, because they may be missing on another machine; most `-sys` crates already handle their own C build.
