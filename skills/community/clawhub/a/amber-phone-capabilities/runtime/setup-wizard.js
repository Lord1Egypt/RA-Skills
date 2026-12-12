#!/usr/bin/env node
// Amber Voice Assistant — Interactive Setup Wizard
// Usage: npm run setup  (or:  node setup-wizard.js)

import { createInterface } from 'node:readline/promises';
import { stdin, stdout, env } from 'node:process';
import { existsSync, writeFileSync, readFileSync } from 'node:fs';
import { access } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import { runFirstCallCheck } from './first-call-check.js';
import { writePrivateFile } from './write-private-file.js';
import modelConfig from './realtime-models.cjs';
import { Writable } from 'node:stream';
import { randomBytes } from 'node:crypto';
import secrets from './secrets.cjs';
import vaultConfig from './vault-config.cjs';

const { DEFAULT_REALTIME_MODEL, REALTIME_MODELS, normalizeRealtimeModel } = modelConfig;

// ── Colours ──────────────────────────────────────────────────────────
const c = {
  reset: '\x1b[0m',
  bold:  '\x1b[1m',
  dim:   '\x1b[2m',
  green: '\x1b[32m',
  red:   '\x1b[31m',
  yellow:'\x1b[33m',
  cyan:  '\x1b[36m',
  magenta:'\x1b[35m',
};
const ok   = (m) => console.log(`${c.green}  ✓ ${m}${c.reset}`);
const fail = (m) => console.log(`${c.red}  ✗ ${m}${c.reset}`);
const warn = (m) => console.log(`${c.yellow}  ⚠ ${m}${c.reset}`);
const info = (m) => console.log(`${c.cyan}  ℹ ${m}${c.reset}`);
const head = (m) => console.log(`\n${c.bold}${c.magenta}─── ${m} ───${c.reset}\n`);

// ── Helpers ──────────────────────────────────────────────────────────
const __dirname = dirname(fileURLToPath(import.meta.url));
const envPath   = resolve(__dirname, '.env');

let rl;
let muteInput = false;
const terminalOutput = new Writable({ write(chunk, encoding, callback) { if (!muteInput) stdout.write(chunk, encoding); callback(); } });
const ask = async (prompt, defaultVal) => {
  const suffix = defaultVal !== undefined ? ` ${c.dim}(${defaultVal})${c.reset}` : '';
  const isSecret = /Auth Token|API Key|Webhook Secret|Gateway Token/i.test(prompt);
  if (isSecret) stdout.write(`  ${prompt}: `);
  muteInput = isSecret;
  let answer;
  try { answer = (await rl.question(isSecret ? '' : `  ${prompt}${suffix}: `)).trim(); }
  finally { muteInput = false; if (isSecret) stdout.write('\n'); }
  return answer || (defaultVal ?? '');
};

const yesNo = async (prompt, defaultYes = true) => {
  const hint = defaultYes ? 'Y/n' : 'y/N';
  const answer = (await rl.question(`  ${prompt} ${c.dim}[${hint}]${c.reset} `)).trim().toLowerCase();
  if (!answer) return defaultYes;
  return answer.startsWith('y');
};

const spinner = (label) => {
  const frames = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏'];
  let i = 0;
  const id = setInterval(() => {
    stdout.write(`\r  ${c.cyan}${frames[i++ % frames.length]} ${label}${c.reset}`);
  }, 80);
  return { stop: (msg) => { clearInterval(id); stdout.write(`\r${' '.repeat(label.length + 10)}\r`); if (msg) console.log(msg); } };
};

// ── Validators ───────────────────────────────────────────────────────
const isE164 = (v) => /^\+[1-9]\d{6,14}$/.test(v);
const VOICES = ['alloy','echo','fable','onyx','nova','shimmer'];

async function validateTwilio(sid, token) {
  const s = spinner('Validating Twilio credentials…');
  try {
    const res = await fetch(`https://api.twilio.com/2010-04-01/Accounts/${sid}.json`, {
      headers: { Authorization: 'Basic ' + Buffer.from(`${sid}:${token}`).toString('base64') },
    });
    s.stop();
    if (res.ok) { ok('Twilio credentials verified with Twilio over HTTPS'); return true; }
    fail(`Twilio auth failed (HTTP ${res.status})`);
    return false;
  } catch (e) {
    s.stop();
    fail(`Twilio network error: ${e.message}`);
    return false;
  }
}

async function validateOpenAI(key) {
  const s = spinner('Validating OpenAI API key…');
  try {
    const res = await fetch('https://api.openai.com/v1/models', {
      headers: { Authorization: `Bearer ${key}` },
    });
    s.stop();
    if (res.ok) { ok('OpenAI API key verified with OpenAI over HTTPS'); return true; }
    fail(`OpenAI auth failed (HTTP ${res.status})`);
    return false;
  } catch (e) {
    s.stop();
    fail(`OpenAI network error: ${e.message}`);
    return false;
  }
}

async function detectNgrok() {
  const pathDirs = (env.PATH || '').split(':').filter(Boolean);
  for (const dir of pathDirs) {
    try {
      await access(resolve(dir, 'ngrok'));
      return true;
    } catch {}
  }
  return false;
}

async function getActiveNgrokTunnel() {
  try {
    const res = await fetch('http://127.0.0.1:4040/api/tunnels', { signal: AbortSignal.timeout(2000) });
    if (!res.ok) return null;
    const data = await res.json();
    const https = data.tunnels?.find(t => t.proto === 'https');
    return https?.public_url ?? data.tunnels?.[0]?.public_url ?? null;
  } catch { return null; }
}

async function startNgrok(port) {
  info(`Open a second terminal and run: ngrok http ${String(port)}`);
  info('Then paste the HTTPS forwarding URL below.');
  return null;
}

function shellQuote(value) {
  return "'" + String(value).replace(/'/g, "'\\''") + "'";
}

function writeHermesInstallFiles(cfg) {
  const repoRoot = resolve(__dirname, '..');
  const runtimeDir = __dirname;
  const hermesDir = resolve(repoRoot, 'packaging', 'hermes');
  const skillSourcePath = resolve(hermesDir, 'SKILL.md');
  const mcpSourcePath = resolve(hermesDir, 'mcp_servers.yaml');
  const generatedPath = resolve(runtimeDir, 'hermes-install.md');
  const mcpServerPath = resolve(runtimeDir, 'dist', 'mcp-server.js');
  const bridgeUrl = `http://127.0.0.1:${cfg.PORT || '8000'}`;
  const content = `# Amber for Hermes — Generated Install Notes

Generated: ${new Date().toISOString()}

## 1. Install the Hermes skill wrapper

\`\`\`bash
mkdir -p ~/.hermes/skills/amber-phone-agent
cp ${shellQuote(skillSourcePath)} ~/.hermes/skills/amber-phone-agent/SKILL.md
\`\`\`

## 2. Add Amber MCP to Hermes config

Add this block to your Hermes Agent config, then restart Hermes or run \`/reload-mcp\`:

\`\`\`yaml
mcp_servers:
  amber_voice:
    command: "node"
    args:
      - ${JSON.stringify(mcpServerPath)}
    env:
      AMBER_BRIDGE_URL: ${JSON.stringify(bridgeUrl)}
      BRIDGE_API_TOKEN: ""
\`\`\`

## 3. Start Amber

\`\`\`bash
cd ${shellQuote(runtimeDir)}
npm start
\`\`\`

## 4. Verify

- \`curl ${bridgeUrl}/healthz\` should return \`{"ok":true}\`.
- In Hermes, ask: \`Tell me which MCP-backed tools are available right now.\`
- Use \`bridge_health\` before trying real calls.

Static reference files:

- ${skillSourcePath}
- ${mcpSourcePath}
`;
  writeFileSync(generatedPath, content);
  return { generatedPath, skillSourcePath, mcpSourcePath, bridgeUrl };
}

// ── Main ─────────────────────────────────────────────────────────────
async function main() {
  rl = createInterface({ input: stdin, output: terminalOutput, terminal: Boolean(stdin.isTTY) });

  console.log(`
${c.bold}${c.cyan}╔══════════════════════════════════════════════╗
║   ☎️  Amber Voice Assistant — Setup Wizard    ║
╚══════════════════════════════════════════════╝${c.reset}
`);
  info('This wizard will walk you through configuration and generate a .env file.');
  warn('Amber is a sensitive communications system: calls may be handled by AI providers and logged locally.');
  warn('Vault mode stores credentials in your selected manager; runtime/.env keeps non-secret settings and operator contact details. Legacy mode writes credentials there too. Keep local configuration private.');
  info('Credential validation calls only the relevant provider APIs over HTTPS (Twilio/OpenAI) and does not send secrets to Amber or ClawHub.');
  info('Press Enter to accept defaults shown in parentheses.\n');

  const cfg = {};

  // ── Twilio ─────────────────────────────────────────────────────────
  head('Twilio Configuration');
  info('Get credentials at https://console.twilio.com');

  while (true) {
    cfg.TWILIO_ACCOUNT_SID = await ask('Account SID (starts with AC)');
    if (!cfg.TWILIO_ACCOUNT_SID.startsWith('AC') || cfg.TWILIO_ACCOUNT_SID.length < 34) {
      fail('Account SID must start with "AC" and be 34 characters'); continue;
    }
    cfg.TWILIO_AUTH_TOKEN = await ask('Auth Token');
    if (!cfg.TWILIO_AUTH_TOKEN) { fail('Auth Token is required'); continue; }
    if (await validateTwilio(cfg.TWILIO_ACCOUNT_SID, cfg.TWILIO_AUTH_TOKEN)) break;
    if (!(await yesNo('Try again?'))) break;
  }

  while (true) {
    cfg.TWILIO_CALLER_ID = await ask('Twilio phone number (E.164, e.g. +15555551234)');
    if (isE164(cfg.TWILIO_CALLER_ID)) { ok('Phone number format valid'); break; }
    fail('Must be E.164 format: +<country><number>');
  }

  // ── OpenAI ─────────────────────────────────────────────────────────
  head('OpenAI Configuration');
  info('Get your API key at https://platform.openai.com/api-keys');

  while (true) {
    cfg.OPENAI_API_KEY = await ask('API Key (starts with sk-)');
    if (!cfg.OPENAI_API_KEY.startsWith('sk-')) { fail('API key should start with "sk-"'); continue; }
    if (await validateOpenAI(cfg.OPENAI_API_KEY)) break;
    if (!(await yesNo('Try again?'))) break;
  }

  while (true) {
    cfg.OPENAI_PROJECT_ID = await ask('Project ID (starts with proj_)');
    if (!cfg.OPENAI_PROJECT_ID) {
      warn('Project ID is required');
      continue;
    }
    if (!cfg.OPENAI_PROJECT_ID.startsWith('proj_')) {
      warn('Project ID usually starts with "proj_" — using as-is');
    }
    break;
  }

  while (true) {
    cfg.OPENAI_WEBHOOK_SECRET = await ask('Webhook Secret (starts with whsec_)');
    if (!cfg.OPENAI_WEBHOOK_SECRET) {
      warn('Webhook Secret is required');
      continue;
    }
    if (!cfg.OPENAI_WEBHOOK_SECRET.startsWith('whsec_')) {
      warn('Webhook secret usually starts with "whsec_" — using as-is');
    }
    break;
  }

  while (true) {
    cfg.OPENAI_VOICE = (await ask('Voice', 'alloy')).toLowerCase();
    if (VOICES.includes(cfg.OPENAI_VOICE)) { ok(`Voice: ${cfg.OPENAI_VOICE}`); break; }
    fail(`Must be one of: ${VOICES.join(', ')}`);
  }

  while (true) {
    cfg.AMBER_REALTIME_MODEL = normalizeRealtimeModel((await ask('Default realtime model', DEFAULT_REALTIME_MODEL)).toLowerCase());
    if (REALTIME_MODELS.includes(cfg.AMBER_REALTIME_MODEL)) {
      ok(`Default realtime model: ${cfg.AMBER_REALTIME_MODEL}`);
      break;
    }
    fail(`Must be one of: ${REALTIME_MODELS.join(', ')}`);
  }

  // ── Server ─────────────────────────────────────────────────────────
  head('Server Configuration');

  cfg.PORT = await ask('Port', '8000');

  // ngrok detection
  const ngrokInstalled = await detectNgrok();
  let publicUrl = null;

  if (ngrokInstalled) {
    ok('ngrok binary detected locally');
    const tunnel = await getActiveNgrokTunnel();
    if (tunnel) {
      ok(`Active local ngrok tunnel detected: ${tunnel}`);
      if (await yesNo(`Use ${tunnel} as PUBLIC_BASE_URL?`)) publicUrl = tunnel;
    } else {
      info('No active ngrok tunnel found.');
      if (await yesNo(`Show ngrok command for port ${cfg.PORT}?`)) {
        await startNgrok(cfg.PORT);
      }
    }
  } else {
    info('ngrok not detected. You\'ll need a public URL for webhooks.');
  }

  if (!publicUrl) {
    cfg.PUBLIC_BASE_URL = await ask('Public base URL (e.g. https://your-domain.com)');
  } else {
    cfg.PUBLIC_BASE_URL = publicUrl;
  }

  head('Outbound Calls (optional)');
  info('Outbound calling is enabled by default for the full Amber experience. You can disable it later.');
  cfg.AMBER_ENABLE_OUTBOUND_CALLS = await yesNo('Enable outbound calling?', true) ? 'true' : 'false';

  // ── CRM / Caller Memory ───────────────────────────────────────────
  head('CRM Caller Memory (optional)');
  info('CRM lets Amber recognize known callers by phone number and keep local interaction history.');
  warn('Twilio and OpenAI Realtime process call audio. Local call transcripts and summaries can contain personal information.');
  warn('CRM stores caller/contact records locally. Enable it only with appropriate caller notice, consent, retention, and review practices.');
  cfg.AMBER_CRM_ENABLED = await yesNo('Enable local CRM caller memory?', false) ? 'true' : 'false';
  if (cfg.AMBER_CRM_ENABLED === 'true') {
    warn('Transcript enrichment can write AI-extracted caller details into CRM after calls. Leave it off unless you really want that workflow.');
    cfg.AMBER_CRM_TRANSCRIPT_ENRICHMENT = await yesNo('Enable post-call CRM transcript enrichment?', false) ? 'true' : 'false';
  }

  // ── Agent Platform Integration ───────────────────────────────────
  head('Agent Platform Integration');
  info("Amber's phone runtime is platform-agnostic. This only changes the agent-facing setup notes.");
  info('Supported targets: openclaw, hermes, mcp, none');

  while (true) {
    cfg.AMBER_AGENT_PLATFORM = (await ask('Target agent platform', 'openclaw')).toLowerCase();
    if (['openclaw', 'hermes', 'mcp', 'none'].includes(cfg.AMBER_AGENT_PLATFORM)) break;
    fail('Choose one of: openclaw, hermes, mcp, none');
  }

  if (cfg.AMBER_AGENT_PLATFORM === 'openclaw') {
    info('If you have an OpenClaw gateway, the assistant can consult it during calls.');
    if (await yesNo('Configure OpenClaw integration?', false)) {
      cfg.OPENCLAW_GATEWAY_URL = await ask('Gateway URL', 'http://127.0.0.1:18789');
      cfg.OPENCLAW_GATEWAY_TOKEN = await ask('Gateway Token', '');
    }
  } else if (cfg.AMBER_AGENT_PLATFORM === 'hermes') {
    info("Hermes integration uses Amber's MCP server plus a Hermes AgentSkill wrapper.");
    info('The wizard will generate runtime/hermes-install.md with exact paths for this machine.');
  } else if (cfg.AMBER_AGENT_PLATFORM === 'mcp') {
    info('Generic MCP mode uses runtime/dist/mcp-server.js from any MCP-compatible client.');
  }

  // ── Optional: Personalization ──────────────────────────────────────
  head('Personalization (optional)');

  if (await yesNo('Customize assistant identity?', false)) {
    cfg.ASSISTANT_NAME = await ask('Assistant name', 'Amber');
    cfg.OPERATOR_NAME  = await ask('Operator name (person being assisted)', '');
    cfg.OPERATOR_PHONE = await ask('Operator phone (E.164)', '');
    if (cfg.OPERATOR_PHONE && !isE164(cfg.OPERATOR_PHONE)) warn('Not a valid E.164 number');
    cfg.OPERATOR_EMAIL = await ask('Operator email', '');
    cfg.ORG_NAME       = await ask('Organization name', '');
    cfg.DEFAULT_CALENDAR = await ask('Default calendar name', '');
  }

  // ── Optional: Call Screening ───────────────────────────────────────
  head('Call Screening (optional)');

  if (await yesNo('Configure GenZ-style call screening numbers?', false)) {
    cfg.GENZ_CALLER_NUMBERS = await ask('Comma-separated E.164 numbers', '');
  }

  // ── Generate .env ──────────────────────────────────────────────────
  head('Credential storage');
  info('Secrets will be saved in your vault, with non-secret configuration in .env.');
  const backend = (await ask('Vault backend: keychain or 1password', process.platform === 'darwin' ? 'keychain' : '1password')).toLowerCase();
  const vaultName = backend === '1password' ? await ask('1Password vault name or ID') : undefined;
  cfg.BRIDGE_API_TOKEN = randomBytes(32).toString('hex');
  if (existsSync(resolve(__dirname, 'secrets.json')) || existsSync(envPath)) throw new Error('Existing installation: use migrate-secrets.js instead of replacing its configuration.');

  if (existsSync(envPath)) {
    warn(`Existing .env will be replaced without creating a plaintext backup. Rotate credentials if any prior backup was exposed.`);
  }

  const lines = [
    '# Amber Voice Assistant - Generated by setup wizard',
    `# ${new Date().toISOString()}`,
    '',
    '# === Telephony Provider ===',
    'VOICE_PROVIDER=twilio',
    '',
    '# === Twilio ===',
    `TWILIO_ACCOUNT_SID=${cfg.TWILIO_ACCOUNT_SID}`,
    `TWILIO_AUTH_TOKEN=${cfg.TWILIO_AUTH_TOKEN}`,
    `TWILIO_CALLER_ID=${cfg.TWILIO_CALLER_ID}`,
    '',
    '# === OpenAI ===',
    `OPENAI_API_KEY=${cfg.OPENAI_API_KEY}`,
    `OPENAI_PROJECT_ID=${cfg.OPENAI_PROJECT_ID || ''}`,
    `OPENAI_WEBHOOK_SECRET=${cfg.OPENAI_WEBHOOK_SECRET || ''}`,
    `OPENAI_VOICE=${cfg.OPENAI_VOICE}`,
    `AMBER_REALTIME_MODEL=${cfg.AMBER_REALTIME_MODEL}`,
    'AMBER_REALTIME_VAD_THRESHOLD=0.5',
    'AMBER_REALTIME_VAD_PREFIX_PADDING_MS=500',
    'AMBER_REALTIME_VAD_SILENCE_DURATION_MS=650',
    '',
    '# === Server ===',
    `PORT=${cfg.PORT}`,
    `PUBLIC_BASE_URL=${cfg.PUBLIC_BASE_URL}`,
    '',
    '# === Agent Platform ===',
    `AMBER_AGENT_PLATFORM=${cfg.AMBER_AGENT_PLATFORM || 'openclaw'}`,
    '',
    '# === Safety ===',
    '# Outbound calling defaults to enabled. Set false to disable the outbound call endpoint.',
    `AMBER_ENABLE_OUTBOUND_CALLS=${cfg.AMBER_ENABLE_OUTBOUND_CALLS}`,
    '',
    '# === CRM / Caller Memory ===',
    '# Local caller memory is opt-in. Enable only with caller notice/consent and retention controls.',
    `AMBER_CRM_ENABLED=${cfg.AMBER_CRM_ENABLED}`,
    `AMBER_CRM_TRANSCRIPT_ENRICHMENT=${cfg.AMBER_CRM_TRANSCRIPT_ENRICHMENT || 'false'}`,
  ];

  if (cfg.OPENCLAW_GATEWAY_URL) {
    lines.push('', '# === OpenClaw Gateway ===',
      `OPENCLAW_GATEWAY_URL=${cfg.OPENCLAW_GATEWAY_URL}`,
      `OPENCLAW_GATEWAY_TOKEN=${cfg.OPENCLAW_GATEWAY_TOKEN || ''}`);
  }

  if (cfg.ASSISTANT_NAME || cfg.OPERATOR_NAME) {
    lines.push('', '# === Personalization ===');
    for (const k of ['ASSISTANT_NAME','OPERATOR_NAME','OPERATOR_PHONE','OPERATOR_EMAIL','ORG_NAME','DEFAULT_CALENDAR']) {
      if (cfg[k]) lines.push(`${k}=${cfg[k]}`);
    }
  }

  if (cfg.GENZ_CALLER_NUMBERS) {
    lines.push('', '# === Call Screening ===', `GENZ_CALLER_NUMBERS=${cfg.GENZ_CALLER_NUMBERS}`);
  }

  lines.push('');
  const references = vaultConfig.createReferences(cfg, backend, vaultName);
  const nonsecretLines = lines.filter(line => !secrets.SECRET_NAMES.some(name => line.startsWith(name + '=')));
  vaultConfig.persist(__dirname, nonsecretLines.join('\n'), references);
  ok('Vault credentials verified; non-secret .env and reference file saved.');

  let hermesInstall = null;
  if (cfg.AMBER_AGENT_PLATFORM === 'hermes') {
    hermesInstall = writeHermesInstallFiles(cfg);
    ok(`Hermes install notes written to ${hermesInstall.generatedPath}`);
  }

  // ── Post-setup ─────────────────────────────────────────────────────
  head('Post-Setup');
  info('Configuration is complete. To keep this wizard safe and transparent, it does not run install/build commands itself.');
  info('Run these commands next from the runtime directory:');
  info('  npm install');
  if (cfg.AMBER_CRM_ENABLED === 'true') {
    info('  cd ../amber-skills/crm && npm install   # required for CRM caller memory');
    info('  cd ../../runtime');
  }
  info('  npm run build');
  if (cfg.AMBER_CRM_ENABLED !== 'true') {
    info('CRM caller memory is off. To enable it later, set AMBER_CRM_ENABLED=true and install amber-skills/crm dependencies.');
  }

  if (process.platform === 'darwin') {
    head('Native Tools (macOS)');
    info('Amber can use native macOS helpers for Calendar and Contacts access.');
    info('If you need Calendar support, compile the helper after setup:');
    info('  mkdir -p ../tools');
    info('  swiftc src/ical-query.swift -o ../tools/ical-query -framework EventKit -O');
    info('Then trigger the macOS permission dialog with:');
    info('  ../tools/ical-query today');
  }

  head('Claude Desktop / Cowork Plugin (optional)');
  let isCowork = false;
  if (await yesNo('Are you setting up for Claude Desktop / Cowork?', false)) {
    isCowork = true;
    info('To sync Apple Contacts after setup, run:');
    info('  npm run sync-contacts');
    info('The cache stays local at runtime/contacts-cache.json.');
  }

  // ── Summary ────────────────────────────────────────────────────────
  head('First Call Setup');

  const publicBaseUrl = cfg.PUBLIC_BASE_URL.replace(/\/+$/, '');
  const webhookUrl = `${publicBaseUrl}/twilio/inbound`;
  const hasNativeTools = process.platform === 'darwin' &&
    existsSync(resolve(__dirname, '..', 'tools', 'ical-query'));
  const hasContactsCache = isCowork && existsSync(resolve(__dirname, 'contacts-cache.json'));
  const hermesNotes = cfg.AMBER_AGENT_PLATFORM === 'hermes' && hermesInstall ? `
  ${hasNativeTools || hasContactsCache ? '6' : '4'}. ${c.cyan}Hermes Agent integration:${c.reset}
     Install notes generated at:
     ${c.bold}${hermesInstall.generatedPath}${c.reset}
     Copy the skill wrapper to ~/.hermes/skills/amber-phone-agent/ and add the MCP config snippet.
` : '';

  console.log(`
${c.bold}Next steps:${c.reset}

  1. ${c.cyan}Configure Twilio webhook:${c.reset}
     Go to ${c.bold}https://console.twilio.com${c.reset} → Phone Numbers → ${cfg.TWILIO_CALLER_ID}
     Set Voice webhook (HTTP POST) to:
     ${c.green}${c.bold}${webhookUrl}${c.reset}
     In your OpenAI project, set the Realtime incoming call webhook to:
     ${c.green}${c.bold}${publicBaseUrl}/openai/webhook${c.reset}

  2. ${c.cyan}Start the bridge in another terminal:${c.reset}
     ${c.bold}npm start${c.reset}

  3. ${c.cyan}Check readiness before dialing:${c.reset}
     The check verifies the running bridge, public URL, and webhook signatures.
${hasNativeTools ? `
  4. ${c.cyan}Calendar access:${c.reset}
     ical-query compiled and configured.
     If permission was denied, grant it in:
     ${c.bold}System Settings → Privacy & Security → Calendar${c.reset}
` : ''}${hasContactsCache ? `
  ${hasNativeTools ? '5' : '4'}. ${c.cyan}Contacts:${c.reset}
     Apple Contacts synced to local cache.
     To refresh: ${c.bold}npm run sync-contacts${c.reset}
` : ''}${hermesNotes}
${c.dim}Config saved to: ${envPath}${c.reset}
`);

  const choice = await ask('Press Enter when the bridge and tunnel are up, or type later to skip');
  if (choice.toLowerCase() === 'later') {
    info('When you are ready, run npm run setup -- --check.');
  } else if (await runFirstCallCheck()) {
    info(`Call ${cfg.TWILIO_CALLER_ID} to hear Amber answer.`);
  } else {
    process.exitCode = 1;
  }
  rl.close();
}

const run = process.argv.includes('--check')
  ? async () => { if (!(await runFirstCallCheck())) process.exitCode = 1; }
  : main;

run().catch((err) => {
  if (err.code === 'ERR_USE_AFTER_CLOSE' || err.message?.includes('readline was closed')) {
    // user hit Ctrl+C
    console.log(`\n${c.yellow}Setup cancelled.${c.reset}`);
  } else {
    console.error(`\n${c.red}Setup error: ${err.message}${c.reset}`);
  }
  process.exit(1);
});
