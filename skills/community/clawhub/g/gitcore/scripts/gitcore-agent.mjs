#!/usr/bin/env node
/**
 * Zero-dependency CLI helper for the `gitcore` Agent Skill.
 * Usage:
 *   GITCORE_TOKEN=gitcore_pat_... node gitcore-agent.mjs create-repo --name demo-repo
 *   GITCORE_TOKEN=gitcore_pat_... node gitcore-agent.mjs push-stacked-pr --owner acme --repo demo-repo --head stack/1 --title "feat: init" --file src/index.js="export const ok = true;"
 *   GITCORE_TOKEN=gitcore_pat_... node gitcore-agent.mjs get-sarif --owner acme --repo demo-repo --pr 1
 *   GITCORE_TOKEN=gitcore_pat_... node gitcore-agent.mjs attest --owner acme --repo demo-repo --pr 1 --agent swe-1 --model gemini-2.5-pro
 *   GITCORE_TOKEN=gitcore_pat_... node gitcore-agent.mjs enqueue --owner acme --repo demo-repo --pr 1 --strategy squash
 */

const baseUrl = String(process.env.GITCORE_URL || 'https://gitcore.net').replace(/\/+$/, '');
const token = String(process.env.GITCORE_TOKEN || '').trim();

function parseArgs(argv) {
  const [cmd, ...rest] = argv;
  const flags = { files: [] };
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (a === '--file' && rest[i + 1]) {
      const raw = rest[++i];
      const eq = raw.indexOf('=');
      if (eq > 0) flags.files.push({ path: raw.slice(0, eq), content: raw.slice(eq + 1) });
    } else if (a.startsWith('--')) {
      const key = a.slice(2);
      const val = rest[i + 1] && !rest[i + 1].startsWith('--') ? rest[++i] : 'true';
      flags[key] = val;
    }
  }
  return { cmd, flags };
}

async function request(path, method = 'GET', body = undefined) {
  const headers = { 'Accept': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const res = await fetch(`${baseUrl}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined
  });
  const json = await res.json();
  if (!res.ok) {
    console.error(JSON.stringify(json, null, 2));
    process.exit(1);
  }
  console.log(JSON.stringify(json, null, 2));
}

const { cmd, flags } = parseArgs(process.argv.slice(2));

if (!cmd || cmd === '--help' || cmd === 'help') {
  console.log('Commands: create-repo | push-stacked-pr | get-sarif | attest | enqueue');
  process.exit(0);
}

if (cmd === 'create-repo') {
  await request('/api/repos', 'POST', {
    owner: flags.owner,
    name: flags.name,
    description: flags.description || '',
    defaultBranch: flags.branch || 'main',
    isPrivate: flags.private === 'true'
  });
} else if (cmd === 'push-stacked-pr') {
  await request(`/api/repos/${encodeURIComponent(flags.owner)}/${encodeURIComponent(flags.repo)}/pulls/stacked`, 'POST', {
    head: flags.head,
    base: flags.base || null,
    parentPrNumber: flags.parent ? parseInt(flags.parent, 10) : null,
    title: flags.title,
    body: flags.body || '',
    files: flags.files.length > 0 ? flags.files : null
  });
} else if (cmd === 'get-sarif') {
  await request(`/api/repos/${encodeURIComponent(flags.owner)}/${encodeURIComponent(flags.repo)}/pulls/${encodeURIComponent(flags.pr)}/reviews/sarif`);
} else if (cmd === 'attest') {
  await request(`/api/repos/${encodeURIComponent(flags.owner)}/${encodeURIComponent(flags.repo)}/pulls/${encodeURIComponent(flags.pr)}/attestation`, 'POST', {
    agentId: flags.agent || 'gitcore-cli-agent',
    model: flags.model || 'unknown-model',
    runId: flags.run || '',
    confidenceScore: flags.confidence ? parseFloat(flags.confidence) : 1.0
  });
} else if (cmd === 'enqueue') {
  await request(`/api/repos/${encodeURIComponent(flags.owner)}/${encodeURIComponent(flags.repo)}/pulls/${encodeURIComponent(flags.pr)}/queue`, 'POST', {
    mergeStrategy: flags.strategy || 'merge'
  });
} else {
  console.error(`Unknown command: ${cmd}`);
  process.exit(1);
}
