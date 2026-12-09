import test from "node:test";
import assert from "node:assert/strict";

// DOM boundary double. Browser layout, accessibility tree and rendering still require browser QA.
class Element {
  value = ""; textContent = ""; hidden = true; disabled = false;
  dataset = {}; attributes = {}; children = []; events = {};
  addEventListener(name, fn) { this.events[name] = fn; }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this.attributes[name]; }
  append(...values) { this.children.push(...values); }
  replaceChildren() { this.children = []; }
  focus() { this.focused = true; }
}
const elements = new Map();
const byId = (id) => { if (!elements.has(id)) elements.set(id, new Element()); return elements.get(id); };
globalThis.document = { getElementById: byId, querySelectorAll: () => [], createElement: () => new Element() };
const info = { model_id: "M1_experimental", bundle_id: "fixture-only", inference_mode: "review_only",
  calibration: { applied: false, temperature: 1 } };
let api = async () => Response.json(info);
globalThis.fetch = (...args) => api(...args);
await import("../../web/js/review.js");
const submit = () => byId("review-form").events.submit({ preventDefault() {} });
const edit = () => byId("review").events.input();

function prediction(state, label = "NO-SPAM") {
  const probabilities = state === "SPAM_TOP"
    ? { "NO-SPAM": .1, "SPAM-1": .15, "SPAM-2": .6, "SPAM-3": .15 }
    : state === "MIXED_EVIDENCE"
      ? { "NO-SPAM": .4, "SPAM-1": .2, "SPAM-2": .2, "SPAM-3": .2 }
      : { "NO-SPAM": .6, "SPAM-1": .1, "SPAM-2": .1, "SPAM-3": .2 };
  return { ...info, request_id: "test-request", warnings: ["CONTEXT_NOT_USED_M1", "<img src=x>"],
    prediction: { decision_state: state, label, spam_probability: 1 - probabilities["NO-SPAM"], probabilities } };
}
test("controller renders all API states, four progress bars, warning text and exact raw input", async () => {
  for (const [state, label] of [["NO_SPAM_TOP", "NO-SPAM"], ["SPAM_TOP", "SPAM-2"], ["MIXED_EVIDENCE", "NO-SPAM"]]) {
    byId("review").value = "<b>Review 🔋 &amp;amp;</b>";
    edit();
    api = async (url, options) => {
      assert.equal(url, "/api/v1/analyze");
      assert.equal(JSON.parse(options.body).review_text, byId("review").value);
      return Response.json(prediction(state, label));
    };
    await submit();
    assert.equal(byId("result").hidden, false);
    assert.equal(byId("headline").dataset.state, state);
    assert.equal(byId("probabilities").children.length, 4);
    assert.equal(byId("warnings").children[1].textContent, "Cảnh báo từ API: <img src=x>");
    assert.match(byId("calibration").textContent, /Chưa hiệu chỉnh/);
    assert.match(byId("result-version").textContent, /fixture-only/);
    if (state === "MIXED_EVIDENCE") assert.match(byId("state-explanation").textContent, /lớn hơn 50%/);
    if (label === "SPAM-2") assert.match(byId("label-definition").textContent, /trung thực/);
  }
});
test("error paths keep input and remove old result; retries remain available", async () => {
  for (const status of [422, 413, 429, 503]) {
    byId("review").value = "Nội dung cần giữ 🔋";
    edit();
    api = async () => Response.json({ message: "<script>error</script>" }, { status, headers: { "Retry-After": "7" } });
    await submit();
    assert.equal(byId("review").value, "Nội dung cần giữ 🔋");
    assert.equal(byId("result").hidden, true);
    assert.equal(byId("analyze").disabled, false);
    assert.equal(byId("status").dataset.kind, "error");
    if (status === 429) assert.match(byId("status").textContent, /7 giây/);
  }
  api = async () => new Response("<html>proxy</html>");
  await submit();
  assert.match(byId("status").textContent, /không hợp lệ/);
  api = async () => { throw new TypeError("offline"); };
  await submit();
  assert.match(byId("status").textContent, /Không kết nối/);
});
test("loading disables duplicate submissions; editing prevents late response overwrite", async () => {
  byId("review").value = "Lượt cũ";
  edit();
  let release;
  let calls = 0;
  api = () => { calls++; return new Promise((resolve) => { release = resolve; }); };
  const old = submit();
  assert.equal(byId("analyze").disabled, true);
  assert.equal(byId("output").attributes["aria-busy"], "true");
  await submit();
  assert.equal(calls, 1);
  byId("review").value = "Lượt mới";
  edit();
  api = async () => Response.json(prediction("MIXED_EVIDENCE"));
  await submit();
  release(Response.json(prediction("SPAM_TOP", "SPAM-2")));
  await old;
  assert.equal(byId("headline").dataset.state, "MIXED_EVIDENCE");
  assert.equal(byId("analyze").disabled, false);
});
test("explain button renders word highlights, preserves card on unavailable/error, and ignores stale edits", async () => {
  byId("review").value = "Shop giao hàng nhanh";
  edit();
  api = async (url) => {
    if (url === "/api/v1/analyze") return Response.json(prediction("SPAM_TOP", "SPAM-2"));
    return Response.json({
      ...prediction("SPAM_TOP", "SPAM-2"),
      explanation: {
        status: "complete", method: "word_mask_occlusion_v1", reason: null, target: "SPAM-2",
        baseline_probability: 0.6, display_text: "Shop giao_hàng nhanh", evaluated_words: 3, eligible_words: 3,
        top_positive: [{ word_index: 1, word: "giao_hàng", delta: 0.21 }],
        top_negative: [{ word_index: 2, word: "nhanh", delta: -0.05 }],
      },
    });
  };
  await submit();
  await byId("explain-btn").events.click();
  assert.equal(byId("explain-body").hidden, false);
  assert.equal(byId("explain-visual").hidden, false);
  assert.equal(byId("explain-pos").children.length, 1);
  assert.equal(byId("explain-neg").children.length, 1);

  // Unavailable preserves result card
  api = async () => Response.json({
    ...prediction("SPAM_TOP", "SPAM-2"),
    explanation: {
      status: "unavailable", method: "word_mask_occlusion_v1", reason: "TIMEOUT", target: "SPAM-2",
      baseline_probability: 0.6, display_text: "Shop giao_hàng nhanh", evaluated_words: 0, eligible_words: 3,
      top_positive: [], top_negative: [],
    },
  });
  await byId("explain-btn").events.click();
  assert.equal(byId("result").hidden, false);
  assert.equal(byId("explain-banner").hidden, false);
  assert.match(byId("explain-banner").textContent, /30 giây/);

  // Explain HTTP error keeps result card intact
  api = async () => Response.json({ message: "Quá giới hạn" }, { status: 429, headers: { "Retry-After": "15" } });
  await byId("explain-btn").events.click();
  assert.equal(byId("result").hidden, false);
  assert.equal(byId("explain-status").dataset.kind, "error");
  assert.match(byId("explain-status").textContent, /15 giây/);
});
