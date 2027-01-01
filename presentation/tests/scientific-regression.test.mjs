import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { VIETTRUST_EVIDENCE as EV } from "../src/data/evidence.generated.ts";
import { DEFENSE_QA } from "../src/data/defenseQa.ts";
import {
  ADAPTIVE_DELIVERY_PATHS,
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
    p1.indexOf("export function Slide03FormulationAndRQ"),
  );
  assert.equal(s02Section.includes("13,74%"), false, "S02 should not mix 30-product contamination with ViSpamReviews");
  assert.equal(s02Section.includes("13.322"), true, "S02 must state Train 5-star denominator 13.322 / 14.284");
});

test("F02 & App J: Bootstrap p-value formula matches src/reviewtrust/evaluation/bootstrap.py", () => {
  const stats = readJson("reproducibility/metrics/e04_guard_stats.json");
  const c1 = stats.primary_comparisons.C1;
  const c2 = stats.primary_comparisons.C2;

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

test("F03: Pre-Test model selection chronology separated from 2-seed pooled bootstrap & post-hoc Test", () => {
  const rq1 = readJson("reproducibility/metrics/rq1_cv.json");
  const prom = rq1.promotion_cv_inputs;
  const boot = rq1.rq1_bootstrap;

  assert.ok(Math.abs(prom.cv3_row.macro_f1_gain * 100 - 0.38) < 0.02);
  assert.ok(Math.abs(prom.gcv3_product.macro_f1_gain * 100 - -0.93) < 0.02);
  assert.ok(Math.abs(prom.gcv3_product.spam2_f1_change * 100 - -3.31) < 0.02);
  assert.ok(Math.abs(boot.m5_minus_m4_cv3_row.estimate * 100 - 1.26) < 0.02);
  assert.ok(Math.abs(boot.m5_minus_m4_gcv3_product.estimate * 100 - 0.3) < 0.02);

  const m5DropPp = (rq1.tables.M5.gcv3_product.macro_f1_mean - rq1.tables.M5.cv3_row.macro_f1_mean) * 100;
  assert.ok(Math.abs(m5DropPp - -1.592) < 0.01);

  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const s09 = p2.slice(p2.indexOf("export function Slide09ContextFinding"));
  assert.equal(s09.includes("trùng 99% sản phẩm"), false, "Row CV must not be mislabeled with Test-vs-Train 99% overlap");
  assert.equal(s09.includes("−1,60 pp)."), false, "S09a must report exact −1,59 pp for M5 3-seed CV drop");
  assert.equal(s09.includes("Trước khi mở Test"), true, "S09b must anchor model choice strictly before Test");
  assert.equal(s09.includes("Xác nhận hậu nghiệm"), true, "S09b must label Test numbers as post-hoc confirmation");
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
  assert.equal(p3.includes("28 / 33 ca (84,8%)"), true);
  assert.equal(p3.includes("3 / 33 ca (9,1%)"), true);
  assert.equal(p3.includes("2 / 33 ca (6,1%)"), true);
});

test("F06: End-to-end metrics distinguish spam reference (85) vs match reference (91)", () => {
  const e08 = readJson("reproducibility/metrics/e08_endtoend_test.json");
  const spamP0 = e08.metrics.references.spam.product.P0;
  const spamP1 = e08.metrics.references.spam.product.P1;
  const matchP0 = e08.metrics.references.match.product.P0;
  const matchP1 = e08.metrics.references.match.product.P1;

  assert.equal(spamP0.reference, 85);
  assert.equal(spamP0.recall, spamP1.recall);
  assert.equal(matchP0.reference, 91);
  assert.ok(matchP1.recall < matchP0.recall);
  assert.ok(matchP1.precision > matchP0.precision);

  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  assert.equal(p3.includes("91 nhận định"), true, "S15a must distinguish the 91-claim match reference alongside 85-claim spam reference");
  assert.equal(app2.includes("e2e.matchReference"), true, "Appendix N must render matchReference table");
});

test("ReviewInsight I2 honest Precision/Recall shift & MatchGate Dev/Test separation", () => {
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
  assert.equal(app2.includes("D-114"), true, "Appendix M must preserve D-114 traceability for MatchGate display_only lock");
});

test("Two-speaker timing budget (18 main slides: Huy S01-S09, Minh S10-S17 + Demo + S18 Q&A) & 17 Appendices A-Q", () => {
  assert.equal(MAIN_SLIDES.length, 18);
  assert.equal(APPENDICES.length, 17);
  assert.equal(APPENDICES[16].code, "Q");
  assert.equal(STATIC_SUBMISSION_PAGES.length, 34);

  const huySlides = MAIN_SLIDES.filter((s) => s.speaker === "Huy");
  const minhSlides = MAIN_SLIDES.filter((s) => s.speaker === "Minh");
  assert.deepEqual(
    huySlides.map((s) => s.id),
    ["s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09"],
  );
  assert.deepEqual(
    minhSlides.map((s) => s.id),
    ["s10", "s11", "s12", "s13", "s14", "s15", "s16", "s17", "s18"],
  );

  // Separate ending: S16 Conclusion, S17 Demo Transition, S18 standalone Thank You/Q&A
  assert.equal(MAIN_SLIDES[15].id, "s16");
  assert.equal(MAIN_SLIDES[15].phase, "academic");
  assert.equal(MAIN_SLIDES[16].id, "s17");
  assert.equal(MAIN_SLIDES[16].phase, "demo-transition");
  assert.equal(MAIN_SLIDES[17].id, "s18");
  assert.equal(MAIN_SLIDES[17].phase, "post-demo-qa");
  assert.equal(MAIN_SLIDES[17].durationSec, 0);

  const huySec = huySlides.reduce((a, s) => a + s.durationSec, 0);
  const minhSec = minhSlides.reduce((a, s) => a + s.durationSec, 0);
  const totalSec = huySec + minhSec;
  assert.equal(huySec, PRESENTATION_TIMING.speakers.Huy.plannedSec);
  assert.equal(minhSec, PRESENTATION_TIMING.speakers.Minh.plannedSec);
  assert.equal(totalSec, PRESENTATION_TIMING.plannedSlidesSec);
  assert.equal(totalSec + PRESENTATION_TIMING.reserveSec, PRESENTATION_TIMING.totalBudgetSec);
  assert.ok(totalSec >= 800 && totalSec <= 840, `Planned slides time ${totalSec}s should be within 13m20s..14m00s`);

  // Every static submission page step must stay within its slide's stepLabels bounds
  const byId = new Map(MAIN_SLIDES.map((s) => [s.id, s]));
  for (const sp of STATIC_SUBMISSION_PAGES) {
    const sm = byId.get(sp.slideId);
    assert.ok(sm, `Unknown slideId ${sp.slideId} in STATIC_SUBMISSION_PAGES`);
    assert.ok(
      sp.step >= 0 && sp.step < sm.stepLabels.length,
      `STATIC_SUBMISSION_PAGES ${sp.pageLabel} step=${sp.step} out of range for ${sp.slideId} (${sm.stepLabels.length} steps)`,
    );
  }

  let totalAcademicUnits = 0;
  for (const s of MAIN_SLIDES) {
    assert.ok(s.deliveryScript.trim().length > 30, `${s.id} deliveryScript missing`);
    assert.ok(s.presenterReference.trim().length > 40, `${s.id} presenterReference missing`);
    assert.ok(s.shortPathCue.trim().length > 15, `${s.id} shortPathCue missing`);
    assert.ok(s.transitionCue.trim().length > 15, `${s.id} transitionCue missing`);
    assert.equal("speakerNotes" in s, false, `${s.id} must use two-layer deliveryScript/presenterReference`);
    const units = s.deliveryScript.trim().split(/\s+/).length;
    if (s.durationSec > 0) {
      const wpm = units / (s.durationSec / 60);
      assert.ok(wpm <= 160, `${s.id} deliveryScript pacing too fast (${wpm.toFixed(1)} units/min > 160)`);
      totalAcademicUnits += units;
    }
  }
  assert.ok(
    totalAcademicUnits >= 1650 && totalAcademicUnits <= 2050,
    `Total academic deliveryScript whitespace units (${totalAcademicUnits}) outside [1650, 2050]`,
  );
});

test("Pedagogical curation: Zero repository leakage on main slides & zero premature model IDs on S01-S05", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const allMainSlides = `${p1}\n${p2}\n${p3}`;
  const allMainFooters = MAIN_SLIDES.map((s) => `${s.id}: ${s.footerSource}`).join("\n");

  const forbiddenRepoTokens = [
    ".json",
    "PROJECT_SPEC",
    "DATA_SPEC",
    "ML_SPEC",
    "SYSTEM_SPEC",
    "src/reviewtrust",
    "D-23",
    "D-103",
    "D-113",
    "D-114",
    "D-116",
    "D-119",
    "D-120",
    "Gate G2",
    "Gate G3",
    "Gate G4",
    "P_bench",
    "U02",
    "U09",
    "U10",
    "SHA-256",
    "139/139",
    "LIVE_DEMO_5MIN_STEPS",
    "/readyz",
    "azurecontainerapps",
    "evidence-sheet",
    "Cao trào",
  ];
  for (const tok of forbiddenRepoTokens) {
    assert.equal(allMainSlides.includes(tok), false, `Repository/internal token "${tok}" leaked into main slide TSX`);
    assert.equal(allMainFooters.includes(tok), false, `Repository/internal token "${tok}" leaked into main slide footer`);
  }

  // S01-S05 must not mention model shorthand M4, M5, M2w, I2, R1 before architecture introduction on S06
  for (const premature of [/\bM4\b/, /\bM5\b/, /\bM2w\b/, /\bI2\b/, /\bR1\b/]) {
    assert.equal(premature.test(p1), false, `Premature model identifier ${premature} appeared in S01-S05 before introduction on S06`);
  }

  // Appendix Q must hold verified academic citations from references.bib (including corrected surname Kim Nguyen et al., 2021)
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const appQ = app2.slice(app2.indexOf("export function AppendixQ"));
  for (const cite of ["Dinh, Luu & Nguyen (2022)", "Nguyen & Nguyen (2020)", "Guo et al. (2017)", "Kim Thi-Thanh Nguyen et al. (2021)", "Vaswani et al. (2017)", "Cohen (1960)", "Efron & Tibshirani (1993)", "Holm (1979)", "Menon et al. (2021)"]) {
    assert.equal(appQ.includes(cite), true, `Appendix Q missing verified citation ${cite}`);
  }
  assert.equal(p2.includes("Softmax / T"), false, "S06 must write Softmax(z / T), never Softmax / T");
  assert.equal(p1.includes("Math.max(2.2"), false, "S04 class imbalance bar must be strictly 0-anchored without artificial floor");
  assert.equal(p2.includes("w.val * 260"), false, "S06 attention schematic bars must match exact track width 174");
  assert.equal(readPresText("src/data/slidesMeta.ts").includes("96,08%"), false, "S11 presenterReference must report exact M4 Recall 96,05% -> 95,88%, not M5 96,08%");
});

test("B01 fix & Strict Audience/Presenter Isolation + LearningCurveChart balanced epochs", () => {
  const charts = readPresText("src/components/Charts.tsx");
  assert.equal(charts.includes("balancedPoints"), true, "LearningCurveChart must filter to balanced common runs");

  const appTsx = readPresText("src/App.tsx");
  const overlays = readPresText("src/components/Overlays.tsx");
  const presenter = readPresText("src/components/PresenterConsole.tsx");

  assert.equal(overlays.includes("LIVE_DEMO_5MIN_STEPS"), true, "LiveDemoModal (L) must own canonical LIVE_DEMO_5MIN_STEPS");
  assert.equal(presenter.includes("LIVE_DEMO_5MIN_STEPS"), true, "PresenterConsole must own canonical LIVE_DEMO_5MIN_STEPS");
  assert.equal(appTsx.includes("onPointerMove"), false, "Audience stage must NOT reveal dock on pointermove");
  assert.equal(appTsx.includes("singleScreenFallback"), true, "App.tsx must isolate private overlays behind explicit singleScreenFallback");
  assert.equal(appTsx.includes("data-presenter-isolation"), true, "App.tsx must expose presenter isolation state attribute");
  assert.equal(overlays.includes("singleScreenFallback"), true, "ControlDock must gate private Q&A/Demo/Notes buttons behind singleScreenFallback");
  assert.equal(presenter.includes("onReturnFromAppendix"), true, "PresenterConsole must support synced Backspace return from appendix");

  // B01 architectural check: Alt+Shift+P handler MUST precede modal/input early returns in onKey
  const onKeyBlock = appTsx.slice(appTsx.indexOf("const onKey = (e: KeyboardEvent)"));
  const altShiftIdx = onKeyBlock.indexOf("toggleSingleScreenFallback();");
  const modalGuardIdx = onKeyBlock.indexOf('if (modal !== "none") return;');
  const inputGuardIdx = onKeyBlock.indexOf("instanceof HTMLInputElement");
  assert.ok(altShiftIdx > 0 && modalGuardIdx > 0 && inputGuardIdx > 0);
  assert.ok(altShiftIdx < inputGuardIdx, "B01: Alt+Shift+P must execute before input focus guard");
  assert.ok(altShiftIdx < modalGuardIdx, "B01: Alt+Shift+P must execute before modal !== 'none' guard");
});

test("F07-F14 Scientific & Editorial Polish Regression Checks", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const metaSrc = readPresText("src/data/slidesMeta.ts");
  const qaSrc = readPresText("src/data/defenseQa.ts");
  const allSlidesAndMeta = `${p1}\n${p2}\n${p3}\n${app2}\n${metaSrc}\n${qaSrc}`;

  // F07: Macro-F1 evaluates classes equally; does not handle imbalance in training
  assert.equal(allSlidesAndMeta.includes("Macro-F1 xử lý lệch lớp"), false, "F07: forbidden phrase Macro-F1 xử lý lệch lớp");

  // F08: M5 attention is weighted sum (d = D^T alpha), not hard selection
  const neuralPy = fs.readFileSync(path.join(repoRoot, "src/reviewtrust/models/neural.py"), "utf8");
  assert.equal(neuralPy.includes('torch.einsum("bk,bkd->bd", attention, windows)'), true, "F08: verify neural.py uses weighted sum");
  assert.equal(allSlidesAndMeta.includes("Chọn cửa sổ liên quan nhất"), false, "F08: must not describe softmax attention as hard selection");
  assert.equal(p2.includes("Tổng hợp có trọng số"), true, "F08: S06b must describe attention as weighted sum");

  // F09: Never claim 2-seed bootstrap is unbiased
  assert.equal(allSlidesAndMeta.includes("không thiên lệch"), false, "F09: must not claim 2-seed bootstrap is unbiased without proof");

  // F10: Unrounded reconciliation: Test C2 (-1.5975 pp -> -1,60 pp) vs Train CV 3-seed M5 drop (-1.5920 pp -> -1,59 pp)
  const e04 = readJson("reproducibility/metrics/e04_guard_stats.json");
  const rq1 = readJson("reproducibility/metrics/rq1_cv.json");
  const exactTestC2 = e04.primary_comparisons.C2.estimate * 100;
  const exactCvM5Drop = (rq1.tables.M5.gcv3_product.macro_f1_mean - rq1.tables.M5.cv3_row.macro_f1_mean) * 100;
  assert.ok(Math.abs(exactTestC2 - -1.5975) < 0.001, `Expected exact Test C2 ~ -1.5975 pp, got ${exactTestC2}`);
  assert.ok(Math.abs(exactCvM5Drop - -1.592) < 0.001, `Expected exact 3-seed CV M5 drop ~ -1.5920 pp, got ${exactCvM5Drop}`);
  assert.equal(p2.includes("−1,60 pp"), true, "F10: S09b must report Test C2 as −1,60 pp");
  assert.equal(app2.includes("−1,59 pp"), true, "F10: Appendix I must preserve Train CV 3-seed M5 drop as −1,59 pp");

  // F11: S13a must separate quantitative drop from qualitative explanation
  const s13 = p3.slice(p3.indexOf("export function Slide13InsightAndMatchGate"), p3.indexOf("export function Slide14WorkedExampleE2E"));
  assert.ok(s13.length > 200, "S13 slice must match");
  assert.equal(s13.includes("laptop, SSD, router"), false, "F11: S13 must not assert unverified laptop/SSD/router vocabulary list");
  assert.equal(s13.includes("Bằng chứng thực đo"), true, "F11: S13a must explicitly separate verified evidence from explanation");

  // F12: S15b must not overclaim coverage preservation
  const s15 = p3.slice(p3.indexOf("export function Slide15EndToEndAndErrors"), p3.indexOf("export function Slide16ConclusionAndLimits"));
  assert.ok(s15.length > 200, "S15 slice must match");
  assert.equal(s15.includes("không phá hủy độ bao phủ"), false, "F12: S15b must not overclaim coverage preservation");
  assert.equal(s15.includes("2/21 ca sót phối hợp"), true, "F12: S15b must qualify 0/21 M4-only with 2/21 combined missed claims");

  // F13 & F14: Replace 'âm tính có kiểm soát' and keep audit boilerplate off S16
  assert.equal(allSlidesAndMeta.includes("âm tính có kiểm soát"), false, "F13: replace 'âm tính có kiểm soát' with clear scientific phrasing");
  const s16 = p3.slice(p3.indexOf("export function Slide16ConclusionAndLimits"), p3.indexOf("export function Slide17DemoTransition"));
  assert.equal(s16.includes("SHA-256"), false, "F14: S16 must not display SHA-256 audit metadata");
  assert.equal(s16.includes("139/139"), false, "F14: S16 must not display 139/139 freeze count");
});

test("F15-F22 Final Content Diet & Scientific Visual Teaching Regression Checks", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const metaSrc = readPresText("src/data/slidesMeta.ts");
  const allSlidesAndMeta = `${p1}\n${p2}\n${p3}\n${app2}\n${metaSrc}`;

  // F15: S02 staticMode MUST explicitly display Train and 13.322 / 14.284
  const s02Static = p1.slice(
    p1.indexOf("if (staticMode)"),
    p1.indexOf("if (step === 0)", p1.indexOf("if (staticMode)")),
  );
  assert.equal(s02Static.includes("Train"), true, "F15: S02 staticMode must explicitly specify Train scope");
  assert.equal(s02Static.includes("13.322 / 14.284"), true, "F15: S02 staticMode must state denominator 13.322 / 14.284");

  // F16: Remove "chống lệch lớp" from S05 and all slides/metadata
  assert.equal(allSlidesAndMeta.includes("chống lệch lớp"), false, "F16: Macro-F1 must not be described as 'chống lệch lớp'");

  // F17: S06c fusion blocks must state schematic / not-to-scale
  const s06 = p2.slice(p2.indexOf("export function Slide06NeuralArchitecture"), p2.indexOf("export function Slide07TrainingAndScreening"));
  assert.equal(s06.includes("không theo tỷ lệ"), true, "F17: S06c must explicitly note fusion blocks are not drawn to scale");
  assert.equal(s06.includes("computeMaskedMeanPooling"), true, "S06a must compute Masked Mean Pooling via formula");
  assert.equal(s06.includes("computeScaledDotAttention"), true, "S06b must compute Softmax Attention via formula");

  // F18: Replace informal "học vẹt" with scientific "overfitting"
  assert.equal(allSlidesAndMeta.includes("học vẹt"), false, "F18: forbidden informal phrase 'học vẹt'");
  assert.equal(p2.includes("xuất hiện dấu hiệu overfitting") || p2.includes("Xuất hiện dấu hiệu overfitting"), true, "F18: S07a must use scientific overfitting phrasing");

  // F19: S09a must distinguish BOTH seed set AND aggregation method
  const s09 = p2.slice(p2.indexOf("export function Slide09ContextFinding"));
  assert.equal(s09.includes("cả tập seed lẫn phương pháp tổng hợp"), true, "F19: S09a must note 2-seed OOF bootstrap and 3-seed mean differ in both seed set and aggregation method");

  // F20: S11a must frame diacritic-removal tokenizer explanation as a hypothesis (not proven cause)
  const s11 = p3.slice(p3.indexOf("export function Slide11RobustnessAndLive"), p3.indexOf("export function Slide12ApplicationPipeline"));
  assert.equal(s11.includes("Giả thuyết giải thích"), true, "F20: S11a must label tokenizer explanation as a hypothesis without separate ablation");

  // F21: Move "chấm logit mệnh đề: 90,43%" off S13a main badge into Appendix L with exact definition
  const s13 = p3.slice(p3.indexOf("export function Slide13InsightAndMatchGate"), p3.indexOf("export function Slide14WorkedExampleE2E"));
  assert.equal(s13.includes("Chấm logit mệnh đề"), false, "F21: remove ambiguous 'Chấm logit mệnh đề' badge from S13a");
  assert.equal(app2.includes("evidence span hit rate"), true, "F21: Appendix L must define evidence span hit rate metric");
  assert.equal(app2.includes("312/345"), true, "F21: Appendix L must state 312/345 denominator for Eval Primary");

  // F22: S16a must distinguish Recall unchanged vs unfiltered (75,29%) AND higher than random (+10,12 pp)
  const s16 = p3.slice(p3.indexOf("export function Slide16ConclusionAndLimits"), p3.indexOf("export function Slide17DemoTransition"));
  assert.equal(s16.includes("giữ nguyên Recall"), true, "F22: S16a must state Recall unchanged vs unfiltered");
  assert.equal(s16.includes("+10,12 pp"), true, "F22: S16a must distinguish +10,12 pp vs random filtering on spam ref");

  // State-specific headlines & 39 total interactive reveal states (S13 now 3 pedagogical steps, S14 3 sequential steps)
  const totalInteractiveStates = MAIN_SLIDES.reduce((acc, s) => acc + s.stepLabels.length, 0);
  assert.equal(totalInteractiveStates, 39, `Expected 39 interactive reveal states, got ${totalInteractiveStates}`);
  for (const id of ["s02", "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11", "s12", "s13", "s14", "s15", "s16"]) {
    const sm = MAIN_SLIDES.find((s) => s.id === id);
    assert.ok(sm?.stepTitles && sm.stepTitles.length === sm.stepLabels.length, `${id} must define stepTitles matching every reveal step`);
    assert.equal(new Set(sm.stepTitles).size, sm.stepTitles.length, `${id} stepTitles must be distinct per state`);
  }
});

test("F23-F28 Final Scientific Visualization Sign-Off Checks", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app1 = readPresText("src/slides/AppendicesPart1.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const metaSrc = readPresText("src/data/slidesMeta.ts");
  const qaSrc = readPresText("src/data/defenseQa.ts");
  const allSrc = `${p1}\n${p2}\n${p3}\n${app1}\n${app2}\n${metaSrc}\n${qaSrc}`;

  // F23: S06a toy 5x3 pooling output must be labeled minh họa (1 x 3), never Vector 1 x 768
  const s06 = p2.slice(
    p2.indexOf("export function Slide06NeuralArchitecture"),
    p2.indexOf("export function Slide07TrainingAndScreening"),
  );
  assert.equal(s06.includes("Vector 1 × 768"), false, "F23: toy 5x3 table must NOT label output as Vector 1 × 768");
  assert.equal(s06.includes(String.raw`\mathbb{R}^{5 \times 3} \longrightarrow \mathbb{R}^{1 \times 3}`), true, "F23: toy 5x3 pooling must show explicit 5x3 -> 1x3 KaTeX transform");
  assert.equal(s06.includes("Ví dụ thu nhỏ (minh họa)"), true, "F23: toy 5x3 table must explicitly label minh họa");
  assert.equal(s06.includes(String.raw`\mathbf{h}_r \in \mathbb{R}^{768}`), true, "F23: real M4 architecture must preserve 768 dimensions in KaTeX");
  assert.equal(s06.includes(String.raw`\mathbf{d} \in \mathbb{R}^{3}`), true, "F23: S06b toy attention must label 3D vector in KaTeX");
  assert.equal(s06.includes(String.raw`\mathbb{R}^{256}`), true, "F23: S06b must distinguish real 256D vector space");

  // F24: S05b headline & copy must not imply Accuracy has no value or Macro-F1 replaces it mandatorily
  const s05Meta = MAIN_SLIDES.find((s) => s.id === "s05");
  assert.equal(s05Meta?.stepTitles?.[1], "Vì sao chọn Macro-F1 làm thước đo chính?");
  assert.equal(allSrc.includes("bắt buộc thay Accuracy"), false, "F24: remove 'bắt buộc thay Accuracy'");

  // F25: S05c Test 3.963 box must NOT conflate 30-product VietTrust-Eval E2E into Test 3.963
  const s05 = p1.slice(p1.indexOf("export function Slide05Methodology"));
  assert.ok(s05.length > 200, "S05 slice must match");
  assert.equal(s05.includes("Nhiễu tiếng Việt &amp; đầu cuối"), false, "F25: separate official Test 3.963 from VietTrust-Eval 30-product E2E");
  assert.equal(s05.includes("VietTrust-Eval riêng"), true, "F25: S05c must distinguish separate VietTrust-Eval 30-product E2E");

  // F26: S07c headline must match what the visual actually demonstrates (why standard Cross-Entropy is kept)
  const s07Meta = MAIN_SLIDES.find((s) => s.id === "s07");
  assert.equal(s07Meta?.stepTitles?.[2], "Vì sao giữ Cross-Entropy chuẩn?");
  assert.equal(metaSrc.includes("Class Weighting có giúp lớp hiếm không?"), false, "F26: S07c headline must match Macro-F1 + NLL visual");

  // F27: S09a & S16a must qualify 1.637 product groups as Train Group CV (unseen in training fold, not external dataset)
  const s09 = p2.slice(p2.indexOf("export function Slide09ContextFinding"));
  const s16 = p3.slice(
    p3.indexOf("export function Slide16ConclusionAndLimits"),
    p3.indexOf("export function Slide17DemoTransition"),
  );
  assert.equal(s09.includes("Train Group CV (1.637 nhóm SP)"), true, "F27: S09a must qualify Train Group CV");
  assert.equal(s09.includes("nhóm chưa thấy trong fold huấn luyện"), true, "F27: S09a must explain unseen in training fold");
  assert.equal(s09.includes("1.637 nhóm mới"), false, "F27: avoid ambiguous '1.637 nhóm mới' without Train Group CV scope");
  assert.equal(s16.includes("Train Group CV: 1.637 nhóm SP"), true, "F27: S16a must qualify Train Group CV without nested parentheses");

  // F28: Never imply statistical independence of the 30 multi-label Sigmoid outputs
  for (const badPhrase of ["Sigmoid độc lập", "nhãn nhị phân độc lập", "30 cặp độc lập", "đa nhãn độc lập"]) {
    assert.equal(allSrc.includes(badPhrase), false, `F28: forbidden statistical-independence phrasing "${badPhrase}"`);
  }
  const s13 = p3.slice(
    p3.indexOf("export function Slide13InsightAndMatchGate"),
    p3.indexOf("export function Slide14WorkedExampleE2E"),
  );
  assert.equal(s13.includes("I2: 30 đầu ra Sigmoid (BCE, kích hoạt từng cặp"), true, "F28: S13a must accurately state 30 Sigmoid + threshold implementation");
  assert.equal(s13.includes(String.raw`p_j \ge \tau = 0{,}50`), true, "F28: S13a must typeset exact Sigmoid threshold in KaTeX");
});

test("Ultimate Excellence Scientific Fixes (S07c NLL, S13b Domain-Shift Hypothesis, S16a Chronology) & Adaptive Delivery Paths", () => {
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const metaSrc = readPresText("src/data/slidesMeta.ts");

  // F29 (S07c): Use exact NLL definition & comparison; never misinterpret NLL as 'xác suất giảm', 'lệch P(y|x) thực nghiệm', or 'độ sắc nét xác suất'
  const s07 = p2.slice(p2.indexOf("export function Slide07TrainingAndScreening"), p2.indexOf("export function Slide08GuardTestResults"));
  assert.equal(s07.includes("lẫn xác suất"), false, "F29: S07c must not equate higher NLL with 'xác suất giảm'");
  assert.equal(s07.includes("xác suất lệch khỏi"), false, "F29: S07c must not use inaccurate 'xác suất lệch khỏi P(y|x) thực nghiệm'");
  assert.equal(s07.includes("độ sắc nét xác suất"), false, "F29: S07c must not claim higher NLL proves reduced probability sharpness");
  assert.equal(metaSrc.includes("độ sắc nét xác suất"), false, "F29: speaker notes must not claim higher NLL proves reduced probability sharpness");
  assert.equal(app2.includes("độ sắc nét xác suất"), false, "F29: appendices must not claim higher NLL proves reduced probability sharpness");
  assert.equal(s07.includes(String.raw`\log p_\theta(y_i \mid \mathbf{x}_i)`), true, "F29: S07c must state exact NLL log-loss definition");
  assert.equal(s07.includes("Macro-F1 thấp hơn và NLL cao hơn L0"), true, "F29: S07c must state exact L1/L2 comparison vs L0");

  // Reviewer A & B Major remediation locks
  const chartsSrc = readPresText("src/components/Charts.tsx");
  const s06 = p2.slice(p2.indexOf("export function Slide06NeuralArchitecture"), p2.indexOf("export function Slide07TrainingAndScreening"));
  assert.equal(s06.includes("Vector đánh giá (M4)"), false, "Major-1: M5 review branch is freshly initialized from pretrained PhoBERT, never M4 weights");
  const s10 = p3.slice(p3.indexOf("export function Slide10CalibrationMechanism"), p3.indexOf("export function Slide11RobustnessAndLive"));
  assert.equal(s10.includes("curRes.probs[0]"), true, "Major-2: S10a right routing text must track live Temperature slider via curRes.probs[0]");
  const s13 = p3.slice(p3.indexOf("export function Slide13InsightAndMatchGate"), p3.indexOf("export function Slide14WorkedExampleE2E"));
  assert.equal(s13.includes("Giảm bằng chứng sai SP"), true, "Major-3: S13c must name the metric for -7,04 pp counterfactual active mode");
  assert.equal(s13.includes("23 / 89 ca tráo"), true, "Major-3: S13c must state exact 23 / 89 denominator for 25,84% Swap Recall");
  assert.equal(s13.includes("Bộ nhớ đã 0% từ miền gốc UIT"), true, "Major-4: S13b must distinguish STORAGE in-domain 0% from cross-domain Recall drop");
  assert.equal(chartsSrc.includes("const maxY = 0.7;"), true, "Major-5: LearningCurveChart maxY=0.7 prevents M5 Ep1 (0.6363) top-border overflow");

  // S13b & Appendix L: Separate measured domain-shift evidence from unverified out-of-phone vocabulary hypothesis
  assert.equal(s13.includes("Giả thuyết cần kiểm chứng (chưa có ablation tách riêng)"), true, "S13b must frame out-of-phone vocabulary as hypothesis");
  assert.equal(app2.includes("Giả thuyết cần kiểm chứng (chưa có ablation tách riêng)"), true, "Appendix L must separate measured Recall drop from untested vocabulary hypothesis");

  // S16a: Separate 2-seed Group CV pooled bootstrap from 3-seed pre-Test promotion gate without misleading arrow
  const s16 = p3.slice(p3.indexOf("export function Slide16ConclusionAndLimits"), p3.indexOf("export function Slide17DemoTransition"));
  assert.equal(s16.includes("]) → chốt M4"), false, "S16a must not link 2-seed bootstrap to pre-Test M4 choice via misleading arrow");
  assert.equal(s16.includes("Cổng thăng hạng 3 seed (trước khi mở Test)"), true, "S16a must explicitly distinguish 3-seed pre-Test promotion gate");

  // B03 Adaptive delivery architecture: 5 state-level depth routes on ONE canonical 18-slide deck
  assert.deepEqual(
    ADAPTIVE_DELIVERY_PATHS.map((p) => p.id),
    ["5m", "10m", "15m", "20m", "full"],
  );
  assert.deepEqual(
    ADAPTIVE_DELIVERY_PATHS.map((p) => p.stops.length),
    [12, 20, 38, 43, 46],
    "B03: 5 routes must form a genuine 3-level state depth staircase (12, 20, 38, 43, 46)",
  );
  const validMainIds = new Set(MAIN_SLIDES.map((s) => s.id));
  const coreOverviewSlides = ["s01", "s02", "s03", "s05", "s08", "s09", "s12", "s15", "s16", "s17", "s18"];
  for (const pathItem of ADAPTIVE_DELIVERY_PATHS) {
    for (const id of pathItem.includedSlideIds) {
      assert.equal(validMainIds.has(id), true, `Adaptive path ${pathItem.id} has unknown slide ${id}`);
    }
    for (const reqId of coreOverviewSlides) {
      assert.equal(pathItem.includedSlideIds.includes(reqId), true, `Adaptive path ${pathItem.id} missing core overview slide ${reqId}`);
    }
  }
  assert.equal(ADAPTIVE_DELIVERY_PATHS.find((p) => p.id === "full")?.budgetSec, null);
  assert.equal(metaSrc.includes("official academic presentation slot"), false, "Remove assumption that 15m is an official course slot");
});

test("F29-F33 Scientific Precision & Visual Curation Regression Locks", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const metaSrc = readPresText("src/data/slidesMeta.ts");
  const qaSrc = readPresText("src/data/defenseQa.ts");
  const allPresentation = `${p1}\n${p2}\n${p3}\n${metaSrc}\n${qaSrc}`;

  // F30 (S13a): Separate Softmax (sum = 1) + argmax from Sigmoid + threshold; never write 'sum p_c = 1 => chỉ 1 nhãn thắng'
  const s13 = p3.slice(p3.indexOf("export function Slide13InsightAndMatchGate"), p3.indexOf("export function Slide14WorkedExampleE2E"));
  assert.equal(allPresentation.includes("chỉ 1 nhãn thắng"), false, "F30: must not deduce 'chỉ 1 nhãn thắng' from sum p_c = 1");
  assert.equal(s13.includes(String.raw`\hat{y} = \arg\max_c`), true, "F30: S13a must show explicit argmax selection rule");
  assert.equal(s13.includes("Sigmoid từng đầu ra + ngưỡng"), true, "F30: S13a must distinguish Sigmoid score + threshold");
  assert.equal(s13.includes(String.raw`p_j = \sigma(z_j) = \dfrac{1}{1 + e^{-z_j}}`), true, "F30: S13a must typeset explicit Sigmoid display-fraction equation in KaTeX");

  // F31 (S06b): State general convex hull theorem without overclaiming strictly interior / always distinct
  const s06 = p2.slice(p2.indexOf("export function Slide06NeuralArchitecture"), p2.indexOf("export function Slide07TrainingAndScreening"));
  assert.equal(s06.includes("không bao giờ trùng"), false, "F31: must not claim weighted sum is always distinct from inputs");
  assert.equal(s06.includes("thuộc bao lồi các cửa sổ hợp lệ"), true, "F31: S06b must state exact convex hull theorem");

  // F32 (S05a & docs): Distinguish product-group/shared-description overlap & shortcut risk from proven label leakage
  const s05 = p1.slice(p1.indexOf("export function Slide05Methodology"));
  assert.equal(s05.includes("Rò rỉ chéo SP"), false, "F32: S05a must not conflate product overlap with proven leakage");
  assert.equal(s05.includes("Chồng lấn SP"), true, "F32: S05a must name product-group overlap accurately");
  assert.equal(s05.includes("chưa tự chứng minh rò rỉ nhãn"), true, "F32: S05a must separate overlap/shortcut risk from proven label leakage");

  // F33 (Static submission page mapping exact verification)
  assert.equal(STATIC_SUBMISSION_PAGES.length, 34);
  assert.equal(STATIC_SUBMISSION_PAGES[27].slideId, "s14", "F33: Static PDF page 28 (index 27) must be S14");
  assert.equal(STATIC_SUBMISSION_PAGES[28].slideId, "s15", "F33: Static PDF page 29 (index 28) must be S15a");
  assert.equal(STATIC_SUBMISSION_PAGES[28].step, 0);
  assert.equal(STATIC_SUBMISSION_PAGES[29].slideId, "s15", "F33: Static PDF page 30 (index 29) must be S15b");
  assert.equal(STATIC_SUBMISSION_PAGES[29].step, 1);
  assert.equal(STATIC_SUBMISSION_PAGES[33].slideId, "s18", "F33: Static PDF page 34 (index 33) must be S18");

  // Visual craftsmanship curation locks: S06a no 135,20M bloat; S16 no redundant Appendix Q footer; zero audience-facing Appendix pointers on main slides
  const s06a = s06.slice(0, s06.indexOf("if (step === 1)"));
  assert.equal(s06a.includes("135,20M"), false, "Visual curation: S06a pooling slide must not clutter with 135,20M parameter count");
  const s16Meta = MAIN_SLIDES.find((s) => s.id === "s16");
  assert.equal(s16Meta?.footerSource, "", "Visual curation: S16 must not carry redundant Appendix Q footer");
  const mainRenderCode = `${p1}\n${p2}\n${p3}`;
  assert.equal(mainRenderCode.includes("Phụ lục"), false, "Audience curation: main slides must not show internal Appendix pointers to listeners");
  const s12 = p3.slice(
    p3.indexOf("export function Slide12ApplicationPipeline"),
    p3.indexOf("export function Slide13InsightAndMatchGate"),
  );
  assert.ok(s12.length > 500, "Regression guard: Slide12ApplicationPipeline slice must be non-empty");
  assert.equal(s12.includes('"display_only"'), false, "Audience curation: S12 must use plain Vietnamese instead of raw display_only token");
  assert.equal(s12.includes(">NO_SPAM_TOP<"), false, "Audience curation: S12 must not display raw NO_SPAM_TOP token");
  assert.equal(s12.includes(">MIXED_EVIDENCE<"), false, "Audience curation: S12 must not display raw MIXED_EVIDENCE token");
  assert.equal(s12.includes("SER&amp;ACC"), false, "Audience curation: S12 must not display raw SER&ACC token");
  assert.equal(s06.includes("project3D("), true, "Phase C/D: S06b must render true 3D perspective attention space");
  // Reviewer B M1-M5 locks: exact M5 trainable projection, masked -inf attention, 7/9 Ep2 distribution, 29-SP pooled precision, E05 diacritics breakdown
  assert.equal(s06.includes("chiếu huấn luyện từ cache 768d đóng băng"), true, "Reviewer B M1: S06b must state W is trainable projection of frozen 768d cache");
  assert.equal(s06.includes(String.raw`\text{(đệm: }{-}\infty\text{)}`), true, "Reviewer B M2: S06b formula must show explicit padding -inf mask");
  assert.equal(p2.includes("7/9 lượt M4 tối ưu ở Ep 2"), true, "Reviewer B M3: S07a must report exact 7/9 Ep 2 distribution");
  assert.equal(p3.includes("Gộp 29 SP chung"), true, "Reviewer B M4: S15a must label +2,16 pp as micro-pooled over 29 shared products");
  assert.equal(p3.includes("263/309 → NO-SPAM"), true, "Reviewer B M5: S11a must report measured E05 SPAM-1/SPAM-2 -> NO-SPAM shift separately from hypothesis");

  // Seamless Navigation, S06b Selective Contrast, Synthetic Axes, and Numerical Display Precision locks
  assert.equal(s06.includes("opacity: activeFocus >= 3 ? 1 : 0.38"), false, "S06b must NEVER dim the 3D panel to opacity 0.38");
  assert.equal(s06.includes("3 trục tọa độ giả lập"), true, "S06b must explicitly state synthetic 3D axes");
  assert.equal(s06.includes("M5 thật: 256 chiều ẩn"), true, "S06b must explicitly contrast real 256-dim latent space");
  assert.equal(s06.includes("e₁ (giả lập: Pin)"), true, "S06b axes must explicitly indicate synthetic/illustrative coordinates");
  assert.equal(s06.includes("không phải giải thích nhân quả"), true, "S06b must clarify attention weights are not causal explanations");
  assert.equal(s06.includes("1.22"), false, "S06b must not hide 2-decimal query inputs behind 1-decimal display");
  assert.equal(p1.includes("useState("), false, "MainSlidesPart1 must lift sequential visualization state to unified navigation");
  assert.equal(p2.includes("useState("), false, "MainSlidesPart2 must lift sequential/explore visualization state to unified navigation");
  assert.equal(p3.includes("useState("), false, "MainSlidesPart3 must lift sequential/explore visualization state to unified navigation");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  assert.equal(app2.includes("useState<number>(m4Dev.temperature)"), true, "Appendix K must initialize from exact EV M4 temperature 1.212031");
});

test("Defense Navigator Q&A integrity and coverage (>= 30 evidence-backed items)", () => {
  assert.ok(DEFENSE_QA.length >= 30, `Expected >= 30 Q&As covering adversarial topics, found ${DEFENSE_QA.length}`);
  const validIds = new Set([...MAIN_SLIDES.map((s) => s.id), ...APPENDICES.map((a) => a.id)]);
  const seenIds = new Set();

  for (const item of DEFENSE_QA) {
    assert.equal(seenIds.has(item.id), false, `Duplicate Q&A id ${item.id}`);
    seenIds.add(item.id);
    assert.equal(validIds.has(item.jumpId), true, `Invalid jumpId ${item.jumpId} in ${item.id}`);
    if (typeof item.jumpStep === "number") {
      const targetSlide = MAIN_SLIDES.find((s) => s.id === item.jumpId);
      if (targetSlide) {
        assert.ok(
          item.jumpStep >= 0 && item.jumpStep < targetSlide.stepLabels.length,
          `Invalid jumpStep ${item.jumpStep} for ${item.jumpId} in ${item.id}`,
        );
      }
    }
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

test("Mandatory Mathematical Typography & LaTeX Notation Standardization across Main Slides & Appendices", () => {
  const p1 = readPresText("src/slides/MainSlidesPart1.tsx");
  const p2 = readPresText("src/slides/MainSlidesPart2.tsx");
  const p3 = readPresText("src/slides/MainSlidesPart3.tsx");
  const app1 = readPresText("src/slides/AppendicesPart1.tsx");
  const app2 = readPresText("src/slides/AppendicesPart2.tsx");
  const allRenderedSlides = `${p1}\n${p2}\n${p3}\n${app1}\n${app2}`;

  // Disallow manual Unicode / HTML / plain-text math shortcuts where KaTeX must render
  const forbiddenRawMath = [
    "ℝ^",
    "ℝ²",
    "Wᵀα",
    "m<sub>min</sub>",
    "m_min = 2",
    "m_min=2",
    "p_Holm =",
    "q = 1 − p_NO",
    "Softmax(z / T)",
    "p̂(y | x)",
    "\\alpha = 0.05",
    "+ 0.5",
  ];
  for (const raw of forbiddenRawMath) {
    assert.equal(allRenderedSlides.includes(raw), false, `Raw non-LaTeX math string "${raw}" must be rendered with KaTeX`);
  }

  // Verify standardized KaTeX expressions across core ML mechanisms & appendices (display fractions \dfrac for 720p readability)
  const requiredLatex = [
    String.raw`\mathbf{x} \mapsto p_\theta(y \mid \mathbf{x})`,
    String.raw`\operatorname{Macro-F1} = \frac{1}{4}\sum`,
    String.raw`\mathbf{h}_r = \dfrac{\sum_{i=1}^{N} m_i\, \mathbf{H}_i}`,
    String.raw`s_k = \dfrac{\mathbf{w}_k^\top \mathbf{r}}{\sqrt{d_a}}`,
    String.raw`\operatorname{conv}(\mathbf{w}_1, \mathbf{w}_2, \mathbf{w}_3)`,
    String.raw`\mathbf{z}_{\text{fuse}} \in \mathbb{R}^{1057}`,
    String.raw`|\mathbf{r} - \mathbf{d}|`,
    String.raw`\mathbf{r} \odot \mathbf{d}`,
    String.raw`\operatorname{NLL} = -\dfrac{1}{N}\sum_{i=1}^{N}\log p_\theta(y_i \mid \mathbf{x}_i)`,
    String.raw`p_c(T) = \dfrac{\exp(z_c / T)}{\sum_{j=0}^{3} \exp(z_j / T)}`,
    String.raw`\operatorname{ECE}_{15} = \sum_{b=1}^{15}`,
    String.raw`p_j = \sigma(z_j) = \dfrac{1}{1 + e^{-z_j}}`,
    String.raw`\mathbb{I}[p_j \ge \tau]`,
    String.raw`\alpha = 0{,}05`,
  ];
  for (const tex of requiredLatex) {
    assert.equal(allRenderedSlides.includes(tex), true, `Missing standardized KaTeX formula: ${tex}`);
  }
});

test("A01 Mathematical Accessibility: KaTeX emits structured MathML with CSS layout isolation", () => {
  const mathTex = readPresText("src/components/MathTex.tsx");
  const themeCss = readPresText("src/styles/theme.css");

  assert.equal(
    mathTex.includes('output: "htmlAndMathml"'),
    true,
    'MathTex.tsx must use KaTeX output: "htmlAndMathml" to preserve structured <math> MathML accessibility',
  );
  assert.equal(
    mathTex.includes('output: "html"'),
    false,
    'MathTex.tsx must not strip MathML via output: "html"',
  );
  assert.equal(
    mathTex.includes('aria-label={tex}'),
    false,
    "MathTex.tsx must not override structured <math> semantics with raw LaTeX aria-label",
  );
  assert.equal(
    themeCss.includes(".katex .katex-mathml") && themeCss.includes("contain: strict;"),
    true,
    "theme.css must isolate visually-hidden .katex-mathml layout via contain: strict",
  );
  assert.equal(
    themeCss.includes(".katex .katex-mathml math"),
    true,
    "theme.css must set self-hosted font stack on hidden .katex-mathml math to avoid cold system math-font lookup stalls",
  );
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
    "Cắt 2/3",
    "cắt 2/3",
    "Hạt giống",
    "hạt giống",
    "rác nhận xu",
    "chất lượng máy",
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
