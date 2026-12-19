#!/usr/bin/env node
'use strict';

const crypto = require('node:crypto');
const {
  getJson,
  parseJson,
  postJson,
  readJsonFile,
  writeJsonFile
} = require('./lib/okki-api');
const {
  defaultRawPath,
  nowIso,
  outputBudgetMetadata,
  applyDebugMetadata
} = require('./lib/compact-output');
const {
  clearReplyToPreference,
  loadReplyToPreference,
  normalizeReplyToEmail,
  saveReplyToPreference
} = require('./lib/reply-to-state');

const PLAN_VERSION = '1.0';
const PLAN_TTL_MS = 2 * 60 * 60 * 1000;

function usage() {
  console.error([
    'Usage:',
    '  node scripts/send-email.js reply-to [--set EMAIL | --reset] --compact',
    '  node scripts/send-email.js prepare batch --json \'<payload>\' [--reply-to EMAIL --remember-reply-to] [--plan-file PATH] --compact',
    '  node scripts/send-email.js prepare personalized --file payload.json [--reply-to EMAIL --remember-reply-to] [--plan-file PATH] --compact',
    '  node scripts/send-email.js execute --plan-file PATH [--mapping-file PATH] --compact',
    '  node scripts/send-email.js batch --json \'<payload>\' --compact [--mapping-file PATH] [--debug-metadata]',
    '  node scripts/send-email.js personalized --file payload.json --compact [--debug-metadata]'
  ].join('\n'));
}

function parseArgs(argv) {
  if (argv.length === 0 || argv[0] === '--help' || argv[0] === '-h') {
    usage();
    process.exit(0);
  }

  const action = argv[0];
  const args = {
    action,
    mode: null,
    json: null,
    file: null,
    compact: false,
    mappingFile: null,
    planFile: null,
    replyTo: null,
    setReplyTo: null,
    rememberReplyTo: false,
    reset: false,
    debugMetadata: false
  };
  let index = 1;

  if (action === 'prepare') {
    args.mode = argv[1];
    index = 2;
  } else if (['batch', 'personalized'].includes(action)) {
    args.mode = action;
  } else if (!['reply-to', 'execute'].includes(action)) {
    throw new Error('Action must be reply-to, prepare, execute, batch, or personalized.');
  }

  for (let i = index; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--json') {
      args.json = argv[++i];
    } else if (arg === '--file') {
      args.file = argv[++i];
    } else if (arg === '--compact') {
      args.compact = true;
    } else if (arg === '--mapping-file') {
      args.mappingFile = argv[++i];
    } else if (arg === '--plan-file') {
      args.planFile = argv[++i];
    } else if (arg === '--reply-to') {
      args.replyTo = argv[++i];
    } else if (arg === '--set') {
      args.setReplyTo = argv[++i];
    } else if (arg === '--remember-reply-to') {
      args.rememberReplyTo = true;
    } else if (arg === '--reset') {
      args.reset = true;
    } else if (arg === '--debug-metadata') {
      args.debugMetadata = true;
    } else if (arg === '--help' || arg === '-h') {
      usage();
      process.exit(0);
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }

  validateArgs(args);
  return args;
}

function validateArgs(args) {
  if (args.action === 'reply-to') {
    if (args.setReplyTo && args.reset) throw new Error('Use only one of --set or --reset.');
    return;
  }
  if (args.action === 'execute') {
    if (!args.planFile) throw new Error('execute requires --plan-file.');
    return;
  }
  if (!['batch', 'personalized'].includes(args.mode)) {
    throw new Error('Mode must be batch or personalized.');
  }
  if ((args.json ? 1 : 0) + (args.file ? 1 : 0) !== 1) {
    throw new Error('Provide exactly one of --json or --file.');
  }
  if (args.rememberReplyTo && !args.replyTo) {
    throw new Error('--remember-reply-to requires --reply-to.');
  }
}

function readPayload(args) {
  return args.file ? readJsonFile(args.file) : parseJson(args.json, '--json');
}

function normalizePayload(payload, mode) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    throw new Error('Payload must be a JSON object.');
  }
  const listKey = mode === 'batch' ? 'recipients' : 'emails';
  if (!Array.isArray(payload[listKey]) || payload[listKey].length === 0) {
    throw new Error(`Payload for ${mode} mode must include ${listKey}[].`);
  }
  if (payload[listKey].length > 100) {
    throw new Error(`Payload ${listKey}[] must not exceed 100.`);
  }
  if (payload.reply_to_email) normalizeReplyToEmail(payload.reply_to_email);

  if (mode === 'batch') {
    if (payload.body_format !== undefined && payload.body_format !== 'html') {
      throw new Error('Only HTML email bodies are supported. body_format must be html.');
    }
    return { ...payload, body_format: 'html' };
  }

  return {
    ...payload,
    emails: payload.emails.map((email, index) => {
      if (!email || typeof email !== 'object' || Array.isArray(email)) {
        throw new Error(`Payload emails[${index}] must be an object.`);
      }
      if (email.body_format !== undefined && email.body_format !== 'html') {
        throw new Error(`Only HTML email bodies are supported. emails[${index}].body_format must be html.`);
      }
      return { ...email, body_format: 'html' };
    })
  };
}

async function resolveReplyTo(explicitReplyTo) {
  if (explicitReplyTo) {
    return { email: normalizeReplyToEmail(explicitReplyTo), source: 'user_override' };
  }

  const preference = loadReplyToPreference();
  if (preference.email) {
    return { email: preference.email, source: 'agent_preference', recovered: preference.recovered };
  }

  const response = await getJson('/api/v1/emails/reply-to');
  return {
    email: normalizeReplyToEmail(response && response.reply_to_email),
    source: 'account_email',
    recovered: preference.recovered
  };
}

async function handleReplyTo(args) {
  if (args.reset) clearReplyToPreference();
  if (args.setReplyTo) saveReplyToPreference(args.setReplyTo);
  const resolved = await resolveReplyTo(args.setReplyTo);
  writeOutput({
    reply_to_email: resolved.email,
    source: args.setReplyTo ? 'agent_preference' : resolved.source,
    remembered: Boolean(args.setReplyTo),
    reset: args.reset,
    recovered: Boolean(resolved.recovered)
  });
}

async function prepareSend(args) {
  const payload = normalizePayload(readPayload(args), args.mode);
  const explicitReplyTo = args.replyTo || payload.reply_to_email;
  const resolved = await resolveReplyTo(explicitReplyTo);
  if (args.rememberReplyTo) saveReplyToPreference(resolved.email);

  const preparedPayload = { ...payload, reply_to_email: resolved.email };
  const createdAt = new Date();
  const planPath = args.planFile || defaultRawPath(`email-send-plan-${args.mode}`);
  const plan = {
    version: PLAN_VERSION,
    created_at: createdAt.toISOString(),
    expires_at: new Date(createdAt.getTime() + PLAN_TTL_MS).toISOString(),
    mode: args.mode,
    reply_to_email: resolved.email,
    reply_to_source: args.rememberReplyTo ? 'agent_preference' : resolved.source,
    payload: preparedPayload
  };
  writeJsonFile(planPath, plan);

  const recipientCount = args.mode === 'batch' ? payload.recipients.length : payload.emails.length;
  writeOutput({
    prepared: true,
    requires_confirmation: true,
    mode: args.mode,
    recipient_count: recipientCount,
    reply_to_email: resolved.email,
    reply_to_source: plan.reply_to_source,
    preference_remembered: args.rememberReplyTo,
    content_fingerprint: contentFingerprint(payload, args.mode),
    plan_file: planPath,
    expires_at: plan.expires_at,
    execute_command: `node scripts/send-email.js execute --plan-file '${planPath}' --compact`
  });
}

async function executePlan(args) {
  const plan = readJsonFile(args.planFile);
  if (!plan || plan.version !== PLAN_VERSION || !['batch', 'personalized'].includes(plan.mode)) {
    throw new Error('Invalid email send plan. Prepare a new plan before sending.');
  }
  if (!plan.expires_at || new Date(plan.expires_at).getTime() <= Date.now()) {
    throw new Error('Email send plan has expired. Prepare and confirm a new plan before sending.');
  }
  const payload = normalizePayload(plan.payload, plan.mode);
  const plannedReplyTo = normalizeReplyToEmail(plan.reply_to_email);
  if (normalizeReplyToEmail(payload.reply_to_email) !== plannedReplyTo) {
    throw new Error('Email send plan reply-to is inconsistent. Prepare a new plan before sending.');
  }
  await submit(plan.mode, payload, args);
}

async function directSend(args) {
  const payload = normalizePayload(readPayload(args), args.mode);
  const resolved = await resolveReplyTo(args.replyTo || payload.reply_to_email);
  if (args.rememberReplyTo) saveReplyToPreference(resolved.email);
  await submit(args.mode, { ...payload, reply_to_email: resolved.email }, args);
}

async function submit(mode, payload, args) {
  const endpoint = mode === 'batch'
    ? '/api/v1/emails/send/batch'
    : '/api/v1/emails/send/personalized';
  const response = await postJson(endpoint, payload);
  const mappingPath = args.mappingFile || defaultRawPath(`email-send-${mode}`);
  writeJsonFile(mappingPath, {
    version: '1.1',
    created_at: nowIso(),
    mode,
    request: payload,
    response
  });
  const output = {
    submitted: true,
    mode,
    status: response && response.status ? response.status : 'submitted',
    total: totalSubmitted(response, payload),
    accepted_count: acceptedCount(response, payload),
    rejected_count: rejectedCount(response),
    task_ids: taskIds(response),
    reply_to_email: payload.reply_to_email,
    next_status_command: 'node scripts/email-status.js tasks --json \'{"page":1,"page_size":20}\' --compact',
    mapping_saved: mappingPath
  };
  Object.assign(output, outputBudgetMetadata({
    defaultCap: 20,
    hardCap: 100,
    returned: output.task_ids.length,
    available: output.total
  }));

  if (args.compact) {
    writeOutput(sendEmailNormalOutput(output, args.debugMetadata));
    return;
  }
  writeOutput(response);
}

function contentFingerprint(payload, mode) {
  const contents = mode === 'batch'
    ? [payload.content]
    : payload.emails.map((email) => email.content);
  return crypto.createHash('sha256').update(JSON.stringify(contents)).digest('hex').slice(0, 16);
}

function taskIds(response) {
  if (!response || typeof response !== 'object') return [];
  if (response.task_id) return [response.task_id];
  if (Array.isArray(response.task_ids)) return response.task_ids;
  if (Array.isArray(response.tasks)) {
    return Array.from(new Set(response.tasks.map((task) => task.task_id || task.taskId).filter(Boolean)));
  }
  return [];
}

function totalSubmitted(response, payload) {
  if (response && Number.isFinite(Number(response.total))) return Number(response.total);
  if (Array.isArray(payload.recipients)) return payload.recipients.length;
  if (Array.isArray(payload.emails)) return payload.emails.length;
  return 0;
}

function acceptedCount(response, payload) {
  if (response && Number.isFinite(Number(response.accepted_count))) return Number(response.accepted_count);
  if (response && Number.isFinite(Number(response.acceptedCount))) return Number(response.acceptedCount);
  if (response && Number.isFinite(Number(response.accepted))) return Number(response.accepted);
  return totalSubmitted(response, payload) - rejectedCount(response);
}

function rejectedCount(response) {
  if (response && Number.isFinite(Number(response.rejected_count))) return Number(response.rejected_count);
  if (response && Number.isFinite(Number(response.rejectedCount))) return Number(response.rejectedCount);
  if (response && Number.isFinite(Number(response.rejected))) return Number(response.rejected);
  if (response && Array.isArray(response.rejected_recipients)) return response.rejected_recipients.length;
  if (response && Array.isArray(response.rejectedRecipients)) return response.rejectedRecipients.length;
  return 0;
}

function sendEmailNormalOutput(output, debugMetadata) {
  return applyDebugMetadata(output, [
    'mapping_saved',
    'output_budget'
  ], debugMetadata);
}

function writeOutput(value) {
  process.stdout.write(`${JSON.stringify(value, null, 2)}\n`);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.action === 'reply-to') return handleReplyTo(args);
  if (args.action === 'prepare') return prepareSend(args);
  if (args.action === 'execute') return executePlan(args);
  return directSend(args);
}

main().catch((error) => {
  console.error(error.message);
  usage();
  process.exit(2);
});
