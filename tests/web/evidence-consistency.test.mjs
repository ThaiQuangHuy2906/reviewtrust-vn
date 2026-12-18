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
