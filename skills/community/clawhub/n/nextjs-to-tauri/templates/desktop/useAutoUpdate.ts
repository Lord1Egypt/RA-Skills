"use client";
import { useEffect, useRef, useCallback } from "react";
import { App } from "antd"; // swap for your UI lib's dialog/toast
import { checkForUpdates, UpdateCheckResult } from "./updater";
import { isTauri } from "./externalLink";

const SKIPPED_KEY = "<app>_skipped_version";

export const useAutoUpdate = ({ startupDelay = 3000, checkInterval = 24 * 60 * 60 * 1000 } = {}) => {
  // App.useApp(), not the static `Modal`/`message` imports: antd v5's static methods sit
  // outside React context, so they miss the app's theme and locale (and antd warns about it).
  const { modal, message } = App.useApp();
  const checkedStartup = useRef(false);
  const lastCheck = useRef(0);
  const busy = useRef(false);
  const mounted = useRef(true);
  const pending = useRef<{result: UpdateCheckResult; destroy: () => void} | null>(null);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      pending.current?.destroy();
      void pending.current?.result.close?.().catch(error => console.error("Update cleanup failed:", error));
      pending.current = null;
    };
  }, []);

  const confirm = useCallback((r: UpdateCheckResult) => {
    const dialog = modal.confirm({
      title: "Update Available",
      content: "Version " + r.version + " downloaded. Install now and restart?",
      okText: "Install Now",
      cancelText: "Skip This Version",
      onOk: async () => {
        message.loading({ content: "Installing update…", key: "installing", duration: 0 });
        try {
          if (!r.install) throw new Error("No downloaded update to install");
          await r.install();
        } catch (e) {
          console.error("Install failed:", e);
          message.error("Installation failed. Please download the latest version manually.");
        } finally {
          message.destroy("installing");
          await r.close?.().catch(error => console.error("Update cleanup failed:", error));
          busy.current = false;
          pending.current = null;
        }
      },
      onCancel: async () => {
        try { localStorage.setItem(SKIPPED_KEY, r.version!); } catch {}
        try { await r.close?.(); }
        catch (error) { console.error("Update cleanup failed:", error); }
        finally { busy.current = false; pending.current = null; }
      },
    });
    pending.current = {result: r, destroy: () => dialog.destroy()};
  }, [modal, message]);

  const run = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    if (!(await isTauri())) { busy.current = false; return; }
    const now = Date.now();
    if (now - lastCheck.current < 60 * 60 * 1000) { busy.current = false; return; } // throttle 1h
    lastCheck.current = now;
    let skipped = ""; try { skipped = localStorage.getItem(SKIPPED_KEY) || ""; } catch {}
    const r = await checkForUpdates(skipped);
    if (!mounted.current) {
      await r.close?.().catch(error => console.error("Update cleanup failed:", error));
      busy.current = false;
      return;
    }
    if (r.hasUpdate && r.downloaded && r.version) {
      try { confirm(r); }
      catch (error) {
        await r.close?.().catch(cleanupError => console.error("Update cleanup failed:", cleanupError));
        busy.current = false;
        console.error("Update dialog failed:", error);
      }
    } else busy.current = false;
  }, [confirm]);

  useEffect(() => {
    if (checkedStartup.current) return;
    const t = setTimeout(() => { checkedStartup.current = true; run(); }, startupDelay);
    return () => clearTimeout(t);
  }, [run, startupDelay]);

  useEffect(() => {
    const id = setInterval(run, checkInterval);
    return () => clearInterval(id);
  }, [run, checkInterval]);
};
