import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { VIETTRUST_EVIDENCE as EV } from "../../web/js/evidence-data.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..", "..");

test("web/js/model.js does not contain stale hardcoded ReviewInsight literals", () => {
  const src = fs.readFileSync(path.join(root, "web", "js", "model.js"), "utf8");
  for (const stale of ["0.7289", "0.4836", "0.3474"]) {
    assert.equal(src.includes(stale), false, `Found stale hardcoded metric literal ${stale} in web/js/model.js`);
  }
});

test("evidence-data.mjs and presentation evidence.generated.ts share identical JSON payload", () => {
  const tsText = fs.readFileSync(path.join(root, "presentation", "src", "data", "evidence.generated.ts"), "utf8");
  const start = tsText.indexOf("{");
  const end = tsText.lastIndexOf("} as const");
  assert.ok(start > 0 && end > start, "Could not locate JSON payload inside evidence.generated.ts");
  const parsedTs = JSON.parse(tsText.slice(start, end + 1));
  assert.deepEqual(EV, parsedTs);
});

test("evidence-data.mjs ReviewInsight verified metrics match G4 ground truth", () => {
  const uit = new Map(EV.reviewinsight.uitTest.map((r) => [r.model, r.pairMicroF1]));
  const evp = new Map(EV.reviewinsight.evalPrimaryGoldNoSpam.map((r) => [r.model, r.pairMicroF1]));
  assert.ok(Math.abs(uit.get("I2") - 0.841129) < 1e-4);
  assert.ok(Math.abs(uit.get("I1") - 0.708645) < 1e-4);
  assert.ok(Math.abs(evp.get("I2") - 0.657837) < 1e-4);
  assert.ok(Math.abs(evp.get("I1") - 0.528993) < 1e-4);
  assert.ok(Math.abs(evp.get("I0") - 0.375132) < 1e-4);
});

test("EV.reviewguard.robustness separates 3 macro_f1 perturbations from repeated_characters recall", () => {
  const robustness = EV.reviewguard.robustness;
  assert.equal(robustness.length, 4);

  const macroRows = robustness.filter((item) => item.metric === "macro_f1");
  const recallRows = robustness.filter((item) => item.metric === "NO-SPAM recall");

  assert.equal(macroRows.length, 3);
  assert.deepEqual(
    macroRows.map((item) => item.perturbation).sort(),
    ["no_diacritics", "spacing_punctuation", "teencode"],
  );
  for (const item of macroRows) {
    assert.equal(item.evaluationRows, 3963, `${item.perturbation} evaluationRows must be 3963`);
    assert.equal(item.models.M4.rows, 3963, `${item.perturbation} models.M4.rows must be 3963`);
    for (const [modelId, stats] of Object.entries(item.models)) {
      assert.equal(stats.rows, 3963, `${item.perturbation} models.${modelId}.rows must be 3963`);
    }
  }

  assert.equal(recallRows.length, 1);
  const repeated = recallRows[0];
  assert.equal(repeated.perturbation, "repeated_characters");
  assert.equal(repeated.metric, "NO-SPAM recall");
  assert.equal(repeated.evaluationRows, 2911);
  assert.equal(repeated.models.M4.rows, 2911);
  for (const [modelId, stats] of Object.entries(repeated.models)) {
    assert.equal(stats.rows, 2911, `repeated_characters models.${modelId}.rows must be 2911`);
  }
});

test("web/js/model.js does not enforce artificial minimum bar-width floors", () => {
  const src = fs.readFileSync(path.join(root, "web", "js", "model.js"), "utf8");
  assert.equal(src.includes("Math.max(3,"), false, "Found prohibited Math.max(3, bar-width floor in web/js/model.js");
  assert.equal(src.includes("Math.max(4,"), false, "Found prohibited Math.max(4, bar-width floor in web/js/model.js");
  assert.equal(
    /Math\.max\(\s*[34]\s*,/.test(src),
    false,
    "Found prohibited Math.max(3|4, ...) bar-width floor in web/js/model.js",
  );
});

test("every /fonts/*.woff2 URL in web/css/fonts.css exists in web/fonts/ with valid wOF2 header", () => {
  const css = fs.readFileSync(path.join(root, "web", "css", "fonts.css"), "utf8");
  const matches = [...css.matchAll(/url\(\s*["']?(\/fonts\/[^)"'\s]+\.woff2)["']?\s*\)/g)];
  const urls = [...new Set(matches.map((m) => m[1]))];
  assert.ok(urls.length > 0, "Expected at least one /fonts/*.woff2 URL in web/css/fonts.css");

  for (const url of urls) {
    const filename = path.basename(url);
    assert.equal(url, `/fonts/${filename}`, `Unexpected font URL path: ${url}`);
    const fontPath = path.join(root, "web", "fonts", filename);
    assert.equal(fs.existsSync(fontPath), true, `Missing referenced font file: ${fontPath}`);
    const magic = fs.readFileSync(fontPath).subarray(0, 4).toString("ascii");
    assert.equal(magic, "wOF2", `Invalid WOFF2 magic header in ${filename}: ${magic}`);
  }
});

test("EV.reviewguard.rq1ContextCv matches frozen rq1_cv.json and context_probe.json", () => {
  const rq1Json = JSON.parse(fs.readFileSync(path.join(root, "reproducibility", "metrics", "rq1_cv.json"), "utf8"));
  const probeJson = JSON.parse(fs.readFileSync(path.join(root, "reproducibility", "metrics", "context_probe.json"), "utf8"));
  const bs = EV.reviewguard.rq1ContextCv.bootstrapUnbiasedSeeds;
  const frozenBs = rq1Json.rq1_bootstrap;

  assert.ok(Math.abs(bs.m5MinusM4Row.estimate - frozenBs.m5_minus_m4_cv3_row.estimate) < 1e-6);
  assert.ok(Math.abs(bs.m5MinusM4Group.estimate - frozenBs.m5_minus_m4_gcv3_product.estimate) < 1e-6);
  assert.ok(Math.abs(bs.m5MinusShuffled.estimate - frozenBs.m5_minus_m5_shuffled_cv3_row.estimate) < 1e-6);
  assert.ok(Math.abs(bs.rowMinusGroup.estimate - frozenBs.row_gain_minus_group_gain.estimate) < 1e-6);
  assert.equal(bs.rowMinusGroup.pValue, frozenBs.row_gain_minus_group_gain.p_value);

  const probe = EV.reviewguard.rq1ContextCv.contextProbeN16;
  const frozenProbe = probeJson.probe.metrics;
  assert.equal(probe.changedStateRows, frozenProbe.decision_state_changed_count);
  assert.equal(probe.goldNoSpamRows, frozenProbe.n_nospam_rows);
  assert.ok(Math.abs(probe.changedStatePct - frozenProbe.decision_state_changed_rate * 100) < 1e-3);
});

test("EV.matchgate.devPolicy and architectureParams match frozen D-113 and E01 artifacts", () => {
  const devJson = JSON.parse(
    fs.readFileSync(path.join(root, "reproducibility", "metrics", "matchgate_dev_d113_20261208.json"), "utf8"),
  );
  const e01Json = JSON.parse(
    fs.readFileSync(path.join(root, "reproducibility", "metrics", "e01_refit.json"), "utf8"),
  );
  const bsJson = JSON.parse(
    fs.readFileSync(path.join(root, "reproducibility", "metrics", "backbone_screen.json"), "utf8"),
  );

  const dp = EV.matchgate.devPolicy;
  const frozen = devJson.last_five_policy;
  assert.equal(dp.products, 5);
  assert.equal(dp.items, 78);
  assert.equal(dp.candidateMode, "display_only");
  assert.equal(dp.goldMatch, frozen.rule_counts.gold_match);
  assert.equal(dp.goldMatchRejected, frozen.rule_counts.gold_match_rejected);
  assert.ok(Math.abs(dp.falseRejection - 3 / 54) < 1e-5);
  assert.equal(dp.swapGoldMismatch, frozen.rule_counts.swap_gold_mismatch);
  assert.equal(dp.swapGoldMismatchDetected, frozen.rule_counts.swap_gold_mismatch_detected);
  assert.ok(Math.abs(dp.swapRecall - 5 / 13) < 1e-5);

  assert.equal(EV.reviewguard.architectureParams.effectiveBatchSize, e01Json.effective_batch_size);
  assert.equal(EV.reviewguard.architectureParams.effectiveBatchSize, 16);
  assert.equal(EV.reviewguard.backboneScreen.totalFits, bsJson.execution.total_fits);
  assert.equal(EV.reviewguard.backboneScreen.totalFits, 39);
});

test("Presentation and web/model.html do not contain retracted scientific errata strings", () => {
  const slide07 = fs.readFileSync(path.join(root, "presentation", "src", "slides", "MainSlidesPart2.tsx"), "utf8");
  for (const stale of ["0.6860", "0.6644", "0.5174"]) {
    assert.equal(slide07.includes(stale), false, `Found stale hardcoded Slide 07 literal ${stale}`);
  }

  const app1 = fs.readFileSync(path.join(root, "presentation", "src", "slides", "AppendicesPart1.tsx"), "utf8");
  assert.equal(app1.includes("batch hiệu dụng 32"), false, "Found retracted batch hiệu dụng 32 in AppendicesPart1.tsx");

  const matchgateFiles = [
    path.join(root, "presentation", "src", "slides", "MainSlidesPart3.tsx"),
    path.join(root, "presentation", "src", "slides", "AppendicesPart2.tsx"),
    path.join(root, "presentation", "src", "data", "defenseQa.ts"),
    path.join(root, "presentation", "src", "data", "slidesMeta.ts"),
    path.join(root, "web", "model.html"),
  ];
  const retracted = [
    "chưa đạt ngưỡng Recall ≥ 30% trên dev",
    "Recall phát triển chưa đạt ngưỡng cắt tự động",
    "độ nhạy trên tập phát triển chưa đạt ngưỡng tự động loại",
    "Vì Recall trên văn bản tự nhiên còn khiêm tốn và chưa đạt ngưỡng tự động loại bỏ",
  ];
  for (const filePath of matchgateFiles) {
    const src = fs.readFileSync(filePath, "utf8");
    for (const phrase of retracted) {
      assert.equal(src.includes(phrase), false, `Found retracted MatchGate phrase in ${path.basename(filePath)}: ${phrase}`);
    }
  }
});
