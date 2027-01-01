/**
 * Pure mathematical right-handed 3D perspective camera projection for scientific
 * vector-space visualization (e.g. M5 Softmax Attention Convex Hull in R^3).
 *
 * Zero external runtime dependencies, 100% deterministic across live Chromium,
 * offline single-file HTML, and vector PDF/PPTX exports.
 */

export type Vec3 = readonly [number, number, number];

export interface Camera3D {
  /** Horizontal orbit angle around Z axis in degrees (42 puts X front-left, Y front-right). */
  readonly azimuthDeg: number;
  /** Vertical elevation angle above XY plane in degrees. */
  readonly elevationDeg: number;
  /** Perspective camera distance along viewing axis (must exceed max scene depth). */
  readonly distance: number;
  /** Projection scale in SVG units per world unit. */
  readonly scale: number;
  /** Screen origin X in SVG viewBox coordinates. */
  readonly cx: number;
  /** Screen origin Y in SVG viewBox coordinates. */
  readonly cy: number;
}

export interface ProjectedPoint {
  readonly u: number;
  readonly v: number;
  readonly depth: number;
  readonly persp: number;
}

/**
 * Project a 3D world point (x, y, z) using a right-handed spherical orbit camera:
 *   Right   R = (-sin(az), cos(az), 0)
 *   Up      U = (-cos(az) sin(el), -sin(az) sin(el), cos(el))
 *   Towards T = ( cos(az) cos(el),  sin(az) cos(el), sin(el))
 */
export function project3D(point: Vec3, cam: Camera3D): ProjectedPoint {
  const az = (cam.azimuthDeg * Math.PI) / 180;
  const el = (cam.elevationDeg * Math.PI) / 180;
  const ca = Math.cos(az);
  const sa = Math.sin(az);
  const ce = Math.cos(el);
  const se = Math.sin(el);

  const [x, y, z] = point;
  const rx = -sa * x + ca * y;
  const uy = -ca * se * x - sa * se * y + ce * z;
  const depth = ca * ce * x + sa * ce * y + se * z;

  const denom = Math.max(0.5, cam.distance - depth);
  const persp = cam.distance / denom;

  return {
    u: cam.cx + rx * cam.scale * persp,
    v: cam.cy - uy * cam.scale * persp,
    depth,
    persp,
  };
}

/**
 * Verify that `d` is an exact convex combination of `vertices` under `weights`:
 * weights >= 0, sum(weights) == 1, and ||d - sum_k weights[k] * vertices[k]|| <= tol.
 */
export function isConvexCombination3D(
  d: Vec3,
  vertices: readonly Vec3[],
  weights: readonly number[],
  tol = 1e-9,
): boolean {
  if (vertices.length !== weights.length || vertices.length === 0) return false;
  let wSum = 0;
  let cx = 0;
  let cy = 0;
  let cz = 0;
  for (let i = 0; i < vertices.length; i++) {
    const w = weights[i];
    if (!Number.isFinite(w) || w < -tol) return false;
    wSum += w;
    cx += w * vertices[i][0];
    cy += w * vertices[i][1];
    cz += w * vertices[i][2];
  }
  if (Math.abs(wSum - 1) > tol) return false;
  const err = Math.hypot(d[0] - cx, d[1] - cy, d[2] - cz);
  return err <= tol;
}
