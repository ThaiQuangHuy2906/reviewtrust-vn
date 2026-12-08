import assert from "node:assert/strict";
import { test } from "node:test";
import { parseReviewCsv } from "../../web/js/product-contract.mjs";

test("decodes quoted commas, newlines, quotes, CRLF and BOM", () => {
  assert.deepEqual(parseReviewCsv('\uFEFFreview_id,review_text\r\nr1,"Pin, tốt\n""mượt"""\r\n'), [
    { text: 'Pin, tốt\n"mượt"', review_id: "r1" },
  ]);
});

test("retains empty reviews for server error accounting", () => {
  assert.deepEqual(parseReviewCsv('review_text\n""\nTốt\n'), [{ text: "" }, { text: "Tốt" }]);
});

test("rejects missing headers, incomplete rows and malformed escaping", () => {
  for (const value of ["wrong\ntext", "review_text,review_id\ntext", 'review_text\n"bad', 'review_text\n"bad"x']) {
    assert.throws(() => parseReviewCsv(value));
  }
});

test("dashboard shows claims, evidence and case-safe errors at the DOM boundary", async () => {
  class Element {
    value = ""; textContent = ""; hidden = false; disabled = false;
    children = []; events = {}; attributes = {}; files = [];
    constructor(tag = "", namespaceURI = null) { this.tag = tag; this.namespaceURI = namespaceURI; }
    addEventListener(event, action) { this.events[event] = action; }
    querySelector() { return button; }
    setAttribute(key, value) { this.attributes[key] = value; }
    append(...children) { this.children.push(...children); }
    replaceChildren() { this.children = []; }
    get firstChild() { return this.children[0]; }
  }
  const button = new Element("button");
  const elements = new Map();
  const find = (id) => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  globalThis.document = {
    getElementById: find,
    createElement: (tag) => new Element(tag),
    createElementNS: (ns, tag) => new Element(tag, ns),
  };
  const literal = '<img src="x">';
  const contextWarnings = {
    CONTEXT_NOT_USED_M1: "M1 chỉ đọc review và bỏ qua ngữ cảnh sản phẩm.",
    CONTEXT_MISSING: "Thiếu mô tả sản phẩm. ReviewGuard chỉ đọc review.",
    CONTEXT_UNUSABLE_AFTER_PREPROCESSING: "Mô tả sản phẩm trống sau khi chuẩn hóa. ReviewGuard chỉ đọc review.",
    CONTEXT_MODEL_NOT_DEPLOYED: "ReviewGuard chạy ở chế độ chỉ đọc review.",
  };
  const report = {
    product: { name: literal, category: "UNK" },
    bundle_id: "test", versions: { guard_model_id: "M1", insight_model_id: "I0" },
    counts: { valid: 2, submitted: 2, product: 2, flagged: 0, service: 0, uncertain: 0, context_mismatch: 0 },
    guard_classes: { "NO-SPAM": 2 }, warnings: Object.keys(contextWarnings),
    strengths: [{ aspect_vi: "Pin", count: 2, support: 2, polarity: "POSITIVE", warnings: [],
      evidence: [{ review_id: "r1", clause: literal }] }],
    weaknesses: [], aspects: [],
    service: { reviews: 0, ser_acc_positive: 0, ser_acc_negative: 0, strengths: [], weaknesses: [] },
    reviews: [{ review_id: "r1", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP", pairs: [] }],
    errors: [],
  };
  globalThis.fetch = async (url, init) => {
    assert.equal(url, "/api/v1/product/analyze");
    assert.deepEqual(JSON.parse(init.body).reviews, [{ text: literal }, { text: "Pin tốt" }]);
    return Response.json(report);
  };
  await import("../../web/js/product.js");
  find("reviews").value = `${literal}\nPin tốt`;
  const submit = () => find("product-form").events.submit({ preventDefault() {} });
  await submit();
  assert.equal(find("product-report").hidden, false);
  function walk(element) {
    return [element, ...element.children.filter((child) => child instanceof Element).flatMap(walk)];
  }
  const rendered = walk(find("product-report"));
  for (const [code, message] of Object.entries(contextWarnings)) {
    assert.ok(rendered.some((element) => element.textContent === message), code);
    assert.ok(rendered.every((element) => element.textContent !== code), code);
  }
  assert.equal(rendered.find((element) => element.tag === "mark").textContent, literal);
  assert.equal(rendered.some((element) => element.tag === "img"), false);
  const select = rendered.find((element) => element.tag === "select");
  select.value = "uncertain";
  select.events.change();
  assert.equal(walk(find("product-report")).some(
    (element) => element.tag === "summary" && element.textContent.startsWith("r1 ·"),
  ), false);
  globalThis.fetch = async () => Response.json({ message: literal }, { status: 422 });
  await submit();
  assert.equal(find("product-report").hidden, true);
  assert.equal(find("product-status").textContent, literal);
  assert.equal(button.disabled, false);
});
