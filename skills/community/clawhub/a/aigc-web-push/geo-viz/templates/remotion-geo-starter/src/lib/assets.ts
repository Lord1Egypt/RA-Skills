import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import { FONT } from "../theme";

/** Absolute URL of a file in public/ (MapLibre resolves tile templates against the page). */
export const publicUrl = (path: string) => new URL(staticFile(path), window.location.href).href;

/** Load JSON from public/ before the first frame is captured. `null` = optional file not used. */
export const useJson = <T,>(path: string | null): T | null => {
  const [data, setData] = useState<T | null>(null);
  const [handle] = useState(() => (path === null ? null : delayRender(`Loading ${path}`)));
  useEffect(() => {
    if (path === null || handle === null) return;
    fetch(staticFile(path))
      .then((r) => {
        if (!r.ok) throw new Error(`${path}: HTTP ${r.status}. Run "npm run data" first.`);
        return r.json();
      })
      .then((j) => {
        setData(j);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [handle, path]);
  return data;
};

/**
 * Wait until the bundled CJK font covers every string that will be drawn.
 * Containers usually have no Chinese fonts; without this, labels render as tofu or a fallback face.
 */
export const useFonts = (texts: string[]) => {
  const key = texts.join("\u0000");
  const [first] = useState(() => ({ handle: delayRender("Loading fonts"), done: false }));
  useEffect(() => {
    // Texts known only after data loads (country names…) change the key; each change is awaited again.
    const h = delayRender("Loading fonts for new text");
    const sample = key.replace(/\u0000/g, "") || "地图";
    Promise.all([400, 700].map((w) => document.fonts.load(`${w} 40px ${FONT}`, sample)))
      .then(() => document.fonts.ready)
      .then(() => {
        continueRender(h);
        if (!first.done) {
          first.done = true;
          continueRender(first.handle);
        }
      });
  }, [first, key]);
};
