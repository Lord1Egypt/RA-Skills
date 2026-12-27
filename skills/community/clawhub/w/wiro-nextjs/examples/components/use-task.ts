// components/use-task.ts
'use client';

import { useEffect, useState } from 'react';

export type TaskState = {
  status?: string;
  done?: boolean;
  ok?: boolean;
  files?: string[];
  text?: string | null;
  cost?: number | null;
  error?: string;
};

/** Polls /api/tasks/[token] every 3 seconds until the task ends, then up to 5 times more for its cost. */
export function useTask(token: string | null): TaskState | null {
  const [state, setState] = useState<TaskState | null>(null);

  useEffect(() => {
    if (!token) return;
    let stopped = false;
    let costReads = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      try {
        const response = await fetch(`/api/tasks/${token}`, { cache: 'no-store' });
        const next = (await response.json()) as TaskState;
        if (stopped || (next.error && costReads > 0)) return; // the finished result stays
        setState(next);
        if (next.error) return;
        if (!next.done) timer = setTimeout(poll, 3000);
        else if (next.cost === null && costReads++ < 5) timer = setTimeout(poll, 1000);
      } catch {
        if (!stopped) timer = setTimeout(poll, 5000);
      }
    };
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [token]);

  return state;
}
