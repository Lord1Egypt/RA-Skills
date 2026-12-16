const { app, BrowserWindow } = require("electron");
const path = require("path");
const { registerScheme, handleProtocol } = require("./protocol");
const { createStore } = require("./store");
const { startUrl, trackLocale } = require("./locale");
const { createWindowStateKeeper } = require("./window-state");
const { setupTray } = require("./tray");

const isDev = process.env.ELECTRON_DEV === "1";
// Packaged paths must match electron-builder extraResources `to:` targets.
const OUT_DIR = app.isPackaged
  ? path.join(process.resourcesPath, "out")
  : path.join(__dirname, "..", "out");
const ICON_PATH = app.isPackaged
  ? path.join(process.resourcesPath, "icon.png")
  : path.join(__dirname, "..", "build", "icon.png");

registerScheme(); // before ready

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  let win = null;
  let tray = null;
  app.isQuitting = false; // flipped true only by the tray "Quit" item
  const store = createStore(app.getPath("userData"));
  const windowState = createWindowStateKeeper(store);

  app.on("second-instance", () => {
    if (win) {
      if (win.isMinimized()) win.restore();
      if (!win.isVisible()) win.show();
      win.focus();
    }
  });

  function createWindow() {
    const s = windowState.saved;
    win = new BrowserWindow({
      width: s.width, height: s.height, x: s.x, y: s.y,
      show: false,
      icon: ICON_PATH,
      webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false },
    });

    windowState.track(win);
    trackLocale(win, store);

    win.on("close", (e) => {
      // Close = hide to tray — UNLESS we're really quitting, the tray failed to init
      // (no tray ⇒ let it close so window-all-closed can quit; no unquittable zombie),
      // or we're in dev (X should terminate the dev process, not orphan it in the tray).
      if (!isDev && !app.isQuitting && tray) { e.preventDefault(); win.hide(); }
    });

    if (isDev) win.loadURL("http://localhost:3000");   // run `yarn dev` separately
    else win.loadURL(startUrl(store)); // For a locale-only export, pass its default locale as the second argument.
    win.once("ready-to-show", () => win.show());
    return win;
  }

  app.whenReady().then(() => {
    if (!isDev) handleProtocol(OUT_DIR); // after ready
    createWindow();
    try {
      tray = setupTray(app, () => win, ICON_PATH); // leaves tray=null if it throws
    } catch (err) {
      console.error("Tray init failed; close will quit instead of hide-to-tray.", err);
    }
    app.on("activate", () => {
      if (BrowserWindow.getAllWindows().length === 0) createWindow();
    });
  });

  // Stay resident in the tray on close (Windows). Tray "Quit" sets app.isQuitting then app.quit().
  // If the tray never initialized, quit normally so the app can't get stuck headless.
  app.on("window-all-closed", () => {
    if (isDev || !tray) app.quit();
  });
}
