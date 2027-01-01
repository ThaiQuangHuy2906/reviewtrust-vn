import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  S06B_QUERY_PRESETS,
  S06B_WINDOW_KEYS,
  computeMaskedMeanPooling,
  computeMetricsFromConfusion,
  computeS06bAttention,
  computeScaledDotAttention,
  copyContainment5Gram,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
} from "../src/lib/math.ts";
import { isConvexCombination3D, project3D } from "../src/lib/proj3d.ts";
import { RELEASE3_DEPLOYED } from "../src/data/release3.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const evSrc = fs.readFileSync(path.join(__dirname, "../src/data/evidence.generated.ts"), "utf8");
const evMatch = evSrc.match(/export const VIETTRUST_EVIDENCE = (\{[\s\S]*\}) as const;/);
assert.ok(evMatch, "evidence.generated.ts must contain VIETTRUST_EVIDENCE JSON object");
const EV = JSON.parse(evMatch[1]);

test("softmaxWithTemp preserves argmax for any positive T and matches MIXED_EVIDENCE boundary", () => {
  const logits = [1.6, 0.25, 0.55, 0.35];
  const r1 = softmaxWithTemp(logits, 1.0);
  const r2 = softmaxWithTemp(logits, 1.212031);
  const r3 = softmaxWithTemp(logits, 2.5);
  assert.equal(r1.label, "NO-SPAM");
  assert.equal(r2.label, "NO-SPAM");
  assert.equal(r3.label, "NO-SPAM");
  assert.equal(r1.decisionState, "NO_SPAM_TOP");
  assert.equal(r2.decisionState, "MIXED_EVIDENCE");
  assert.equal(r3.decisionState, "MIXED_EVIDENCE");
  const sum = r2.probs.reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(sum - 1) < 1e-12);
});

test("softmaxWithTemp obeys fixed tie-breaking order [NO-SPAM, SPAM-1, SPAM-2, SPAM-3]", () => {
  const res = softmaxWithTemp([0, 0, 0, 0], 1.0);
  assert.equal(res.label, "NO-SPAM");
  assert.equal(res.decisionState, "MIXED_EVIDENCE");
});

test("projectLightV2 performs single-pass HTML unescape, NFC, whitespace collapse, and control strip", () => {
  assert.equal(projectLightV2("  A &amp;lt; B\t\nC\u0007  "), "A &lt; B C");
  assert.equal(projectLightV2("e\u0301"), "\u00e9");
  assert.equal(projectLightV2("&eacute;"), "\u00e9");
  assert.equal(projectLightV2("&#1114112;"), "\uFFFD");
  assert.equal(projectLightV2("&#0; &#128; &#55296;"), "\uFFFD \u20AC \uFFFD");
  assert.equal(projectLightV2("a\u001cb\u0085c"), "a b c");
});

test("copyContainment5Gram detects copied description text accurately using Unicode code points", () => {
  const desc = "Tai nghe bluetooth pin trâu 30 giờ chống ồn chủ động";
  const spam1 = "Tai nghe bluetooth pin trâu 30 giờ chống ồn chủ động";
  const normal = "Giao nhanh đóng gói cẩn thận";
  assert.equal(copyContainment5Gram(spam1, desc), 1);
  assert.ok(copyContainment5Gram(normal, desc) < 0.1);
  assert.equal(copyContainment5Gram("😀😀😀", "😀😀😀"), 0);
  assert.equal(copyContainment5Gram("😀😀😀😀😀", "😀😀😀😀😀"), 1);
});

test("selectDescriptionWindows matches ML_SPEC §6.2 half-up index formula", () => {
  assert.deepEqual(selectDescriptionWindows(6, 3), [0, 3, 5]);
  assert.deepEqual(selectDescriptionWindows(3, 4), [0, 1, 2]);
  assert.deepEqual(selectDescriptionWindows(7, 4), [0, 2, 4, 6]);
  assert.deepEqual(selectDescriptionWindows(1, 4), [0]);
});

test("routeReviewV1 matches SYSTEM_SPEC §4 fixtures for display_only vs active", () => {
  const rDisplay = routeReviewV1([0.85, 0.05, 0.05, 0.05], "MISMATCH", "display_only");
  assert.equal(rDisplay.bucket, "product");
  const rActive = routeReviewV1([0.85, 0.05, 0.05, 0.05], "MISMATCH", "active");
  assert.equal(rActive.bucket, "context_mismatch");
  assert.equal(rActive.label, "NO-SPAM");
  const rService = routeReviewV1([0.1, 0.05, 0.8, 0.05], "MISMATCH", "active");
  assert.equal(rService.bucket, "service");
  const rMixed = routeReviewV1([0.45, 0.2, 0.2, 0.15], "MATCH", "display_only");
  assert.equal(rMixed.decisionState, "MIXED_EVIDENCE");
  assert.equal(rMixed.bucket, "uncertain");
});

test("computeMetricsFromConfusion reproduces exact M4 Test Macro-F1 and Accuracy from confusion matrix", () => {
  const m = computeMetricsFromConfusion(EV.reviewguard.m4Test.confusion);
  assert.equal(m.total, 3963);
  assert.ok(Math.abs(m.macroF1 - EV.reviewguard.m4Test.macroF1) < 1e-5);
  assert.ok(Math.abs(m.accuracy - EV.reviewguard.m4Test.accuracy) < 1e-5);
});

test("evidence layer invariants match frozen checkpoints", () => {
  assert.ok(Math.abs(EV.reviewguard.m4Test.macroF1 - 0.771801) < 1e-5);
  assert.ok(Math.abs(EV.reviewguard.m5Test.macroF1 - 0.755826) < 1e-5);
  assert.ok(Math.abs(EV.reviewguard.m2wTest.macroF1 - 0.720267) < 1e-5);
  assert.equal(EV.reviewguard.calibration.devInSample.M4.temperature.toFixed(6), "1.212031");
  assert.equal(EV.matchgate.runtimeMode, "display_only");
  assert.equal(EV.project.deployedRelease.bundleId, "2377ef1b19bb");
});

test("RELEASE3_DEPLOYED matches committed release3 acceptance and R05 JSONs exactly", () => {
  const acceptance = JSON.parse(
    fs.readFileSync(path.join(__dirname, "../../reproducibility/release/release3_azure_acceptance.json"), "utf8"),
  );
  const load = JSON.parse(
    fs.readFileSync(path.join(__dirname, "../../reproducibility/release/release3_r05_load_test.json"), "utf8"),
  );

  assert.equal(RELEASE3_DEPLOYED.tag, acceptance.release_tag);
  assert.equal(RELEASE3_DEPLOYED.sourceCommit, acceptance.source_commit);
  assert.equal(RELEASE3_DEPLOYED.shortCommit, acceptance.source_commit.slice(0, 7));
  assert.equal(RELEASE3_DEPLOYED.bundleId, acceptance.bundle_id);
  assert.equal(RELEASE3_DEPLOYED.ociIndexDigest, acceptance.oci_index_digest);
  assert.equal(RELEASE3_DEPLOYED.publicUrl, acceptance.azure_target.url);
  assert.equal(RELEASE3_DEPLOYED.rollback.tag, acceptance.azure_target.rollback_target.release_tag);
  assert.equal(RELEASE3_DEPLOYED.rollback.bundleId, acceptance.azure_target.rollback_target.bundle_id);
  assert.equal(RELEASE3_DEPLOYED.coldStartS, acceptance.r04_cold_start_zero_replicas.cold_start_s);
  assert.equal(
    RELEASE3_DEPLOYED.memory.cgroupPeakGiB,
    acceptance.r03_local_docker_verification.memory_under_2user_load_60s.cgroup_v2_peak_gib,
  );
  assert.equal(
    RELEASE3_DEPLOYED.memory.procSumVmHwmGiB,
    acceptance.r03_local_docker_verification.memory_under_2user_load_60s.proc_sum_vmhwm_gib,
  );
  assert.equal(RELEASE3_DEPLOYED.audit.appFilesAllowed, acceptance.r03_local_docker_verification.app_audit.app_actual);
  assert.equal(RELEASE3_DEPLOYED.audit.layersScanned, acceptance.r06_streaming_oci_credential_scan.layers_scanned);
  assert.equal(
    RELEASE3_DEPLOYED.audit.layerFilesScanned,
    acceptance.r06_streaming_oci_credential_scan.layer_files_scanned,
  );
  assert.equal(
    RELEASE3_DEPLOYED.audit.credentialMatchesOutsideHfXet,
    acceptance.r06_streaming_oci_credential_scan.credential_matches_outside_hf_xet_elf_symbols,
  );

  assert.equal(RELEASE3_DEPLOYED.r05.durationS, load.duration_s);
  assert.equal(RELEASE3_DEPLOYED.r05.concurrentUsers, load.concurrent_users);
  assert.equal(RELEASE3_DEPLOYED.r05.totalRequests, load.overall.total_requests);
  assert.equal(RELEASE3_DEPLOYED.r05.http200, load.overall.ok_count);
  assert.equal(RELEASE3_DEPLOYED.r05.http429, load.overall.status_counts["429"]);
  assert.equal(RELEASE3_DEPLOYED.r05.http5xx, 0);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.analyze.p50s, load.endpoints.analyze.p50_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.analyze.p95s, load.endpoints.analyze.p95_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.explain.p50s, load.endpoints.explain.p50_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.explain.p95s, load.endpoints.explain.p95_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.product50.p50s, load.endpoints.product_50.p50_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.product50.p95s, load.endpoints.product_50.p95_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.batch200.p50s, load.endpoints.batch_200.p50_s);
  assert.equal(RELEASE3_DEPLOYED.r05.endpoints.batch200.maxS, load.endpoints.batch_200.max_s);
});

test("computeMaskedMeanPooling excludes special and padding tokens with exact arithmetic", () => {
  const vectors = [
    [0.9, -0.4, 0.6], // <s> (special -> excluded)
    [0.9, 0.3, -0.3], // Pin (kept)
    [0.3, 0.6, 0.0], // dùng (kept)
    [0.6, 0.3, 0.6], // ổn (kept)
    [0.0, 0.0, 0.0], // <pad> (padding -> excluded)
  ];
  const res = computeMaskedMeanPooling(vectors, [1, 1, 1, 1, 0], [1, 0, 0, 0, 0]);
  assert.deepEqual(res.keepMask, [0, 1, 1, 1, 0]);
  assert.equal(res.keptCount, 3);
  assert.equal(res.denom, 3);
  assert.ok(Math.abs(res.pooled[0] - 0.6) < 1e-12);
  assert.ok(Math.abs(res.pooled[1] - 0.4) < 1e-12);
  assert.ok(Math.abs(res.pooled[2] - 0.1) < 1e-12);

  // Empty content mask clamps denominator to 1 and yields zero vector (neural.py parity)
  const emptyRes = computeMaskedMeanPooling([[1, 2], [3, 4]], [1, 0], [1, 0]);
  assert.equal(emptyRes.keptCount, 0);
  assert.equal(emptyRes.denom, 1);
  assert.deepEqual(emptyRes.pooled, [0, 0]);
});

test("computeScaledDotAttention masks padding with -Infinity and returns weighted sum (not argmax)", () => {
  const query = [1.1, 0.3];
  const keys = [
    [1.2, 0.2], // W1
    [0.4, 1.0], // W2
    [-0.2, 0.3], // W3
    [9.9, 9.9], // W4 (<pad>, masked out despite huge values)
  ];
  const res = computeScaledDotAttention(query, keys, [1, 1, 1, 0], Math.SQRT2);
  assert.equal(res.scaledScores[3], -Infinity);
  assert.equal(res.weights[3], 0);
  const weightSum = res.weights.reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(weightSum - 1) < 1e-12);
  // Proves weighted aggregation: all valid windows contribute and result differs from argmax window W1
  assert.ok(res.weights[0] > res.weights[1] && res.weights[1] > res.weights[2] && res.weights[2] > 0.1);
  assert.ok(Math.abs(res.weightedSum[0] - keys[0][0]) > 0.2);
  // Verify exact linear combination
  const expected0 =
    res.weights[0] * keys[0][0] + res.weights[1] * keys[1][0] + res.weights[2] * keys[2][0];
  const expected1 =
    res.weights[0] * keys[0][1] + res.weights[1] * keys[1][1] + res.weights[2] * keys[2][1];
  assert.ok(Math.abs(res.weightedSum[0] - expected0) < 1e-12);
  assert.ok(Math.abs(res.weightedSum[1] - expected1) < 1e-12);
});

test("project3D produces deterministic finite coordinates and responds to spherical camera orbit", () => {
  const camDefault = { azimuthDeg: 42, elevationDeg: 24, distance: 9.2, scale: 186, cx: 356, cy: 318 };
  const camTop = { ...camDefault, azimuthDeg: 44, elevationDeg: 54 };
  const camSide = { ...camDefault, azimuthDeg: 16, elevationDeg: 16 };

  const oDef = project3D([0, 0, 0], camDefault);
  const w1Def = project3D([1.4, 0.2, 0.1], camDefault);
  const w3Def = project3D([0.1, 0.2, 1.3], camDefault);
  const w3Top = project3D([0.1, 0.2, 1.3], camTop);
  const w1Side = project3D([1.4, 0.2, 0.1], camSide);

  for (const p of [oDef, w1Def, w3Def, w3Top, w1Side]) {
    assert.ok(Number.isFinite(p.u) && Number.isFinite(p.v) && Number.isFinite(p.depth));
    assert.ok(p.persp > 0);
  }
  assert.equal(oDef.depth, 0);
  assert.ok(w1Def.depth > 0 && w3Def.depth > 0);
  // +Z axis must project higher on screen (smaller SVG y) than origin
  assert.ok(w3Def.v < oDef.v);
  // Orbiting camera changes projected screen positions
  assert.ok(Math.hypot(w3Def.u - w3Top.u, w3Def.v - w3Top.v) > 10);
  assert.ok(Math.hypot(w1Def.u - w1Side.u, w1Def.v - w1Side.v) > 10);
});

test("S06b 3D attention presets use exact 1-decimal inputs with zero display/computation discrepancy and convex hull closure", () => {
  const expected = [
    { label: "Nhắc Pin", expS: [1.01, 0.39, 0.18], expA: [0.51, 0.27, 0.22], expD: [0.79, 0.53, 0.39] },
    { label: "Nhắc Chống ồn", expS: [0.39, 1.02, 0.23], expA: [0.27, 0.50, 0.23], expD: [0.50, 0.80, 0.43] },
    { label: "Nhắc Bảo hành", expS: [0.25, 0.38, 0.80], expA: [0.26, 0.29, 0.45], expD: [0.47, 0.55, 0.66] },
    { label: "Pin + Chống ồn", expS: [0.93, 0.94, 0.25], expA: [0.40, 0.40, 0.20], expD: [0.66, 0.68, 0.38] },
  ];
  assert.equal(S06B_QUERY_PRESETS.length, expected.length);
  const keys = S06B_WINDOW_KEYS.map((w) => w.vec);
  const outputs = expected.map((p, idx) => {
    const { preset, result: res } = computeS06bAttention(idx);
    assert.equal(preset.label, p.label);
    // Every input coordinate must be exact at 1 decimal place (zero hidden truncation between display and computation)
    for (const v of preset.r) {
      assert.equal(Number(v.toFixed(1)), v, `Preset ${p.label} coordinate ${v} must be exact 1-decimal`);
    }
    assert.equal(res.scaledScores[3], -Infinity);
    assert.equal(res.weights[3], 0);
    assert.ok(Math.abs(res.weights.reduce((a, b) => a + b, 0) - 1) < 1e-12);
    // Displayed 2-decimal weights must sum exactly to 1.00 across all 4 queries
    const displayedAlphaSum = res.weights
      .slice(0, 3)
      .reduce((acc, w) => acc + Number(w.toFixed(2)), 0);
    assert.ok(
      Math.abs(displayedAlphaSum - 1.0) < 1e-9,
      `Preset ${p.label} rounded weights sum to ${displayedAlphaSum} != 1.00`,
    );
    assert.deepEqual(
      res.scaledScores.slice(0, 3).map((x) => Number(x.toFixed(2))),
      p.expS,
      `Preset ${p.label} s_k mismatch`,
    );
    assert.deepEqual(
      res.weights.slice(0, 3).map((x) => Number(x.toFixed(2))),
      p.expA,
      `Preset ${p.label} alpha_k mismatch`,
    );
    assert.deepEqual(
      res.weightedSum.map((x) => Number(x.toFixed(2))),
      p.expD,
      `Preset ${p.label} d mismatch`,
    );
    assert.equal(
      isConvexCombination3D(
        [res.weightedSum[0], res.weightedSum[1], res.weightedSum[2]],
        [
          [keys[0][0], keys[0][1], keys[0][2]],
          [keys[1][0], keys[1][1], keys[1][2]],
          [keys[2][0], keys[2][1], keys[2][2]],
        ],
        [res.weights[0], res.weights[1], res.weights[2]],
      ),
      true,
    );
    return res;
  });
  // Dominant weight tracks aligned synthetic axis
  assert.ok(outputs[0].weights[0] > outputs[0].weights[1] && outputs[0].weights[0] > outputs[0].weights[2]);
  assert.ok(outputs[1].weights[1] > outputs[1].weights[0] && outputs[1].weights[1] > outputs[1].weights[2]);
  assert.ok(outputs[2].weights[2] > outputs[2].weights[0] && outputs[2].weights[2] > outputs[2].weights[1]);
  assert.ok(outputs[3].weights[0] > outputs[3].weights[2] && outputs[3].weights[1] > outputs[3].weights[2]);
});
