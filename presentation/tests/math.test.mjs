import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  computeMetricsFromConfusion,
  copyContainment5Gram,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
} from "../src/lib/math.ts";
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
