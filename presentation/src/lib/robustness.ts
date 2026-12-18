/**
 * Pure robustness metric separation and truthful proportional chart-scale helpers (VT-09).
 * Prevents mixing Macro-F1 (3,963 Test rows) with NO-SPAM Recall (2,911 gold NO-SPAM rows)
 * and eliminates artificial minimum bar-width floors (such as Math.max(3, ...)).
 */

export interface RobustnessModelScore {
  readonly benchmark: number;
  readonly perturbed: number;
  readonly delta: number;
  readonly rows: number;
}

export interface RobustnessEntry {
  readonly perturbation: string;
  readonly labelVi: string;
  readonly metric: string;
  readonly metricLabelVi?: string;
  readonly evaluationPopulationVi?: string;
  readonly evaluationRows?: number;
  readonly models: Readonly<Record<string, RobustnessModelScore>>;
}

export interface PartitionedRobustness<T extends RobustnessEntry> {
  readonly macroF1Rows: readonly T[];
  readonly noSpamRecallRows: readonly T[];
}

export function partitionRobustnessEntries<T extends RobustnessEntry>(
  rows: readonly T[],
): PartitionedRobustness<T> {
  const macroF1Rows: T[] = [];
  const noSpamRecallRows: T[] = [];
  for (const row of rows) {
    if (row.metric === "macro_f1") {
      macroF1Rows.push(row);
    } else if (row.metric === "NO-SPAM recall") {
      noSpamRecallRows.push(row);
    } else {
      throw new Error(`Unsupported robustness metric "${row.metric}" for ${row.perturbation}`);
    }
  }
  return { macroF1Rows, noSpamRecallRows };
}

/**
 * Compute strictly proportional bar width percentage in [0, 100] anchored at 0.
 * Zero delta maps strictly to 0% width (no deceptive minimum floor).
 */
export function computeProportionalBarPct(deltaPp: number, maxAbsPp: number): number {
  if (!Number.isFinite(deltaPp) || !Number.isFinite(maxAbsPp) || maxAbsPp <= 0) {
    return 0;
  }
  const absDelta = Math.abs(deltaPp);
  if (absDelta === 0) return 0;
  return Math.min(100, (absDelta / maxAbsPp) * 100);
}

/**
 * Format signed delta in percentage points (Vietnamese comma decimal).
 * Keeps sign explicit so negative drops vs zero vs gains are unmistakable.
 */
export function formatSignedPpVi(deltaFraction: number, digits = 2): string {
  const pp = deltaFraction * 100;
  if (Math.abs(pp) < 10 ** -(digits + 1)) {
    return `0,${"0".repeat(digits)} pp`;
  }
  const sign = pp > 0 ? "+" : "−";
  return `${sign}${Math.abs(pp).toFixed(digits).replace(".", ",")} pp`;
}
