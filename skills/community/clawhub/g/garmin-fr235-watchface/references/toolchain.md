# Toolchain acquisition (verified 2026-12-16)

These are the exact, working sources for building a Connect IQ watch face for
FR235 on a Windows machine with restricted network access. All versions and
hashes below were verified on a real build. Re-verify hashes after any download.

## Target device facts

- Garmin Forerunner 235, firmware 8.30, CIQ API level 1.4 (devices.xml:
  `grouping="API level 1.4"`, `family="semiround-215x180"`).
- Screen: 215x180 semi-round. Center (107, 90). Shape mask in SDK:
  `sdk/resources/device-reference/fr235/layout0.svg`.
- USB mount: shows up as removable drive (e.g. `D:\GARMIN`), FAT, ~10 MB.
  Apps live in `D:\GARMIN\APPS\*.PRG`; FIT data in `ACTIVITY`, `TOTALS`, etc.
  Mount is read-mostly: copying a .prg in is fine; never format or delete FIT files.

## SDK compiler

- Connect IQ SDK 9.2.0 Linux zip works on Windows too — the compiler is a
  cross-platform Java JAR (`sdk/bin/monkeybrains.jar`). No Linux/Docker needed.
- Direct URL (no login):
  `https://developer.garmin.com/downloads/connect-iq/sdks/connectiq-sdk-lin-9.2.0-2026-06-09-92a1605b2.zip`
- SHA256: `4907d8455b651c5a00a865e364cc4f1921c055b9279c7c8634c7a7a6773b5593`
- Official SDK Manager download now requires Garmin login (GUI). Old
  `connectiq-sdk-win-*.zip` and `connect-iq-sdk-*-windows.zip` direct links are
  dead (404). The versioned Linux link above is the reliable exception.

## Java runtime

- Compiler needs Java; no Java on the machine was assumed. Use Adoptium JRE 17.
- Tsinghua mirror (works when GitHub is blocked):
  `https://mirrors.tuna.tsinghua.edu.cn/Adoptium/17/jre/x64/windows/`
  pick a file like `OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip`.
- Extract to `<root>/jre/`, then find `jre/jdk-*/bin/java.exe`.

## Device definitions (the hard part)

The compiler does NOT ship complete device JSON in the SDK zip. Without it every
device reports `Invalid device id: fr235`. Two sources:

1. `monkeybrains.jar` embeds `com/garmin/monkeybrains/devices/devices.xml`
   (extract with `scripts/extract_devices.py`, parameterize the jar path).
   It lists fr235 and its API level, but passing it via `-u` did NOT satisfy the
   compiler in this build. Useful for confirming device id/capabilities only.
2. Working source: `devices.tar.gz` from the `blackshadev/garmin-connectiq-tools`
   GitHub repo (mirror of SDK Manager device data), 94.7 MB.
   - SHA256: `329ebb68bf55a07d86cda993a1381b20f7fc786eba059737abbf1d72778d2feb`
   - GitHub raw/releases are blocked on the host; use proxy:
     `https://gh-proxy.com/https://raw.githubusercontent.com/blackshadev/garmin-connectiq-tools/cd073d7fc4083edf75eb3e1068d7ee4087c19423/devices.tar.gz`
   - Extract only fr235: `tar -xzf devices.tar.gz -C <DevicesDir> "./fr235"`
     (entries are prefixed `./`).
   - The compiler reads device JSON from `%APPDATA%\Garmin\ConnectIQ\Devices\fr235\`
     (Windows) / `~/.Garmin/ConnectIQ/Devices/fr235` (elsewhere). Place `compiler.json`
     and `simulator.json` there. `scripts/compile_prg.ps1` redirects APPDATA and
     user.home into the workdir so nothing global is touched.

## Signing key

- Generate once with `scripts/gen_key.py` (RSA-4096, PKCS#8 DER), pass via `-y`.
- Reuse the SAME key for updates to the same app id, otherwise the watch treats
  it as a different developer and will not overwrite the installed app.

## Compile command (essential form)

```
java -Duser.home=<root>\home -cp <root>\sdk\bin\monkeybrains.jar \
  com.garmin.monkeybrains.Monkeybrains \
  -d fr235 -f <project>\monkey.jungle -o <out>.prg \
  -y <root>\developer_key.der -w
```

with `APPDATA=<root>\home\Roaming` set in the environment. `-w` shows warnings.
A harmless warning: launcher icon 24x24 scaled to device's 40x40.

## Local environment quirks

- PowerShell tool channel on this host does not return stdout reliably: write
  command output to a file, then read the file with the Read tool.
- Bash channel's portable git env is broken (no `dirname`/`uname`/`head`/`grep`).
  Do not call `powershell.exe` or `Add-Type` from Bash — blocked by policy.
- `tar`, `Expand-Archive`, `Invoke-WebRequest` are available in PowerShell.
  Set `[Net.ServicePointManager]::SecurityProtocol='Tls12'` for HTTPS downloads.
- Python venv with `fitdecode` + `cryptography`. Use any Python 3 environment
  with `pip install fitdecode cryptography`; point commands at that interpreter.
