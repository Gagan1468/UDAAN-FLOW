// D3 Motion Pro — Spring Physics & Deterministic 60 FPS Engine

export interface SpringPreset {
  stiffness: number;
  damping: number;
}

export const D3_SPRINGS = {
  follow: { stiffness: 900, damping: 50 },
  settle: { stiffness: 280, damping: 22 },
  soft: { stiffness: 260, damping: 24 },
  lead: { stiffness: 620, damping: 36 },
  trail: { stiffness: 190, damping: 19 },
  pop: { stiffness: 520, damping: 16 },
  fade: { stiffness: 420, damping: 32 },
} as const satisfies Record<string, SpringPreset>;

export interface SpringState {
  x: number;
  v: number;
}

/**
 * Semi-implicit Euler spring integrator sub-stepped at max 1/120s
 * for frame-rate independence across 60/120 FPS displays.
 */
export function stepSpring(
  state: SpringState,
  target: number,
  stiffness = 280,
  damping = 22,
  dt = 1 / 60
): number {
  const steps = Math.max(1, Math.ceil(dt / (1 / 120)));
  const h = dt / steps;
  for (let i = 0; i < steps; i++) {
    const force = -stiffness * (state.x - target) - damping * state.v;
    state.v += force * h;
    state.x += state.v * h;
  }
  return state.x;
}

// Deterministic from-rest damped spring (zero start velocity, normalized to 1)
const sprRaw = (p: number) =>
  1 - Math.exp(-6.5 * p) * (Math.cos(9.86 * p) + (6.5 / 9.86) * Math.sin(9.86 * p));
const sprNorm = sprRaw(1);

export function d3Spring(p: number): number {
  if (p <= 0) return 0;
  if (p >= 1) return 1;
  return sprRaw(p) / sprNorm;
}

// Critically damped soft curve for crossfades
const softRaw = (q: number) => 1 - Math.exp(-7 * q) * (1 + 7 * q);
const softNorm = softRaw(1);

export function d3Soft(p: number): number {
  if (p <= 0) return 0;
  if (p >= 1) return 1;
  return softRaw(p) / softNorm;
}
