const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");

// Single writer in the main process. Reopen after repairing a damaged state file.
function createStore(dir, filename = "app-state.json") {
  const file = path.join(dir, filename);
  let data = {};
  let writable = true;
  try {
    const saved = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(fs.readFileSync(file)));
    if (saved && typeof saved === "object" && !Array.isArray(saved)) data = saved;
    else writable = false;
  } catch (error) {
    writable = error.code === "ENOENT";
  }
  return {
    get(key, fallback) {
      return Object.hasOwn(data, key) ? data[key] : fallback;
    },
    set(key, value) {
      if (!writable) return false;
      const temp = file + "." + randomUUID() + ".tmp";
      try {
        if (JSON.stringify(data[key]) === JSON.stringify(value)) return true;
        const next = { ...data, [key]: value };
        const json = JSON.stringify(next, null, 2);
        fs.mkdirSync(dir, { recursive: true });
        fs.writeFileSync(temp, json, { flag: "wx" });
        fs.renameSync(temp, file);
        data = next;
        return true;
      } catch {
        // Preserve the last committed state so a later save can retry.
        try { fs.unlinkSync(temp); } catch {}
        return false;
      }
    },
  };
}

module.exports = { createStore };
