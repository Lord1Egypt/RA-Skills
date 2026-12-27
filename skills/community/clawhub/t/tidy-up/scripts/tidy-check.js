#!/usr/bin/env node
// Stop hook: a turn that changed things must end with a Tidy report.
//
// Blocks the stop (once; stop_hook_active prevents a loop) when, since the last assistant
// message that contained a "Tidy:" report, the session used a tool that creates or changes
// something (file edits, worktrees, commits, builds, installs, background services,
// delegated or remote work) and the final message has no "Tidy:" section. Read-only
// sessions and plain Q&A pass. Fails open: any error lets the stop through.
// Lives in claude-skills/skills/tidy-up/scripts/ so every machine gets it with git pull; settings.json on each
// machine runs it as a Stop hook (see SKILL.md, "When it runs").

const fs = require("fs");

const CHANGING_TOOLS = /^(Edit|Write|NotebookEdit|EnterWorktree)$|delegate_task|t3_thread_send|t3_thread_launch|create_threads|preview_open|device_open/;
const CHANGING_BASH =
  /\bgit\s+(worktree\s+add|commit|clone|checkout\s+-b|switch\s+-c|branch\s+\S|stash)|\b(mkdir|cp|mv|curl\s.*-[oO]|wget|unzip|tar\s+-?x|7z\s+x)\b|\b(cargo\s+(build|test|run|clean)|npm\s+(ci|install|i|run)|npx|pnpm|yarn|bun|pip\s+install|tauri|ffmpeg|docker\s+(run|compose|build))\b|\b(systemd-run|nohup|setsid|start-process)\b|\bssh\s|[^2&]>\s*[^&\s]/;

// The report's title: "Tidy:" at the start of a line (bold or not), or a heading, with or without the colon.
const TIDY_REPORT = /(^|\n)\s*(?:(?:#{1,6}\s+)?\**Tidy\**\s*:|#{1,6}\s+\**Tidy\**\s*(?:\n|$))/;

function textOf(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return "";
  return content.filter((c) => c && c.type === "text").map((c) => c.text || "").join("\n");
}

function changes(content) {
  if (!Array.isArray(content)) return false;
  return content.some((c) => {
    if (!c || c.type !== "tool_use") return false;
    if (CHANGING_TOOLS.test(c.name || "")) return true;
    if (c.name === "Bash" || c.name === "PowerShell") {
      const cmd = (c.input && c.input.command) || "";
      return CHANGING_BASH.test(cmd);
    }
    return false;
  });
}

function main(raw) {
  const input = JSON.parse(raw || "{}");
  if (input.stop_hook_active) return;
  const path = input.transcript_path;
  if (!path || !fs.existsSync(path)) return;

  const lines = fs.readFileSync(path, "utf8").split("\n");
  let changedSinceTidy = false;
  let lastText = "";
  for (const line of lines) {
    if (!line.trim()) continue;
    let entry;
    try { entry = JSON.parse(line); } catch { continue; }
    if (entry.isSidechain) continue;
    if (entry.type !== "assistant" || !entry.message) continue;
    const content = entry.message.content;
    const text = textOf(content);
    if (text.trim()) lastText = text;
    if (TIDY_REPORT.test(text)) changedSinceTidy = false;
    if (changes(content)) changedSinceTidy = true;
  }
  if (!changedSinceTidy) return;
  if (TIDY_REPORT.test(lastText)) return;

  process.stdout.write(JSON.stringify({
    decision: "block",
    reason:
      "This turn created or changed things but the reply has no Tidy report. Before finishing, run the " +
      "tidy-up skill on everything this session created (worktrees, branches, scratch/test files, temp " +
      "patches, build output inside throwaway worktrees, dev servers and background services, and the same " +
      "on other machines or delegated agents), then end the reply with the 'Tidy:' section " +
      "(removed / kept with reason / not run). If the work is still in progress or the user needs it " +
      "running, say so in 'Tidy:' (kept: <item> - in use) rather than removing it.",
  }));
}

let raw = "";
process.stdin.on("data", (d) => (raw += d));
process.stdin.on("end", () => {
  try { main(raw); } catch { /* fail open */ }
});
