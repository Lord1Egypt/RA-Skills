import { createContext, useContext } from "react";

/**
 * Per-shot overrides a film applies to the scene it mounts: title text, no title at all, `enter`, the frames
 * the title waits so it does not cross the previous shot's title during the transition, and `credits`: "end" when
 * the sources go on the closing card instead of under the shot.
 */
export type ShotOverrides = { title?: string; subtitle?: string; titles?: boolean; enter?: number; credits?: "end" | "shots" };

export const ShotContext = createContext<ShotOverrides | null>(null);

export const useShot = () => useContext(ShotContext);
