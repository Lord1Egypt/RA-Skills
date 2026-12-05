#!/usr/bin/env node
const fs = require("node:fs");
const path = require("node:path");
const { spawn, spawnSync } = require("node:child_process");

const FORMAT_MAP = Object.freeze({
  svg: "svg",
  vsdx: "vsdx-native",
  "vsdx-native": "vsdx-native",
  pptx: "pptx-native",
  "pptx-native": "pptx-native",
  "pptx-svg": "pptx-svg",
  "pptx-legacy": "pptx",
  video: "local-video",
  mp4: "local-video",
  "motion-html": "local-motion-html",
});
const SUPPORTED_FORMATS = Object.freeze(Object.keys(FORMAT_MAP));
const ENGINE = path.join(__dirname, "render_motion_video.py");
const HELP = [
  "Export a ContextWeave scientific figure or render its motion storyboard locally.",
  "",
  "node scripts/export_session_asset.cjs --session_id ID --format svg|vsdx|vsdx-native|pptx|pptx-native|pptx-svg|pptx-legacy",
  "node scripts/export_session_asset.cjs (--svg_file FILE | --session_id ID) --format motion-html|video|mp4",
  "node scripts/export_session_asset.cjs --video_stage check",
  "",
  "--output_name NAME (-n)   Output basename       --output_dir DIR (-o)   Output directory",
  "--session_id ID (-s)      Existing session      --format NAME (-f)      Export format",
  "--pptx_connector_mode fidelity|editable        --skill-version VERSION",
  "--video_stage check|inspect|scaffold|keyframes|render",
  "--storyboard_file FILE    Authored motion JSON  --auto_render true|false",
  "--lang auto|en|zh         SVG label detection by default",
  "--platform_preset x-16x9|shorts-9x16|reels-9x16|tiktok-9x16|linkedin-16x9|social-1x1|xhs-9x16",
  "--cover_aspect 16:9|9:16|3:4                    --keyframes_only true|false",
  "--tts true|false         --tts_provider edge-tts|openai|elevenlabs|dashscope",
  "--tts_voice VOICE        --bgm_style none|tech-pulse       --reuse_video FILE",
  "",
  "motion-html and the initial MP4 storyboard preview use Python 3.10+ with its standard library.",
  "Edit the draft with the host AI, then pass --storyboard_file to render. --auto_render true uses the scaffold directly.",
  "Local overrides: CW_PYTHON, CW_BROWSER_PATH, CW_FFMPEG_PATH. See references/ops/local-video-export.md.",
].join("\n");

function resolveFormat(formatName) {
  return Object.hasOwn(FORMAT_MAP, formatName) ? FORMAT_MAP[formatName] : null;
}

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i++) {
    if (!argv[i].startsWith("-")) continue;
    const name = argv[i];
    const hasValue = i + 1 < argv.length && !argv[i + 1].startsWith("-");
    args[name] = hasValue ? argv[++i] : "true";
  }
  return args;
}

function localError(code, message, details = {}) {
  return { status: "error", mode: "local_host", error: { code, message, recoverable: true, ...details } };
}

function findPython() {
  const candidates = [[process.env.CW_PYTHON], ["python3"], ["python"], ["py", "-3"]];
  for (const [command, ...prefix] of candidates) {
    if (!command) continue;
    const probe = spawnSync(command, [...prefix, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
      { encoding: "utf8", windowsHide: true, timeout: 5000 });
    const version = /^(\d+)\.(\d+)$/.exec(probe.stdout?.trim());
    if (probe.status === 0 && version && (+version[1] > 3 || (+version[1] === 3 && +version[2] >= 10))) {
      return { command, prefix };
    }
  }
  return null;
}

function runEngine(python, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(python.command, [...python.prefix, "-X", "utf8", ENGINE, ...args],
      { windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let diagnostic = "";
    child.stdout.setEncoding("utf8").on("data", chunk => { stdout += chunk; });
    child.stderr.setEncoding("utf8").on("data", chunk => {
      diagnostic = (diagnostic + chunk).slice(-4096);
      process.stderr.write(chunk);
    });
    child.on("error", reject);
    child.on("close", (code, signal) => {
      if (code !== 0) {
        reject(new Error(diagnostic.trim() || "Local renderer stopped (" + (signal || code) + ")."));
        return;
      }
      try { resolve(JSON.parse(stdout)); }
      catch { reject(new Error("The local renderer returned invalid JSON.")); }
    });
  });
}

async function sessionExport(sessionId, format, args, outputName, outputDir, svgOnly = false) {
  const { CWClient, downloadAssetsLocally, visualAssetUrls } = require("./cw_client.cjs");
  const client = new CWClient({ skillVersion: args["--skill-version"] });
  let result = svgOnly
    ? await client.exportSessionAsset(sessionId, "svg")
    : await client.exportSessionAsset(sessionId, format, args["--pptx_connector_mode"]);
  if (result.status === "error" && String(result.error?.message || "").toLowerCase().includes("session")) {
    return { status: "error", error: {
      code: "SESSION_INVALID_OR_EXPIRED", message: result.error.message || "session_id 无效或已过期",
      recoverable: true, recovery_hint: "请先重新生成以获取新的 session_id",
    } };
  }
  if (result.status === "ok") {
    result.format = result.format || format;
    if (svgOnly) {
      // Session responses can advertise several assets. Fetch only the SVG needed by the player.
      const { svg } = visualAssetUrls(result);
      const artifacts = (result.artifacts || []).filter(a => a.format === "svg" || a.original_format === "svg");
      const url = svg && new URL(svg, client.baseUrl);
      if (url && url.origin !== new URL(client.baseUrl).origin) {
        return localError("SVG_DOWNLOAD_FAILED", "The SVG download URL is outside the session service origin.");
      }
      const selected = artifacts.filter(a => a.download_path === svg);
      result = { status: "ok", format: "svg", session_id: sessionId, svg_content: result.svg_content,
        raw_svg_url: selected.length ? svg : url?.href, receipt: result.receipt, _artifactAuth: result._artifactAuth,
        artifacts: svg || result.svg_content ? selected : artifacts };
    }
    result.output_name = outputName;
    result.output_dir = outputDir;
  }
  if (svgOnly && result.status !== "ok") return result;
  await downloadAssetsLocally(result, client);
  if (svgOnly && !result.saved_svg_file) {
    result.saved_svg_file = result.saved_artifacts?.find(a => a.format === "svg" && a.reassembled)?.file_path
      || result.saved_artifacts?.find(a => a.format === "svg")?.file_path;
  }
  return result;
}

function validateLocalArgs(args) {
  const choices = {
    "--video_stage": ["check", "inspect", "scaffold", "keyframes", "render"],
    "--lang": ["auto", "en", "zh"],
    "--cover_aspect": ["16:9", "9:16", "3:4"],
    "--platform_preset": ["x-16x9", "shorts-9x16", "reels-9x16", "tiktok-9x16", "linkedin-16x9", "social-1x1", "xhs-9x16"],
    "--tts_provider": ["edge-tts", "openai", "elevenlabs", "dashscope"],
    "--bgm_style": ["none", "tech-pulse"],
    "--tts": ["true", "false"], "--auto_render": ["true", "false"], "--keyframes_only": ["true", "false"],
  };
  for (const [option, allowed] of Object.entries(choices)) {
    if (args[option] !== undefined && !allowed.includes(args[option])) {
      return localError("INVALID_VIDEO_OPTION", option + " accepts " + allowed.join("|") + ".");
    }
  }
  return null;
}

function commandArgument(value) {
  // Quote paths in the follow-up command for PowerShell or a POSIX shell.
  return "'" + value.replaceAll("'", process.platform === "win32" ? "''" : "'\\''") + "'";
}

async function localExport(args, format, sessionId, outputName, outputDir) {
  const invalid = validateLocalArgs(args);
  if (invalid) return invalid;
  const python = findPython();
  if (!python) return localError("LOCAL_PYTHON_MISSING",
    "Install Python 3.10+ or set CW_PYTHON to its executable, then rerun --video_stage check.");

  const stage = args["--video_stage"];
  if (stage === "check") return runEngine(python, ["--check-env"]);
  const input = args["--svg_file"];
  if (!input && !sessionId) return localError("MISSING_REQUIRED_ARGS", "Supply --svg_file FILE or --session_id ID.");
  const name = outputName || (input ? path.parse(input).name : "diagram_" + sessionId);
  if (!name || name === "." || name === ".." || /[\\/\0]/.test(name)) {
    return localError("INVALID_OUTPUT_NAME", "Use a basename for --output_name and a directory for --output_dir.");
  }
  const prefix = path.resolve(outputDir || ".", name);
  let svg;
  if (input) {
    svg = path.resolve(input);
    if (!fs.statSync(svg, { throwIfNoEntry: false })?.isFile()) return localError("SVG_FILE_MISSING", "SVG file not found: " + svg);
  } else {
    const downloaded = await sessionExport(sessionId, "svg", args, name, path.dirname(prefix), true);
    if (downloaded.status === "error") return { ...downloaded, mode: "local_host" };
    svg = downloaded.saved_svg_file;
    if (!svg) return localError("SVG_DOWNLOAD_FAILED", "The session export did not save an SVG. Retry or pass --svg_file.",
      { warnings: downloaded.warnings || [] });
  }

  if (stage === "inspect") {
    const inventory = await runEngine(python, ["--inspect-svg", svg]);
    return { status: "ok", mode: "local_host", stage: "inspected", svg_file: svg, inventory };
  }

  const authored = args["--storyboard_file"];
  const storyboard = authored ? path.resolve(authored) : prefix + ".motion.json";
  const layout = ["--lang", args["--lang"] || "auto"];
  for (const option of ["platform_preset", "cover_aspect"]) {
    if (args["--" + option]) layout.push("--" + option.replaceAll("_", "-"), args["--" + option]);
  }
  const voice = [];
  for (const option of ["tts_provider", "tts_voice"]) {
    if (args["--" + option]) voice.push("--" + option.replaceAll("_", "-"), args["--" + option]);
  }
  if (authored && !fs.statSync(storyboard, { throwIfNoEntry: false })?.isFile()) {
    return localError("STORYBOARD_FILE_MISSING", "Storyboard file not found: " + storyboard);
  }
  if (!authored) await runEngine(python, ["--scaffold-storyboard", "--svg", svg, "--out", storyboard, ...layout, ...voice]);

  const saved = {
    saved_svg_file: svg, saved_storyboard_file: storyboard,
    saved_motion_html_file: prefix + "_motion.html", saved_srt_file: prefix + ".srt",
  };
  const base = ["--svg", svg, "--storyboard", storyboard, ...layout,
    "--out-html", saved.saved_motion_html_file, "--out-srt", saved.saved_srt_file];
  const renderRequested = authored || args["--auto_render"] === "true" || stage === "keyframes" || stage === "render";
  if (format === "local-motion-html" || !renderRequested) {
    const metadata = await runEngine(python, [...base, "--bgm-style", "none"]);
    const result = { status: "ok", mode: "local_host", stage: "html_ready", ...saved, metadata };
    if (format === "local-video") {
      result.stage = "scaffold_ready";
      result.next_step = "Use the host AI's own LLM to customize scene headlines, beats and narration. Then run: node " +
        commandArgument(__filename) + " --svg_file " + commandArgument(svg) + " --storyboard_file " +
        commandArgument(storyboard) + " --format mp4 --output_dir " + commandArgument(path.dirname(prefix)) +
        " --output_name " + commandArgument(name);
    }
    return result;
  }

  const env = await runEngine(python, ["--check-env"]);
  async function missingDeps(missing, commands) {
    await runEngine(python, [...base, "--bgm-style", "none"]);
    return { ...localError("LOCAL_VIDEO_DEPS_MISSING", "Install the missing local rendering dependencies. Your offline preview is ready.",
      { missing_deps: missing, install_commands: commands }), ...saved };
  }
  if (!env.can_render_mp4) return missingDeps(env.missing_for_mp4, env.install_commands);

  const keyframesOnly = stage === "keyframes" || args["--keyframes_only"] === "true";
  const cover = prefix + "_cover.png";
  const contact = prefix + "_contact.png";
  const keyframes = prefix + "_keyframes";
  const mp4 = prefix + ".mp4";
  const renderArgs = [...base, "--out-cover", cover, "--out-contact", contact, "--keyframes-dir", keyframes,
    "--audio-dir", prefix + "_audio", "--bgm-style", args["--bgm_style"] || "none", ...voice];
  if (args["--tts"] === "true") renderArgs.push("--tts");
  if (keyframesOnly) renderArgs.push("--keyframes-only");
  else {
    renderArgs.push("--out-mp4", mp4);
    if (args["--reuse_video"]) renderArgs.push("--reuse-video", path.resolve(args["--reuse_video"]));
  }
  let metadata;
  try { metadata = await runEngine(python, renderArgs); }
  catch (error) {
    // Playwright can be importable before its bundled browser has been installed.
    if (!env.browser_executable && /executable doesn't exist/i.test(error.message)) {
      return missingDeps(["chromium"], env.install_commands);
    }
    throw error;
  }
  const scenes = JSON.parse(fs.readFileSync(storyboard, "utf8").replace(/^\uFEFF/, "")).scenes;
  const frames = scenes.map((scene, i) => path.join(keyframes, "scene_" + String(i + 1).padStart(2, "0") + "_" + scene.id + ".png"));
  const result = { status: "ok", mode: "local_host", stage: keyframesOnly ? "keyframes_ready" : "rendered",
    ...saved, saved_cover_file: cover, saved_contact_file: contact, saved_keyframes_dir: keyframes,
    saved_keyframe_files: frames, ...(keyframesOnly ? {} : { saved_mp4_file: mp4 }), metadata };
  if (!keyframesOnly && !args["--reuse_video"]) {
    result.saved_interactive_preview_file = path.join(keyframes, "interactive_preview_check.png");
  }
  if (metadata.audio_files) {
    result.saved_audio_wav_file = metadata.audio_files.wav;
    result.saved_audio_mp3_file = metadata.audio_files.mp3;
  }
  return result;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args["--help"] || args["-h"]) {
    process.stdout.write(HELP + "\n");
    return;
  }
  const sessionId = args["--session_id"] || args["-s"];
  const name = args["--format"] || args["-f"] || (args["--video_stage"] ? "video" : null);
  const outputName = args["--output_name"] || args["-n"];
  const outputDir = args["--output_dir"] || args["-o"];
  const format = resolveFormat(name);
  let result;
  if (format?.startsWith("local-")) {
    try { result = await localExport(args, format, sessionId, outputName, outputDir); }
    catch (error) { result = localError("LOCAL_VIDEO_FAILED", error.message); }
  } else if (!name || !sessionId) {
    result = { status: "error", error: { code: "MISSING_REQUIRED_ARGS", message: "必须提供 session_id 和 format",
      recoverable: true, recovery_hint: "补充参数后重试" } };
  } else if (!format) {
    result = { status: "error", error: { code: "INVALID_FORMAT", message: "format 仅支持 " + SUPPORTED_FORMATS.join("、"),
      recoverable: true, recovery_hint: "普通 Visio 使用 vsdx；普通 PPTX 使用 pptx；视觉保真使用 pptx-svg；旧版使用 pptx-legacy" } };
  } else {
    result = await sessionExport(sessionId, format, args, outputName, outputDir);
    if (result.status === "ok") result.requested_format = name;
  }
  process.stdout.write(JSON.stringify(result, null, 2) + "\n");
  if (result.status === "error") process.exitCode = 1;
}

module.exports = { FORMAT_MAP, SUPPORTED_FORMATS, resolveFormat };

if (require.main === module) main().catch(error => {
  process.stdout.write(JSON.stringify({ status: "error", error: { code: "EXPORT_FAILED", message: error.message } }) + "\n");
  process.exitCode = 1;
});
