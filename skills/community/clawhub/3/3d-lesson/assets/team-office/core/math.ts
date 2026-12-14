export const clamp = (v: number) => Math.min(1, Math.max(0, v))
export const ease = (v: number) => clamp(v) ** 2 * (3 - 2 * clamp(v))
