"use client";
import { isTauri } from "./externalLink";

export interface UpdateCheckResult {
  hasUpdate: boolean;
  version?: string;
  downloaded?: boolean;
  install?: () => Promise<void>;
  close?: () => Promise<void>;
  error?: string;
}

export const checkForUpdates = async (skippedVersion = ""): Promise<UpdateCheckResult> => {
  if (!(await isTauri())) return { hasUpdate: false, error: "Not in Tauri" };
  let update: import("@tauri-apps/plugin-updater").Update | null = null;
  const close = async () => {
    const current = update;
    update = null;
    await current?.close();
  };
  try {
    const { check } = await import("@tauri-apps/plugin-updater");
    update = await check();
    if (!update) return { hasUpdate: false };
    if (update.version === skippedVersion) {
      await close();
      return { hasUpdate: false };
    }
    await update.download(); // auto-download, install on confirm
    return { hasUpdate: true, version: update.version, downloaded: true, close,
      install: async () => {
        const current = update;
        if (!current) throw new Error("This update has already been released");
        update = null; // Installation owns the resource until it finishes.
        try {
          await current.install(); // Windows exits here after starting its installer.
          const { relaunch } = await import("@tauri-apps/plugin-process");
          await relaunch(); // macOS/Linux need an explicit restart.
        } finally {
          await current.close().catch(error => console.error("Update cleanup failed:", error));
        }
      } };
  } catch (error) {
    await close().catch(cleanupError => console.error("Update cleanup failed:", cleanupError));
    return { hasUpdate: false, error: String(error) };
  }
};
