/**
 * Shared starting grade for satellite imagery draped on terrain. Inspect representative frames and adjust
 * for the film's palette and imagery source.
 */
export const TERRAIN_IMAGERY_PAINT = {
  "raster-fade-duration": 0,
  "raster-resampling": "linear",
  "raster-saturation": -0.12,
  "raster-brightness-max": 0.92,
  "raster-contrast": 0.08,
} as const;
