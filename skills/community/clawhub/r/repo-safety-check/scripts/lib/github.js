'use strict';
// Read-only questions to GitHub through the `gh` CLI. Every call is an explicit GET.

const { run, plural, baseEnv } = require('./util');

const GH_BIN = process.env.GH_BIN || 'gh';
const REPO_RE = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\/[A-Za-z0-9._-]{1,100}$/;
const USER_RE = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$/;

/**
 * gh gets the base environment (PATH, HOME, LANG, TMPDIR) plus only what it needs to find its own sign-in:
 * a GitHub token variable if the user set one, its config folder, and on Linux the session bus for the system
 * keyring. This tool never reads these values itself.
 */
const GH_ENV_KEYS = ['GH_TOKEN', 'GITHUB_TOKEN', 'GH_ENTERPRISE_TOKEN', 'GITHUB_ENTERPRISE_TOKEN', 'GH_HOST', 'GH_CONFIG_DIR',
  'XDG_CONFIG_HOME', 'DBUS_SESSION_BUS_ADDRESS'];

function ghEnv() {
  return baseEnv(GH_ENV_KEYS, { GH_PROMPT_DISABLED: '1', GH_NO_UPDATE_NOTIFIER: '1', NO_COLOR: '1', CLICOLOR: '0', GH_PAGER: 'cat', PAGER: 'cat', GIT_TERMINAL_PROMPT: '0', GIT_CONFIG_NOSYSTEM: '1' });
}

/** GET an API path. Returns { ok, status, data, missing }. Never throws. */
function api(apiPath) {
  const r = run(GH_BIN, ['api', '--method', 'GET', '-H', 'Accept: application/vnd.github+json', apiPath], { env: ghEnv(), timeout: 30000 });
  let data = null;
  if (r.stdout && r.stdout.trim()) {
    try { data = JSON.parse(r.stdout); } catch { data = null; }
  }
  if (r.ok) return { ok: true, status: 200, data };
  const m = /\(HTTP (\d{3})\)/.exec(r.stderr);
  return { ok: false, status: m ? Number(m[1]) : 0, data, missing: r.missing };
}

function whoAmI() {
  const r = api('user');
  if (!r.ok || !r.data || !USER_RE.test(String(r.data.login || ''))) return { ok: false, missing: r.missing };
  return { ok: true, login: r.data.login, id: Number(r.data.id) || 0 };
}

function paged(basePath) {
  const all = [];
  for (let page = 1; page <= 30; page++) {
    const r = api(`${basePath}${basePath.includes('?') ? '&' : '?'}per_page=100&page=${page}`);
    if (!r.ok || !Array.isArray(r.data)) return page === 1 ? null : all;
    all.push(...r.data);
    if (r.data.length < 100) break;
  }
  return all;
}

/** Public repositories only: private ones are never requested, so nothing about them reaches this tool. */
function listPublicRepos({ user, includeForks }) {
  const rows = user ? paged(`users/${encodeURIComponent(user)}/repos?type=owner`) : paged('user/repos?visibility=public&affiliation=owner');
  if (!rows) return null;
  return rows
    .filter((r) => r && r.private === false && REPO_RE.test(String(r.full_name || '')))
    .filter((r) => !r.archived && (includeForks || !r.fork))
    .map((r) => r.full_name);
}

/**
 * Public gists only. This asks GitHub for the account's *public* gist list (users/NAME/gists), which never
 * contains secret gists, instead of the signed-in list (gists), which does. The filter below is a second guard.
 */
function listPublicGists(login) {
  if (!USER_RE.test(String(login || ''))) return null;
  const rows = paged(`users/${encodeURIComponent(login)}/gists`);
  if (!rows) return null;
  return rows.filter((g) => g && g.public === true && /^[0-9a-f]{6,64}$/.test(String(g.id || ''))).map((g) => g.id);
}

function repoMeta(repo) {
  const r = api(`repos/${repo}`);
  if (!r.ok || !r.data) return { ok: false, status: r.status, missing: r.missing };
  return { ok: true, data: r.data };
}

function settingsFindings(repo, meta, head) {
  const findings = [];
  const notes = [];
  const settingsUrl = `https://github.com/${repo}/settings/security_analysis`;
  const sa = meta.security_and_analysis;
  if (!sa) {
    notes.push('Could not read the secret-scanning settings (GitHub only shows them to people who administer the repository).');
  } else {
    const scanning = (sa.secret_scanning || {}).status;
    const push = (sa.secret_scanning_push_protection || {}).status;
    if (scanning !== 'enabled') findings.push({
      check: 'settings', severity: 'look',
      title: 'Secret scanning is off, so GitHub will not tell you when a known kind of key is pushed to this repository.',
      where: [settingsUrl],
      fix: `gh api --method PATCH repos/${repo} -f 'security_and_analysis[secret_scanning][status]=enabled'   (or switch it on at the address above; it is free for public repositories)`,
    });
    if (push !== 'enabled') findings.push({
      check: 'settings', severity: 'look',
      title: 'Push protection is off; with it on, GitHub refuses a push that contains a recognised key before it becomes public.',
      where: [settingsUrl],
      fix: `gh api --method PATCH repos/${repo} -f 'security_and_analysis[secret_scanning][status]=enabled' -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'`,
    });
  }

  const alerts = api(`repos/${repo}/vulnerability-alerts`);
  if (!alerts.ok && alerts.status === 404) findings.push({
    check: 'settings', severity: 'tidy',
    title: 'Dependabot alerts are off, so you are not told when a package this project uses gets a known security hole.',
    where: [settingsUrl],
    fix: `gh api --method PUT repos/${repo}/vulnerability-alerts`,
  });
  else if (!alerts.ok) notes.push('Could not tell whether Dependabot alerts are on.');

  const pvr = api(`repos/${repo}/private-vulnerability-reporting`);
  if (pvr.ok && pvr.data && pvr.data.enabled === false) findings.push({
    check: 'settings', severity: 'tidy',
    title: 'Private vulnerability reporting is off, so someone who finds a security problem can only tell you in a public issue.',
    where: [settingsUrl],
    fix: `gh api --method PUT repos/${repo}/private-vulnerability-reporting`,
  });
  else if (!pvr.ok) notes.push('Could not tell whether private vulnerability reporting is on.');

  const hasLicenceFile = [...head.keys()].some((p) => /^(LICEN[CS]E|COPYING|UNLICENSE)(\.[A-Za-z0-9]+)?$/i.test(p));
  if (!meta.license && !hasLicenceFile) findings.push({
    check: 'settings', severity: 'tidy',
    title: 'There is no licence file, so legally nobody may reuse this code even though they can read it.',
    where: [`https://github.com/${repo}`],
    fix: `Add a LICENSE file (pick one at https://choosealicense.com), or on GitHub: Add file > Create new file > name it LICENSE > "Choose a license template".`,
  });

  // hide_secret keeps the secret values out of the response; only the number of alerts is used.
  const secretAlerts = api(`repos/${repo}/secret-scanning/alerts?state=open&per_page=100&hide_secret=true`);
  if (secretAlerts.ok && Array.isArray(secretAlerts.data) && secretAlerts.data.length) {
    const n = secretAlerts.data.length;
    findings.push({
      check: 'settings', severity: 'high',
      title: `GitHub itself has ${n >= 100 ? '100 or more' : n} open secret-scanning ${n === 1 ? 'alert' : 'alerts'} on this repository: it recognised real key formats in what was pushed.`,
      where: [`https://github.com/${repo}/security/secret-scanning`],
      fix: 'Open the address above, rotate each key at its provider, then close the alert as "revoked". Rotating is the fix; deleting the file is not.',
    });
  } else if (!secretAlerts.ok && ![404, 403].includes(secretAlerts.status)) {
    notes.push('Could not read the open secret-scanning alerts.');
  }

  const depAlerts = api(`repos/${repo}/dependabot/alerts?state=open&per_page=100`);
  if (depAlerts.ok && Array.isArray(depAlerts.data) && depAlerts.data.length) {
    const n = depAlerts.data.length;
    const counts = {};
    for (const a of depAlerts.data) {
      const sev = String(((a || {}).security_advisory || {}).severity || 'unknown').replace(/[^a-z]/gi, '').toLowerCase().slice(0, 12);
      counts[sev] = (counts[sev] || 0) + 1;
    }
    const serious = (counts.critical || 0) + (counts.high || 0);
    findings.push({
      check: 'settings', severity: serious ? 'look' : 'tidy',
      title: `${n >= 100 ? '100 or more' : n} open Dependabot ${n === 1 ? 'alert' : 'alerts'}: packages this project uses have known security holes (${Object.entries(counts).map(([k, v]) => `${v} ${k}`).join(', ')}).`,
      where: [`https://github.com/${repo}/security/dependabot`],
      fix: 'Open the address above; most alerts offer an "update" pull request. For Node projects: npm audit fix',
    });
  } else if (!depAlerts.ok && ![404, 403].includes(depAlerts.status)) {
    notes.push('Could not read the open Dependabot alerts.');
  }
  return { findings, notes };
}

function pagesInfo(repo) {
  const r = api(`repos/${repo}/pages`);
  if (!r.ok) return { enabled: false, unknown: r.status !== 404 };
  const d = r.data || {};
  return {
    enabled: true,
    url: typeof d.html_url === 'string' ? d.html_url : '',
    buildType: d.build_type === 'workflow' ? 'workflow' : 'legacy',
    branch: d.source && typeof d.source.branch === 'string' ? d.source.branch : '',
    path: d.source && typeof d.source.path === 'string' ? d.source.path : '/',
  };
}

function identityFinding(history, who) {
  const { maskEmail, isNoReply, capList } = require('./util');
  const rows = [];
  for (const [email, counts] of history.emails) {
    if (isNoReply(email)) continue;
    rows.push({ masked: maskEmail(email), n: Math.max(counts.author, counts.committer) });
  }
  if (!rows.length) return [];
  rows.sort((a, b) => b.n - a.n);
  const address = who && who.id ? `${who.id}+${who.login}@users.noreply.github.com` : 'ID+LOGIN@users.noreply.github.com';
  const hint = who && who.id ? '' : ' (your own address of that form is shown on that page)';
  return [{
    check: 'identity', severity: 'look',
    title: `${plural(rows.length, 'real email address', 'real email addresses')} ${rows.length === 1 ? 'is' : 'are'} stamped on the commits; anyone can read them with "git log".`,
    where: capList(rows.map((r) => `${r.masked} on ${plural(r.n, 'commit')}`), 6),
    fix: `For future commits: tick "Keep my email addresses private" and "Block command line pushes that expose my email" at https://github.com/settings/emails, then run: git config --global user.email "${address}"${hint}. ` +
      'Commits already pushed keep the old address unless history is rewritten (git filter-repo --mailmap), which changes every commit id; for most people, fixing it going forward is enough.',
  }];
}

module.exports = { GH_BIN, GH_ENV_KEYS, ghEnv, REPO_RE, USER_RE, api, whoAmI, listPublicRepos, listPublicGists, repoMeta, settingsFindings, pagesInfo, identityFinding };
