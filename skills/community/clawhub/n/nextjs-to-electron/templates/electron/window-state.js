// No require("electron"): win is passed to track().
function createWindowStateKeeper(store) {
  const previous = store.get("windowState", null);
  const isInt32 = n => Number.isInteger(n) && n >= -2147483648 && n <= 2147483647;
  const saved = { width: 1200, height: 800 };
  if (isInt32(previous?.width) && previous.width > 0 && isInt32(previous.height) && previous.height > 0) {
    saved.width = previous.width;
    saved.height = previous.height;
    if (isInt32(previous.x) && isInt32(previous.y)) {
      saved.x = previous.x;
      saved.y = previous.y;
    }
    saved.maximized = previous.maximized === true;
  }

  function track(win) {
    let pending = saved;
    let timer;
    const capture = () => {
      if (win.isMaximized()) {
        pending = { ...pending, maximized: true };
      } else if (!win.isMinimized()) {
        pending = { ...win.getBounds(), maximized: false };
      }
    };
    const flush = () => store.set("windowState", pending);
    const schedule = () => {
      capture(); // Keep the last normal bounds even if maximized before the timer fires.
      clearTimeout(timer);
      timer = setTimeout(flush, 150);
    };
    win.on("resize", schedule);
    win.on("move", schedule);
    win.on("close", () => {
      capture();
      clearTimeout(timer);
      flush();
    });
    if (saved.maximized) win.maximize();
  }

  return { saved, track };
}

module.exports = { createWindowStateKeeper };
