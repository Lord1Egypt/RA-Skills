// 同时打开几个页面由这里决定，模型不用管。实测 2 核机器：2 个比 5 个快且不超时，按 CPU 忙闲动态增减反而更慢，所以用固定公式。
import os from 'node:os';

/** 逻辑核数的一半，最少 2、最多 5；单核或可用内存不足 1 GB 时只开 1 个（macOS 报的空闲内存偏低，不参考） */
export function pageLimit({cores = os.availableParallelism?.() ?? os.cpus().length, freeMB = os.freemem() / 1048576, platform = process.platform} = {}) {
  if (cores <= 1 || (platform !== 'darwin' && freeMB < 1024)) return 1;
  return Math.max(2, Math.min(5, Math.floor(cores / 2)));
}

/**
 * run(index) 返回 {timedOut}。和别的任务同时跑时超时的，最后单独重试一次；连续 3 个重试仍超时就停，说明不是机器忙造成的。
 * 返回实际最大并发、重试后通过的数量，以及最后一次运行时有别的任务同时在跑的任务下标。
 */
export async function taskPool(count, run, limit = pageLimit()) {
  const running = new Set(), shared = new Set(), retry = [];
  let cursor = 0, peak = 0, recovered = 0, misses = 0;
  const worker = async () => {
    while (cursor < count) {
      const index = cursor++;
      running.add(index);
      if (running.size > 1) for (const i of running) shared.add(i);
      peak = Math.max(peak, running.size);
      try { if ((await run(index)).timedOut && shared.has(index)) retry.push(index); }
      finally { running.delete(index); }
    }
  };
  await Promise.all(Array.from({length: Math.min(limit, count)}, worker));
  for (const index of retry) {
    if (misses >= 3) break;
    shared.delete(index);
    if ((await run(index)).timedOut) misses++; else { misses = 0; recovered++; }
  }
  return {peak, recovered, shared};
}
