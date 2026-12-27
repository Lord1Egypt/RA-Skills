# `src-tauri/tauri.conf.json`

```json
{
  "$schema": "https://schema.tauri.app/config/2",
  "productName": "{{ProductName}}",
  "version": "0.1.0",
  "identifier": "{{bundle.identifier}}",
  "build": {
    "beforeDevCommand": "npm run dev",
    "devUrl": "http://localhost:5173",
    "beforeBuildCommand": "npm run build",
    "frontendDist": "../dist"
  },
  "app": {
    "security": {
      "csp": null
    },
    "windows": [
      {
        "label": "main",
        "title": "{{ProductName}}",
        "width": 1000,
        "height": 700,
        "minWidth": 600,
        "minHeight": 400,
        "center": true,
        "visible": true,
        "dragDropEnabled": true
      }
    ]
  },
  "bundle": {
    "active": true,
    "targets": "all",
    "icon": [
      "icons/32x32.png",
      "icons/128x128.png",
      "icons/128x128@2x.png",
      "icons/icon.icns",
      "icons/icon.ico"
    ],
    "macOS": {
      "infoPlist": "./Info.plist",
      "entitlements": "./entitlements.plist",
      "minimumSystemVersion": "10.15",
      "hardenedRuntime": true
    },
    "windows": {
      "nsis": {
        "displayLanguageSelector": false,
        "installMode": "perMachine",
        "compression": "lzma"
      },
      "webviewInstallMode": {
        "type": "embedBootstrapper"
      }
    }
  }
}
```

## When the updater is enabled

The tracked config carries only `plugins.updater = { "pubkey": "<public key>", "endpoints": [] }`. The release script passes `createUpdaterArtifacts` and the real endpoint through `tauri build --config`, as [`updater-and-e2e.md`](../updater-and-e2e.md) describes, so that dev and CI builds need no signing key. The merged result looks like this (`active` and `dialog` are Tauri 1 keys the v2 plugin doesn't read; leave them out):

```json
"bundle": {
  // ... other fields
  "createUpdaterArtifacts": true
},
"plugins": {
  "updater": {
    "active": true,
    "endpoints": ["{{updater_manifest_url}}"],
    "dialog": false,
    "pubkey": "{{tauri_signing_pubkey}}"
  }
}
```

The endpoint and the `pubkey` come from the user. `npx tauri signer generate` produces the key pair.

## Updater manifest shape (the URL points at this)

```json
{
  "version": "1.0.0",
  "notes": "Initial release",
  "pub_date": "2026-01-15T10:30:00Z",
  "platforms": {
    "windows-x86_64": {
      "signature": "{{full base64 contents of .sig file}}",
      "url": "{{cdn-url}}/{{ProductName}}_1.0.0_x64-setup.exe"
    },
    "darwin-aarch64": {
      "signature": "{{full base64 contents of .sig file}}",
      "url": "{{cdn-url}}/{{ProductName}}_1.0.0_aarch64.dmg"
    }
  }
}
```

## Why these defaults

- **`csp: null`** is Tauri's default. Set an explicit policy before release, or record why the app can't have one.
- **`devtools`** is omitted, because Tauri turns it off in release builds.
- **`hardenedRuntime`** is required for notarization.
- **`nsis.installMode: "perMachine"`** needs admin rights. `"currentUser"` doesn't.
- **`embedBootstrapper`** ships the WebView2 bootstrapper for Windows machines without WebView2.

## Local config overlay

`tauri build --config <file>` merges a second config file over this one:

```bash
# src-tauri/tauri.local-no-updater.conf.json
{
  "$schema": "https://schema.tauri.app/config/2",
  "plugins": {
    "updater": {
      "active": false
    }
  }
}
```

Then build with:

```bash
npx @tauri-apps/cli build --config tauri.local-no-updater.conf.json
```

With the tracked config above, a local build needs no such overlay. The v2 plugin doesn't read `active`, so to keep an app from checking, leave the plugin unregistered or use an env switch.
