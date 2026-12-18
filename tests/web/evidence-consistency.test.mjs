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
