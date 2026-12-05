import "@fontsource/noto-sans-sc/400.css";
import "@fontsource/noto-sans-sc/700.css";
import config from "../scenes.config.json";
import { resolveTheme } from "../scripts/lib/theme.mjs";

export { alpha, mix } from "../scripts/lib/theme.mjs";

export const FONT = '"Noto Sans SC", sans-serif';

/** The film palette from scenes.config.json → theme (preset + colour overrides). */
export const theme = resolveTheme((config as { theme?: Parameters<typeof resolveTheme>[0] }).theme);

/** Sizes scale with the short edge so 16:9 and 9:16 share one design. */
export const useScale = (width: number, height: number) => {
  const u = Math.min(width, height) / 1080;
  return {
    u,
    title: 64 * u,
    subtitle: 34 * u,
    label: 38 * u,
    labelSmall: 28 * u,
    note: 22 * u,
    margin: 72 * u,
  };
};
