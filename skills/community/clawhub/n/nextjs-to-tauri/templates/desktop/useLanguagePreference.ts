"use client";
import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { isTauriRuntime } from "./externalLink";

const KEY = "<app>_preferred_language";

// The locale the app starts in when the user has not chosen one. This is a configuration
// value, not a guess: set it to your app's default ("en", "zh", …) and keep it in sync
// with the window's entry URL in tauri.conf.json (app.windows[].url).
export const DEFAULT_LOCALE = "en";

// The locale the USER picked in the language switcher. Nothing else writes this key.
export const setPreferredLanguage = (l: string) => { try { localStorage.setItem(KEY, l); } catch {} };
const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const localeOf = (p: string, valid: string[]) => {
  const segment = p.split("/")[1];
  return valid.includes(segment) ? segment : null;
};

// Optional: detect the OS language to OFFER it. It is never applied or stored on its
// own — call it from a UI that asks ("Start in your system language?"), and it returns
// null for any locale you do not ship.
export const detectSystemLocale = (valid: string[]): string | null => {
  const s = (typeof navigator !== "undefined" && navigator.language) || "";
  const guess = s.startsWith("zh") ? (/TW|HK|Hant/i.test(s) ? "zh-hant" : "zh") : s.split("-")[0];
  return valid.includes(guess) ? guess : null;
};

// MODULE-level, not a ref: survives the [locale] layout remount a switch triggers, so
// the redirect runs exactly once per app launch and never bounces a switch (gotcha #11).
let sessionRedirectDone = false;

export function useLanguagePreference(valid: string[]) {
  const pathname = usePathname();
  const router = useRouter();
  useEffect(() => {
    if (!pathname || sessionRedirectDone || !isTauriRuntime()) return;
    const cur = localeOf(pathname, valid);
    if (!cur) return;
    sessionRedirectDone = true;
    // The entry URL already supplies the default. Preserve deep links without a saved choice.
    const pref = read();
    if (pref && valid.includes(pref) && pref !== cur) {
      const next = "/" + pref + pathname.slice(cur.length + 1);
      router.replace(next + window.location.search + window.location.hash); // soft, once
    }
  }, [pathname, router, valid]);
}
