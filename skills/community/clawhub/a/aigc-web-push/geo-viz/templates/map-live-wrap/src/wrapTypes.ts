export type Caption = { startSec: number; endSec: number; text: string };
export type Marker = { atSec: number; text: string; holdSec?: number };
export type Card = { text: string; subtitle?: string; seconds: number };

export type MapLiveSkin = "plane" | "satellite" | "satellite3d" | "building3d" | "street";

export type Grade = {
  saturate?: number;
  brightness?: number;
  contrast?: number;
  hueRotateDeg?: number;
  tintColor?: string;
  tintOpacity?: number;
  tintBlendMode?: "normal" | "multiply" | "screen" | "overlay" | "soft-light";
  applyToSkins?: MapLiveSkin[];
};

export type GradeSegment = Omit<Grade, "applyToSkins"> & { startSec: number; endSec: number };

export type WrapConfig = {
  fps: number;
  width: number;
  height: number;
  video: string;
  videoDurationSec: number;
  narration?: string;
  music?: string;
  musicVolume?: number;
  grade?: Grade | GradeSegment[];
  skinTimeline?: { t: number; skin?: string }[];
  title?: Card;
  endCard?: Card;
  captions?: Caption[];
  markers?: Marker[];
};
