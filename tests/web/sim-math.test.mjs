import assert from "node:assert/strict";
import { test } from "node:test";
import {
  copyContainment5Gram,
  evaluateClaimSupport,
  htmlUnescape,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
} from "../../web/js/sim-math.mjs";
import { RECORDED_DEMO } from "../../web/js/recorded-demo.mjs";

test("sim-math softmaxWithTemp preserves argmax and transitions MIXED_EVIDENCE across T", () => {
  const r1 = softmaxWithTemp([1.6, 0.25, 0.55, 0.35], 1.0);
  const r2 = softmaxWithTemp([1.6, 0.25, 0.55, 0.35], 1.212031);
  assert.equal(r1.label, "NO-SPAM");
  assert.equal(r2.label, "NO-SPAM");
  assert.equal(r1.decisionState, "NO_SPAM_TOP");
  assert.equal(r2.decisionState, "MIXED_EVIDENCE");
});

test("sim-math projectLightV2, copyContainment5Gram, and selectDescriptionWindows match specs", () => {
  assert.equal(projectLightV2("  A &amp;lt; B\tC\u0007 "), "A &lt; B C");
  assert.equal(copyContainment5Gram("Pin trâu dùng tốt", "Pin trâu dùng tốt cả ngày"), 1);
  assert.deepEqual(selectDescriptionWindows(6, 3), [0, 3, 5]);
  assert.deepEqual(selectDescriptionWindows(7, 4), [0, 2, 4, 6]);
});

test("VT-05 regression: htmlUnescape & projectLightV2 match Python html.unescape and Unicode whitespace", () => {
  // Named HTML5 entities (including accented Latin & legacy semicolon-less refs)
  assert.equal(projectLightV2("&eacute;"), "\u00e9");
  assert.equal(projectLightV2("&Eacute; &copy; &mdash;"), "\u00c9 \u00a9 \u2014");
  assert.equal(projectLightV2("&eacute"), "\u00e9");
  // Out-of-range, null, surrogate, and Windows-1252 numeric entities must never throw RangeError
  assert.equal(projectLightV2("&#1114112;"), "\uFFFD");
  assert.equal(projectLightV2("&#x110000;"), "\uFFFD");
  assert.equal(projectLightV2("&#9999999999999999999999;"), "\uFFFD");
  assert.equal(projectLightV2("&#0;"), "\uFFFD");
  assert.equal(projectLightV2("&#55296;"), "\uFFFD");
  assert.equal(projectLightV2("&#128;"), "\u20AC");
  assert.equal(htmlUnescape("&#7;"), "");
  assert.equal(projectLightV2("&#65; &#x1F600;"), "A \u{1F600}");
  // Python str.split() whitespace code points (\x1c-\x1f, \x85) collapse before C0/C1 strip
  assert.equal(projectLightV2("a\u001cb\u001dc\u001ed\u001fe\u0085f"), "a b c d e f");
  assert.equal(projectLightV2("a \u0000 b"), "a  b");
});

test("VT-05 regression: copyContainment5Gram counts Unicode code points, not UTF-16 code units", () => {
  // 3 surrogate-pair emojis = 3 Unicode code points (< 5) even though JS UTF-16 .length === 6
  assert.equal(copyContainment5Gram("😀😀😀", "😀😀😀"), 0);
  assert.equal(copyContainment5Gram("😀😀😀😀", "😀😀😀😀"), 0);
  // 5 Unicode code points -> 1 distinct 5-gram matching itself
  assert.equal(copyContainment5Gram("😀😀😀😀😀", "😀😀😀😀😀"), 1);
  // 5-gram with combining accent normalized via NFC
  assert.equal(copyContainment5Gram("e\u0301e\u0301e\u0301e\u0301", "éééé"), 0);
  assert.equal(copyContainment5Gram("e\u0301e\u0301e\u0301e\u0301e\u0301", "ééééé"), 1);
  // Post-lowercase whitespace collapse matching copy_signal.py
  assert.equal(copyContainment5Gram("A \u0000 B C D", "a b c d"), 1);
});

test("sim-math routeReviewV1 and evaluateClaimSupport match deterministic contracts", () => {
  assert.equal(routeReviewV1([0.88, 0.04, 0.04, 0.04], "MISMATCH", "display_only").bucket, "product");
  assert.equal(routeReviewV1([0.88, 0.04, 0.04, 0.04], "MISMATCH", "active").bucket, "context_mismatch");
  assert.equal(routeReviewV1([0.45, 0.2, 0.2, 0.15], "MATCH", "display_only").bucket, "uncertain");
  const agg = evaluateClaimSupport(2, 2, 2);
  assert.equal(agg.strengths, true);
  assert.equal(agg.weaknesses, true);
  assert.equal(agg.mixed, true);
  assert.equal(agg.lowSupport, true);
});

test("RECORDED_DEMO explicitly labels RECORDED_EXECUTION and contains truthful VT-06 measured stages", () => {
  const prodTrace = RECORDED_DEMO.recordedProductReport.trace;
  const singleTrace = RECORDED_DEMO.recordedSingleReview.trace;
  assert.equal(prodTrace.source, "RECORDED_EXECUTION");
  assert.equal(prodTrace.execution_model, "per_review_aggregated");
  assert.equal(singleTrace.source, "RECORDED_EXECUTION");
  assert.equal(singleTrace.execution_model, "sequential_single_review");
  assert.equal(RECORDED_DEMO.recordedProductReport.counts.valid, 12);
  assert.deepEqual(
    prodTrace.stages.map((s) => s.id),
    ["validation", "target_detection", "preprocessing", "guard_inference", "routing", "insight", "matchgate", "aggregation"],
  );
  const cal = singleTrace.stages.find((s) => s.id === "calibration");
  assert.ok(cal);
  assert.equal(cal.duration_ms, null);
  assert.equal(cal.timing_scope, "fused_unmeasured");
  assert.equal(cal.summary.includes("< 0,01"), false);
  assert.ok(singleTrace.stages.some((s) => s.id === "insight" && s.status === "skipped"));
});
