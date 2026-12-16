import { setPreferredLanguage } from "@/app/desktop/useLanguagePreference";
import { isTauriRuntime } from "@/app/desktop/externalLink";

const onPick = (locale: string) => {
  if (!pathname) return;
  if (isTauriRuntime()) setPreferredLanguage(locale);      // remember the explicit choice — the user's, and changeable at any time
  const segments = pathname.split("/");
  segments[1] = locale;
  const next = segments.join("/");
  router.push(next + window.location.search + window.location.hash); // SOFT nav — works in Tauri
};
