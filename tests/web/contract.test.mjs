import test from "node:test";
import assert from "node:assert/strict";
import { LABELS, STATES, codepoints, formatExplanationWord, signedDelta, validatePrediction,
  validateExplanation, requestJson, errorMessage, RequestError, RequestSlot, retrySeconds } from "../../web/js/contract.js";

function response(state = "NO_SPAM_TOP") {
  const probabilities = state === "SPAM_TOP"
    ? { "NO-SPAM": .1, "SPAM-1": .15, "SPAM-2": .6, "SPAM-3": .15 }
    : state === "MIXED_EVIDENCE"
      ? { "NO-SPAM": .4, "SPAM-1": .2, "SPAM-2": .2, "SPAM-3": .2 }
      : { "NO-SPAM": .6, "SPAM-1": .1, "SPAM-2": .1, "SPAM-3": .2 };
  return { bundle_id: "fixture-only", model_id: "M1_experimental", inference_mode: "review_only",
    calibration: { applied: false, temperature: 1 }, warnings: ["M1_UNCALIBRATED_SMOKE"],
    prediction: { label: state === "SPAM_TOP" ? "SPAM-2" : "NO-SPAM", decision_state: state,
      probabilities, spam_probability: 1 - probabilities["NO-SPAM"] } };
}
test("Unicode code points include astral emoji once and preserve ZWJ sequence", () => {
  assert.equal(codepoints("a🔋"), 2);
  assert.equal(codepoints("👩‍💻"), 3);
  assert.equal(codepoints("🔋".repeat(3000)), 3000);
  assert.equal(codepoints("🔋".repeat(3001)), 3001);
});
test("all API states are accepted without recalculating them from rounded display values", () => {
  for (const state of Object.keys(STATES)) assert.equal(validatePrediction(response(state)).prediction.decision_state, state);
  assert.match(LABELS["SPAM-2"][1], /trung thực/);
});
test("bad shapes, distributions, identities and calibration fail closed", () => {
  for (const edit of [
    (v) => { v.prediction.probabilities["NO-SPAM"] = NaN; },
    (v) => { v.prediction.probabilities.extra = 0; },
    (v) => { v.prediction.probabilities["SPAM-1"] = -.1; },
    (v) => { v.prediction.spam_probability = .9; },
    (v) => { v.prediction.decision_state = "UNKNOWN"; },
    (v) => { v.prediction.label = "toString"; },
    (v) => { v.calibration.applied = true; },
    (v) => { v.inference_mode = "context"; },
    (v) => { v.warnings = [null]; },
  ]) { const value = response(); edit(value); assert.throws(() => validatePrediction(value), /INVALID_RESPONSE/); }
  for (const value of [null, [], {}, "html"]) assert.throws(() => validatePrediction(value));
});
test("transport preserves raw entities/Unicode and uses same-origin no-store", async () => {
  const payload = { review_text: "<img src=x> &amp;amp; 🔋" };
  await requestJson("/api/v1/analyze", { body: JSON.stringify(payload) }, async (url, options) => {
    assert.equal(url, "/api/v1/analyze");
    assert.equal(options.cache, "no-store");
    assert.equal(options.credentials, "same-origin");
    assert.deepEqual(JSON.parse(options.body), payload);
    return Response.json(response());
  });
});
test("HTTP error statuses, safe display strings and Retry-After survive malformed responses", async () => {
  for (const status of [413, 422, 429, 503, 500]) {
    await assert.rejects(() => requestJson("/", {}, async () => Response.json(
      { message: "<script>API message</script>" }, { status, headers: { "Retry-After": "12" } })),
    (error) => error instanceof RequestError && error.status === status && errorMessage(error).includes("<script>"));
    await assert.rejects(() => requestJson("/", {}, async () => new Response("<html>", { status })),
      (error) => error instanceof RequestError && error.status === status);
  }
  assert.match(errorMessage(new RequestError(429, "busy", 12)), /12 giây/);
  assert.match(errorMessage(new RequestError(503, "busy")), /chưa sẵn sàng/);
  assert.equal(retrySeconds("Mon, 01 Jan 2024 00:00:10 GMT", Date.parse("2024-01-01T00:00:00Z")), 10);
  assert.equal(retrySeconds("invalid"), null);
});
test("success with non-JSON/invalid JSON and network errors do not become predictions", async () => {
  for (const reply of [new Response("<html>"), new Response("{", { headers: { "Content-Type": "application/json" } })]) {
    await assert.rejects(() => requestJson("/", {}, async () => reply), /INVALID_RESPONSE/);
  }
  await assert.rejects(() => requestJson("/", {}, async () => { throw new TypeError("offline"); }));
  assert.match(errorMessage(new TypeError("offline")), /Nội dung vẫn được giữ/);
});
test("duplicate submit blocked; editing supersedes a late response and its cleanup", () => {
  const slot = new RequestSlot();
  const first = slot.begin();
  assert.equal(slot.begin(), null);
  slot.invalidate();
  assert.equal(first.signal.aborted, true);
  const second = slot.begin();
  assert.equal(slot.current(first), false);
  slot.finish(first);
  assert.equal(slot.begin(), null);
  assert.equal(slot.current(second), true);
  slot.finish(second);
  assert.notEqual(slot.begin(), null);
});
test("explanation validation accepts complete/partial/unavailable and rejects bad shapes", () => {
  const base = response("SPAM_TOP");
  const valid = {
    ...base,
    explanation: {
      status: "complete", method: "word_mask_occlusion_v1", reason: null, target: "SPAM-2",
      baseline_probability: 0.6, display_text: "giao_hàng nhanh", evaluated_words: 2, eligible_words: 2,
      top_positive: [{ word_index: 0, word: "giao_hàng", delta: 0.18 }],
      top_negative: [{ word_index: 1, word: "nhanh", delta: -0.04 }],
    },
  };
  assert.equal(validateExplanation(valid).explanation.status, "complete");
  assert.equal(formatExplanationWord("giao_hàng"), "giao hàng");
  assert.equal(signedDelta(0.18), "+0,180");
  assert.equal(signedDelta(-0.04), "−0,040");
  const unavailable = {
    ...base,
    explanation: {
      status: "unavailable", method: "word_mask_occlusion_v1", reason: "TIMEOUT", target: "SPAM-2",
      baseline_probability: 0.6, display_text: null, evaluated_words: 0, eligible_words: 0,
      top_positive: [], top_negative: [],
    },
  };
  assert.equal(validateExplanation(unavailable).explanation.reason, "TIMEOUT");
  for (const edit of [
    (e) => { e.status = "bad"; },
    (e) => { e.method = "other"; },
    (e) => { e.target = "INVALID"; },
    (e) => { e.baseline_probability = 1.5; },
    (e) => { e.top_positive = [{ word_index: -1, word: "x", delta: 0.1 }]; },
  ]) {
    const copy = structuredClone(valid);
    edit(copy.explanation);
    assert.throws(() => validateExplanation(copy), /INVALID_RESPONSE/);
  }
});
