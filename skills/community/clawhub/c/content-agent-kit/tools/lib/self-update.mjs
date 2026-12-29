// Update helpers for a content-agent-kit clone and optional managed skill installs.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";
import { MANIFEST_NAME, installManagedSkills } from "../install-skills.mjs";

function git(repo, args) {
  const result = spawnSync("git", ["-C", repo, ...args], { encoding: "utf8" });
  return { ok: result.status === 0, out: (result.stdout ?? "").trim(), err: (result.stderr ?? "").trim() };
}

export function checkoutStatus(repo, { remote = "origin", branch = "main" } = {}) {
  const root = resolve(repo);
  if (!existsSync(join(root, ".git"))) return { isGit: false, upToDate: true, behind: 0, ahead: 0, dirty: false, message: "Not a Git checkout; skipped git update." };
  const head = git(root, ["rev-parse", "HEAD"]);
  const dirty = git(root, ["status", "--porcelain"]);
  const fetch = git(root, ["fetch", "--prune", remote, branch]);
  if (!fetch.ok) return { isGit: true, upToDate: false, error: `git fetch failed: ${fetch.err || fetch.out}`, head: head.out, dirty: Boolean(dirty.out), behind: 0, ahead: 0 };
  const target = git(root, ["rev-parse", "refs/remotes/" + remote + "/" + branch]);
  if (!head.ok || !target.ok) return { isGit: true, upToDate: false, error: "Cannot resolve local or remote branch", dirty: Boolean(dirty.out), behind: 0, ahead: 0 };
  const behind = Number(git(root, ["rev-list", "--count", "HEAD.." + target.out]).out || "0");
  const ahead = Number(git(root, ["rev-list", "--count", target.out + "..HEAD"]).out || "0");
  return { isGit: true, upToDate: behind === 0, head: head.out, remoteHead: target.out, behind, ahead, dirty: Boolean(dirty.out), branch, remote };
}

export function updateFromOrigin(repo, { remote = "origin", branch = "main", check = false } = {}) {
  const status = checkoutStatus(repo, { remote, branch });
  if (!status.isGit || status.error) return { ...status, checked: check, updated: false };
  const base = { ...status, checked: check, updated: false };
  if (check || status.behind === 0) return base;
  if (status.dirty) throw new Error("Working tree has local changes. Commit or stash them before updating.");
  if (status.ahead > 0) throw new Error(`Local branch is ahead of ${remote}/${branch} by ${status.ahead} commit(s); fast-forward update is not possible.`);
  const pull = git(resolve(repo), ["pull", "--ff-only", remote, branch]);
  if (!pull.ok) throw new Error(`git pull --ff-only failed: ${pull.err || pull.out}`);
  const after = checkoutStatus(repo, { remote, branch });
  return { ...after, prevHead: status.head, head: after.head, checked: check, updated: true };
}

export function updateKit({ repo, installTarget, check = false, force = false } = {}) {
  const gitResult = updateFromOrigin(repo, { check });
  let installResult = null;
  if (installTarget) {
    const target = resolve(installTarget);
    const installed = existsSync(join(target, MANIFEST_NAME));
    if (!installed && check) {
      installResult = { ok: false, mode: "check", target, upToDate: false, differences: ["no managed install found"], changed: false };
    } else {
      installResult = installManagedSkills({ target, source: repo, mode: installed ? "update" : "install", check, force });
    }
  }
  return { ok: true, git: gitResult, install: installResult };
}
