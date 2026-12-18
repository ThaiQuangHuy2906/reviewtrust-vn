import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  computeProportionalBarPct,
  formatSignedPpVi,
  partitionRobustnessEntries,
} from "../src/lib/robustness.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const evSrc = fs.readFileSync(path.join(__dirname, "../src/data/evidence.generated.ts"), "utf8");
const evMatch = evSrc.match(/export const VIETTRUST_EVIDENCE = (\{[\s\S]*\}) as const;/);
assert.ok(evMatch, "evidence.generated.ts must contain VIETTRUST_EVIDENCE JSON object");
const EV = JSON.parse(evMatch[1]);

test("VT-09: partitionRobustnessEntries separates Macro-F1 (3,963) from NO-SPAM Recall (2,911)", () => {
  const { macroF1Rows, noSpamRecallRows } = partitionRobustnessEntries(EV.reviewguard.robustness);
  assert.deepEqual(
    macroF1Rows.map((r) => r.perturbation),
    ["no_diacritics", "spacing_punctuation", "teencode"],
  );
  assert.deepEqual(
    noSpamRecallRows.map((r) => r.perturbation),
    ["repeated_characters"],
  );
  for (const row of macroF1Rows) {
    assert.equal(row.metric, "macro_f1");
    assert.equal(row.evaluationRows, 3963);
    assert.equal(row.models.M4.rows, 3963);
  }
  for (const row of noSpamRecallRows) {
    assert.equal(row.metric, "NO-SPAM recall");
    assert.equal(row.evaluationRows, 2911);
    assert.equal(row.models.M4.rows, 2911);
  }
});

test("VT-09: computeProportionalBarPct is strictly linear from 0 with no deceptive minimum floor", () => {
  assert.equal(computeProportionalBarPct(0, 36), 0);
  assert.ok(Math.abs(computeProportionalBarPct(-0.17, 36) - (0.17 / 36) * 100) < 1e-12);
  assert.ok(Math.abs(computeProportionalBarPct(-0.98, 36) - (0.98 / 36) * 100) < 1e-12);
  assert.ok(Math.abs(computeProportionalBarPct(-1.24, 36) - (1.24 / 36) * 100) < 1e-12);
  assert.ok(Math.abs(computeProportionalBarPct(-32.31, 36) - (32.31 / 36) * 100) < 1e-12);
  // Ratio preservation: -1.24 pp must be >7x wider than -0.17 pp (old Math.max(3,...) made them nearly equal!)
  const ratio = computeProportionalBarPct(-1.24, 36) / computeProportionalBarPct(-0.17, 36);
  assert.ok(Math.abs(ratio - 1.24 / 0.17) < 1e-9);
  assert.equal(computeProportionalBarPct(-45, 36), 100);
});

test("VT-09: formatSignedPpVi preserves sign and Vietnamese comma decimals", () => {
  assert.equal(formatSignedPpVi(-0.3231), "−32,31 pp");
  assert.equal(formatSignedPpVi(-0.0017), "−0,17 pp");
  assert.equal(formatSignedPpVi(0.0515), "+5,15 pp");
  assert.equal(formatSignedPpVi(0), "0,00 pp");
});
