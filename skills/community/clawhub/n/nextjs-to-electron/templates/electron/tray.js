const { Tray, Menu, nativeImage } = require("electron");

// Tray icon + Quit item. The window's close→hide-to-tray handler lives in main.js
// (createWindow) so it's wired even if tray creation throws. getWin returns the
// current BrowserWindow (or null). Quit sets app.isQuitting (initialized in main.js).
function setupTray(app, getWin, iconPath) {
  const tray = new Tray(nativeImage.createFromPath(iconPath));
  tray.setToolTip("TextDiff");

  const show = () => {
    const w = getWin();
    if (w) { w.show(); w.focus(); }
  };

  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: "Show window", click: show },
      { type: "separator" },
      { label: "Quit", click: () => { app.isQuitting = true; app.quit(); } },
    ])
  );
  tray.on("click", show);
  return tray; // caller must retain this (assign to a var) or the icon is GC'd
}

module.exports = { setupTray };
