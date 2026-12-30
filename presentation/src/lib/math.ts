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
