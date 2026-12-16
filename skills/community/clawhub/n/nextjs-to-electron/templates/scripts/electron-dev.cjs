// Launch electron with ELECTRON_DEV=1, pointed at `next dev` (localhost:3000).
// A node launcher sets the env var without a cross-env dependency.
process.env.ELECTRON_DEV = "1";
const { spawn } = require("child_process");
const electron = require("electron"); // under plain node, require returns the electron binary path
spawn(electron, ["."], { stdio: "inherit" }).on("close", (code) => process.exit(code ?? 0));
