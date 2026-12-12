'use strict';
// Secret scanning with gitleaks (https://github.com/gitleaks/gitleaks) when it is installed.
// The report is read from a pipe, reduced to rule / file / line / date / a short hint, and the values are dropped.

const { run, secretHint, looksLikePlaceholder, fingerprint, safeText, capList } = require('./util');
const { gitEnv } = require('./git');
const { secretFinding } = require('./content');

const GITLEAKS_BIN = process.env.GITLEAKS_BIN || 'gitleaks';

const RULE_NAMES = {
  'aws-access-token': 'AWS access key',
  'github-pat': 'GitHub personal access token',
  'github-fine-grained-pat': 'GitHub fine-grained token',
  'github-oauth': 'GitHub OAuth token',
  'github-app-token': 'GitHub app token',
  'private-key': 'private key',
  'generic-api-key': 'generic API key or password',
  'slack-bot-token': 'Slack bot token',
  'slack-user-token': 'Slack user token',
  'slack-webhook-url': 'Slack webhook address',
  'stripe-access-token': 'Stripe key',
  'gcp-api-key': 'Google API key',
  'openai-api-key': 'OpenAI API key',
  'anthropic-api-key': 'Anthropic API key',
  'cloudflare-api-key': 'Cloudflare API key',
  'npm-access-token': 'npm access token',
  'jwt': 'JSON web token',
  'telegram-bot-api-token': 'Telegram bot token',
  'discord-bot-token': 'Discord bot token',
  'sendgrid-api-token': 'SendGrid key',
  'twilio-api-key': 'Twilio key',
};

function ruleName(id) {
  const clean = String(id || 'unknown').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 60);
  return RULE_NAMES[clean] || clean.replace(/[-_]+/g, ' ');
}

function gitleaksVersion() {
  if (process.env.REPO_SAFETY_CHECK_NO_GITLEAKS === '1') return null;
  const r = run(GITLEAKS_BIN, ['version'], { timeout: 15000 });
  if (!r.ok) return null;
  return r.stdout.trim().split(/\s+/)[0].replace(/[^0-9A-Za-z.+-]/g, '').slice(0, 20) || 'unknown';
}

/**
 * Returns { ok, groups } where each group is one distinct secret. `known` keeps the raw values in memory
 * only long enough to check whether each is still in the current files; it is never printed or stored.
 */
function runGitleaks(gitDir, scratchDir) {
  const r = run(GITLEAKS_BIN, [
    'git', '--no-banner', '--no-color', '--log-level', 'error', '--report-format', 'json', '--report-path', '-',
    '--exit-code', '0', '--log-opts=--all', '--max-target-megabytes', '10', '--timeout', '900',
    '--gitleaks-ignore-path', scratchDir, gitDir,
  ], { env: gitEnv(), cwd: scratchDir, timeout: 960000 });
  if (!r.ok) return { ok: false, groups: [], known: [] };
  let rows;
  try {
    rows = JSON.parse(r.stdout || '[]');
  } catch {
    return { ok: false, groups: [], known: [] };
  }
  if (!Array.isArray(rows)) return { ok: false, groups: [], known: [] };
  const groups = new Map();
  for (const row of rows) {
    const secret = String(row.Secret || row.Match || '');
    const fp = fingerprint(secret);
    const key = `${row.RuleID}:${fp}`;
    let g = groups.get(key);
    if (!g) {
      groups.set(key, (g = {
        fp, secret, rule: String(row.RuleID || ''), hint: secretHint(secret), placeholder: looksLikePlaceholder(secret),
        places: new Map(), commits: new Set(), first: '',
      }));
      if (g.rule === 'private-key') { g.hint = 'a private key block'; g.placeholder = false; }
    }
    const date = typeof row.Date === 'string' ? row.Date : '';
    if (date && (!g.first || date < g.first)) g.first = date;
    g.commits.add(String(row.Commit || ''));
    const placeKey = `${row.File}:${row.StartLine}`;
    if (!g.places.has(placeKey)) g.places.set(placeKey, `${safeText(row.File, 120)}:${Number(row.StartLine) || 0}${date ? ` (committed ${date.slice(0, 10)})` : ''}`);
  }
  const list = [...groups.values()];
  return { ok: true, groups: list, known: list.map((g) => ({ fp: g.fp, secret: g.secret })) };
}

function gitleaksFindings(result, acc, repo, version) {
  return result.groups.map((g) => secretFinding({
    ruleName: ruleName(g.rule),
    generic: g.rule === 'generic-api-key',
    placeholder: g.placeholder,
    hint: g.hint,
    where: capList([...g.places.values()], 4),
    first: g.first,
    inHead: g.secret.length >= 8 ? acc.knownSecretInHead.has(g.fp) : undefined,
    repo,
    engine: `gitleaks ${version}`,
    count: g.commits.size,
  }));
}

module.exports = { gitleaksVersion, runGitleaks, gitleaksFindings, ruleName };
