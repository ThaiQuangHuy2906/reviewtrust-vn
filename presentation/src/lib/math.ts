/**
 * Verified mathematical simulations & deterministic rule evaluators for VietTrust Presentation.
 * Delegates all shared mathematical rules to the single canonical implementation in
 * `web/js/sim-math.mjs` so Web Presentation and Web Application never diverge.
 */

import {
  LABELS,
  copyContainment5Gram,
  evaluateClaimSupport,
  htmlUnescape,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
  type Bucket,
  type ClaimSupportResult,
  type DecisionState,
  type MatchStatus,
  type SoftmaxResult,
  type SpamLabel,
} from "../../../web/js/sim-math.mjs";

export {
  LABELS,
  copyContainment5Gram,
  evaluateClaimSupport,
  htmlUnescape,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
};

export type { Bucket, ClaimSupportResult, DecisionState, MatchStatus, SoftmaxResult, SpamLabel };

/** Compute exact per-class P/R/F1, Macro-F1, and Accuracy from 4x4 confusion matrix. */
export function computeMetricsFromConfusion(matrix: readonly (readonly number[])[]) {
  const k = matrix.length;
  let total = 0;
  let correct = 0;
  const perClass = [];
  for (let i = 0; i < k; i++) {
    const tp = matrix[i][i];
    const rowSum = matrix[i].reduce((a, b) => a + b, 0);
    let colSum = 0;
    for (let r = 0; r < k; r++) colSum += matrix[r][i];
    total += rowSum;
    correct += tp;
    const precision = colSum > 0 ? tp / colSum : 0;
    const recall = rowSum > 0 ? tp / rowSum : 0;
    const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;
    perClass.push({ label: LABELS[i], tp, support: rowSum, predicted: colSum, precision, recall, f1 });
  }
  const macroF1 = perClass.reduce((a, b) => a + b.f1, 0) / k;
  const accuracy = total > 0 ? correct / total : 0;
  return { total, correct, errors: total - correct, accuracy, macroF1, perClass };
}

export const fmtPct = (v: number, digits = 2) => `${(v * 100).toFixed(digits).replace(".", ",")}%`;
export const fmtSignedPp = (v: number, digits = 2) => {
  const scaled = Math.abs(v * 100);
  if (scaled < 0.5 * 10 ** -digits) return `${(0).toFixed(digits).replace(".", ",")} pp`;
  return `${v >= 0 ? "+" : "−"}${scaled.toFixed(digits).replace(".", ",")} pp`;
};
export const fmtDec = (v: number, digits = 4) => v.toFixed(digits).replace(".", ",");
export const fmtInt = (v: number) => v.toLocaleString("vi-VN");

export interface MaskedMeanPoolingResult {
  readonly keepMask: readonly (0 | 1)[];
  readonly keptCount: number;
  readonly denom: number;
  readonly sums: readonly number[];
  readonly pooled: readonly number[];
}

/**
 * Exact parity with `src/reviewtrust/models/neural.py:masked_mean`:
 * averages only positions where `attentionMask === 1 && specialMask === 0`,
 * dividing by `max(1, keptCount)`.
 */
export function computeMaskedMeanPooling(
  vectors: readonly (readonly number[])[],
  attentionMask: readonly (0 | 1)[],
  specialMask: readonly (0 | 1)[],
): MaskedMeanPoolingResult {
  if (vectors.length === 0) {
    throw new Error("Masked mean pooling requires at least one token vector.");
  }
  const dim = vectors[0].length;
  if (attentionMask.length !== vectors.length || specialMask.length !== vectors.length) {
    throw new Error("Masks must align with token vectors.");
  }
  const keepMask: (0 | 1)[] = [];
  const sums = new Array<number>(dim).fill(0);
  let keptCount = 0;

  for (let i = 0; i < vectors.length; i++) {
    if (vectors[i].length !== dim) {
      throw new Error("All token vectors must have identical dimensionality.");
    }
    const keep: 0 | 1 = attentionMask[i] === 1 && specialMask[i] === 0 ? 1 : 0;
    keepMask.push(keep);
    if (keep === 1) {
      keptCount += 1;
      for (let d = 0; d < dim; d++) sums[d] += vectors[i][d];
    }
  }
  const denom = Math.max(1, keptCount);
  const pooled = sums.map((s) => s / denom);
  return { keepMask, keptCount, denom, sums, pooled };
}

export interface ScaledDotAttentionResult {
  readonly rawDots: readonly number[];
  readonly scaledScores: readonly number[];
  readonly weights: readonly number[];
  readonly weightedSum: readonly number[];
}

/**
 * Exact parity with `src/reviewtrust/models/neural.py:M5Model.forward`:
 * `scores = dot(query, key_k) / scaleDivisor`, masked positions set to `-Infinity`,
 * `weights = softmax(scores)`, `weightedSum = sum_k weights[k] * key_k`.
 */
export function computeScaledDotAttention(
  query: readonly number[],
  keys: readonly (readonly number[])[],
  validMask: readonly (0 | 1)[],
  scaleDivisor: number = Math.sqrt(query.length),
): ScaledDotAttentionResult {
  if (query.length === 0 || keys.length === 0) {
    throw new Error("Attention requires non-empty query and keys.");
  }
  if (validMask.length !== keys.length) {
    throw new Error("validMask must match number of key windows.");
  }
  if (!Number.isFinite(scaleDivisor) || scaleDivisor <= 0) {
    throw new Error("scaleDivisor must be a positive finite number.");
  }
  if (!validMask.some((m) => m === 1)) {
    throw new Error("Attention requires at least one valid window.");
  }

  const dim = query.length;
  const rawDots: number[] = [];
  const scaledScores: number[] = [];
  let maxScore = -Infinity;

  for (let k = 0; k < keys.length; k++) {
    if (keys[k].length !== dim) {
      throw new Error("Each key window must match query dimensionality.");
    }
    let dot = 0;
    for (let d = 0; d < dim; d++) dot += query[d] * keys[k][d];
    rawDots.push(dot);
    if (validMask[k] === 1) {
      const sc = dot / scaleDivisor;
      scaledScores.push(sc);
      if (sc > maxScore) maxScore = sc;
    } else {
      scaledScores.push(-Infinity);
    }
  }

  const exps = scaledScores.map((sc) => (Number.isFinite(sc) ? Math.exp(sc - maxScore) : 0));
  const sumExp = exps.reduce((a, b) => a + b, 0);
  const weights = exps.map((e) => e / sumExp);

  const weightedSum = new Array<number>(dim).fill(0);
  for (let k = 0; k < keys.length; k++) {
    if (weights[k] === 0) continue;
    for (let d = 0; d < dim; d++) weightedSum[d] += weights[k] * keys[k][d];
  }

  return { rawDots, scaledScores, weights, weightedSum };
}

export interface S06bWindowKey {
  readonly code: string;
  readonly topic: string;
  readonly valid: 0 | 1;
  readonly vec: readonly [number, number, number];
  readonly color: string;
}

export interface S06bQueryPreset {
  readonly label: string;
  readonly r: readonly [number, number, number];
}

/**
 * Single Source of Truth for S06b synthetic 3D attention keys and exact 1-decimal query presets.
 * Shared across Audience SVG/table, Presenter live spoken cues, and unit/regression tests.
 */
export const S06B_WINDOW_KEYS: readonly S06bWindowKey[] = [
  { code: "W1", topic: "Pin 30h", valid: 1, vec: [1.4, 0.2, 0.1], color: "#087869" },
  { code: "W2", topic: "Chống ồn", valid: 1, vec: [0.2, 1.4, 0.2], color: "#164f9f" },
  { code: "W3", topic: "Bảo hành", valid: 1, vec: [0.1, 0.2, 1.3], color: "#b4512a" },
  { code: "W4", topic: "<pad>", valid: 0, vec: [0.0, 0.0, 0.0], color: "#8d9ea6" },
];

export const S06B_QUERY_PRESETS: readonly S06bQueryPreset[] = [
  { label: "Nhắc Pin", r: [1.2, 0.3, 0.1] },
  { label: "Nhắc Chống ồn", r: [0.3, 1.2, 0.1] },
  { label: "Nhắc Bảo hành", r: [0.2, 0.3, 1.0] },
  { label: "Pin + Chống ồn", r: [1.0, 1.0, 0.1] },
];

export function computeS06bAttention(queryIdx: 0 | 1 | 2 | 3) {
  const safeIdx = Math.max(0, Math.min(S06B_QUERY_PRESETS.length - 1, queryIdx)) as 0 | 1 | 2 | 3;
  const preset = S06B_QUERY_PRESETS[safeIdx];
  const result = computeScaledDotAttention(
    preset.r,
    S06B_WINDOW_KEYS.map((w) => w.vec),
    S06B_WINDOW_KEYS.map((w) => w.valid),
    Math.sqrt(3),
  );
  return { preset, result };
}

/** Single Source of Truth for S10a synthetic boundary logits. */
export const S10A_BOUNDARY_LOGITS: readonly [number, number, number, number] = [1.3, 0.05, 0.15, 0.02];
