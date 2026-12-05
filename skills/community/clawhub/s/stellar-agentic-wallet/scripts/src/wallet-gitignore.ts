import * as fs from "node:fs";
import * as path from "node:path";
import { spawnSync } from "node:child_process";
import type { SecretSource } from "./secret.js";

/**
 * Walk up from `startDir` looking for a `.git` directory. Returns the
 * repo root or null if none found before the filesystem root.
 */
function findGitRoot(startDir: string): string | null {
  let dir = path.resolve(startDir);
  while (true) {
    if (fs.existsSync(path.join(dir, ".git"))) return dir;
    const parent = path.dirname(dir);
    if (parent === dir) return null;
    dir = parent;
  }
}

// Git applies nested ignore files, negations and the index. A tracked file never
// passes this check, even if a matching ignore rule was added afterward.
function isIgnored(filePath: string, repoRoot: string): boolean {
  const result = spawnSync("git", ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
    "-C", repoRoot, "check-ignore", "-q", "--", path.relative(repoRoot, filePath)],
    { stdio: "ignore", env: { PATH: process.env.PATH, GIT_CONFIG_NOSYSTEM: "1", GIT_CONFIG_GLOBAL: "/dev/null" } });
  return result.status === 0;
}

export interface GitignoreStatus {
  inRepo: boolean;
  repoRoot: string | null;
  unignored: string[];
}

export function auditGitignore(secretSource: SecretSource): GitignoreStatus {
  const candidates = [
    secretSource.path,
    path.join(path.dirname(secretSource.path), ".stellar-secret"),
    path.join(path.dirname(secretSource.path), ".env"),
    path.join(path.dirname(secretSource.path), ".env.prod"),
  ].filter((p, i, arr) => arr.indexOf(p) === i && fs.existsSync(p));

  const repoRoot = candidates.length > 0 ? findGitRoot(path.dirname(candidates[0])) : null;
  if (!repoRoot) {
    return { inRepo: false, repoRoot: null, unignored: [] };
  }
  const unignored = candidates.filter((c) => !isIgnored(c, repoRoot));
  return { inRepo: true, repoRoot, unignored };
}
