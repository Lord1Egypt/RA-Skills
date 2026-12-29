// Shared helpers for shotkit components. Copy this file together with the components you use.
import { useVideoConfig } from "remotion";

/**
 * Scale factor relative to a 1080-short-side reference frame (1080×1920 portrait / 1920×1080 landscape
 * both give 1). Multiply reference pixel sizes by it so typography stays readable on any output size.
 */
export const useScale = (): number => {
  const { width, height } = useVideoConfig();
  return Math.min(width, height) / 1080;
};

export const usePortrait = (): boolean => {
  const { width, height } = useVideoConfig();
  return height > width;
};

/** Clamp a value into [min, max]. */
export const clamp = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v));

/**
 * Title font size that shrinks with length instead of overflowing: `base` for up to `fitChars`
 * characters, scaling down to at most 60% of base beyond that.
 */
export const fitFontSize = (text: string, base: number, fitChars = 8): number => {
  const len = [...text].length;
  return len <= fitChars ? base : Math.max(base * 0.6, (base * fitChars) / len);
};

/** Soft readable text shadow that works on any footage without a solid backing box. */
export const textShadow = "0 2px 12px rgba(0,0,0,0.55), 0 0 3px rgba(0,0,0,0.7)";

/** Safe margins (fraction of frame) for platform UI on the short side. */
export const useSafeArea = () => {
  const { width, height } = useVideoConfig();
  const portrait = height > width;
  return {
    x: Math.round(width * 0.06),
    top: Math.round(height * (portrait ? 0.1 : 0.08)),
    bottom: Math.round(height * (portrait ? 0.14 : 0.1)),
  };
};
