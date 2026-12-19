// Generated from studio/src by studio/build.mjs. Uses Node built-ins only.

// src/cli.ts
import { spawn } from "node:child_process";
import { readFile as readFile8, realpath as realpath2 } from "node:fs/promises";
import { homedir as homedir2 } from "node:os";
import { join as join5 } from "node:path";
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";

// src/bridge.ts
import { execFile } from "node:child_process";
import { homedir } from "node:os";
import { delimiter, isAbsolute, join as join2 } from "node:path";
import { mkdir as mkdir2 } from "node:fs/promises";
import { promisify } from "node:util";

// src/error.ts
var StudioError = class extends Error {
  code;
  status;
  retryable;
  requestId;
  constructor(details) {
    super(details.message);
    this.code = details.code;
    this.status = details.status;
    this.retryable = details.retryable;
    this.requestId = details.requestId;
  }
};

// src/dialogue.ts
var other = /(?:^|[^a-z])(?:ui|menu|sfx|fx|se|bgs|bgm|music|mus|ost|soundtrack|effects?|soundeffects?|ambience|ambient|amb|foley|jingles?|loops?|audioeffects?)(?:$|[^a-z])|音效|音乐|音楽|効果音|环境音|環境音/i;
var speech = /(?:^|[^a-z])(?:vo|vox|voices?|voiceovers?|dialogues?|dialogs?|dlg|speech|spoken|narration|narrator|talk|lines?|dubbing|dialogueaudio|voiceacting)(?:$|[^a-z])|台词|台詞|配音|对白|對白|ボイス|セリフ|音声/i;
var splitWords = (path) => path.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/([A-Z])([A-Z][a-z])/g, "$1 $2");
function isOtherAudio(path) {
  return typeof path === "string" && (other.test(path) || other.test(splitWords(path)));
}
function likelyDialogue(path) {
  return !isOtherAudio(path) && (speech.test(path) || speech.test(splitWords(path)));
}
function dialogueOnly(project) {
  const lines = project.lines.filter((l) => l.kind === "voice");
  const ids = new Set(lines.map((l) => l.id));
  const roles = new Set(lines.map((l) => l.role.trim()));
  return {
    ...project,
    lines,
    choices: project.choices.filter((c) => ids.has(c.id)),
    cast: project.cast.filter((m) => roles.has(m.role))
  };
}

// src/project.ts
import { createHash, randomUUID } from "node:crypto";
import { lstat, mkdir, readFile, readdir, realpath, rename, rm, stat, writeFile } from "node:fs/promises";
import { basename, extname, join, resolve } from "node:path";

// src/casting.ts
function roleOf(line) {
  return line.kind === "voice" ? line.role.trim() : "";
}
function voiceFor(project, line) {
  return line.voiceId || project.cast.find((entry) => entry.role === roleOf(line))?.voiceId || "";
}
function sampleFor(line, voiceId) {
  if (!voiceId) return;
  return line.auditions.slice().reverse().find((t) => t.voiceId === voiceId && t.text === line.text);
}
function batchLines(project, role) {
  const voiceId = project.cast.find((entry) => entry.role === role)?.voiceId;
  if (!role || !voiceId || voiceId.startsWith("local:")) return [];
  const selected = new Set(project.choices.map((choice) => choice.id));
  return project.lines.filter(
    (line) => roleOf(line) === role && !line.voiceId && line.text.trim() && !line.path && !line.takes.length && !selected.has(line.id) && !sampleFor(line, voiceId) && (line.originalText === void 0 || line.originalText === line.text)
  );
}
function auditionFor(line, id) {
  return sampleFor(line, id) ?? line.takes.slice().reverse().find((t) => t.voiceId === id && t.text === line.text);
}
function speeds(count, vary) {
  return Array.from({ length: count }, (_, i) => vary ? Number((0.9 + 0.2 * i / (count - 1)).toFixed(2)) : 1);
}

// src/project.ts
var manifest = ".aniwaffle/manifest.json";
var history = ".aniwaffle/last-apply.json";
function indexes(project) {
  const locale = project.language;
  const dir = locale && locale !== project.sourceLanguage ? ".aniwaffle/dubs/" + sha(locale).slice(0, 24) : ".aniwaffle";
  return { recordings: dir + "/takes/index.json", selection: dir + "/selection.json" };
}
var skip = /* @__PURE__ */ new Set(["node_modules", "vendor", "Library", "Temp", "coverage", "target", "__pycache__"]);
var mime = {
  ".aac": "audio/aac",
  ".wav": "audio/wav",
  ".mp3": "audio/mpeg",
  ".m4a": "audio/mp4",
  ".ogg": "audio/ogg",
  ".webm": "audio/webm",
  ".flac": "audio/flac",
  ".opus": "audio/ogg"
};
var contentType = (path) => mime[extname(path).toLowerCase()];
var sha = (data) => createHash("sha256").update(data).digest("hex");
var revision = (value) => sha(JSON.stringify(value));
function check(ok, message) {
  if (!ok) throw new Error(message);
}
function encodeProjectFile(value) {
  const bytes = JSON.stringify(value, null, 2) + "\n";
  check(Buffer.byteLength(bytes) <= 16 * 1024 * 1024, "Too much project data.");
  return Buffer.from(bytes);
}
function record(value) {
  check(value && typeof value === "object" && !Array.isArray(value), "Expected a JSON object.");
  return value;
}
function str(value, key, max = 5e3, optional = false) {
  if (optional && value === void 0) return "";
  check(
    typeof value === "string" && (optional || value.trim()) && value.length <= max && !value.includes("\0"),
    "Invalid " + key
  );
  return value;
}
function list(value, key, max = 1e4) {
  check(Array.isArray(value) && value.length <= max, "Invalid " + key + " (limit " + max + ")");
  return value;
}
function parts(path) {
  const components = path.split("/");
  check(
    !/[\\:\u0000-\u001f]/.test(path) && components.every(
      (s, i) => s && (!s.startsWith(".") || i === 0 && s === ".aniwaffle") && !skip.has(s) && !/[. ]$/.test(s)
    ),
    "Use a relative project path without hidden directories, dot segments or drive letters: " + path
  );
  return components;
}
var visuals = new Map(
  Object.entries({
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".png": "image/png",
    ".avif": "image/avif",
    ".mp4": "video/mp4",
    ".webm": "video/webm"
  })
);
var visualType = (path) => visuals.get(extname(path).toLowerCase());
function visual(raw) {
  if (raw === null || raw === void 0) return;
  const v = record(raw);
  const path = str(v.path, "visual.path", 1024);
  parts(path);
  const type = visualType(path);
  check(type, "Unsupported scene media: " + path);
  const kind = v.kind;
  check(kind === "frame" || kind === "background" || kind === "animation", "Use frame, background or animation.");
  check(!type.startsWith("video/") || kind === "animation", "Use animation for a video clip.");
  return { path, kind };
}
function audioPath(value) {
  const path = str(value, "audio path", 1024);
  parts(path);
  check(contentType(path), "Unsupported audio file: " + path);
  return path;
}
function parseTake(raw, defaultText) {
  const t = record(raw);
  const path = audioPath(t.path);
  return {
    path,
    ...typeof t.speed === "number" && t.speed > 0 ? { speed: t.speed } : {},
    label: str(t.label, "label", 256, true) || basename(path),
    text: t.text === void 0 ? defaultText : str(t.text, "text", 5e3, true),
    voiceId: str(t.voiceId, "voiceId", 256, true) || void 0
  };
}
function parseVoice(raw) {
  const v = record(raw);
  const id = str(v.id, "voice ID", 256);
  return { id, label: str(v.label, "voice name", 256, true) || id };
}
function parseMember(raw) {
  const m = record(raw);
  const role = str(m.role, "role", 256).trim();
  const voiceId = str(m.voiceId, "voiceId", 256, true) || void 0;
  const label = str(m.label, "label", 256, true) || void 0;
  const portrait = str(m.portrait, "portrait", 1024, true) || void 0;
  if (portrait) {
    parts(portrait);
    check(visualType(portrait)?.startsWith("image/"), "Expected a portrait image.");
  }
  return {
    role,
    voiceId,
    label,
    portrait,
    ...m.favorites ? { favorites: list(m.favorites, "favorite voices").map(parseVoice) } : {},
    ...m.used ? { used: list(m.used, "previous voices").map(parseVoice) } : {}
  };
}
function parseTranslations(raw) {
  if (raw == null) return;
  const entries = Object.entries(record(raw));
  check(entries.length <= 64, "Too many languages.");
  return Object.fromEntries(
    entries.map(([locale, value]) => {
      check(/^[a-zA-Z]{2,8}([-_][a-zA-Z0-9]{1,8})*$/.test(locale), "Invalid language code.");
      return [locale, str(value, "translation", 5e3)];
    })
  );
}
function languageInfo(data, lines) {
  if (!data) return {};
  const dialogue = lines.filter((l) => l.kind === "voice");
  const available = new Set(dialogue.flatMap((l) => Object.keys(l.translations ?? {})));
  const originals = dialogue.filter((l) => l.translations && (l.originalText ?? l.text));
  const matches2 = [...available].filter(
    (code) => originals.length && originals.every((l) => l.translations?.[code] === (l.originalText ?? l.text))
  );
  const sourceLanguage = data.sourceLanguage === void 0 ? matches2.length === 1 ? matches2[0] : "" : str(data.sourceLanguage, "sourceLanguage", 64, true);
  const language = data.language === void 0 ? sourceLanguage : str(data.language, "language", 64, true);
  const languages = [
    .../* @__PURE__ */ new Set([sourceLanguage, ...available, ...Object.keys(record(data.dubs ?? {})), "en", "ja", "zh"])
  ];
  check(
    languages.length <= 68 && languages.every((code) => code === "" || /^[a-zA-Z]{2,8}([-_][a-zA-Z0-9]{1,8})*$/.test(code)) && languages.includes(language),
    "Invalid dubbing language."
  );
  return { language, sourceLanguage, languages };
}
function edition(data, create = true) {
  if (!data.language || data.language === data.sourceLanguage) return data;
  if (!create && !data.dubs) return {};
  const dubs = record(data.dubs ??= {});
  const key = str(data.language, "language", 64);
  if (!Object.hasOwn(dubs, key)) {
    if (!create) return {};
    dubs[key] = {};
  }
  return record(dubs[key]);
}
function localizedLine(data, row, language) {
  const versions = record(row.dubs ??= {});
  if (!Object.hasOwn(versions, language)) versions[language] = {};
  const version = record(versions[language]);
  edition(data);
  return version;
}
function sceneReview(state) {
  const lines = state.lines.filter((l) => l.kind === "voice");
  const missing2 = lines.filter((l) => !l.visual);
  const moving = lines.filter((l) => l.visual?.kind === "animation").length;
  const linked = lines.length - missing2.length;
  return {
    total: lines.length,
    linked,
    moving,
    stills: linked - moving,
    missing: missing2.length,
    missingIds: missing2.slice(0, 50).map((l) => l.id),
    ...missing2.length > 50 ? { more: missing2.length - 50 } : {},
    status: !lines.length ? "empty" : missing2.length ? "incomplete" : "linked",
    next: !lines.length ? "Map dialogue first." : missing2.length ? "Scene work is incomplete. Read references/scenes.md. Trace missing cue IDs in a local copy, capture playback, and attach verified visuals with edit. Report remaining blockers." : "Verify playback and timing in Studio. For moving scenes replace stills with verified clips when possible."
  };
}
function parseLine(raw) {
  const r = record(raw);
  const text = str(r.text, "text", 5e3, true);
  const kind = r.kind ?? (isOtherAudio(r.path) ? "unknown" : "voice");
  check(kind === "voice" || kind === "music" || kind === "sfx" || kind === "unknown", "Invalid kind");
  const path = r.path === null ? null : audioPath(r.path);
  check(path || text.trim() && kind === "voice", "Unvoiced lines need dialogue text.");
  const auditions = list(r.auditions ?? [], "auditions", 200).map((t) => parseTake(t, text));
  check((/* @__PURE__ */ new Set([path, ...auditions.map((t) => t.path)])).size === auditions.length + 1, "Duplicate audition.");
  const takes = list(r.takes ?? [], "takes", 200).map((t) => parseTake(t, text));
  check((/* @__PURE__ */ new Set([path, ...takes.map((t) => t.path)])).size === takes.length + 1, "Duplicate take for " + path);
  return {
    id: str(r.id, "id", 1024),
    path,
    text,
    kind,
    auditions,
    originalText: r.originalText === void 0 ? void 0 : str(r.originalText, "originalText", 5e3, true),
    role: str(r.role, "role", 256, true),
    visual: visual(r.visual),
    translations: parseTranslations(r.translations),
    scene: str(r.scene, "scene", 512, true),
    source: str(r.source, "source", 1024, true),
    voiceId: str(r.voiceId, "voiceId", 256, true),
    takes
  };
}
function parseChoice(raw) {
  const r = record(raw);
  return {
    id: str(r.id, "id", 1024),
    path: r.path === null ? null : audioPath(r.path),
    originalSha256: r.path === null && r.originalSha256 === null ? null : str(r.originalSha256, "original hash", 64),
    take: audioPath(r.take),
    takeSha256: str(r.takeSha256, "take hash", 64),
    text: str(r.text, "text", 5e3, true),
    voiceId: str(r.voiceId, "voiceId", 256, true) || void 0
  };
}
function assertRevision(state, expected) {
  if (state.revision !== expected)
    throw new StudioError({
      message: "Run list again and reconcile the current revision.",
      code: "studio_revision_conflict",
      status: 409,
      retryable: false
    });
}
function missing(err) {
  return err.code === "ENOENT";
}
var StudioProject = class _StudioProject {
  constructor(root) {
    this.root = root;
  }
  root;
  static async open(dir = ".") {
    const root = await realpath(resolve(dir));
    check((await stat(root)).isDirectory(), "Expected a game directory.");
    return new _StudioProject(root);
  }
  async file(path, createParents = false) {
    let current = this.root;
    const segments = parts(path);
    for (const [i, part] of segments.entries()) {
      current = join(current, part);
      const parent = i !== segments.length - 1;
      if (parent && createParents) {
        const created = await mkdir(current, { mode: 448 }).then(
          () => true,
          (e) => {
            if (e.code !== "EEXIST") throw e;
            return false;
          }
        );
        if (created && i === 0 && part === ".aniwaffle")
          await writeFile(join(current, ".gitignore"), "*\n", { mode: 384, flag: "wx" });
      }
      const info = await lstat(current).catch((e) => {
        if (!missing(e)) throw e;
        return null;
      });
      if (info)
        check(
          !info.isSymbolicLink() && (parent ? info.isDirectory() : info.isFile() && info.nlink === 1),
          "Unsafe project path: " + path
        );
    }
    return current;
  }
  async bytes(path) {
    const file = await this.file(audioPath(path));
    const info = await stat(file);
    check(info.size > 0 && info.size <= 100 * 1024 * 1024, "Audio must be 1 byte to 100 MB: " + path);
    return readFile(file);
  }
  async sceneBytes(path) {
    check(visualType(path), "Unsupported scene format.");
    const file = await this.file(path);
    const { size } = await stat(file);
    check(size > 0 && size <= 32 * 1024 * 1024, "Use a still or short clip up to 32 MB.");
    return readFile(file);
  }
  async read(path) {
    const file = await this.file(path);
    try {
      check((await stat(file)).size <= 16 * 1024 * 1024, "Project JSON too large: " + path);
      return record(JSON.parse(await readFile(file, "utf8")));
    } catch (e) {
      if (missing(e)) return null;
      if (e instanceof SyntaxError) throw new Error("Invalid JSON in " + path);
      throw e;
    }
  }
  async write(path, value) {
    await this.replace(path, encodeProjectFile(value));
  }
  async replace(path, data, mode = 384) {
    const file = await this.file(path, true);
    const temp = file + "." + randomUUID() + ".tmp";
    await writeFile(temp, data, { mode, flag: "wx" });
    try {
      await rename(temp, file);
    } finally {
      await rm(temp, { force: true });
    }
  }
  async scan(match = contentType) {
    const found = [];
    let visited = 0;
    const walk = async (base) => {
      for (const entry of await readdir(join(this.root, base), { withFileTypes: true })) {
        check(++visited <= 1e5, "Large project. Ask your agent to create " + manifest);
        if (entry.name.startsWith(".") || skip.has(entry.name) || entry.isSymbolicLink()) continue;
        const path = base + entry.name;
        if (entry.isDirectory()) await walk(path + "/");
        if (entry.isFile() && match(path)) found.push(path);
      }
    };
    await walk("");
    return found.sort();
  }
  async inventory() {
    return {
      version: 1,
      project: basename(this.root),
      mode: "files",
      lines: (await this.scan((path) => contentType(path) && likelyDialogue(path))).map((path) => ({
        id: path,
        path,
        kind: "voice"
      }))
    };
  }
  // The editor and independent CLI processes can both write. Serialize the short
  // read/validate/rename section only, never hold this while waiting for speech.
  async mutate(work) {
    return this.exclusive(".aniwaffle/studio.lock", work);
  }
  async exclusive(path, work) {
    const lock = await this.file(path, true);
    try {
      await writeFile(lock, String(process.pid), { flag: "wx", mode: 384 });
    } catch (e) {
      if (e.code !== "EEXIST") throw e;
      throw new StudioError({
        message: "Studio operation in progress. If interrupted, check the PID in " + path + " before removing it.",
        code: "studio_busy",
        status: 409,
        retryable: path === ".aniwaffle/studio.lock"
      });
    }
    try {
      return await work();
    } finally {
      await rm(lock, { force: true });
    }
  }
  async init(input) {
    return this.mutate(async () => {
      check(!await this.read(manifest), "A manifest already exists. Run list and edit the existing manifest.");
      const data = Object.keys(input).length ? input : await this.inventory();
      const result = await this.validate(await this.load(data));
      const body2 = JSON.stringify(data, null, 2) + "\n";
      check(Buffer.byteLength(body2) <= 16 * 1024 * 1024, "Manifest is too large.");
      await writeFile(await this.file(manifest, true), body2, { mode: 384, flag: "wx" });
      return result;
    });
  }
  async castVoice(input) {
    const role = str(input.role, "role", 256).trim();
    const voiceId = input.voiceId === null ? void 0 : str(input.voiceId, "voiceId", 256);
    const label = voiceId ? str(input.label, "label", 256, true) || voiceId : void 0;
    return this.mutate(async () => {
      const data = await this.read(manifest);
      check(data, "Create a manifest with roles first.");
      const current = await this.load(data);
      assertRevision(current, input.revision);
      check(
        current.lines.some((l) => roleOf(l) === role),
        "Unknown voice role."
      );
      const dub = edition(data);
      const members = list(dub.cast ?? [], "cast").map(record);
      const index = members.findIndex((m) => parseMember(m).role === role);
      const prior = current.cast.find((m) => m.role === role);
      const member = { ...members[index], role, voiceId, label };
      if (prior?.voiceId && prior.voiceId !== voiceId) {
        member.used = [
          { id: prior.voiceId, label: prior.label || prior.voiceId },
          ...(prior.used ?? []).filter((v) => v.id !== prior.voiceId)
        ];
      }
      if (index === -1) members.push(member);
      else members[index] = member;
      dub.cast = members;
      if (input.preview !== void 0) {
        const preview = record(input.preview);
        const line = current.lines.find((l) => l.id === preview.id && roleOf(l) === role);
        const sample = line?.auditions.find((t) => t.path === preview.path && !t.voiceId);
        check(line && sample && voiceId, "Unknown design preview.");
        const row = list(data.lines, "lines").map(record).find((r) => r.id === line.id);
        const target2 = dub === data ? row : localizedLine(data, row, current.language);
        const auditions = list(target2.auditions ?? [], "auditions").map(record);
        const existing = auditions.find((a) => a.path === sample.path);
        if (existing) Object.assign(existing, { voiceId, label });
        else auditions.push({ ...sample, voiceId, label });
        target2.auditions = auditions;
      }
      const next = await this.load(data);
      assertRevision(await this.load(), current.revision);
      await this.write(manifest, data);
      return { revision: next.revision, cast: next.cast };
    });
  }
  async edit(expected, changes, allowScan = false) {
    return this.mutate(async () => {
      const current = await this.read(manifest);
      const data = current ?? (allowScan ? await this.inventory() : null);
      check(data, "Create a manifest with init first.");
      const active = await this.load(current ?? void 0);
      assertRevision(active, expected);
      const rows = new Map(
        list(data.lines, "lines").map(record).map((r) => [r.id, r])
      );
      const edited = /* @__PURE__ */ new Set();
      for (const item of list(changes, "changes", 500)) {
        const change = record(item);
        const id = str(change.id, "id", 1024);
        const shared = rows.get(id);
        check(shared && !edited.has(id), "Unknown or duplicate line id: " + id);
        edited.add(id);
        const { take, text, voiceId, ...fields2 } = change;
        const row = active.language && active.language !== active.sourceLanguage ? localizedLine(data, shared, active.language) : shared;
        check(
          Object.keys(fields2).every(
            (key) => ["id", "role", "scene", "visual", "text", "kind", "source", "voiceId", "translations"].includes(key)
          ),
          "Unexpected line field."
        );
        const currentText = row.text ?? (row !== shared ? parseTranslations(shared.translations)?.[active.language] : void 0) ?? "";
        if (text !== void 0 && text !== currentText) {
          row.originalText ??= currentText;
          for (const key of ["takes", "auditions"])
            if (row[key]) row[key] = list(row[key], key).map((t) => ({ text: currentText, ...record(t) }));
        }
        Object.assign(shared, fields2);
        if (text !== void 0) row.text = text;
        if (voiceId !== void 0) row.voiceId = voiceId;
        if (take !== void 0) {
          const transcript = text ?? (row === shared ? currentText : row.text ?? parseTranslations(shared.translations)?.[active.language] ?? "");
          row.takes = [...list(row.takes ?? [], "takes"), { text: transcript, ...record(take) }];
        }
      }
      check(edited.size, "Provide at least one change.");
      const result = await this.validate(await this.load(data));
      assertRevision(await this.load(), expected);
      await this.write(manifest, data);
      return { ...result, edited: [...edited] };
    });
  }
  async setLanguage(expected, locale) {
    return this.mutate(async () => {
      const data = await this.read(manifest);
      check(data, "Map dialogue before switching language.");
      const current = await this.load(data);
      assertRevision(current, expected);
      check(typeof locale === "string" && current.languages?.includes(locale), "Unknown dubbing language.");
      data.sourceLanguage = current.sourceLanguage;
      data.language = locale;
      edition(data);
      const next = await this.load(data);
      await this.write(manifest, data);
      return { language: locale, revision: next.revision };
    });
  }
  // Applying or restoring an original affects every dub. Read only recording
  // references from the other languages, without switching the active project.
  async inactiveRecordingPaths(project) {
    const paths = /* @__PURE__ */ new Set();
    const collect = (entries) => {
      for (const take of list(entries ?? [], "recordings")) paths.add(audioPath(record(take).path));
    };
    const data = await this.read(manifest);
    for (const raw of list(data?.lines ?? [], "lines")) {
      const line = record(raw);
      const versions = Object.entries(record(line.dubs ?? {}));
      versions.push([project.sourceLanguage ?? "", line]);
      for (const [language, version] of versions) {
        if (language === project.language) continue;
        const performance = record(version);
        collect(performance.takes);
        collect(performance.auditions);
      }
    }
    for (const language of project.languages ?? []) {
      if (language === project.language) continue;
      const { recordings } = indexes({ language, sourceLanguage: project.sourceLanguage });
      collect((await this.read(recordings))?.takes);
    }
    return paths;
  }
  async signature(project) {
    const { recordings, selection } = indexes(project);
    return Promise.all(
      [manifest, recordings, selection, history].map(async (path) => {
        try {
          const info = await stat(await this.file(path), { bigint: true });
          return [info.ino, info.ctimeNs, info.size].join("-");
        } catch (e) {
          if (missing(e)) return "";
          throw e;
        }
      })
    ).then((values) => values.join("/"));
  }
  async load(proposal) {
    const data = proposal ?? await this.read(manifest);
    check(!data || data.version === 1, "Expected version 1 in " + manifest);
    const mode = data?.mode ?? "files";
    check(mode === "files" || mode === "packed", "Expected mode files or packed.");
    const lines = list(data ? data.lines : (await this.inventory()).lines, "lines").map(parseLine);
    let cast = list(data?.cast ?? [], "cast").map(parseMember);
    const info = languageInfo(data, lines);
    const { language, sourceLanguage } = info;
    const { recordings, selection } = indexes(info);
    if (data && language && language !== sourceLanguage) {
      const members = list(edition(data, false).cast ?? [], "cast").map(parseMember);
      const assigned = new Map(members.map((m) => [m.role, m]));
      check(assigned.size === members.length, "Duplicate localized role.");
      cast = cast.map(({ role, portrait }) => ({ ...assigned.get(role), role, portrait }));
      const existing = new Set(cast.map((m) => m.role));
      cast.push(...members.filter((m) => !existing.has(m.role)));
      const rows = list(data.lines, "lines").map(record);
      for (const [i, line] of lines.entries()) {
        if (line.kind !== "voice") continue;
        const versions = record(rows[i].dubs ?? {});
        const localized = Object.hasOwn(versions, language) ? record(versions[language]) : {};
        line.text = str(localized.text ?? line.translations?.[language], "text", 5e3, true);
        line.originalText = localized.originalText === void 0 ? void 0 : str(localized.originalText, "originalText", 5e3, true);
        line.voiceId = str(localized.voiceId, "voiceId", 256, true);
        line.takes = list(localized.takes ?? [], "takes", 200).map((t) => parseTake(t, line.text));
        line.auditions = list(localized.auditions ?? [], "auditions", 200).map((t) => parseTake(t, line.text));
        for (const rows2 of [line.takes, line.auditions])
          check((/* @__PURE__ */ new Set([line.path, ...rows2.map((t) => t.path)])).size === rows2.length + 1, "Duplicate localized audio.");
      }
    }
    check(new Set(cast.map((m) => m.role)).size === cast.length, "Duplicate cast role.");
    const keys = new Map(lines.map((l) => [l.id, l]));
    check(keys.size === lines.length, "Every line needs a unique id.");
    const generated = await this.read(recordings);
    for (const raw of list(generated?.takes ?? [], "generated takes")) {
      const r = record(raw);
      const line = keys.get(str(r.id, "id", 1024));
      if (line && r.original === line.path) {
        const take = parseTake(r, line.text);
        const target2 = r.audition === true ? line.auditions : line.takes;
        if (take.path !== line.path && !target2.some((t) => t.path === take.path)) target2.push(take);
      }
    }
    for (const item of list(generated?.rounds ?? [], "rounds")) {
      const r = record(item);
      const line = keys.get(str(r.id, "line", 1024));
      if (!line || r.original !== line.path) continue;
      check(r.mode === "voices" || r.mode === "takes", "Invalid round type.");
      const paths = list(r.paths, "round recordings", 5).map(audioPath);
      check(
        typeof r.requested === "number" && Number.isInteger(r.requested) && r.requested >= (r.mode === "voices" ? 3 : 2) && r.requested <= 5 && paths.length <= r.requested,
        "Invalid round size."
      );
      (line.rounds ??= []).push({ key: str(r.key, "round", 64), mode: r.mode, paths, requested: r.requested });
    }
    const saved = await this.read(selection);
    for (const item of list(saved?.marks ?? [], "recording marks")) {
      const mark = record(item);
      const l = keys.get(str(mark.id, "line", 1024));
      if (!l || mark.original !== l.path) continue;
      l.favorites = list(mark.favorites ?? [], "favorite takes").map(audioPath);
      l.used = list(mark.used ?? [], "previous takes").map(audioPath);
    }
    const choices = list(saved?.lines ?? [], "selection").map(parseChoice);
    check(new Set(choices.map((c) => c.id)).size === choices.length, "Duplicate selection.");
    const project = str(data?.project, "project", 256, true) || basename(this.root);
    const source = data ? "manifest" : "scan";
    const audioRevision = revision(await this.read(history));
    return {
      ...info,
      project,
      source,
      mode,
      cast,
      lines,
      choices,
      audioRevision,
      revision: revision({ ...info, project, source, mode, cast, lines, choices, audioRevision })
    };
  }
  async validate(full) {
    const project = dialogueOnly(full);
    const paths = new Set(
      project.lines.flatMap((l) => [...l.path ? [l.path] : [], ...[...l.takes, ...l.auditions].map((t) => t.path)])
    );
    const media = new Set(project.lines.flatMap((l) => l.visual ? [l.visual.path] : []));
    for (const m of project.cast)
      if (m.portrait) {
        const { size } = await stat(await this.file(m.portrait));
        check(size > 0 && size <= 32 * 1024 * 1024, "Invalid portrait size: " + m.portrait);
      }
    for (const path of media) {
      const { size } = await stat(await this.file(path));
      check(size > 0 && size <= 32 * 1024 * 1024, "Invalid scene size: " + path);
    }
    for (const path of paths) {
      const info = await stat(await this.file(path));
      check(info.size > 0 && info.size <= 100 * 1024 * 1024, "Invalid audio size: " + path);
    }
    return {
      project: project.project,
      source: project.source,
      mode: project.mode,
      lines: project.lines.length,
      files: paths.size,
      visuals: media.size,
      sceneReview: sceneReview(project),
      illustrated: project.lines.filter((l) => l.visual).length,
      castRoles: project.cast.filter((m) => m.voiceId).length,
      auditions: project.lines.reduce((total, line) => total + line.auditions.length, 0),
      coverage: {
        roles: new Set(project.lines.map((l) => l.role.trim()).filter(Boolean)).size,
        unassignedVoices: project.lines.filter((l) => l.kind === "voice" && !l.role.trim()).length,
        unvoiced: project.lines.filter((l) => l.path === null).length,
        animation: project.lines.filter((l) => l.visual?.kind === "animation").length,
        frame: project.lines.filter((l) => l.visual?.kind === "frame").length,
        background: project.lines.filter((l) => l.visual?.kind === "background").length,
        noVisual: project.lines.filter((l) => !l.visual).length
      },
      selected: project.choices.length,
      revision: project.revision
    };
  }
  // Keep review metadata separate from the list of approved replacements.
  // Assignments and their prior values commit together under the same file lock.
  async writeReview(state, line, choices, favorites, used) {
    const { selection } = indexes(state);
    const old = await this.read(selection);
    const marks = list(old?.marks ?? [], "recording marks").filter(
      (m) => record(m).id !== line.id || record(m).original !== line.path
    );
    marks.push({ id: line.id, original: line.path, favorites, used });
    list(marks, "recording marks");
    await this.write(selection, {
      ...old,
      version: 1,
      language: state.language,
      project: state.project,
      mode: state.mode,
      lines: choices,
      marks
    });
  }
  async favorite(input) {
    return this.mutate(async () => {
      const full = await this.load();
      assertRevision(full, input.revision);
      const enabled = input.enabled;
      check(typeof enabled === "boolean", "Set enabled to true or false.");
      if (input.role !== void 0) {
        check(input.id === void 0 && input.take === void 0, "Choose a voice or a take.");
        const role = str(input.role, "role", 256).trim();
        check(role && full.lines.some((l) => roleOf(l) === role), "Unknown voice role.");
        const data = await this.read(manifest);
        check(data, "Create a manifest with roles first.");
        const voice = parseVoice(input.voice);
        const old = full.cast.find((m) => m.role === role);
        const favorites = (old?.favorites ?? []).filter((v) => v.id !== voice.id);
        if (enabled) favorites.unshift(voice);
        const dub = edition(data);
        const cast = list(dub.cast ?? [], "cast").map(record);
        const member = cast.find((m) => parseMember(m).role === role);
        if (member) member.favorites = favorites;
        else cast.push({ role, favorites });
        dub.cast = cast;
        await this.load(data);
        await this.write(manifest, data);
      } else {
        check(input.voice === void 0, "Provide a role for a favorite voice.");
        const line = full.lines.find((l) => l.kind === "voice" && l.id === input.id);
        const take = line?.takes.find((t) => t.path === input.take);
        check(line && take, "Unknown take.");
        const favorites = (line.favorites ?? []).filter((path) => path !== take.path);
        if (enabled) favorites.unshift(take.path);
        await this.writeReview(full, line, full.choices, favorites, line.used ?? []);
      }
      return { revision: (await this.load()).revision };
    });
  }
  async select(state, id, path, reviewed) {
    check(
      state.lines.some((l) => l.id === id && l.kind === "voice"),
      "Unknown dialogue line."
    );
    const choices = [];
    if (path !== null) {
      const line = state.lines.find((x) => x.id === id);
      const take = line?.takes.find((t) => t.path === path);
      check(line && take, "Unknown take.");
      const originalSha256 = line.path ? sha(await this.bytes(line.path)) : null;
      const takeSha256 = sha(await this.bytes(take.path));
      if (reviewed && (reviewed.originalSha256 !== originalSha256 || reviewed.takeSha256 !== takeSha256)) {
        throw new StudioError({
          status: 409,
          code: "studio_audio_changed",
          message: "Audio changed on disk. Refresh and listen again before selecting.",
          retryable: false
        });
      }
      choices.push({
        id,
        path: line.path,
        originalSha256,
        take: take.path,
        takeSha256,
        text: take.text,
        voiceId: take.voiceId
      });
    }
    await this.mutate(async () => {
      const current = await this.load();
      assertRevision(current, state.revision);
      const line = current.lines.find((l) => l.id === id);
      const previous = current.choices.find((c) => c.id === id && c.path === line.path);
      const used = /* @__PURE__ */ new Set([...path ? [path] : [], ...previous ? [previous.take] : [], ...line.used ?? []]);
      await this.writeReview(
        current,
        line,
        [...current.choices.filter((c) => c.id !== id), ...choices],
        line.favorites ?? [],
        [...used]
      );
    });
  }
  async keepAudition(state, input) {
    assertRevision(state, input.revision);
    const line = state.lines.find((l) => l.id === input.id);
    const take = line?.auditions.find((t) => t.path === input.path);
    check(line && take && take.text === line.text, "Unknown or outdated audition.");
    check(!line.takes.some((t) => t.path === take.path), "Already a take.");
    await this.bytes(take.path);
    const revision2 = await this.saveTake(line, take, state.revision);
    return { revision: revision2, take };
  }
  async nextRecordings(recordings, line, take, audition = false, round) {
    const previous = await this.read(recordings);
    const takes = list(previous?.takes ?? [], "generated takes", take ? 9999 : 1e4);
    if (take) takes.push({ id: line.id, original: line.path, ...take, ...audition ? { audition: true } : {} });
    const next = { ...previous, version: 1, takes };
    if (round) {
      const rounds = list(previous?.rounds ?? [], "rounds");
      const index = rounds.findIndex((row) => record(row).key === round.key);
      const entry = { id: line.id, original: line.path, ...round };
      if (index === -1) rounds.push(entry);
      else rounds[index] = entry;
      next.rounds = list(rounds, "rounds");
    }
    return next;
  }
  async saveRound(line, round, expected) {
    return this.mutate(async () => {
      const state = await this.load();
      assertRevision(state, expected);
      const { recordings } = indexes(state);
      await this.write(recordings, await this.nextRecordings(recordings, line, void 0, false, round));
      return (await this.load()).revision;
    });
  }
  // All cues share a revision and index. Keep edits available while the CLI is
  // waiting for speech. Check index capacity and revision before incurring cost.
  async withGeneration(line, take, audition, expected, work, round) {
    return this.exclusive(".aniwaffle/generation.lock", async () => {
      const state = await this.load();
      assertRevision(state, expected);
      encodeProjectFile(await this.nextRecordings(indexes(state).recordings, line, take, audition, round));
      return work();
    });
  }
  async saveTake(line, take, expected, audition = false, round) {
    return this.mutate(async () => {
      const state = await this.load();
      if (expected !== void 0) assertRevision(state, expected);
      const { recordings } = indexes(state);
      await this.write(recordings, await this.nextRecordings(recordings, line, take, audition, round));
      return (await this.load()).revision;
    });
  }
};

// src/bridge.ts
function loginRejected(code) {
  return code === "unauthorized" || code === "not_logged_in" || code === "invalid_login";
}
function invoke(env, command, args, input = {}, signal) {
  return new Promise((resolve2, reject) => {
    const child = execFile(
      "aniwaffle",
      [...command.split(" "), "--json", ...args],
      {
        cwd: homedir(),
        env: { ...env, PATH: (env.PATH ?? "").split(delimiter).filter(isAbsolute).join(delimiter) },
        signal,
        timeout: command === "login" ? 15 * 60 * 1e3 : command === "tts generate" || command === "voices preview-design" ? 18e4 : 3e4,
        maxBuffer: 8 * 1024 * 1024,
        windowsHide: true
      },
      (err, stdout, stderr) => {
        if (err?.code === "ENOENT") {
          reject(
            new StudioError({
              code: "cli_missing",
              status: 503,
              retryable: false,
              message: "Install @aniwaffle/cli and run aniwaffle login."
            })
          );
          return;
        }
        try {
          const response = record(JSON.parse(stdout.trim() || stderr.trim().split("\n").at(-1)));
          if (!err && response.ok === true) return resolve2(record(response.data));
          const code = typeof response.error?.code === "string" ? String(response.error.code) : "cli_failed";
          reject(
            new StudioError({
              code: /^[a-z_0-9]{1,64}$/.test(code) ? code : "cli_failed",
              status: 502,
              retryable: false,
              message: loginRejected(code) ? "Run aniwaffle login and check your workspace." : "aniwaffle " + command + " failed. Check your CLI version, permissions and workspace."
            })
          );
        } catch {
          reject(
            new StudioError({
              code: "cli_failed",
              status: 502,
              retryable: false,
              message: "No valid result from aniwaffle " + command + ". Check existing outputs before retrying."
            })
          );
        }
      }
    );
    child.stdin?.on("error", () => {
    }).end(JSON.stringify(input));
  });
}
async function capabilities(env) {
  const supported = (name) => invoke(env, name, ["--help"]).then(
    (r) => typeof r.usage === "string",
    () => false
  );
  const [tts, voices, design2] = await Promise.all([
    supported("tts generate"),
    supported("voices list"),
    supported("voices design-capabilities")
  ]);
  return { offline: true, tts, voices, design: design2 };
}
async function identity(env, org, origin, signal) {
  const status = await invoke(env, "status", origin ? ["--origin", origin] : [], {}, signal);
  const apiOrigin = str(status.apiOrigin, "CLI API origin", 2048);
  const url = new URL(apiOrigin);
  check(
    url.origin === apiOrigin && (url.protocol === "https:" || url.hostname === "127.0.0.1" || url.hostname === "localhost"),
    "Invalid CLI origin."
  );
  const organizationId = org || env.WAFFLE_ORGANIZATION_ID || status.selectedOrganizationId;
  return { apiOrigin, organizationId };
}
async function workspaceApi(env, apiOrigin, organizationId) {
  check(
    typeof organizationId === "string" && organizationId.trim(),
    "Select a workspace with aniwaffle organizations use or --org ID."
  );
  const features = await capabilities(env);
  check(features.tts && features.voices, "Your aniwaffle CLI needs tts generate and voices list.");
  const args = ["--origin", apiOrigin, "--org", organizationId];
  return {
    apiOrigin,
    organizationId,
    designSupported: features.design,
    run(command, input, output) {
      return invoke(env, command, output ? [...args, "--output", output] : args, input);
    }
  };
}
async function connect(env, org, origin) {
  const { apiOrigin, organizationId } = await identity(env, org, origin);
  return workspaceApi(env, apiOrigin, organizationId);
}
function studioEnv(env, config) {
  return { ...env, PATH: [env.PATH, join2(config, "cli", "node_modules", ".bin")].filter(Boolean).join(delimiter) };
}
var StudioAccount = class {
  api;
  pending;
  options;
  available;
  version = 0;
  constructor(options, api) {
    this.options = options;
    this.api = api;
  }
  get prompt() {
    return !this.api;
  }
  cancel() {
    this.pending?.abort();
  }
  invalidate() {
    this.api = void 0;
    this.version++;
  }
  async inspect(signal, selected) {
    if (!this.api) {
      const { env, org, origin } = this.options;
      if (selected)
        check(
          this.available?.workspaces.some((o) => o.id === selected),
          "Choose an available workspace."
        );
      const { apiOrigin, organizationId } = await identity(env, org, origin, signal);
      signal.throwIfAborted();
      let workspaceName;
      if (!organizationId || selected) {
        const data = await invoke(env, "organizations list", ["--origin", apiOrigin], {}, signal);
        signal.throwIfAborted();
        const workspaces = Array.isArray(data.organizations) ? data.organizations.map((value) => {
          const o = record(value);
          const id = str(o.id, "workspace", 256);
          return { id, name: str(o.name, "name", 256, true) || id };
        }) : [];
        if (!selected) {
          this.available = { state: "workspace", origin: apiOrigin, workspaces };
          return this.available;
        }
        const workspace = workspaces.find((o) => o.id === selected);
        check(this.available?.origin === apiOrigin && workspace, "Workspace changed.");
        workspaceName = workspace.name;
      }
      const api = await workspaceApi(env, apiOrigin, selected || organizationId);
      signal.throwIfAborted();
      this.api = { ...api, workspaceName };
      this.version++;
      this.available = void 0;
    }
    return { state: "ready", origin: this.api.apiOrigin, workspace: this.api.organizationId };
  }
  async probe(signal, selected) {
    try {
      return await this.inspect(signal, selected);
    } catch (error) {
      if (error instanceof StudioError) {
        if (error.code === "cli_missing") return { state: "missing" };
        if (error.code === "invalid_login") return { state: "invalidLogin" };
        if (loginRejected(error.code)) return { state: "signedOut" };
      }
      if (error instanceof Error && error.message.includes("needs tts generate")) return { state: "unsupported" };
      return { state: "error" };
    }
  }
  async request(action2 = "check", workspace) {
    check(["check", "login", "install", "choose"].includes(String(action2)), "Unknown account action.");
    check(!this.pending, "Account operation already in progress.");
    const op = this.pending = new AbortController();
    const { env, config, origin } = this.options;
    try {
      if (action2 === "choose") return await this.probe(op.signal, str(workspace, "workspace id", 256));
      let result = await this.probe(op.signal);
      op.signal.throwIfAborted();
      if (action2 === "install" && result.state === "missing") {
        const dir = join2(config, "cli");
        await mkdir2(dir, { recursive: true, mode: 448 });
        await promisify(execFile)(
          "npm",
          [
            "install",
            "--prefix",
            dir,
            "--no-save",
            "--ignore-scripts",
            "--no-package-lock",
            "--no-fund",
            "--no-audit",
            "--registry=https://registry.npmjs.org/",
            "@aniwaffle/cli@latest"
          ],
          {
            cwd: dir,
            env: { ...env, PATH: (env.PATH ?? "").split(delimiter).filter(isAbsolute).join(delimiter) },
            timeout: 12e4,
            signal: op.signal
          }
        );
        result = await this.probe(op.signal);
      }
      op.signal.throwIfAborted();
      if ((action2 === "login" || action2 === "install") && (result.state === "signedOut" || result.state === "invalidLogin")) {
        await invoke(env, "login", origin ? ["--origin", origin] : [], {}, op.signal);
        return await this.probe(op.signal);
      }
      return result;
    } catch (error) {
      if (error instanceof StudioError && error.code === "already_logged_in") return { state: "invalidLogin" };
      return { state: "error" };
    } finally {
      this.pending = void 0;
    }
  }
};

// src/rounds.ts
import { randomUUID as randomUUID3 } from "node:crypto";

// src/speech.ts
import { randomUUID as randomUUID2 } from "node:crypto";
import { setTimeout as delay } from "node:timers/promises";
async function catalog(api) {
  const result = record(await api.run("voices list", {}));
  return list(result.voices, "voices").map(record).filter((v) => v.enabled !== false).map((v) => {
    const preset = typeof v.isBuiltIn === "boolean" ? v.isBuiltIn : Array.isArray(v.variants) && v.variants.some((variant) => variant?.origin === "preset");
    return {
      id: str(v.id, "voice id", 256),
      label: str(v.label, "label", 256),
      source: preset ? "builtin" : "workspace"
    };
  });
}
async function design(api, action2, input) {
  if (!api.designSupported && action2 === "capabilities") return { available: false, languages: [] };
  check(api.designSupported, "Voice Design is unavailable with this CLI.");
  if (action2 === "capabilities") {
    try {
      return await api.run("voices design-capabilities", {});
    } catch (error) {
      if (error instanceof StudioError && (error.code === "not_found" || error.code === "forbidden"))
        return { available: false, languages: [] };
      throw error;
    }
  }
  if (action2 === "design") return api.run("voices design", { language: input.language, description: input.description });
  const draftId = str(input.draftId, "draftId", 40);
  if (action2 === "save") return api.run("voices save-design", { draftId, name: input.name });
  if (action2 === "status") return api.run("voices design-status", { draftId });
  throw new Error("Unknown design action.");
}
var RoundStopped = class extends Error {
};
async function generate(api, store, project, input, step) {
  const line = project.lines.find((l) => l.id === input.id);
  check(line, "Unknown line.");
  check(input.audition === void 0 || typeof input.audition === "boolean", "Expected a boolean for audition.");
  check(input.confirm === true, "Generation can use credits. Confirm this request first.");
  const draftId = input.draftId === void 0 ? void 0 : str(input.draftId, "draftId", 40);
  check(!draftId || api.designSupported, "Voice Design is unavailable with this CLI.");
  if (input.batchRole !== void 0) {
    const role = str(input.batchRole, "batchRole", 256);
    check(
      !draftId && !input.audition && batchLines(project, role).includes(line) && input.voiceId === voiceFor(project, line) && input.text === line.text,
      "Batch changed. Review the remaining lines."
    );
  }
  const text = str(input.text ?? line.text, "text", draftId ? 80 : 5e3);
  const voiceId = draftId ? void 0 : str(input.voiceId ?? voiceFor(project, line), "voiceId", 256);
  check(!voiceId?.startsWith("local:"), "Local sample only. Choose an Aniwaffle voice for synthesis.");
  const label = str(input.label, "label", 256, true);
  const path = ".aniwaffle/takes/" + randomUUID2() + ".wav";
  const output = await store.file(path, true);
  const round = step ? { ...step.round, paths: [...step.round.paths] } : void 0;
  if (step && round) round.paths.splice(step.position, 0, path);
  const speed = step?.speed;
  const take = {
    path,
    text,
    voiceId,
    ...speed ? { speed } : {},
    label: label || voiceId || "Voice Design · " + draftId.slice(-6)
  };
  return store.withGeneration(
    line,
    take,
    input.audition === true,
    project.revision,
    async () => {
      if (step?.shouldStop()) throw new RoundStopped();
      let info;
      try {
        info = record(
          draftId ? await api.run("voices preview-design", { draftId, text }, output) : await api.run(
            "tts generate",
            { voiceId, text, outputFormat: "pcm_48000", ...speed ? { speed } : {} },
            output
          )
        );
      } catch (failure) {
        if (!await store.bytes(path).catch(() => null)) throw failure;
        throw new StudioError({
          code: "studio_output_unconfirmed",
          status: 409,
          retryable: false,
          message: "The CLI left a recording at " + path + ". Inspect the WAV and usage before retrying."
        });
      }
      const bytes = await store.bytes(path).catch(() => null);
      if (!bytes || bytes.length <= 44 || bytes.toString("ascii", 0, 4) !== "RIFF" || bytes.toString("ascii", 8, 12) !== "WAVE" || bytes.readUInt32LE(4) !== bytes.length - 8) {
        throw new StudioError({
          code: "studio_output_invalid",
          status: 502,
          retryable: false,
          message: "No complete WAV at " + path + ". Check usage before retrying."
        });
      }
      for (const wait of [0, 60, 180, 450]) {
        if (wait) await delay(wait);
        try {
          const revision2 = await store.saveTake(line, take, project.revision, input.audition === true, round);
          return {
            id: line.id,
            take,
            durationMs: info.durationMs,
            requestId: info.requestId,
            revision: revision2
          };
        } catch (error) {
          if (error instanceof StudioError && error.code === "studio_busy") continue;
          break;
        }
      }
      throw new StudioError({
        code: "studio_take_saved",
        status: 409,
        retryable: false,
        message: "Speech already generated at " + path + ". Do not regenerate. Run list and use edit to attach the file if missing.",
        requestId: typeof info.requestId === "string" ? info.requestId : void 0
      });
    },
    round
  );
}

// src/rounds.ts
function planRound(state, input) {
  const line = state.lines.find((l) => l.id === input.id && l.kind === "voice");
  check(line && line.text.trim(), "Save a line of dialogue first.");
  const mode = input.mode;
  check(mode === "voices" || mode === "takes", "Use voices or takes.");
  const text = line.text;
  let steps;
  if (mode === "voices") {
    check(
      roleOf(line) && input.voice === void 0 && input.count === void 0 && input.vary === void 0,
      "Choose a named role and distinct voices."
    );
    const voices = list(input.voices, "voices", 5).map(parseVoice);
    check(
      voices.length >= 3 && new Set(voices.map((v) => v.id)).size === voices.length,
      "Choose 3 to 5 different voices."
    );
    steps = voices.map((v) => {
      const reuse = auditionFor(line, v.id)?.path;
      check(reuse || !v.id.startsWith("local:"), "No matching local audition.");
      return { ...v, reuse };
    });
  } else {
    const oneOff = input.voice === void 0 ? void 0 : parseVoice(input.voice);
    const id = oneOff?.id ?? voiceFor(state, line);
    check(id && !id.startsWith("local:"), "Choose a workspace voice first.");
    const count = input.count === void 0 ? 3 : input.count;
    check(typeof count === "number" && Number.isInteger(count) && count >= 2 && count <= 5, "Choose 2 to 5 takes.");
    check(
      input.voices === void 0 && (input.vary === void 0 || typeof input.vary === "boolean"),
      "Expected a pace option and the assigned voice."
    );
    const label = oneOff?.label || state.cast.find((m) => m.voiceId === id)?.label || line.takes.find((t) => t.voiceId === id)?.label || id;
    steps = speeds(count, input.vary !== false).map((speed) => ({ id, label, speed }));
  }
  const calls = steps.filter((s) => !s.reuse).length;
  return {
    id: line.id,
    role: line.role,
    text,
    mode,
    steps,
    calls,
    characters: calls * Array.from(text).length,
    revision: state.revision
  };
}
async function runRound(api, store, state, input, shouldStop = () => false) {
  const plan2 = planRound(state, input);
  if (input.confirm === void 0 || input.confirm === false) return { ...plan2, preview: true };
  check(input.confirm === true, "Confirm the round first.");
  assertRevision(state, input.revision);
  check(!plan2.calls || api, "Connect to a workspace before generating.");
  const line = state.lines.find((l) => l.id === plan2.id);
  const round = { key: randomUUID3(), mode: plan2.mode, paths: [], requested: plan2.steps.length };
  if (shouldStop()) return { ...plan2, round, stopped: true, completed: 0 };
  const paths = /* @__PURE__ */ new Map();
  let revision2 = state.revision;
  for (const [index, step] of plan2.steps.entries()) {
    if (step.reuse) {
      await store.bytes(step.reuse);
      paths.set(index, step.reuse);
    }
  }
  const ordered = () => Array.from(paths.keys()).sort((a, b) => a - b).map((n) => paths.get(n));
  if (paths.size) {
    round.paths = ordered();
    revision2 = await store.saveRound(line, round, revision2);
  }
  for (const [index, step] of plan2.steps.entries()) {
    if (step.reuse) continue;
    const current = await store.load();
    assertRevision(current, revision2);
    if (shouldStop()) break;
    const result = await generate(
      api,
      store,
      current,
      {
        id: line.id,
        text: plan2.text,
        label: step.label,
        voiceId: step.id,
        audition: plan2.mode === "voices",
        confirm: true
      },
      { round, position: [...paths.keys()].filter((i) => i < index).length, speed: step.speed, shouldStop }
    ).catch((error) => {
      if (error instanceof RoundStopped) return null;
      throw error;
    });
    if (!result) break;
    paths.set(index, result.take.path);
    round.paths = ordered();
    revision2 = result.revision;
  }
  return { ...plan2, revision: revision2, round, stopped: paths.size < plan2.steps.length, completed: paths.size };
}

// src/handoff.ts
import { randomUUID as randomUUID4 } from "node:crypto";
import { readFile as readFile2, stat as stat2 } from "node:fs/promises";
import { setTimeout as delay2 } from "node:timers/promises";
var ticket = ".aniwaffle/agent-request.json";
var marker = "__ANIWAFFLE_TAKES_V1__";
async function loadGame(store) {
  const path = await store.file(".aniwaffle/playtest.html");
  check((await stat2(path)).size <= 32 * 1024 * 1024, "Use a standalone playtest under 32 MB.");
  const html2 = await readFile2(path, "utf8");
  check(
    html2.indexOf(marker) >= 0 && html2.indexOf(marker) === html2.lastIndexOf(marker),
    "Expected exactly one " + marker + " in .aniwaffle/playtest.html."
  );
  return html2;
}
async function verified(store, revision2, embed = false) {
  const state = dialogueOnly(await store.load());
  assertRevision(state, revision2);
  check(state.choices.length, "Select a take first.");
  const lines = new Map(state.lines.map((l) => [l.id, l]));
  const replacements = [];
  let size = 0;
  for (const choice of state.choices) {
    const line = lines.get(choice.id);
    const take = line?.takes.find((t) => t.path === choice.take);
    const stale = "Recording changed. Review " + choice.id + " and select it again.";
    check(
      line && line.path === choice.path && take && take.text === choice.text && take.voiceId === choice.voiceId,
      stale
    );
    check((line.path ? sha(await store.bytes(line.path)) : null) === choice.originalSha256, stale);
    const bytes = await store.bytes(take.path);
    check(sha(bytes) === choice.takeSha256, stale);
    if (embed) {
      size += bytes.length;
      check(size <= 48 * 1024 * 1024, "Ask the agent for an external playtest for selections over 48 MB.");
      replacements.push({ id: line.id, type: contentType(take.path), audio: bytes.toString("base64") });
    }
  }
  assertRevision(await store.load(), revision2);
  return { choices: state.choices, replacements };
}
async function playtest(store, revision2, game) {
  const { replacements } = await verified(store, revision2, true);
  const json = JSON.stringify(replacements).replaceAll("<", "\\u003c");
  return game.replace(marker, () => json);
}
function action(value) {
  check(value === "playtest" || value === "apply-preview", "Unknown agent request.");
  return value;
}
async function currentRequest(store, revision2) {
  const data = await store.read(ticket);
  if (!data || data.revision !== revision2) return null;
  return {
    id: str(data.id, "request ID", 64),
    action: action(data.action),
    revision: revision2,
    message: str(data.message, "message", 2e3, true)
  };
}
async function requestAgent(store, revision2, kind) {
  const task = action(kind);
  await verified(store, revision2);
  return store.mutate(async () => {
    assertRevision(await store.load(), revision2);
    const request = { id: randomUUID4(), action: task, revision: revision2, message: "" };
    await store.write(ticket, request);
    return request;
  });
}
async function waitForAgent(store, timeout = 0) {
  check(
    typeof timeout === "number" && Number.isInteger(timeout) && timeout >= 0 && timeout <= 300,
    "Use timeout in seconds from 0 to 300."
  );
  const end = Date.now() + 1e3 * timeout;
  do {
    const data = await store.read(ticket);
    if (data && !data.message) {
      const state = dialogueOnly(await store.load());
      const request = await currentRequest(store, state.revision);
      if (request && !request.message) {
        const { choices } = await verified(store, state.revision);
        return { request, choices };
      }
    }
    if (Date.now() >= end) return { request: null };
    await delay2(Math.min(900, end - Date.now()));
  } while (true);
}
async function reply(store, body2) {
  const revision2 = str(body2.revision, "revision", 64);
  const message = str(body2.message, "message", 2e3);
  await verified(store, revision2);
  return store.mutate(async () => {
    assertRevision(await store.load(), revision2);
    const request = await currentRequest(store, revision2);
    check(request && request.id === body2.id && !request.message, "Request was replaced or already answered.");
    const answer = { ...request, message };
    await store.write(ticket, answer);
    return answer;
  });
}

// src/commands.ts
import { fork } from "node:child_process";
import { readFile as readFile7, mkdir as mkdir3, writeFile as writeFile5, rm as rm4 } from "node:fs/promises";
import { dirname, join as join4 } from "node:path";
import { fileURLToPath } from "node:url";

// src/discovery.ts
import { readFile as readFile3, stat as stat3 } from "node:fs/promises";
import { basename as basename2, extname as extname2 } from "node:path";
var script = /\.(rpy|yarn|ink|json|csv|tsv|tres|gd|asset|dialogue|vtt|srt)$/i;
var engines = [
  ["Ren’Py", /\.rpy$/i],
  ["Godot", /(?:^|\/)project\.godot$/i],
  ["Unity", /(?:^|\/)ProjectSettings\/ProjectVersion\.txt$/i],
  ["RPG Maker", /(?:^|\/)(?:js\/rmm[zv]_core\.js|data\/MapInfos\.json)$/i],
  ["Unreal", /\.uproject$/i],
  ["Web", /(?:^|\/)index\.html$/i],
  ["Yarn Spinner", /\.yarn$/i],
  ["Ink", /\.ink$/i]
];
async function discover(store) {
  const files = await store.scan(() => true);
  const found = engines.filter(([, test]) => files.some((f) => test.test(f))).map(([engine]) => engine);
  const inventory = (matches2) => {
    const paths = files.filter(matches2);
    return { count: paths.length, sample: paths.slice(0, 32) };
  };
  return {
    project: basename2(store.root),
    engines: found,
    scripts: inventory((p) => script.test(p)),
    audio: inventory((path) => contentType(path) && likelyDialogue(path)),
    visuals: inventory(visualType),
    archives: inventory((p) => /\.(rpa|pck|pak|bin|bundle|bank|assets|bnk|zip|asar)$/i.test(p)),
    readers: [
      "scan",
      ...found.includes("Ren’Py") ? ["renpy"] : [],
      ...files.some((p) => /\.(json|csv|tsv|yarn)$/i.test(p)) ? ["map"] : []
    ]
  };
}
function lookup(row, key) {
  if (!key) return row;
  if (row && typeof row === "object" && Object.hasOwn(row, key)) return row[key];
  for (const part of key.split(".")) {
    if (!row || typeof row !== "object" || !Object.hasOwn(row, part)) return;
    row = row[part];
  }
  return row;
}
var fields = ["id", "text", "role", "scene", "path", "visual", "source", "kind", "voiceId"];
function table(raw, separator) {
  const rows = [];
  let header;
  let row = [], field = "", quoted = false, closed = false;
  for (let i = 0; i <= raw.length; ++i) {
    const ch = raw[i];
    if (quoted) {
      check(ch !== void 0, "Unterminated quoted field.");
      if (ch !== '"') field += ch;
      else if (raw[i + 1] === '"') {
        field += '"';
        ++i;
      } else {
        quoted = false;
        closed = true;
      }
    } else if (ch === separator || ch === "\r" || ch === "\n" || ch === void 0) {
      if (ch === "\r" && raw[i + 1] === "\n") ++i;
      if (ch !== separator && !row.length && !field && !closed) continue;
      check(row.length < 1024, "Split tables with more than 1024 columns.");
      row.push(field);
      field = "";
      closed = false;
      if (ch === separator) continue;
      if (!header) {
        header = row.map((k) => k.trim());
        check(header.every(Boolean) && new Set(header).size === header.length, "Expected unique column names.");
      } else {
        check(header.length === row.length, "Wrong column count in record " + (rows.length + 1));
        rows.push(Object.fromEntries(header.map((key, index) => [key, row[index]])));
        check(rows.length <= 1e4, "Split tables over 10000 rows.");
      }
      row = [];
    } else if (ch === '"' && !field && !closed) quoted = true;
    else {
      check(!closed && ch !== '"', "Unexpected quote or trailing text.");
      field += ch;
    }
  }
  return rows;
}
var dictionaryKey = /* @__PURE__ */ Symbol("dictionaryKey");
function readRows(body2, raw, file) {
  const format = extname2(file).toLowerCase();
  check(format === ".json" || body2.rows === void 0, "Only JSON accepts a rows path.");
  if (format === ".csv" || format === ".tsv") return table(raw, format === ".csv" ? "," : "	");
  if (format === ".yarn") {
    const rows = [];
    let scene = "", inside = false;
    for (const [index, row] of raw.split(/\r?\n/).entries()) {
      const value = row.trim();
      if (value.startsWith("title:")) scene = value.slice(6).trim();
      if (value === "---") {
        inside = true;
        continue;
      }
      if (value === "===") {
        inside = false;
        continue;
      }
      if (!inside || !value || /^(?:<<|->|\/\/|#)/.test(value)) continue;
      const match = value.match(/^(?:([^:]{1,100}):\s+)?(.+?)(?:\s+#.*)?$/);
      if (!match) continue;
      const source = file + ":" + (index + 1);
      check(rows.length < 1e4, "Split Yarn scripts over 10000 cues.");
      rows.push({ id: value.match(/\s#line:([\w.-]+)/)?.[1] || source, role: match[1], text: match[2], scene, source });
    }
    return rows;
  }
  check(format === ".json", "Choose JSON, CSV, TSV or Yarn.");
  const root = JSON.parse(raw);
  const items = body2.rows === void 0 ? Array.isArray(root) ? root : lookup(root, "lines") : lookup(root, str(body2.rows, "rows", 256, true));
  if (items && typeof items === "object" && !Array.isArray(items)) {
    const entries = Object.entries(items);
    check(entries.length <= 1e4, "Split scripts over 10000 cues.");
    return entries.map(([id, item]) => ({
      [dictionaryKey]: id,
      ...typeof item === "string" ? { text: item } : record(item)
    }));
  }
  return list(items, "dialogue rows");
}
async function mapScript(store, body2) {
  check(body2.mode === void 0 || body2.mode === "files" || body2.mode === "packed", "Expected mode files or packed.");
  const file = str(body2.file, "file", 1024);
  const input = await store.file(file);
  check((await stat3(input)).size <= 16 * 1024 * 1024, "Split script files over 16 MB.");
  const data = readRows(body2, (await readFile3(input, "utf8")).replace(/^\uFEFF/, ""), file);
  const custom = record(body2.fields ?? {});
  const locales = Object.entries(record(body2.translations ?? {}));
  check(locales.length <= 64, "Too many languages.");
  check(
    Object.keys(custom).every((key) => fields.some((f) => f === key)),
    "Unknown field mapping."
  );
  const warnings = [], seen = /* @__PURE__ */ new Set();
  const lines = [];
  for (const [i, row] of data.entries()) {
    const source = file + "#" + (i + 1);
    const get = (name) => lookup(row, str(custom[name] ?? name, name, 256, true));
    const type = lookup(row, "type");
    const category = get("kind");
    const rawKind = (typeof category === "string" ? category.trim() : category) || (typeof type === "string" && (isOtherAudio(type) || /^(?:sound|unknown)$/i.test(type.trim())) ? type : void 0);
    const kind = typeof rawKind === "string" ? rawKind.trim().toLowerCase() : rawKind;
    if (kind && !["voice", "dialogue", "dialog", "speech", "vo", "narration"].includes(String(kind)) || !kind && isOtherAudio(get("path"))) {
      warnings.push(source + " · skipped " + (kind || "non-dialogue audio"));
      continue;
    }
    const value = get("text"), key = get("id");
    check(
      typeof key !== "number" || Number.isSafeInteger(key),
      source + " · use quoted strings for large or non-integer cue IDs."
    );
    const fallback = row?.[dictionaryKey] ?? source;
    const id = typeof key === "number" ? String(key) : key === "" || key == null ? fallback : key;
    if (typeof value !== "string" || !value.trim()) {
      warnings.push(source + " · no literal text");
      continue;
    }
    const take = get("path"), visual2 = get("visual");
    const candidate = {
      id,
      text: value,
      translations: locales.length ? Object.fromEntries(
        locales.flatMap(([locale, key2]) => {
          const translation = lookup(row, str(key2, "translation field", 256));
          return typeof translation === "string" && translation.trim() ? [[locale, translation]] : [];
        })
      ) : void 0,
      source: get("source") ?? source,
      role: get("role") ?? void 0,
      scene: get("scene") ?? void 0,
      kind: "voice",
      voiceId: get("voiceId") ?? void 0,
      path: take || null,
      visual: typeof visual2 === "string" && visual2 ? { path: visual2, kind: visualType(visual2)?.startsWith("video/") ? "animation" : "frame" } : visual2 || void 0
    };
    const line = parseLine(candidate);
    check(!seen.has(line.id), "Duplicate cue id: " + line.id);
    seen.add(line.id);
    for (const [kind2, path] of [
      ["audio", line.path],
      ["visual", line.visual?.path]
    ]) {
      if (!path) continue;
      const info = await stat3(await store.file(path)).catch((error) => {
        if (error.code !== "ENOENT") throw error;
        return null;
      });
      if (!info || !info.size) {
        warnings.push(source + " · missing " + kind2 + " " + path);
        if (kind2 === "audio") line.path = null;
        else delete line.visual;
      }
    }
    lines.push(line);
  }
  return { plan: { version: 1, project: basename2(store.root), mode: body2.mode ?? "files", lines }, warnings };
}

// src/renpy.ts
import { readFile as readFile4, stat as stat4 } from "node:fs/promises";
import { basename as basename3, extname as extname3 } from "node:path";
async function renpy(store) {
  const files = await store.scan((p) => p.endsWith(".rpy") || visualType(p) || contentType(p));
  const base = files.some((f) => f.startsWith("game/") && f.endsWith(".rpy")) ? "game/" : "";
  const scripts = files.filter((f) => f.startsWith(base) && f.endsWith(".rpy") && !f.startsWith(base + "tl/"));
  const paths = new Set(files);
  const warnings = [];
  const blocks = /* @__PURE__ */ new Map();
  const roles = /* @__PURE__ */ new Map();
  const declarations = /* @__PURE__ */ new Map();
  const implicit = /* @__PURE__ */ new Map();
  const unique = (map, name, file) => {
    map.set(name, map.has(name) && map.get(name) !== file ? null : file);
  };
  for (const path of files) {
    if (path.startsWith(base + "images/") && visualType(path)?.startsWith("image/")) {
      const name = basename3(path, extname3(path)).toLowerCase();
      unique(implicit, name, path);
    }
  }
  let bytes = 0;
  for (const file of scripts) {
    const path = await store.file(file);
    bytes += (await stat4(path)).size;
    check(bytes < 32 * 1024 * 1024, "Limit Ren’Py discovery to 32 MB of scripts.");
    const rows = (await readFile4(path, "utf8")).split(/\r?\n/);
    blocks.set(file, rows);
    for (const row of rows) {
      const who = row.match(/^define\s+(\w+)\s*=\s*Character\(\s*["']([^"']+)["']/);
      if (who) roles.set(who[1], who[2]);
      const image = row.match(/^image\s+([^:=]+?)\s*(?:=|:)(.*)$/);
      if (image) {
        const value = image[2].match(/^\s*(?:Movie\(\s*play\s*=\s*)?["']([^"']+)["']\s*\)?\s*(?:#.*)?$/);
        unique(declarations, image[1].trim(), value ? base + value[1] : null);
      }
      if (/config\.auto_voice/.test(row))
        warnings.push(file + " uses auto_voice. Check IDs against the engine before selecting takes.");
    }
  }
  const lines = [];
  for (const [file, rows] of blocks) {
    let scene = "", voice = null, visual2, indent = 0, visualDepth = 0;
    let blocked, voiceDepth = 0;
    for (const [i, row] of rows.entries()) {
      const raw = row.trim();
      if (!raw || raw.startsWith("#")) continue;
      const depth = row.length - row.trimStart().length;
      const source = file + ":" + (i + 1);
      const label = raw.match(/^label\s+([\w.]+)/);
      if (label) {
        scene = label[1];
        indent = depth;
        voice = null;
        visual2 = void 0;
        blocked = void 0;
        continue;
      }
      if (depth <= indent) scene = "";
      if (!scene) continue;
      if (blocked !== void 0 && depth > blocked) continue;
      blocked = void 0;
      if (depth < visualDepth) visual2 = void 0;
      if (depth !== voiceDepth) voice = null;
      if (/^(?:python\b|init\b|screen\b)/.test(raw)) {
        blocked = depth;
        visual2 = void 0;
        voice = null;
        continue;
      }
      if (/^(?:if\b|elif\b|else:|menu\b|while\b|jump\b|call\b|return\b|\$)/.test(raw)) {
        visual2 = void 0;
        voice = null;
        continue;
      }
      if (/^scene(?:\s|$)/.test(raw)) {
        visual2 = void 0;
        visualDepth = depth;
        voice = null;
        const name = raw.slice(5).trim().split(/\s+(?:with|at|onlayer)(?:\s+|$)|\s+#/)[0].replace(/:$/, "");
        const src = declarations.has(name) ? declarations.get(name) : implicit.get(name);
        if (src && paths.has(src) && visualType(src))
          visual2 = { path: src, kind: visualType(src)?.startsWith("video/") ? "animation" : "background" };
        else if (name) warnings.push(source + " · unresolved scene " + name);
        continue;
      }
      if (/^voice\b/.test(raw)) {
        voiceDepth = depth;
        const ref = raw.match(/^voice\s+["']([^"']+)["']\s*(?:#.*)?$/);
        const path = ref && base + ref[1];
        voice = path && paths.has(path) && contentType(path) ? path : null;
        if (!voice) warnings.push(source + " · unresolved voice");
        continue;
      }
      if (/^(?:play|queue|stop|sound|show|hide|with|pause|window|image|define|extend|centered|nvl)\b/.test(raw))
        continue;
      const say = raw.match(/^(?:(\w+|"(?:[^"\\]|\\.)*")\s+)?("(?:[^"\\]|\\.)*")(?:\s+id\s+([\w.-]+))?\s*(?:#.*)?$/);
      if (!say) {
        voice = null;
        continue;
      }
      let text;
      try {
        text = JSON.parse(say[2]);
      } catch {
        warnings.push(source + " · inspect string escapes");
        voice = null;
        continue;
      }
      const speaker = say[1] ?? "";
      if (text.trim())
        lines.push({
          id: say[3] || source,
          role: roles.get(speaker) ?? speaker.replace(/^"|"$/g, ""),
          text,
          scene,
          source,
          path: voice,
          visual: visual2
        });
      voice = null;
    }
  }
  if (!lines.length) warnings.push("No literal dialogue found. Inspect scripts and packed assets with the creator.");
  return { plan: { version: 1, project: basename3(store.root), mode: "files", lines }, warnings };
}

// src/import.ts
import { randomUUID as randomUUID5 } from "node:crypto";
import { lstat as lstat2, readFile as readFile5, rm as rm2, writeFile as writeFile2 } from "node:fs/promises";
import { basename as basename4, extname as extname4 } from "node:path";
var maxImportBytes = 100 * 1024 * 1024;
function matches(extension, b) {
  const magic = b.toString("latin1", 0, 4);
  if (b.length < 12) return false;
  switch (extension) {
    case ".wav":
      return b.length > 44 && magic === "RIFF" && b.toString("ascii", 8, 12) === "WAVE";
    case ".mp3":
      return magic.startsWith("ID3") || b[0] === 255 && (b[1] & 230) === 226;
    case ".flac":
      return magic === "fLaC";
    case ".ogg":
    case ".opus":
      return magic === "OggS";
    case ".m4a":
      return b.toString("ascii", 4, 8) === "ftyp";
    case ".aac":
      return b[0] === 255 && (b[1] & 246) === 240;
    case ".webm":
      return b.readUInt32BE(0) === 440786851;
    default:
      return false;
  }
}
async function importTake(store, state, fields2, name, bytes) {
  const line = state.lines.find((l) => l.id === fields2.id);
  check(line, "Unknown line.");
  const extension = extname4(name).toLowerCase();
  check(
    bytes.length <= maxImportBytes && matches(extension, bytes),
    "Expected a WAV, MP3, FLAC, M4A, AAC, Ogg, Opus or WebM recording up to 100 MB."
  );
  const take = {
    path: ".aniwaffle/takes/" + randomUUID5() + extension,
    label: str(fields2.label ?? basename4(name), "label", 256),
    text: str(fields2.text ?? line.text, "text", 5e3, true)
  };
  const path = await store.file(take.path, true);
  await writeFile2(path, bytes, { mode: 384, flag: "wx" });
  try {
    await store.saveTake(line, take, state.revision);
  } catch (e) {
    await rm2(path, { force: true });
    throw e;
  }
  return { id: line.id, take, revision: (await store.load()).revision };
}
async function importFile(store, state, fields2) {
  assertRevision(state, fields2.revision);
  const path = str(fields2.file, "file", 4096);
  const info = await lstat2(path);
  check(info.isFile() && info.size <= maxImportBytes, "Select a regular audio file up to 100 MB.");
  return importTake(store, state, fields2, basename4(path), await readFile5(path));
}

// src/changes.ts
import { randomUUID as randomUUID6 } from "node:crypto";
import { extname as extname5 } from "node:path";
import { stat as stat5, writeFile as writeFile3 } from "node:fs/promises";
function target(path) {
  check(
    !path.toLowerCase().startsWith(".aniwaffle/"),
    "Apply to game files only. Use the project adapter for packed audio."
  );
  return path;
}
var mediaKey = (path) => path.normalize("NFC").toLowerCase();
async function referenceGuard(store, project) {
  const originals = /* @__PURE__ */ new Map();
  const linked = /* @__PURE__ */ new Set();
  for (const path of await store.inactiveRecordingPaths(project)) linked.add(mediaKey(path));
  for (const line of project.lines) {
    if (line.path) {
      const key = mediaKey(line.path);
      originals.set(key, (originals.get(key) ?? 0) + 1);
    }
    for (const take of [...line.takes, ...line.auditions]) linked.add(mediaKey(take.path));
    if (line.visual) linked.add(mediaKey(line.visual.path));
  }
  return (path, take) => {
    const key = mediaKey(path);
    check(
      (originals.get(key) ?? 0) <= 1 && !linked.has(key) && (!take || !originals.has(mediaKey(take))),
      "Shared audio. Ask your agent to resolve references before replacing " + path
    );
  };
}
async function plan(store, full) {
  const project = dialogueOnly(full);
  const byId = new Map(project.lines.map((l) => [l.id, l]));
  check(project.choices.length, "Choose at least one take first.");
  check(
    project.mode === "files",
    "Packed project. Ask the current coding agent to apply verified dialogue choices with the project adapter."
  );
  const guard = await referenceGuard(store, full);
  return project.choices.map((choice) => {
    check(
      choice.path && choice.originalSha256,
      "No original recording. Ask your agent to add the first voice cue to the game: " + choice.id
    );
    const line = byId.get(choice.id);
    const take = line?.takes.find((t) => t.path === choice.take);
    check(
      line && line.path === choice.path && take && take.text === choice.text,
      "Selection changed. Review " + choice.id
    );
    guard(choice.path, choice.take);
    check(
      extname5(choice.path).toLowerCase() === extname5(choice.take).toLowerCase(),
      "Different containers. Ask your agent to convert the take to match " + choice.path + " first."
    );
    return {
      id: choice.id,
      script: line.text,
      recorded: take.text,
      path: target(choice.path),
      take: choice.take,
      before: choice.originalSha256,
      after: choice.takeSha256
    };
  });
}
async function restorePlan(store, project) {
  const guard = await referenceGuard(store, project);
  const previous = await store.read(history);
  check(previous && previous.state !== "undone", "No pending backup to restore.");
  const run2 = str(previous.run, "backup id", 36);
  check(/^[0-9a-f-]{36}$/.test(run2), "Invalid backup id.");
  const changes = [];
  for (const [i, raw] of list(previous.files, "backup files").entries()) {
    const entry = record(raw);
    const path = target(str(entry.path, "path", 1024));
    if (sha(await store.bytes(path)) === entry.before) continue;
    guard(path);
    changes.push({
      path,
      take: backup(run2, i, path),
      before: str(entry.after, "hash", 64),
      after: str(entry.before, "hash", 64)
    });
  }
  check(changes.length, "All originals are already restored.");
  return changes;
}
var backup = (run2, i, path) => ".aniwaffle/backups/" + run2 + "/" + i + extname5(path);
async function verify(store, change) {
  const before = await store.bytes(change.path);
  const after = await store.bytes(change.take);
  check(sha(before) === change.before && sha(after) === change.after, "Audio changed since review: " + change.path);
  return { before, after };
}
async function afterApply(store, files, selection) {
  const saved = await store.read(selection);
  if (!saved) return;
  const marks = list(saved.marks ?? [], "recording marks").map(record);
  const lines = list(saved.lines, "selection").filter((raw) => {
    const item = record(raw);
    if (!files.some(
      (file) => file.path === item.path && file.take === item.take && file.before === item.originalSha256 && file.after === item.takeSha256
    ))
      return true;
    let entry = marks.find((m) => m.id === item.id && m.original === item.path);
    if (!entry) {
      entry = { id: item.id, original: item.path };
      marks.push(entry);
    }
    const used = list(entry.used ?? [], "previous takes");
    if (!used.includes(item.take)) entry.used = list([item.take, ...used], "previous takes");
    return false;
  });
  return { ...saved, lines, marks: list(marks, "recording marks") };
}
async function changeFiles(store, undo, confirm) {
  const project = await store.load();
  const files = undo ? await restorePlan(store, project) : await plan(store, project);
  const action2 = undo ? "undo" : "apply";
  const fingerprint = revision({ action: action2, files, revision: project.revision });
  for (const file of files) await verify(store, file);
  if (confirm === void 0) return { action: action2, files, confirm: fingerprint, preview: true };
  check(confirm === fingerprint, "Plan changed. Preview it again.");
  const { selection } = indexes(project);
  const remaining = undo ? void 0 : await afterApply(store, files, selection);
  const run2 = randomUUID6();
  const journal = files.map(({ path, take, before, after }) => ({ path, take, before, after }));
  if (!undo) {
    for (const [i, file] of files.entries()) {
      const path = await store.file(backup(run2, i, file.path), true);
      await writeFile3(path, (await verify(store, file)).before, { flag: "wx", mode: 384 });
    }
    await store.write(history, { run: run2, files: journal, state: "pending" });
  }
  for (const file of files) {
    const { after } = await verify(store, file);
    const mode = (await stat5(await store.file(file.path))).mode & 511;
    await store.replace(file.path, after, mode);
  }
  await store.write(history, { run: run2, files: journal, state: undo ? "undone" : "applied" });
  if (remaining) await store.write(selection, remaining);
  return { action: action2, files, preview: false };
}

// src/server.ts
import { randomBytes } from "node:crypto";
import { readFile as readFile6, rename as rename2, rm as rm3, writeFile as writeFile4 } from "node:fs/promises";
import { join as join3 } from "node:path";
import { createServer } from "node:http";

// src/theme.ts
var themes = ["light", "dark", "system"];
function isTheme(value) {
  return themes.some((theme) => theme === value);
}

// src/server.ts
async function body(req, upload) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    check(size < 64e3 + (upload ? maxImportBytes : 0), "Request too large.");
    chunks.push(chunk);
  }
  if (upload) {
    const response = new Response(new Uint8Array(Buffer.concat(chunks)), {
      headers: { "Content-Type": req.headers["content-type"] }
    });
    const form = await response.formData();
    const file = form.get("file");
    check(file && typeof file !== "string", "Choose an audio file.");
    return {
      id: form.get("id"),
      revision: form.get("revision"),
      text: form.get("text") ?? void 0,
      name: file.name,
      bytes: Buffer.from(await file.arrayBuffer())
    };
  }
  return record(JSON.parse(Buffer.concat(chunks).toString("utf8")));
}
function send(res, status, data, type = "application/json") {
  res.writeHead(status, {
    "Content-Type": type,
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-src 'self'; media-src blob:; img-src 'self' blob: data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
  });
  res.end(type === "application/json" ? JSON.stringify(data) : data);
}
var html = (theme) => '<!doctype html><html data-view="file" data-theme="' + theme + '" lang="en"><head><meta name="color-scheme" content="light dark"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aniwaffle Voice Studio</title><link rel="icon" href="data:,"><link rel="stylesheet" href="/studio.css"></head><body><div id="root"></div><script src="/studio.js"></script></body></html>';
async function readTheme(config) {
  const saved = config && await readFile6(join3(config, "theme"), "utf8").catch(() => null);
  return isTheme(saved) ? saved : "dark";
}
async function saveTheme(config, theme) {
  const tmp = join3(config, "theme." + randomBytes(12).toString("hex"));
  await writeFile4(tmp, theme, { mode: 384, flag: "wx" });
  try {
    await rename2(tmp, join3(config, "theme"));
  } finally {
    await rm3(tmp, { force: true });
  }
}
async function serveStudio(store, initialApi, config, enablePlaytest = false, account) {
  const game = enablePlaytest ? await loadGame(store) : null;
  let pending;
  const clear = () => {
    clearTimeout(pending?.timer);
    pending = void 0;
  };
  const token = randomBytes(32).toString("hex");
  const cancelledRounds = /* @__PURE__ */ new Set();
  let busy = false;
  let origin = "";
  let project = dialogueOnly(await store.load());
  let signatures = "";
  const refresh = async (force = false) => {
    const next = await store.signature(project);
    if (force || signatures !== next) {
      project = dialogueOnly(await store.load());
      signatures = next;
    }
    return project;
  };
  let stop;
  const stopped = new Promise((resolve2) => {
    stop = resolve2;
  });
  async function handle(req, res) {
    if ("http://" + req.headers.host !== origin) return send(res, 421, { error: "Unknown host." });
    if (req.headers.origin && req.headers.origin !== origin) return send(res, 403, { error: "Wrong origin." });
    const url = new URL(req.url ?? "/", origin);
    const path = url.pathname;
    if (req.method === "GET" && path === "/")
      return send(res, 200, html(await readTheme(config)), "text/html; charset=utf-8");
    if (req.method === "GET" && (path === "/studio.js" || path === "/studio.css")) {
      const script2 = path === "/studio.js";
      const file = script2 ? new URL("../assets/studio-ui.js", import.meta.url) : new URL("../assets/studio-ui.css", import.meta.url);
      return send(res, 200, await readFile6(file), script2 ? "text/javascript" : "text/css");
    }
    if (req.method === "GET" && !account?.prompt && pending && path === pending.path) {
      const snapshot = pending.html;
      clear();
      res.writeHead(200, {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox allow-scripts allow-pointer-lock; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src blob: data:; font-src data:; connect-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
      });
      return res.end(snapshot);
    }
    if (req.headers.authorization !== "Bearer " + token)
      return send(res, 401, { error: "Open the private link from the CLI." });
    const upload = path === "/api/import";
    const type = req.headers["content-type"] ?? "";
    if (req.method === "POST" && (req.headers.origin !== origin || !(upload ? type.startsWith("multipart/form-data;") : type === "application/json")))
      return send(res, 403, { error: "Expected a same-origin request." });
    const currentApi = () => account ? account.api : initialApi;
    if (req.method === "GET" && path === "/api/session") {
      const api = currentApi();
      return send(res, 200, {
        pid: process.pid,
        accountSetup: true,
        requiresLogin: !!account,
        rounds: true,
        redub: true,
        promptLogin: account?.prompt ?? false,
        playtest: !!game,
        origin: api?.apiOrigin ?? null,
        workspace: api?.organizationId
      });
    }
    if (req.method === "POST" && path === "/api/theme" && config) {
      const { theme } = await body(req, false);
      check(isTheme(theme), "Invalid theme.");
      await saveTheme(config, theme);
      return send(res, 200, { theme });
    }
    if (req.method === "POST" && path === "/api/stop") {
      if (busy) return send(res, 409, { error: "Studio is busy." });
      send(res, 200, { stopped: true });
      account?.cancel();
      stop();
      return;
    }
    if (req.method === "POST" && path === "/api/account" && account) {
      const data2 = await body(req, false);
      const cancel = () => {
        if (!res.writableEnded) account.cancel();
      };
      res.once("close", cancel);
      try {
        return send(res, 200, await account.request(data2.action, data2.workspace));
      } finally {
        res.off("close", cancel);
      }
    }
    if (account?.prompt) {
      if (req.method === "GET" && path === "/api/state")
        return send(res, 200, { promptLogin: true, origin: null, connection: account.version });
      return send(res, 403, { error: "Sign in to Aniwaffle and choose a workspace to open Studio." });
    }
    if (req.method === "GET") {
      const state = await refresh(url.searchParams.has("refresh"));
      if (req.method === "GET" && path === "/api/handoff")
        return send(res, 200, await currentRequest(store, state.revision));
      if (req.method === "GET" && path === "/api/state") {
        const api = currentApi();
        if (url.searchParams.get("revision") === state.revision && Number(url.searchParams.get("connection")) === (account?.version ?? 0))
          return send(res, 204, null);
        return send(res, 200, {
          ...state,
          connection: account?.version ?? 0,
          promptLogin: false,
          playtest: !!game,
          designSupported: api?.designSupported ?? false,
          origin: api?.apiOrigin ?? null,
          workspace: api?.organizationId,
          workspaceName: api?.workspaceName
        });
      }
      if (req.method === "GET" && path === "/api/portrait") {
        const file = state.cast.find((c) => c.role === url.searchParams.get("role"))?.portrait;
        if (!file || file !== url.searchParams.get("path")) return send(res, 404, { error: "Unknown portrait." });
        return send(res, 200, await store.sceneBytes(file), visualType(file));
      }
      if (req.method === "GET" && path === "/api/visual") {
        const visual2 = state.lines.find((line) => line.id === url.searchParams.get("id"))?.visual;
        if (!visual2 || visual2.path !== url.searchParams.get("path")) return send(res, 404, { error: "Unknown scene." });
        return send(res, 200, await store.sceneBytes(visual2.path), visualType(visual2.path));
      }
      if (req.method === "GET" && path === "/api/audio") {
        const line = state.lines.find((l) => l.id === url.searchParams.get("id"));
        const take = url.searchParams.get("take");
        const file = take ? line && [...line.takes, ...line.auditions].find((t) => t.path === take)?.path : line?.path;
        if (!file) return send(res, 404, { error: "Unknown audio." });
        const bytes = await store.bytes(file);
        res.setHeader("X-Audio-SHA256", sha(bytes));
        return send(res, 200, bytes, contentType(file));
      }
    }
    if (req.method !== "POST") return send(res, 404, { error: "Unknown route." });
    const data = await body(req, upload);
    if (path === "/api/stop-round") {
      const id = str(data.requestId, "request id", 64);
      if (!cancelledRounds.has(id)) {
        if (cancelledRounds.size >= 64) return send(res, 409, { error: "Too many pending cancellations." });
        cancelledRounds.add(id);
        setTimeout(() => cancelledRounds.delete(id), 5 * 60 * 1e3).unref();
      }
      return send(res, 200, { ok: true });
    }
    if (path === "/api/voices") {
      const api = currentApi();
      if (!api) return send(res, 403, { error: "Sign in to Aniwaffle to load voices." });
      const voices = await catalog(api);
      if (api !== currentApi()) return send(res, 409, { error: "Workspace changed. Reload the catalog." });
      return send(res, 200, voices);
    }
    if (busy) return send(res, 409, { error: "Wait for the active operation." });
    busy = true;
    try {
      const state = await refresh();
      if (data.revision !== state.revision)
        return send(res, 409, { error: "Project changed. Refresh before continuing." });
      if (path === "/api/script" || path === "/api/override")
        check(
          state.lines.some((l) => l.id === data.id),
          "Unknown dialogue line."
        );
      if (path === "/api/handoff") return send(res, 200, await requestAgent(store, state.revision, data.action));
      if (path === "/api/playtest" || path === "/api/export-game") {
        check(game, "No playtest prepared. Ask the agent for a game copy.");
        const html2 = await playtest(store, state.revision, game);
        if (path === "/api/export-game") {
          const doc = html2.replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
          const policy = "default-src 'none'; frame-src 'self' about:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src blob: data:; font-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'";
          const copy = `<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${policy}"><title>Aniwaffle · Playtest</title><style>body{margin:0;background:#111}iframe{display:block;width:100vw;height:100vh;border:0}</style><iframe title="Playtest" sandbox="allow-scripts allow-pointer-lock" allow="autoplay; fullscreen" referrerpolicy="no-referrer" srcdoc="${doc}"></iframe>`;
          res.setHeader("Content-Disposition", 'attachment; filename="playtest.html"');
          return send(res, 200, Buffer.from(copy), "application/octet-stream");
        }
        const url2 = "/playtest/" + randomBytes(32).toString("hex");
        clear();
        pending = { path: url2, html: html2, timer: setTimeout(clear, 6e4).unref() };
        return send(res, 200, { url: url2 });
      }
      if (upload && Buffer.isBuffer(data.bytes))
        return send(res, 200, await importTake(store, state, data, str(data.name, "name", 256), data.bytes));
      if (path === "/api/favorite") return send(res, 200, await store.favorite(data));
      if (path === "/api/cast") return send(res, 200, await store.castVoice(data));
      if (path === "/api/keep") return send(res, 200, await store.keepAudition(state, data));
      if (path === "/api/override") {
        const id = str(data.id, "id", 1024);
        const voiceId = data.voiceId === null ? "" : str(data.voiceId, "voiceId", 256);
        return send(res, 200, await store.edit(state.revision, [{ id, voiceId }], true));
      }
      if (path === "/api/language") return send(res, 200, await store.setLanguage(state.revision, data.language));
      if (path === "/api/script") {
        const id = str(data.id, "id", 1024);
        check(typeof data.text === "string", "Enter dialogue text.");
        return send(res, 200, await store.edit(state.revision, [{ id, text: data.text }], true));
      }
      if (path === "/api/select") {
        const reviewed = data.take === null ? void 0 : {
          originalSha256: data.originalSha256 === null ? null : str(data.originalSha256, "original hash", 64),
          takeSha256: str(data.takeSha256, "take hash", 64)
        };
        await store.select(
          state,
          str(data.id, "id", 1024),
          data.take === null ? null : str(data.take, "take", 1024),
          reviewed
        );
        return send(res, 200, { saved: true });
      }
      const api = currentApi();
      if (account && data.connection !== account.version)
        return send(res, 409, { error: "Workspace changed. Review the workspace before continuing." });
      if (path === "/api/round") {
        const id = str(data.requestId, "request id", 64);
        try {
          const result = await runRound(
            api,
            store,
            state,
            data,
            () => cancelledRounds.has(id) || res.destroyed || api !== currentApi()
          );
          return send(res, 200, result);
        } finally {
          cancelledRounds.delete(id);
        }
      }
      if (!api) return send(res, 403, { error: "Sign in to Aniwaffle to connect this project." });
      if (path === "/api/generate") return send(res, 200, await generate(api, store, state, data));
      if (path === "/api/design") return send(res, 200, await design(api, str(data.action, "action", 40), data));
      return send(res, 404, { error: "Unknown route." });
    } finally {
      busy = false;
    }
  }
  const server = createServer((req, res) => {
    const version = account?.version;
    handle(req, res).catch((error) => {
      if (res.headersSent) return res.destroy();
      if (error instanceof StudioError && loginRejected(error.code) && account && account.version === version) {
        account.invalidate();
        clear();
      }
      const status = error instanceof StudioError ? error.status : 400;
      send(res, status && status >= 400 && status < 600 ? status : 500, {
        error: error instanceof Error ? error.message : "Studio failed."
      });
    });
  });
  server.once("close", clear);
  server.once("close", () => account?.cancel());
  await new Promise((ok, fail) => {
    server.once("error", fail);
    server.listen(0, "127.0.0.1", ok);
  });
  const address = server.address();
  check(address && typeof address !== "string", "Cannot start Studio.");
  origin = "http://127.0.0.1:" + address.port;
  return {
    url: origin + "/#" + token,
    stopped,
    close: () => new Promise((done) => {
      account?.cancel();
      server.close(() => done());
    })
  };
}

// src/commands.ts
var inputs = {
  doctor: [],
  wait: ["timeout"],
  reply: ["id", "revision", "message"],
  renpy: [],
  discover: [],
  map: ["file", "fields", "rows", "mode", "translations"],
  serve: [],
  start: [],
  status: [],
  stop: [],
  account: [],
  scan: [],
  check: [],
  init: ["version", "mode", "project", "cast", "lines", "sourceLanguage"],
  language: ["language", "revision"],
  cast: ["revision", "role", "voiceId", "label", "preview"],
  keep: ["revision", "id", "path"],
  favorite: ["id", "take", "role", "voice", "enabled", "revision"],
  round: ["id", "voices", "voice", "mode", "count", "vary", "confirm", "revision"],
  batch: ["role"],
  edit: ["revision", "changes"],
  list: ["id", "query", "offset", "limit"],
  choose: ["id", "take", "revision"],
  import: ["revision", "id", "file", "label", "text"],
  generate: ["id", "label", "audition", "batchRole", "text", "voiceId", "draftId", "confirm", "revision"],
  apply: ["confirm"],
  undo: ["confirm"]
};
var studioCommands = Object.keys(inputs);
async function session(file, stop = false) {
  const url = await readFile7(file, "utf8").catch((e) => {
    if (e.code !== "ENOENT") throw e;
    return null;
  });
  if (!url || !/^http:\/\/127\.0\.0\.1:\d+\/#\w{64}$/.test(url)) return null;
  const { origin, hash } = new URL(url);
  const response = await fetch(origin + (stop ? "/api/stop" : "/api/session"), {
    method: stop ? "POST" : "GET",
    headers: { Authorization: "Bearer " + hash.slice(1), Origin: origin, "Content-Type": "application/json" },
    redirect: "error",
    signal: AbortSignal.timeout(2e3)
  }).catch(() => null);
  if (!response || response.status === 401 || response.status === 404) return null;
  if (!response.ok) throw new Error("Studio is busy. Finish the current operation first.");
  return {
    ...await response.json(),
    url
  };
}
async function background(root, options) {
  const { api, account } = options;
  const origin = api?.apiOrigin || account.origin, org = api?.organizationId || account.org;
  const args = [
    "serve",
    "--dir",
    root,
    "--json",
    "--no-open",
    ...options.playtest ? ["--playtest"] : [],
    ...api ? ["--online"] : [],
    ...origin ? ["--origin", origin] : [],
    ...org ? ["--org", org] : []
  ];
  const child = fork(fileURLToPath(import.meta.url), args, {
    env: options.env,
    detached: true,
    execArgv: [],
    stdio: ["ignore", "ignore", "ignore", "ipc"]
  });
  return new Promise((ok, fail) => {
    const timeout = setTimeout(() => {
      child.kill();
      fail(new Error("Studio startup timed out."));
    }, 3e4);
    const failed = (e) => {
      clearTimeout(timeout);
      fail(e);
    };
    child.once("error", failed);
    child.once(
      "exit",
      () => failed(new Error("Studio could not start. Run studio.mjs serve in the foreground for details."))
    );
    child.once("message", (m) => {
      clearTimeout(timeout);
      child.disconnect();
      child.unref();
      ok(m);
    });
  });
}
async function run(command, body2, opts) {
  check(
    Object.keys(body2).every((k) => inputs[command].includes(k)),
    "Unknown input for " + command
  );
  const store = await StudioProject.open(opts.dir);
  const file = join4(opts.config, sha(store.root) + ".session");
  if (command === "status" || command === "stop") {
    const active = await session(file, command === "stop");
    return command === "stop" ? { stopped: !!active } : active ? { running: true, ...active } : { running: false };
  }
  if (command === "serve" || command === "start") {
    const existing = await session(file);
    if (existing) {
      check(
        existing.requiresLogin === true,
        "A previous version of Studio is running. Save open edits, then run studio.mjs stop for this game and start again."
      );
      check(
        !!existing.playtest === !!opts.playtest && (!opts.api || existing.origin === opts.api.apiOrigin && existing.workspace === opts.api.organizationId) && (!opts.account.org || existing.workspace === opts.account.org) && (!opts.account.origin || existing.origin === opts.account.origin),
        "Studio is already open with different connection settings. Run studio.mjs stop before switching."
      );
      opts.open?.(existing.url);
      return { ...existing, running: true, reused: true, sceneReview: sceneReview(await store.load()) };
    }
    if (command === "start") {
      const initial = await store.load();
      if (opts.playtest) await loadGame(store);
      const active = await background(store.root, opts);
      opts.open?.(active.url);
      return { ...active, running: true, reused: false, sceneReview: sceneReview(initial) };
    }
    const server = await serveStudio(
      store,
      opts.api,
      opts.config,
      opts.playtest,
      new StudioAccount(opts.account, opts.api)
    );
    let stop;
    const signal = new Promise((done) => {
      stop = done;
    });
    process.once("SIGINT", stop);
    process.once("SIGTERM", stop);
    try {
      await mkdir3(dirname(file), { mode: 448, recursive: true });
      await rm4(file, { force: true });
      await writeFile5(file, server.url, { mode: 384, flag: "wx" });
      const data = { url: server.url, pid: process.pid };
      opts.log(
        opts.json ? JSON.stringify({ ok: true, event: "studio_serving", data }) : "Aniwaffle Voice Studio · " + server.url + "\nPress Ctrl-C to stop."
      );
      process.send?.(data);
      opts.open?.(server.url);
      await Promise.race([signal, server.stopped]);
    } finally {
      process.off("SIGINT", stop);
      process.off("SIGTERM", stop);
      await server.close();
      if (await readFile7(file, "utf8").catch(() => null) === server.url) await rm4(file, { force: true });
    }
    return { stopped: true };
  }
  if (command === "apply" || command === "undo") {
    const work = () => changeFiles(store, command === "undo", body2.confirm);
    return body2.confirm === void 0 ? work() : store.mutate(work);
  }
  if (command === "wait") return waitForAgent(store, body2.timeout);
  if (command === "reply") return reply(store, body2);
  if (command === "init") return store.init(body2);
  if (command === "cast") return store.castVoice(body2);
  if (command === "language") return store.setLanguage(body2.revision, body2.language);
  if (command === "edit") return store.edit(body2.revision, body2.changes);
  if (command === "discover") return discover(store);
  if (command === "map") return mapScript(store, body2);
  if (command === "renpy") return renpy(store);
  if (command === "scan") return store.inventory();
  const state = dialogueOnly(await store.load());
  if (command === "favorite") return store.favorite(body2);
  if (command === "round") return runRound(opts.api, store, state, body2);
  if (command === "keep") return store.keepAudition(state, body2);
  if (command === "batch") {
    const role = str(body2.role, "role", 256).trim();
    check(
      state.lines.some((l) => l.kind === "voice" && l.role.trim() === role),
      "Unknown voice role."
    );
    const lines = batchLines(state, role).map(({ id, text }) => ({ id, text }));
    return { role, revision: state.revision, voiceId: state.cast.find((m) => m.role === role)?.voiceId ?? null, lines };
  }
  if (command === "check") return store.validate(state);
  if (command === "list") {
    const q = str(body2.query, "query", 256, true).toLowerCase();
    const offset = body2.offset ?? 0, limit = body2.limit ?? 100;
    check(
      typeof offset === "number" && Number.isSafeInteger(offset) && offset >= 0 && typeof limit === "number" && Number.isSafeInteger(limit) && limit > 0 && limit <= 500,
      "Use offset >= 0 and limit 1–500."
    );
    const rows = state.lines.filter(
      (l) => (body2.id === void 0 || l.id === body2.id) && [l.id, l.path, l.role, l.scene, l.text, l.source].join(" ").toLowerCase().includes(q)
    );
    return {
      ...state,
      total: rows.length,
      lines: rows.slice(offset, offset + limit).map((l) => ({ ...l, effectiveVoiceId: voiceFor(state, l) })),
      nextOffset: rows.length > offset + limit ? offset + limit : null
    };
  }
  if (command === "import") return importFile(store, state, body2);
  assertRevision(state, body2.revision);
  if (command === "choose") {
    await store.select(state, str(body2.id, "id", 1024), body2.take === null ? null : str(body2.take, "take", 1024));
    const latest = dialogueOnly(await store.load());
    return { revision: latest.revision, choices: latest.choices };
  }
  check(command === "generate" && opts.api, "Run aniwaffle login to generate speech.");
  return generate(opts.api, store, state, body2);
}
async function runStudio(command, body2, opts) {
  try {
    return await run(command, body2, opts);
  } catch (error) {
    if (error instanceof StudioError) throw error;
    throw new StudioError({
      code: "studio_error",
      message: error instanceof Error ? error.message : "Studio failed.",
      status: 400,
      retryable: false
    });
  }
}

// src/cli.ts
var usage = `Aniwaffle Voice Studio · Node.js 20.3+
node scripts/studio.mjs <command> [--dir GAME] [--json] [--input JSON | --input @FILE] [-f name=value]

start       Open the local editor and return its private URL. Add --no-open for headless use.
serve       Serve in the foreground. Sign in to open the editor. Use --online to require a ready CLI at startup.
            Add --playtest for a reviewed .aniwaffle/playtest.html in a sandboxed frame.
wait        Read a local preview request and verified choices. Optional -f timeout=30
reply       Answer the current request with id, revision and message
status      Get the current local session
stop        Close the session for this project
account     Check sign-in and workspace without starting a login or returning credentials
doctor      Check the optional aniwaffle CLI commands with --help (no login)
discover    Detect engine clues and sample dialogue assets, visuals, scripts and archives
map         Propose lines from Yarn, JSON, CSV or TSV with field mappings and translations
scan        Find likely dialogue clips without writing a manifest
renpy       Extract a proposed plan and warnings from literal Ren'Py scripts
init        Create .aniwaffle/manifest.json from the scan or a version 1 plan
check       Validate recordings and scenes. See sceneReview for missing cue IDs and next steps
list        Read lines and revision. Filter with id, query, offset, limit
language    Switch the project dub using language and revision from list
cast        Set a role default with revision, role, voiceId and optional label. Use null to clear
round       Compare 3–5 voices or readings of one saved line. Preview first. See references/casting.md
favorite    Star a role voice or a line recording with revision and enabled
batch       Preview eligible lines for one role without generating or spending
keep        Reuse a matching audition as a take with revision, id and path
edit        Apply revision + changes[] to mapped script lines
import      Copy one recording using revision, id, file and optional text or label
choose      Select a take by revision, id and take path. Use JSON null to clear
generate    Use revision, id, confirm=true. Inherits casting. Optional voiceId, draftId or audition=true
apply       Preview loose-file replacements. Confirm using -f confirm=HASH
undo        Preview restoration of the last batch. Confirm using -f confirm=HASH

Speech uses the signed-in aniwaffle CLI. Use --org ID to pin a workspace. Generation can use credits.
No game scripts run in Node. No subcommand reads stdin. See SKILL.md for the manifest contract.`;
function openUrl(url) {
  const [cmd, args] = process.platform === "darwin" ? ["open", [url]] : process.platform === "win32" ? ["rundll32.exe", ["url.dll,FileProtocolHandler", url]] : ["xdg-open", [url]];
  const child = spawn(cmd, args, { detached: true, stdio: "ignore" });
  child.on("error", () => {
  }).unref();
}
async function runCli({
  argv,
  env = process.env,
  writeOut = console.log,
  writeErr = console.error
}) {
  const json = argv.includes("--json");
  const result = (data) => writeOut(
    json ? JSON.stringify({ ok: true, data }) : typeof data === "string" ? data : JSON.stringify(data, null, 2)
  );
  try {
    const { positionals, values: v } = parseArgs({
      args: argv,
      allowPositionals: true,
      options: {
        dir: { type: "string" },
        org: { type: "string" },
        origin: { type: "string" },
        input: { type: "string" },
        field: { type: "string", short: "f", multiple: true },
        json: { type: "boolean" },
        offline: { type: "boolean" },
        online: { type: "boolean" },
        playtest: { type: "boolean" },
        "no-open": { type: "boolean" },
        help: { type: "boolean", short: "h" }
      }
    });
    const cmd = positionals[0];
    if (!cmd || cmd === "help" || v.help) {
      result(json ? { usage } : usage);
      return 0;
    }
    check(positionals.length === 1 && studioCommands.includes(cmd), "Unknown command. Run studio.mjs --help.");
    const session2 = cmd === "start" || cmd === "serve";
    check(!session2 || !v.offline, "Studio requires sign-in. Remove --offline to continue.");
    check(!v.playtest || session2, "--playtest requires start or serve.");
    check(!v.online || session2 || cmd === "generate", "Use --online with start or serve.");
    check(!v.offline || !v.online && cmd !== "generate" && cmd !== "doctor", "Conflicting offline options.");
    check(!v["no-open"] || session2, "--no-open requires start or serve.");
    const raw = v.input ?? "{}";
    const body2 = record(JSON.parse(raw.startsWith("@") ? await readFile8(raw.slice(1), "utf8") : raw));
    for (const field of v.field ?? []) {
      const pos = field.indexOf("="), key = field.slice(0, pos), value = field.slice(pos + 1);
      check(
        pos > 0 && !Object.hasOwn(body2, key) && !Object.hasOwn(Object.prototype, key),
        "Expected unique -f name=value."
      );
      try {
        body2[key] = JSON.parse(value);
      } catch {
        body2[key] = value;
      }
    }
    const config = join5(env.HOME || env.USERPROFILE || homedir2(), ".aniwaffle-voice-studio");
    const options = { env: studioEnv(env, config), config, org: v.org, origin: v.origin };
    if (cmd === "account") {
      check(!v.offline, "Account checks require a connection.");
      result(await new StudioAccount(options).request());
      return 0;
    }
    if (cmd === "doctor") {
      result(await capabilities(options.env));
      return 0;
    }
    if (cmd === "generate") check(body2.confirm === true, "Generation can use credits. Confirm first.");
    const paidRound = cmd === "round" && body2.confirm === true && !!v.org;
    check(!v.offline || !paidRound, "Offline rounds can only reuse local audio. Omit --org.");
    const api = v.online || cmd === "generate" || paidRound ? await connect(options.env, v.org, v.origin) : void 0;
    result(
      await runStudio(cmd, body2, {
        dir: v.dir,
        playtest: v.playtest,
        env,
        config,
        account: options,
        api,
        json,
        open: v["no-open"] ? void 0 : openUrl,
        log: writeErr
      })
    );
    return 0;
  } catch (e) {
    const error = e instanceof StudioError ? e : new StudioError({
      code: "invalid_input",
      status: 400,
      retryable: false,
      message: e instanceof Error ? e.message : "Invalid input."
    });
    writeErr(
      json ? JSON.stringify({
        ok: false,
        error: { code: error.code, message: error.message, retryable: error.retryable, requestId: error.requestId }
      }) : error.message
    );
    return error.status === 409 ? 5 : error.status >= 500 ? 1 : 2;
  }
}
if (process.argv[1] && pathToFileURL(await realpath2(process.argv[1])).href === import.meta.url)
  process.exitCode = await runCli({ argv: process.argv.slice(2) });
export {
  runCli
};
