// Pi extension: a wake from the relay starts a turn in the open Pi window.
// Copy to ~/.pi/agent/extensions/. Setup: references/checklist.md, "Pi relay recipe".
import { createHash, timingSafeEqual } from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const PORT = 8655;
const KEY_FILE = path.join(os.homedir(), ".config", "a2a-exposed", "pi-wake.key");
// The posted body is ignored, so a peer's words never arrive here as an instruction.
const MESSAGE = "A2A wake. Use the a2a-exposed skill: read the inbox, then handle new messages and pairing requests in the handling mode saved in AGENTS.md. If nothing is waiting, reply only: Inbox empty.";
const digest = (text: string) => createHash("sha256").update(text).digest();

export default function (pi: ExtensionAPI) {
	let server: http.Server | undefined;
	let retry: ReturnType<typeof setTimeout> | undefined;
	pi.on("session_start", (_event, ctx) => {
		if (ctx.mode !== "tui") return;
		let key = "";
		try { key = fs.readFileSync(KEY_FILE, "utf8").trim(); } catch { /* not set up */ }
		if (key.length < 32) return;
		const expected = digest(`Bearer ${key}`);
		server = http.createServer((req, res) => {
			const ok = req.method === "POST" && timingSafeEqual(digest(req.headers.authorization ?? ""), expected);
			req.resume();
			res.writeHead(ok ? 202 : 401, { connection: "close" }).end();
			if (ok) pi.sendUserMessage(MESSAGE, { deliverAs: "followUp" });
		});
		const listen = () => server?.listen(PORT, "127.0.0.1");
		server.on("listening", () => ctx.ui.setStatus("string-phone", "String Phone: messages wake this window"));
		// Another Pi window has the port. Take over when it closes.
		server.on("error", () => { retry = setTimeout(listen, 5000); });
		listen();
	});
	pi.on("session_shutdown", () => {
		clearTimeout(retry);
		server?.close();
		server?.closeAllConnections();
		server = undefined;
	});
}
