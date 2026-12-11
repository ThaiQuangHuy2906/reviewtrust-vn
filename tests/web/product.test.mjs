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

test("dashboard shows claims, evidence and case-safe errors at the DOM boundary", async (t) => {
  class Element {
    value = ""; textContent = ""; hidden = false; disabled = false;
    children = []; events = {}; attributes = {}; files = []; options = [];
    constructor(tag = "", namespaceURI = null) { this.tag = tag; this.namespaceURI = namespaceURI; }
    addEventListener(event, action) { this.events[event] = action; }
    querySelector() { return button; }
    setAttribute(key, value) { this.attributes[key] = value; }
    removeAttribute(key) { delete this.attributes[key]; }
    append(...children) { this.children.push(...children); }
    replaceChildren() { this.children = []; }
    get firstChild() { return this.children[0]; }
    get childElementCount() { return this.children.length; }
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
    ASPECT_MODEL_UNVALIDATED_CATEGORY: "Mô hình khía cạnh chưa được kiểm định cho danh mục này",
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
  const modelMeta = {
    bundle_id: "initialbundle", model_id: "M4", insight_model_id: "I2",
    inference_mode: "review_only", calibration: { applied: true, temperature: 1.21 },
  };
  globalThis.fetch = async (url, init) => {
    if (url === "/api/v1/model") return Response.json(modelMeta);
    assert.equal(url, "/api/v1/product/analyze");
    assert.deepEqual(JSON.parse(init.body).reviews, [{ text: literal }, { text: "Pin tốt" }]);
    return Response.json(report);
  };
  await import("../../web/js/product.js");
  await new Promise((resolve) => setTimeout(resolve, 0));
  assert.ok(find("model-status").textContent.includes("initialbundle"));
  find("reviews").value = `${literal}\nPin tốt`;
  const submit = () => find("product-form").events.submit({ preventDefault() {} });
  const importSubmit = () => find("import-form").events.submit({ preventDefault() {} });
  const edit = (id) => find("product-form").events.input({ target: find(id) });
  await submit();
  assert.equal(find("product-report").hidden, false);
  assert.ok(find("model-status").textContent.includes("bundle test"));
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
  rendered.find((element) => element.className === "product-filters").events.change();
  assert.equal(walk(find("product-report")).some(
    (element) => element.tag === "summary" && element.textContent.startsWith("r1 ·"),
  ), false);
  globalThis.fetch = async () => Response.json({ message: literal }, { status: 422 });
  await submit();
  assert.equal(find("product-report").hidden, true);
  assert.equal(find("product-status").textContent, `Hãy kiểm tra lại nội dung nhập. ${literal}`);
  assert.equal(button.disabled, false);
  globalThis.fetch = async () => Response.json({ ...report, counts: { ...report.counts, valid: 0 } });
  await submit();
  assert.equal(find("product-report").hidden, true);
  assert.ok(find("product-status").textContent.includes("Phản hồi API không hợp lệ"));
  assert.equal(button.disabled, false);
  let settleOld;
  globalThis.fetch = async () => new Promise((resolve) => { settleOld = resolve; });
  const old = submit();
  assert.equal(button.disabled, true);
  edit("reviews");
  globalThis.fetch = async () => Response.json({ ...report, bundle_id: "newer" });
  await submit();
  settleOld(Response.json({ ...report, bundle_id: "stale" }));
  await old;
  const parts = walk(find("product-report"));
  assert.ok(parts.some((element) => element.textContent.includes("newer")));
  assert.ok(parts.every((element) => !element.textContent.includes("stale")));

  // An import that completes during analysis supersedes the form and its running report.
  let resolveImport;
  let resolveAnalysis;
  let importSignal;
  globalThis.fetch = (url, { signal }) => new Promise((resolve) => {
    if (url === "/api/v1/product/import") {
      resolveImport = resolve;
      importSignal = signal;
    } else if (url === "/api/v1/product/analyze") resolveAnalysis = resolve;
    else throw new Error("Unexpected request");
  });
  const importResponse = () => Response.json({
    product: { name: "Sản phẩm mẫu" },
    reviews: [{ text: "Pin dùng ổn." }],
    notice: "Review được nhập từ Tiki.",
  });
  find("import-url").value = "https://tiki.vn/p123.html";
  const importing = importSubmit();
  const analyzing = submit();
  assert.equal(button.disabled, true);
  resolveImport(importResponse());
  await importing;
  resolveAnalysis(Response.json({ ...report, bundle_id: "superseded" }));
  await analyzing;
  assert.equal(find("reviews").value, "Pin dùng ổn.");
  assert.equal(find("product-report").hidden, true);
  assert.equal(button.disabled, false);
  assert.equal(Object.hasOwn(find("product-report").attributes, "aria-busy"), false);
  assert.equal(find("product-status").textContent, "");

  await t.test("retains Tiki source while imported reviews remain after a failed retry", async () => {
    const retry = importSubmit();
    const shownDuringRetry = !find("import-notice").hidden;
    resolveImport(Response.json({}, { status: 502 }));
    await retry;
    assert.equal(shownDuringRetry, true);
    assert.equal(find("import-notice").hidden, false);
    assert.equal(find("reviews").value, "Pin dùng ổn.");
    find("import-url").value = "https://tiki.vn/p124.html";
    find("import-url").events.input();
    assert.equal(find("import-status").textContent, "");
    assert.equal(find("import-notice").hidden, false);
  });

  for (const [name, replace] of [
    ["manual text", () => { find("reviews").value = "Review viết tay."; edit("reviews"); }],
    ["a sample product", () => find("sample").events.change({ target: { value: "0" } })],
  ]) {
    await t.test(`clears Tiki source when ${name} replaces imported reviews`, async () => {
      const pending = importSubmit();
      resolveImport(importResponse());
      await pending;
      assert.equal(find("import-notice").hidden, false);
      replace();
      assert.equal(find("import-notice").hidden, true);
      assert.equal(find("import-status").textContent, "");
    });
  }

  await t.test("shows Tiki source only when imported text is selected instead of a CSV", async () => {
    const pending = importSubmit();
    resolveImport(importResponse());
    await pending;
    const csv = find("csv");
    csv.files = [new File(["review_text\nMàn hình rõ.\n"], "reviews.csv")];
    edit("csv");
    const hiddenDuringCsv = find("import-notice").hidden;
    const statusDuringCsv = find("import-status").textContent;
    csv.files = [];
    edit("csv");
    assert.equal(hiddenDuringCsv, true);
    assert.equal(statusDuringCsv, "");
    assert.equal(find("import-notice").hidden, false);
    assert.equal(find("reviews").value, "Pin dùng ổn.");
  });

  // Editing the form cancels an outstanding import and its loading status.
  const canceledImport = importSubmit();
  assert.equal(find("import-btn").disabled, true);
  find("reviews").value = "Review viết tay.";
  edit("reviews");
  assert.equal(importSignal.aborted, true);
  resolveImport(Response.json({
    product: { name: "Sản phẩm cũ" },
    reviews: [{ text: "Review đến muộn." }],
    notice: "Review được nhập từ Tiki.",
  }));
  await canceledImport;
  assert.equal(find("reviews").value, "Review viết tay.");
  assert.equal(find("import-btn").disabled, false);
  assert.equal(find("import-status").textContent, "");

  const canceledByUrl = importSubmit();
  find("import-url").value = "https://tiki.vn/p125.html";
  find("import-url").events.input();
  assert.equal(importSignal.aborted, true);
  resolveImport(Response.json({
    product: { name: "Sản phẩm cũ" },
    reviews: [{ text: "Review đến muộn." }],
    notice: "Review được nhập từ Tiki.",
  }));
  await canceledByUrl;
  assert.equal(find("reviews").value, "Review viết tay.");
  assert.equal(find("import-btn").disabled, false);
  assert.equal(find("import-status").textContent, "");

  await t.test("report timeout leaves a newer import active", async (probe) => {
    let expire;
    const nativeSetTimeout = globalThis.setTimeout;
    probe.mock.method(globalThis, "setTimeout", (callback, delay) => {
      if (delay !== 100_000) return nativeSetTimeout(callback, delay);
      expire = callback;
      return null;
    });
    const reportPending = submit();
    const importPending = importSubmit();
    expire();
    const importAborted = importSignal.aborted;
    const reportCanRetry = !button.disabled && !Object.hasOwn(find("product-report").attributes, "aria-busy");
    resolveAnalysis(Response.json(report));
    resolveImport(importResponse());
    await Promise.all([reportPending, importPending]);
    assert.equal(importAborted, false);
    assert.equal(reportCanRetry, true);
    assert.equal(find("reviews").value, "Pin dùng ổn.");
  });
});
