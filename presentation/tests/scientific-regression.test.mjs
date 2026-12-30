import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { VIETTRUST_EVIDENCE as EV } from "../src/data/evidence.generated.ts";
import { DEFENSE_QA } from "../src/data/defenseQa.ts";
import {
  APPENDICES,
  MAIN_SLIDES,
  PRESENTATION_TIMING,
  STATIC_SUBMISSION_PAGES,
} from "../src/data/slidesMeta.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const presRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(presRoot, "..");

function readJson(relFromRepo) {
  return JSON.parse(fs.readFileSync(path.join(repoRoot, relFromRepo), "utf8"));
}

function readPresText(relFromPres) {
  return fs.readFileSync(path.join(presRoot, relFromPres), "utf8");
}

function walkTsFiles(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkTsFiles(full));
    else if (/\.(ts|tsx)$/.test(entry.name)) out.push(full);
  }
  return out;
}

test("F01: Population denominators match frozen DATA_FACTS.json exactly", () => {
  const facts = readJson("reproducibility/DATA_FACTS.json");
  const splits = facts.counts_paper_population;
  const totalBench = splits.train.total + splits.dev.total + splits.test.total;
  assert.equal(totalBench, 19836);
  assert.equal(EV.datasets.vispamreviews.benchmarkTotal, totalBench);

  assert.equal(splits.train.total, 14284);
  assert.equal(splits.train["NO-SPAM"], 10507);
  assert.equal(splits.train["SPAM-1"], 211);
  assert.ok(Math.abs(splits.train["NO-SPAM"] / splits.train["SPAM-1"] - 49.8) < 0.05);
  assert.equal(facts.train_only_rating_by_label["5"].total, 13322);
  assert.ok(Math.abs((13322 / 14284) * 100 - 93.3) < 0.05);

  const spamBench =
    totalBench - (splits.train["NO-SPAM"] + splits.dev["NO-SPAM"] + splits.test["NO-SPAM"]);
  assert.equal(spamBench, 5236);
  assert.ok(Math.abs((spamBench / totalBench) * 100 - 26.4) < 0.05);

  // S02 must not conflate E08 13.74% with ViSpamReviews population
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const s02Section = p1.slice(
    p1.indexOf("export function Slide02Problem"),
    p1.indexOf("export function Slide03ResearchQuestions"),
  );
  assert.equal(s02Section.includes("13,74%"), false, "S02 should not mix E08 30-product contamination with ViSpamReviews");
  assert.equal(s02Section.includes("13.322"), true, "S02 must state Train 5-star denominator 13.322/14.284");
});

test("F02 & App J: Bootstrap p-value formula matches src/reviewtrust/evaluation/bootstrap.py", () => {
  const stats = readJson("reproducibility/metrics/e04_guard_stats.json");
  const c1 = stats.primary_comparisons.C1;
  const c2 = stats.primary_comparisons.C2;

  // Under B=2000 unsmoothed min(1, 2 * mean(opposite_tail)), exact multiples of 1/1000 appear:
  // p_raw = 0.0010 (1/2000 * 2) and 0.0500 (50/2000 * 2). (2*k + 1)/(B + 1) could NEVER produce 0.0010 or 0.0500!
  assert.equal(c1.replicates, 2000);
  assert.equal(c1.p_value, 0.001);
  assert.equal(c1.p_value_holm, 0.002);
  assert.equal(c1.significant, true);
  assert.equal(c2.p_value, 0.05);
  assert.equal(c2.p_value_holm, 0.05);
  assert.equal(c2.significant, false, "Strict rule p_holm < 0.05 means 0.0500 is NOT significant");
  assert.ok(c2.ci95_upper < 0 && Math.abs(c2.ci95_upper * 100 - -0.0027) < 0.001);

  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  assert.equal(app2.includes("+ 1}{B + 1}"), false, "Appendix J must not show wrong +1/(B+1) smoothed formula");
  assert.equal(app2.includes("bootstrap.py"), true, "Appendix J must reference bootstrap.py");
  assert.equal(app2.includes("−0,003"), true, "Appendix J must preserve precision on C2 CI upper bound");
});

test("F03: Model selection chronology (D-116 pre-Test 3-seed) separated from 2-seed pooled bootstrap & post-hoc Test", () => {
  const rq1 = readJson("reproducibility/metrics/rq1_cv.json");
  const prom = rq1.promotion_cv_inputs;
  const boot = rq1.rq1_bootstrap;

  // Verify two distinct statistics do not match and cannot be swapped
  assert.ok(Math.abs(prom.cv3_row.macro_f1_gain * 100 - 0.38) < 0.02);
  assert.ok(Math.abs(prom.gcv3_product.macro_f1_gain * 100 - -0.93) < 0.02);
  assert.ok(Math.abs(prom.gcv3_product.spam2_f1_change * 100 - -3.31) < 0.02);
  assert.ok(Math.abs(boot.m5_minus_m4_cv3_row.estimate * 100 - 1.26) < 0.02);
  assert.ok(Math.abs(boot.m5_minus_m4_gcv3_product.estimate * 100 - 0.3) < 0.02);

  // Verify M5 drop from cv3_row to gcv3_product is -1.59 pp exact (not -1.60 pp)
  const m5DropPp = (rq1.tables.M5.gcv3_product.macro_f1_mean - rq1.tables.M5.cv3_row.macro_f1_mean) * 100;
  assert.ok(Math.abs(m5DropPp - -1.592) < 0.01);

  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const s11 = p2.slice(p2.indexOf("export function Slide11ContextFinding"));
  assert.equal(s11.includes("trùng 99% sản phẩm"), false, "cv3_row must not be mislabeled with Test-vs-Train 99% overlap");
  assert.equal(s11.includes("−1,60 pp)."), false, "S11a must report exact −1,59 pp for M5 3-seed drop");
  assert.equal(s11.includes("Gate G2 / D-116"), true, "S11b must anchor pre-Test decision in Gate G2 / D-116");
  assert.equal(s11.includes("Xác nhận hậu nghiệm"), true, "S11b must label Test numbers as post-hoc confirmation");
});

test("F05: E06 error attribution separates 28 I2-only, 3 combined I2+M4, and 2 M4-only (sum = 33)", () => {
  const e06 = readJson("reproducibility/metrics/e06_error_analysis.json");
  const audit = e06.endtoend.p1_claim_audit;

  assert.equal(audit.unsupported_claims_count, 12);
  assert.equal(audit.missed_reference_claims_count, 21);

  const urc = audit.unsupported_root_causes;
  const mrc = audit.missed_root_causes;
  const unsupI2Only = (urc.m_min_boundary_aspect ?? 0) + (urc.aspect_error ?? 0);
  const unsupCombined = urc.guard_and_aspect ?? 0;
  const unsupGuardOnly = urc.m_min_boundary_guard ?? 0;
  assert.equal(unsupI2Only, 9);
  assert.equal(unsupCombined, 1);
  assert.equal(unsupGuardOnly, 2);

  const missI2Only = mrc.aspect_miss ?? 0;
  const missCombined = mrc.both ?? 0;
  const missGuardOnly = mrc.guard_overfilter ?? 0;
  assert.equal(missI2Only, 19);
  assert.equal(missCombined, 2);
  assert.equal(missGuardOnly, 0);

  assert.equal(unsupI2Only + missI2Only, 28);
  assert.equal(unsupCombined + missCombined, 3);
  assert.equal(unsupGuardOnly + missGuardOnly, 2);

  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  assert.equal(p3.includes("5 / 33 ca"), false, "S15b must not conflate combined errors into 5/33 spam leaks");
  assert.equal(p3.includes("3 ca lọt spam + 2 ca phối hợp"), false, "S15b must not misattribute U10 or both-missed");
  assert.equal(p3.includes("28 / 33 ca (84,8%)"), true);
  assert.equal(p3.includes("3 / 33 ca (9,1%)"), true);
  assert.equal(p3.includes("2 / 33 ca (6,1%)"), true);
});

test("F06: End-to-end metrics distinguish C* spam (85) vs C*_rel match (91) reference standards", () => {
  const e08 = readJson("reproducibility/metrics/e08_endtoend_test.json");
  const spamP0 = e08.metrics.references.spam.product.P0;
  const spamP1 = e08.metrics.references.spam.product.P1;
  const matchP0 = e08.metrics.references.match.product.P0;
  const matchP1 = e08.metrics.references.match.product.P1;

  assert.equal(spamP0.reference, 85);
  assert.equal(spamP0.recall, spamP1.recall); // exact 75.29% preserved on C* spam
  assert.equal(matchP0.reference, 91);
  assert.ok(matchP1.recall < matchP0.recall); // -1.10 pp on C*_rel match
  assert.ok(matchP1.precision > matchP0.precision);

  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  assert.equal(p3.includes("C*_rel"), true, "S15a must distinguish C*_rel match reference alongside C* spam");
  assert.equal(app2.includes("e2e.matchReference"), true, "Appendix N must render matchReference table");
});

test("ReviewInsight I2 honest Precision/Recall shift & MatchGate D-114 reference", () => {
  const e07 = readJson("reproducibility/metrics/e07_insight_test.json");
  const uit = e07.metrics["insight_I2_42_uit.jsonl"].all;
  const evalPrim = e07.metrics["insight_I2_42_viettrust_eval.jsonl"].gold_no_spam;
  assert.ok(Math.abs(uit.pair_micro_f1 * 100 - 84.11) < 0.02);
  assert.ok(Math.abs(evalPrim.pair_micro_f1 * 100 - 65.78) < 0.02);

  const bd = EV.reviewinsight.i2DomainShiftBreakdown;
  const dPrec = (bd.evalPrimaryPrecision - bd.uitPrecision) * 100;
  const dRec = (bd.evalPrimaryRecall - bd.uitRecall) * 100;
  assert.ok(Math.abs(dPrec - -8.34) < 0.05);
  assert.ok(Math.abs(dRec - -24.97) < 0.05);

  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  assert.equal(p3.includes("Precision giữ vững"), false, "S13 must not claim Precision stayed stable when dropping -8.34 pp");
  assert.equal(app2.includes("Precision giữ tốt"), false, "Appendix L must report -8.34 pp Precision drop honestly");
  assert.equal(p3.includes("D-114"), true, "S13 must cite D-114 for MatchGate display_only lock");
  assert.equal(app2.includes("D-114"), true, "Appendix M must cite D-114 for MatchGate display_only lock");
});

test("Two-speaker timing budget, two-layer notes, and delivery script word count", () => {
  assert.equal(MAIN_SLIDES.length, 16);
  assert.equal(APPENDICES.length, 16);
  assert.equal(STATIC_SUBMISSION_PAGES.length, 26);

  const huySlides = MAIN_SLIDES.filter((s) => s.speaker === "Huy");
  const minhSlides = MAIN_SLIDES.filter((s) => s.speaker === "Minh");
  assert.deepEqual(
    huySlides.map((s) => s.id),
    ["s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08"],
  );
  assert.deepEqual(
    minhSlides.map((s) => s.id),
    ["s09", "s10", "s11", "s12", "s13", "s14", "s15", "s16"],
  );

  const huySec = huySlides.reduce((a, s) => a + s.durationSec, 0);
  const minhSec = minhSlides.reduce((a, s) => a + s.durationSec, 0);
  const totalSec = huySec + minhSec;
  assert.equal(huySec, PRESENTATION_TIMING.speakers.Huy.plannedSec);
  assert.equal(minhSec, PRESENTATION_TIMING.speakers.Minh.plannedSec);
  assert.equal(totalSec, PRESENTATION_TIMING.plannedSlidesSec);
  assert.equal(totalSec + PRESENTATION_TIMING.reserveSec, PRESENTATION_TIMING.totalBudgetSec);
  assert.ok(totalSec >= 795 && totalSec <= 840, `Planned slides time ${totalSec}s should be within 13m15s..14m00s`);

  let totalUnits = 0;
  for (const s of MAIN_SLIDES) {
    assert.ok(s.deliveryScript.trim().length > 40, `${s.id} deliveryScript missing`);
    assert.ok(s.presenterReference.trim().length > 40, `${s.id} presenterReference missing`);
    assert.ok(s.shortPathCue.trim().length > 15, `${s.id} shortPathCue missing`);
    assert.ok(s.transitionCue.trim().length > 15, `${s.id} transitionCue missing`);
    assert.equal("speakerNotes" in s, false, `${s.id} must use two-layer deliveryScript/presenterReference`);
    const units = s.deliveryScript.trim().split(/\s+/).length;
    const wpm = units / (s.durationSec / 60);
    assert.ok(wpm <= 160, `${s.id} deliveryScript pacing too fast (${wpm.toFixed(1)} units/min > 160)`);
    totalUnits += units;
  }
  assert.ok(
    totalUnits >= 1700 && totalUnits <= 1950,
    `Total deliveryScript whitespace units (${totalUnits}) outside [1700, 1950]`,
  );
});

test("Red-Team regression: LearningCurveChart balanced epochs (no Ep 5 survivorship bias) & unified 5-step Demo SSOT", () => {
  const charts = readPresText("src/components/Charts.tsx");
  assert.equal(charts.includes("balancedPoints"), true, "LearningCurveChart must filter to balanced common runs");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const overlays = readPresText("src/components/Overlays.tsx");
  assert.equal(p3.includes("LIVE_DEMO_5MIN_STEPS"), true, "Slide 16b must use canonical LIVE_DEMO_5MIN_STEPS");
  assert.equal(overlays.includes("LIVE_DEMO_5MIN_STEPS"), true, "LiveDemoModal must use canonical LIVE_DEMO_5MIN_STEPS");
  assert.equal(p3.includes("paddingRight: 44"), true, "Slide 16b pill header must clear .evidence-sheet 38px folded corner");
});

test("Defense Navigator Q&A integrity and coverage (>= 30 evidence-backed items)", () => {
  assert.ok(DEFENSE_QA.length >= 30, `Expected >= 30 Q&As covering 40 adversarial topics, found ${DEFENSE_QA.length}`);
  const validIds = new Set([...MAIN_SLIDES.map((s) => s.id), ...APPENDICES.map((a) => a.id)]);
  const seenIds = new Set();

  for (const item of DEFENSE_QA) {
    assert.equal(seenIds.has(item.id), false, `Duplicate Q&A id ${item.id}`);
    seenIds.add(item.id);
    assert.equal(validIds.has(item.jumpId), true, `Invalid jumpId ${item.jumpId} in ${item.id}`);
    if (item.appendixId) {
      assert.equal(validIds.has(item.appendixId), true, `Invalid appendixId ${item.appendixId} in ${item.id}`);
    }
    assert.ok(item.shortAnswer.trim().length > 20, `${item.id} shortAnswer too short`);
    assert.ok(item.detailedAnswer.trim().length > 40, `${item.id} detailedAnswer too short`);
    assert.ok(item.limitation.trim().length > 15, `${item.id} limitation missing`);
    assert.ok(item.evidence.trim().length > 5, `${item.id} evidence missing`);
    assert.ok(item.keywords.length >= 3, `${item.id} needs searchable keywords`);
  }
});

test("AGENTS.md §28 typography hygiene & forbidden overclaim/path scan across presentation/src/", () => {
  const files = walkTsFiles(path.join(presRoot, "src"));
  assert.ok(files.length >= 10);

  const forbiddenPhrases = [
    "ổn định gấp 3,5 lần",
    "truy ngược 1-1",
    "Nhận xét sản phẩm thật",
    "ĐOÁN MÙ",
    "Trần đồng thuận",
    "Cấm sửa mô hình",
    "Precision giữ vững",
    "C:\\Users",
    "D:\\TAI_LIEU",
  ];

  for (const file of files) {
    const rel = path.relative(presRoot, file);
    const content = fs.readFileSync(file, "utf8");
    assert.equal(content.includes("\u2014"), false, `Em Dash (U+2014) found in ${rel}`);
    assert.equal(content.includes("\u00b7"), false, `Middle Dot (U+00B7) found in ${rel}`);
    for (const phrase of forbiddenPhrases) {
      assert.equal(content.includes(phrase), false, `Forbidden phrase "${phrase}" found in ${rel}`);
    }
  }
});
