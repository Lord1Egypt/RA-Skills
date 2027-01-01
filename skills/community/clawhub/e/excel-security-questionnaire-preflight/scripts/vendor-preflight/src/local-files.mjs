import fs from "node:fs/promises";
import { constants } from "node:fs";
import path from "node:path";

const MAX_READ_BYTES = 20 * 1024 * 1024;
const SECRET_DIRECTORIES = new Set([
  ".ssh",
  ".aws",
  ".gnupg",
  ".git",
  ".kube",
  ".azure",
  ".docker",
]);
const SECRET_NAME =
  /^(?:\.env(?:\..*)?|\.npmrc|\.netrc|credentials(?:\.(?:json|txt))?|secrets?(?:\.(?:json|txt))?|id_(?:rsa|dsa|ecdsa|ed25519).*|.*\.(?:pem|key|p12|pfx))$/i;
const SUPPORTED_EXTENSIONS = new Set([".xlsx", ".txt"]);

function rejectSecrets(filename) {
  const segments = filename.split(path.sep);
  if (
    segments.some((part) => SECRET_DIRECTORIES.has(part.toLowerCase())) ||
    SECRET_NAME.test(path.basename(filename))
  ) {
    throw new Error("LOCAL_SECRET_PATH_FORBIDDEN");
  }
}

function inside(root, filename) {
  const relative = path.relative(root, filename);
  return (
    relative !== "" &&
    relative !== ".." &&
    !relative.startsWith(`..${path.sep}`) &&
    !path.isAbsolute(relative)
  );
}

/** Read one explicitly selected local file. No environment lookup or fallback root. */
export async function readLocalFile(
  requestedPath,
  {
    allowedRoots,
    extensions = [".xlsx", ".txt"],
    maxBytes = MAX_READ_BYTES,
  } = {},
) {
  if (
    typeof requestedPath !== "string" ||
    !requestedPath.trim() ||
    requestedPath.includes("\0")
  ) {
    throw new Error("LOCAL_PATH_INVALID");
  }
  if (
    !Array.isArray(allowedRoots) ||
    allowedRoots.length === 0 ||
    allowedRoots.some(
      (root) => typeof root !== "string" || !path.isAbsolute(root),
    )
  ) {
    throw new Error("EXPLICIT_ABSOLUTE_ALLOWED_ROOT_REQUIRED");
  }
  if (
    !Array.isArray(extensions) ||
    extensions.length === 0 ||
    extensions.some((ext) => !SUPPORTED_EXTENSIONS.has(ext))
  ) {
    throw new Error("LOCAL_EXTENSION_POLICY_INVALID");
  }
  if (
    !Number.isSafeInteger(maxBytes) ||
    maxBytes < 1 ||
    maxBytes > MAX_READ_BYTES
  ) {
    throw new Error("LOCAL_READ_LIMIT_INVALID");
  }

  const roots = [];
  for (const root of allowedRoots) {
    rejectSecrets(path.resolve(root));
    const realRoot = await fs.realpath(root);
    rejectSecrets(realRoot);
    if (!(await fs.stat(realRoot)).isDirectory())
      throw new Error("LOCAL_ROOT_NOT_DIRECTORY");
    roots.push({ lexical: path.resolve(root), real: realRoot });
  }
  const lexical = path.resolve(roots[0].lexical, requestedPath);
  rejectSecrets(lexical);
  if (
    !roots.some(
      (root) => inside(root.lexical, lexical) || inside(root.real, lexical),
    )
  ) {
    throw new Error("LOCAL_PATH_OUTSIDE_ALLOWED_ROOT");
  }
  if (!extensions.includes(path.extname(lexical).toLowerCase())) {
    throw new Error("LOCAL_FILE_EXTENSION_UNSUPPORTED");
  }
  const linkStat = await fs.lstat(lexical);
  if (linkStat.isSymbolicLink())
    throw new Error("LOCAL_FILE_SYMLINK_FORBIDDEN");
  if (!linkStat.isFile()) throw new Error("LOCAL_PATH_NOT_REGULAR_FILE");
  const real = await fs.realpath(lexical);
  rejectSecrets(real);
  if (!roots.some((root) => inside(root.real, real))) {
    throw new Error("LOCAL_SYMLINK_OUTSIDE_ALLOWED_ROOT");
  }
  if (!extensions.includes(path.extname(real).toLowerCase())) {
    throw new Error("LOCAL_FILE_EXTENSION_UNSUPPORTED");
  }
  const before = await fs.stat(real);
  if (before.size > maxBytes) throw new Error("LOCAL_FILE_TOO_LARGE");
  const handle = await fs.open(
    real,
    constants.O_RDONLY | (constants.O_NOFOLLOW || 0),
  );
  try {
    const opened = await handle.stat();
    if (
      !opened.isFile() ||
      opened.dev !== before.dev ||
      opened.ino !== before.ino
    ) {
      throw new Error("LOCAL_FILE_CHANGED_DURING_OPEN");
    }
    if (opened.size > maxBytes) throw new Error("LOCAL_FILE_TOO_LARGE");
    const after = await fs.realpath(lexical);
    rejectSecrets(after);
    if (after !== real || !roots.some((root) => inside(root.real, after))) {
      throw new Error("LOCAL_PATH_CHANGED_DURING_OPEN");
    }
    const chunks = [];
    let total = 0;
    while (total <= maxBytes) {
      const chunk = Buffer.alloc(Math.min(65536, maxBytes + 1 - total));
      const { bytesRead } = await handle.read(chunk, 0, chunk.length, null);
      if (!bytesRead) break;
      chunks.push(chunk.subarray(0, bytesRead));
      total += bytesRead;
    }
    if (total > maxBytes) throw new Error("LOCAL_FILE_GREW_BEYOND_LIMIT");
    return { bytes: new Uint8Array(Buffer.concat(chunks, total)), path: real };
  } finally {
    await handle.close();
  }
}
