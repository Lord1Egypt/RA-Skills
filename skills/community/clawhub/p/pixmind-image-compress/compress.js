import { readFile, writeFile, mkdir, readdir, stat } from "node:fs/promises";
import { join, basename, extname, resolve, dirname, relative } from "node:path";
import { parseArgs } from "node:util";
import { homedir } from "node:os";
import { compressImage } from "./pixmind-client.js";

const presets = {
  web: { quality: 75, format: "webp" },
  wechat: { quality: 65, format: "jpg" },
  email: { quality: 55, format: "jpg" },
  quality: { quality: 95 },
  thumbnail: { quality: 60, format: "webp" },
};
const formats = ["webp", "jpg", "png", "avif", "heif", "tpg"];
const inputs = [...formats, "jpeg", "gif", "bmp", "heic"];
const extension = (file) => extname(file).slice(1).toLowerCase();

async function collect(dir, recursive, output) {
  const files = [];
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory() && recursive && path !== output)
      files.push(...(await collect(path, true, output)));
    else if (entry.isFile() && inputs.includes(extension(path))) files.push(path);
  }
  return files;
}

async function save(dir, name, format, bytes) {
  if (!bytes.length) throw Error("Empty image response");
  await mkdir(dir, { recursive: true });
  const stem = basename(name, extname(name)) || "image";
  // 独占创建避免同名文件在检查与写入之间被另一任务覆盖。
  for (let i = 0; ; i++) {
    const suffix = i ? "_" + String(i).padStart(3, "0") : "";
    const target = join(dir, stem + suffix + "." + format);
    try {
      await writeFile(target, bytes, { flag: "wx" });
      return target;
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
    }
  }
}

async function processOne(input, remote, settings, dir) {
  const name = remote ? basename(new URL(input).pathname) : basename(input);
  const ext = extension(name);
  const body = { ...settings };
  if (remote) body.imageUrl = input;
  else {
    if (!inputs.includes(ext)) throw Error("Unsupported image extension");
    const info = await stat(input);
    if (!info.isFile() || !info.size || info.size > 20 * 1024 * 1024)
      throw Error("Use a nonempty image up to 20 MiB");
    body.imageBase64 =
      "data:image/" +
      (ext === "jpg" ? "jpeg" : ext) +
      ";base64," +
      (await readFile(input, "base64"));
  }
  const result = await compressImage(body);
  let bytes;
  if (result.base64) {
    const data = result.base64.replace(/^data:image\/[\w.+-]+;base64,/, "");
    if (!/^[A-Za-z0-9+/]+={0,2}$/.test(data)) throw Error("Invalid image data");
    bytes = Buffer.from(data, "base64");
  } else if (result.compressedUrl) {
    const url = new URL(result.compressedUrl);
    if (url.protocol !== "https:" || url.username || url.password)
      throw Error("Invalid download URL");
    // 下载链路不附加 API 凭据，失败页不能当成图片写盘。
    const response = await fetch(url, { signal: AbortSignal.timeout(120000) });
    if (
      !response.ok ||
      /^(text\/|application\/json)/i.test(response.headers.get("content-type") || "")
    )
      throw Error("Image download failed: HTTP " + response.status);
    bytes = Buffer.from(await response.arrayBuffer());
  } else throw Error("No compressed image returned");
  const format =
    body.format ||
    (inputs.includes(result.format) ? result.format : inputs.includes(ext) ? ext : "jpg");
  const path = await save(dir, name, format, bytes);
  const original = Number(result.originalSize);
  console.log(
    JSON.stringify({
      path,
      originalSize: original,
      compressedSize: bytes.length,
      savingsPercent:
        original > 0 ? Number(((1 - bytes.length / original) * 100).toFixed(1)) : null,
    }),
  );
}

async function main() {
  const str = (short) => (short ? { type: "string", short } : { type: "string" });
  const { values: a } = parseArgs({
    options: {
      url: str("u"),
      file: str("f"),
      dir: str("d"),
      format: str(),
      quality: str("q"),
      width: str("w"),
      height: str(),
      preset: str("p"),
      output: str("o"),
      mode: str(),
      recursive: { type: "boolean", short: "r" },
      help: { type: "boolean", short: "h" },
    },
  });
  if (a.help || process.argv.length === 2) {
    console.log(
      "node compress.js (--file <path> | --dir <path> | --url <url>) [--preset web|wechat|email|quality|thumbnail] [--format webp|jpg|png|avif|heif|tpg] [--quality 1-100] [--width px] [--height px] [--output dir] [--recursive] [--mode url|base64]",
    );
    return;
  }
  if ([a.url, a.file, a.dir].filter(Boolean).length !== 1)
    throw Error("Choose exactly one image source");
  if (a.url && !/^https?:\/\//i.test(a.url)) throw Error("Expected HTTP(S) URL");
  if (a.preset !== undefined && !Object.hasOwn(presets, a.preset)) throw Error("Unknown preset");
  if (a.format !== undefined && !formats.includes(a.format)) throw Error("Invalid output format");
  if (a.mode !== undefined && !["base64", "url"].includes(a.mode)) throw Error("Invalid mode");
  const settings = { ...presets[a.preset], mode: a.mode };
  if (a.format) settings.format = a.format;
  for (const name of ["quality", "width", "height"]) {
    if (a[name] === undefined) continue;
    const n = Number(a[name]);
    if (!Number.isSafeInteger(n) || n < 1 || (name === "quality" && n > 100))
      throw Error("Invalid " + name);
    settings[name] = n;
  }
  const output = resolve(
    a.output ||
      join(homedir(), "Downloads", "compressed-images", new Date().toISOString().slice(0, 10)),
  );
  const files = a.dir
    ? await collect(resolve(a.dir), a.recursive, output)
    : [a.url || resolve(a.file)];
  if (!files.length) throw Error("No supported images");
  let failed = 0;
  for (const input of files) {
    try {
      const dir = a.dir ? join(output, relative(resolve(a.dir), dirname(input))) : output;
      await processOne(input, Boolean(a.url), settings, dir);
    } catch (error) {
      failed++;
      console.error(a.url ? "Remote image" : basename(input), error.message);
      if ([401, 402, 403, 429].includes(error.status)) break;
    }
  }
  if (failed)
    throw Error(
      "Batch incomplete. Failed inputs: " + failed + ". Check saved results before retrying.",
    );
}
main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
