#!/usr/bin/env node
/**
 * Zero-dependency CLI helper for the Toonderly AI Cartoon Generator Agent Skill.
 * Requires Node.js 18+ and TOONDERLY_API_KEY for generation/credit calls.
 */

import fs from 'node:fs/promises';
import path from 'node:path';

const BASE_URL = (
  process.env.TOONDERLY_API_BASE_URL || 'https://aicartoongenerator.io'
).replace(/\/$/, '');
const API_KEY = process.env.TOONDERLY_API_KEY || '';

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === '--list-styles') {
      args.listStyles = true;
    } else if (token === '--credits') {
      args.credits = true;
    } else if (token.startsWith('--')) {
      const key = token.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        args[key] = 'true';
      } else {
        args[key] = next;
        i += 1;
      }
    }
  }
  return args;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function apiFetch(pathname, options = {}) {
  const headers = {
    Accept: 'application/json',
    ...(options.headers || {}),
  };
  if (API_KEY) {
    headers.Authorization = `Bearer ${API_KEY}`;
  }
  const resp = await fetch(`${BASE_URL}${pathname}`, {
    ...options,
    headers,
  });
  const json = await resp.json().catch(() => null);
  if (!resp.ok || !json || json.code !== 0) {
    const msg = json?.message || `HTTP ${resp.status}`;
    throw new Error(msg);
  }
  return json.data;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));

  if (args.listStyles) {
    const data = await apiFetch('/api/v1/styles');
    console.log(JSON.stringify(data, null, 2));
    return;
  }

  if (!API_KEY) {
    console.error(
      'Missing TOONDERLY_API_KEY. Create one at https://aicartoongenerator.io/mcp'
    );
    process.exit(1);
  }

  if (args.credits) {
    const data = await apiFetch('/api/v1/credits');
    console.log(JSON.stringify(data, null, 2));
    return;
  }

  const style = args.style;
  if (!style) {
    console.error(
      'Usage: node generate.mjs --style <style-id> --prompt "<text>" [--image-url <https-url>] [--aspect-ratio 1:1] [--output ./out.png]'
    );
    process.exit(1);
  }

  const payload = {
    style,
    ...(args.prompt ? { prompt: args.prompt } : {}),
    ...(args['image-url'] ? { imageUrl: args['image-url'] } : {}),
    ...(args['aspect-ratio'] ? { aspectRatio: args['aspect-ratio'] } : {}),
    ...(args.resolution ? { resolution: args.resolution } : {}),
  };

  const submitted = await apiFetch('/api/v1/images/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  console.error(
    `Submitted task ${submitted.taskId} (credits used: ${submitted.creditsUsed}). Polling...`
  );

  const deadline = Date.now() + 180_000;
  let task;
  while (Date.now() < deadline) {
    task = await apiFetch(`/api/v1/tasks/${encodeURIComponent(submitted.taskId)}`);
    if (task.status === 'success' || task.status === 'failed') {
      break;
    }
    await sleep(3_000);
  }

  if (!task || task.status !== 'success') {
    throw new Error(task?.errorMessage || `Task did not succeed: ${task?.status}`);
  }

  if (args.output && task.images?.[0]?.url) {
    const imgResp = await fetch(task.images[0].url);
    if (!imgResp.ok) {
      throw new Error(`Failed to download output image: HTTP ${imgResp.status}`);
    }
    const buf = Buffer.from(await imgResp.arrayBuffer());
    const outPath = path.resolve(args.output);
    await fs.mkdir(path.dirname(outPath), { recursive: true });
    await fs.writeFile(outPath, buf);
    task.savedTo = outPath;
  }

  console.log(JSON.stringify(task, null, 2));
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : String(error));
  process.exit(1);
});
