import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { parseReviewCsv } from "../../web/js/product-contract.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const webDir = path.resolve(__dirname, "..", "..", "web");

test("product UI avoids conflating distinct reviews with independent observations (Finding 4.1)", () => {
  const indexHtml = fs.readFileSync(path.join(webDir, "index.html"), "utf8");
  const productJs = fs.readFileSync(path.join(webDir, "js", "product.js"), "utf8");
  assert.equal(indexHtml.includes("đánh giá độc lập"), false);
  assert.equal(productJs.includes("đánh giá độc lập"), false);
  assert.ok(indexHtml.includes("đánh giá riêng biệt"));
  assert.ok(productJs.includes("đánh giá riêng biệt"));
});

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
    (element) => element.tag === "summary" && element.textContent.startsWith("r1:"),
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

  await t.test("journey diagram models product U service SER&ACC flow, separated metrics and display_only MatchGate (Finding 4.2)", async () => {
    const crossFlowReport = {
      product: { name: "Điện thoại TestX", category: "Điện Thoai - Máy Tính" },
      bundle_id: "crossflow01",
      versions: { guard_model_id: "M4", insight_model_id: "I2", relevance_mode: "display_only", m_min: 2 },
      counts: { valid: 3, submitted: 3, product: 2, service: 0, flagged: 1, uncertain: 0, context_mismatch: 0 },
      guard_classes: { "NO-SPAM": 2, "SPAM-3": 1 },
      warnings: ["FEW_USABLE_REVIEWS"],
      strengths: [{
        aspect: "BATTERY", aspect_vi: "Pin", polarity: "POSITIVE", count: 2, support: 2, mixed: false,
        warnings: ["LOW_SUPPORT"],
        evidence: [
          { review_id: "r1", clause: "Pin trâu", score: 0.92 },
          { review_id: "r2", clause: "Pin bền", score: 0.88 },
        ],
      }],
      weaknesses: [],
      aspects: [{ aspect: "BATTERY", aspect_vi: "Pin", positive: 2, neutral: 0, negative: 0, support: 2 }],
      service: {
        reviews: 0,
        ser_acc_positive: 2,
        ser_acc_negative: 0,
        strengths: [{
          aspect: "SER&ACC", aspect_vi: "Dịch vụ & phụ kiện", polarity: "POSITIVE", count: 2, support: 2, mixed: false,
          warnings: ["LOW_SUPPORT"],
          evidence: [
            { review_id: "r1", clause: "giao nhanh", score: 0.91 },
            { review_id: "r2", clause: "đóng gói kỹ", score: 0.85 },
          ],
        }],
        weaknesses: [],
      },
      reviews: [
        {
          review_id: "r1", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP",
          match: { status: "MATCH", reason: "COMPATIBLE_ASPECT", evidence: "Pin trâu" },
          pairs: [
            { pair: "BATTERY#POSITIVE", score: 0.92, clause: "Pin trâu" },
            { pair: "SER&ACC#POSITIVE", score: 0.91, clause: "giao nhanh" },
          ],
        },
        {
          review_id: "r2", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP",
          match: { status: "MISMATCH", reason: "OTHER_PRODUCT_TYPE", evidence: "máy in" },
          pairs: [
            { pair: "BATTERY#POSITIVE", score: 0.88, clause: "Pin bền" },
            { pair: "SER&ACC#POSITIVE", score: 0.85, clause: "đóng gói kỹ" },
          ],
        },
        {
          review_id: "r3", label: "SPAM-3", bucket: "flagged", decision_state: "SPAM_TOP",
          match: null, pairs: [],
        },
      ],
      errors: [],
    };
    find("reviews").value = "Pin trâu, giao nhanh\nPin bền, đóng gói kỹ, máy in\nOk nhận xu";
    globalThis.fetch = async () => Response.json(crossFlowReport);
    await submit();
    const nodes = walk(find("product-report"));
    const texts = nodes.map((el) => el.textContent);

    // Finding 4.1 rendered copy
    assert.ok(texts.some((txt) => txt.includes("ít nhất 2 đánh giá riêng biệt")));
    assert.equal(texts.some((txt) => txt.includes("đánh giá độc lập")), false);

    // Conceptual flow labeling & ARIA group role
    const journeySvg = nodes.find((el) => el.tag === "svg" && el.attributes.class === "journey-svg");
    assert.ok(journeySvg);
    assert.equal(journeySvg.attributes.role, "group");
    assert.ok(texts.some((txt) => txt.includes("Sơ đồ luồng khái niệm, độ rộng nhánh không hàm ý tỷ lệ định lượng")));

    // Product -> Product AND active Product -> Service (SER&ACC) cross-flow without inflating total reviews
    const prodToProd = nodes.find((el) => el.attributes["data-flow"] === "product-to-product");
    const prodToSvc = nodes.find((el) => el.attributes["data-flow"] === "product-to-service");
    assert.ok(prodToProd);
    assert.ok(prodToSvc);
    assert.equal(prodToSvc.attributes["data-ser-acc-pairs"], "2");
    assert.equal(prodToSvc.attributes.class.includes("is-potential"), false);

    // Service card active even when counts.service === 0, and metrics strictly separated
    const svcOutBox = nodes.find((el) => el.tag === "rect" && el.attributes.class === "journey-out-box journey-out-service");
    assert.ok(svcOutBox);
    assert.ok(texts.includes("Tổng 5 nhánh = 3"));
    assert.ok(texts.includes("Khía cạnh SP (nhánh SP): 2 cặp"));
    assert.ok(texts.includes("Bằng chứng được chọn: 2 review"));
    assert.ok(texts.includes("Cặp SER&ACC (SP ∪ dịch vụ): 2 cặp"));
    assert.ok(texts.includes("Bằng chứng: 2 review (nhánh DV: 0)"));

    // MatchGate display_only flags clearly separated and never written as "+1" added to filtered/total counts
    assert.ok(texts.includes("1 đánh giá ngoài tổng hợp"));
    assert.ok(texts.includes("MatchGate (display_only): 1 cờ tham khảo"));
    assert.ok(texts.includes("Gắn cờ trên nhánh SP, không cộng vào tổng"));
    assert.equal(texts.some((txt) => txt.includes("+1 cờ")), false);

    // Both product and service buckets can simultaneously feed SER&ACC
    const dualPoolReport = {
      ...crossFlowReport,
      counts: { valid: 2, submitted: 2, product: 1, service: 1, flagged: 0, uncertain: 0, context_mismatch: 0 },
      service: { ...crossFlowReport.service, reviews: 1 },
      reviews: [
        crossFlowReport.reviews[0],
        {
          review_id: "r2", label: "SPAM-2", bucket: "service", decision_state: "SPAM_TOP",
          match: null, pairs: [{ pair: "SER&ACC#POSITIVE", score: 0.9, clause: "Shop giao nhanh" }],
        },
      ],
    };
    find("reviews").value = "Pin trâu, giao nhanh\nShop giao nhanh";
    globalThis.fetch = async () => Response.json(dualPoolReport);
    await submit();
    const dualNodes = walk(find("product-report"));
    assert.ok(dualNodes.some((el) => el.attributes["data-flow"] === "product-to-service"));
    assert.ok(dualNodes.some((el) => el.attributes["data-flow"] === "service-to-service"));
  });

  await t.test("claim support shows discrete count without percentage bar for n < 10 and proportional bar only for n >= 10 (Finding 4.3)", async () => {
    const supportReport = {
      product: { name: "Điện thoại SampleSize", category: "Điện Thoai - Máy Tính" },
      bundle_id: "support01",
      versions: { guard_model_id: "M4", insight_model_id: "I2", relevance_mode: "display_only", m_min: 2 },
      counts: { valid: 12, submitted: 12, product: 12, service: 0, flagged: 0, uncertain: 0, context_mismatch: 0 },
      guard_classes: { "NO-SPAM": 12 },
      warnings: [],
      strengths: [
        {
          aspect: "BATTERY", aspect_vi: "Pin", polarity: "POSITIVE", count: 8, support: 10, mixed: false,
          warnings: [],
          evidence: [{ review_id: "r1", clause: "Pin trâu", score: 0.95 }],
        },
        {
          aspect: "DESIGN", aspect_vi: "Thiết kế", polarity: "POSITIVE", count: 2, support: 2, mixed: true,
          warnings: ["LOW_SUPPORT"],
          evidence: [{ review_id: "r2", clause: "Thiết kế đẹp", score: 0.91 }],
        },
      ],
      weaknesses: [
        {
          aspect: "CAMERA", aspect_vi: "Camera", polarity: "NEGATIVE", count: 5, support: 7, mixed: false,
          warnings: [],
          evidence: [{ review_id: "r3", clause: "Camera mờ", score: 0.89 }],
        },
      ],
      aspects: [],
      service: { reviews: 0, ser_acc_positive: 0, ser_acc_negative: 0, strengths: [], weaknesses: [] },
      reviews: [
        { review_id: "r1", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP", match: null, pairs: [] },
        { review_id: "r2", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP", match: null, pairs: [] },
        { review_id: "r3", label: "NO-SPAM", bucket: "product", decision_state: "NO_SPAM_TOP", match: null, pairs: [] },
      ],
      errors: [],
    };
    find("reviews").value = "Pin trâu\nThiết kế đẹp\nCamera mờ";
    globalThis.fetch = async () => Response.json(supportReport);
    await submit();
    const nodes = walk(find("product-report"));
    const cards = nodes.filter((el) => typeof el.className === "string" && el.className.startsWith("claim-card "));
    assert.equal(cards.length, 3);

    // Card 0: Pin (8/10) -> proportional bar + percentage + honest non-trust caption
    const pinNodes = walk(cards[0]);
    assert.ok(pinNodes.some((el) => el.className === "claim-heading" && el.textContent === "Pin: 8/10 review có nhận xét tích cực (80%)"));
    assert.ok(pinNodes.some((el) => el.attributes["data-mode"] === "proportional"));
    const pinFill = pinNodes.find((el) => el.tag === "rect" && el.attributes.class === "claim-support-fill--pos");
    assert.ok(pinFill);
    assert.equal(pinFill.attributes.width, "80");
    assert.ok(pinNodes.some((el) => el.className === "claim-support-caption" && el.textContent.includes("không phải điểm tin cậy")));

    // Card 1: Thiết kế (2/2, mixed, LOW_SUPPORT) -> discrete dots only, NO proportional SVG bar, NO "%", badges preserved
    const designNodes = walk(cards[1]);
    assert.ok(designNodes.some((el) => el.className === "claim-heading" && el.textContent === "Thiết kế: 2/2 review có nhận xét tích cực"));
    assert.equal(designNodes.some((el) => el.textContent.includes("%")), false);
    assert.equal(designNodes.some((el) => el.attributes.class === "claim-support-svg"), false);
    assert.ok(designNodes.some((el) => el.attributes["data-mode"] === "discrete"));
    assert.equal(designNodes.filter((el) => el.className === "claim-unit-dot is-pos").length, 2);
    assert.equal(designNodes.filter((el) => el.className === "claim-unit-dot is-other").length, 0);
    assert.ok(designNodes.some((el) => el.textContent === "Ý kiến trái chiều"));
    assert.ok(designNodes.some((el) => el.textContent === "Ít dữ liệu"));
    assert.ok(designNodes.some((el) => el.tag === "mark" && el.textContent === "Thiết kế đẹp"));

    // Card 2: Camera (5/7) -> discrete dots (5 neg + 2 other), NO proportional SVG bar, NO "%"
    const camNodes = walk(cards[2]);
    assert.ok(camNodes.some((el) => el.className === "claim-heading" && el.textContent === "Camera: 5/7 review có nhận xét tiêu cực"));
    assert.equal(camNodes.some((el) => el.textContent.includes("%")), false);
    assert.equal(camNodes.some((el) => el.attributes.class === "claim-support-svg"), false);
    assert.equal(camNodes.filter((el) => el.className === "claim-unit-dot is-neg").length, 5);
    assert.equal(camNodes.filter((el) => el.className === "claim-unit-dot is-other").length, 2);
  });
});
