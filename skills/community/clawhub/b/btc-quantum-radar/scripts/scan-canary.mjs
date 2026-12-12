#!/usr/bin/env node
import { randomUUID } from 'node:crypto';
import { readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createEsploraClient, ESPLORA_SOURCES } from '../public/core/esplora.mjs';
import { applyBlockWithReorgCheck, scanBlockAgainstWatchlist } from '../src/canary/raw-block-scanner.mjs';

const DATA = new URL('../public/data/', import.meta.url);
const STATE_PATH = fileURLToPath(new URL('canary-events.json', DATA));

function parseArgs(args) {
  let maxBlocks = 6;
  let dryRun = false;
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--dry-run') {
      dryRun = true;
    } else if (arg === '--max-blocks') {
      maxBlocks = Number(args[++i]);
      if (!Number.isSafeInteger(maxBlocks) || maxBlocks < 1) throw new Error('--max-blocks 必须为正整数。');
    } else {
      throw new Error('用法：node scripts/scan-canary.mjs [--max-blocks N] [--dry-run]');
    }
  }
  return { maxBlocks, dryRun };
}

function candidateCheckpoints(state) {
  const cursor = state.cursor;
  const checkpoints = new Map((state.checkpoints ?? []).map(block => [block.height, block]));
  checkpoints.set(cursor.height, cursor);
  for (const checkpoint of [...checkpoints.values()]) {
    if (checkpoint.height > 0 && checkpoint.prevBlockHash && !checkpoints.has(checkpoint.height - 1)) {
      checkpoints.set(checkpoint.height - 1, {
        height: checkpoint.height - 1, blockHash: checkpoint.prevBlockHash, prevBlockHash: null,
      });
    }
  }
  return [...checkpoints.values()].sort((a, b) => b.height - a.height);
}

async function findActiveCursor(state, tip, client) {
  if (state.cursor?.height == null) return null;
  for (const checkpoint of candidateCheckpoints(state)) {
    if (checkpoint.height > tip) continue;
    if (await client.getBlockHashByHeight(checkpoint.height) === checkpoint.blockHash) return checkpoint;
  }
  return null;
}

function writeStateAtomically(previous, state) {
  const temporary = `${STATE_PATH}.${randomUUID()}.tmp`;
  try {
    writeFileSync(temporary, JSON.stringify(state, null, 2) + '\n', { flag: 'wx' });
    if (readFileSync(STATE_PATH, 'utf8') !== previous) throw new Error('扫描期间事件文件已更新，请重试。');
    renameSync(temporary, STATE_PATH);
  } finally {
    rmSync(temporary, { force: true });
  }
}

async function main() {
  const { maxBlocks, dryRun } = parseArgs(process.argv.slice(2));
  const watchlist = JSON.parse(readFileSync(new URL('canary-watchlist.json', DATA), 'utf8'));
  const previous = readFileSync(STATE_PATH, 'utf8');
  let state = JSON.parse(previous);
  const client = createEsploraClient();
  const tip = await client.getTipHeight();
  const cursor = await findActiveCursor(state, tip, client);
  const priorHeight = state.cursor?.height;
  const reorg = priorHeight != null && cursor?.blockHash !== state.cursor.blockHash;
  const firstHeight = state.startHeight ?? (priorHeight == null ? Math.max(0, tip - 2)
    : Math.min(priorHeight, ...state.events.map(event => event.blockHeight), ...(state.checkpoints ?? []).map(block => block.height)));
  const nextHeight = Math.max(firstHeight, cursor ? cursor.height + 1 : firstHeight);
  const scanCount = Math.min(maxBlocks, Math.max(0, tip - nextHeight + 1));
  if (!scanCount && !reorg) {
    console.log(`游标已在链头 #${tip}。`);
    return;
  }

  if (reorg) {
    console.log(`检测到区块重组。旧游标 #${priorHeight}，${cursor ? `回滚到共同祖先 #${cursor.height}` : `从 #${firstHeight} 重建扫描历史`}。`);
    state = {
      ...state,
      cursor: cursor ?? { height: null, blockHash: null, prevBlockHash: null },
      checkpoints: (state.checkpoints ?? []).filter(block => cursor && block.height <= cursor.height),
      events: state.events.filter(event => cursor && event.blockHeight <= cursor.height),
    };
  }
  state.startHeight = firstHeight;

  for (let height = nextHeight; height < nextHeight + scanCount; height++) {
    const hash = await client.getBlockHashByHeight(height);
    const bytes = await client.getBlockRaw(hash);
    const { parsedBlock, matchedEvents } = scanBlockAgainstWatchlist(bytes, height, watchlist, state.events);
    if (parsedBlock.blockHash !== hash) throw new Error(`区块 #${height} 的哈希与请求不一致。`);
    state = applyBlockWithReorgCheck(state, parsedBlock, matchedEvents);
    console.log(`#${height} ${hash} · ${parsedBlock.transactions.length} 笔交易 · ${matchedEvents.length} 个事件`);
  }

  if (state.cursor.height !== null && await client.getBlockHashByHeight(state.cursor.height) !== state.cursor.blockHash) {
    throw new Error('扫描期间链头发生重组，请重试。');
  }
  state.source = new URL(ESPLORA_SOURCES[client.sourceUsed]).hostname;
  state.watchedOutpointsCount = new Set(watchlist.entries.flatMap(entry => entry.outpoints ?? [])).size;
  state.updatedAt = new Date().toISOString();
  if (!dryRun) writeStateAtomically(previous, state);
  console.log(dryRun ? `试扫 ${scanCount} 个区块，事件文件保持原样。` : `扫描 ${scanCount} 个区块，已更新事件文件。`);
}

main().catch(error => {
  console.error(`扫描失败：${error.message}`);
  process.exitCode = 1;
});
