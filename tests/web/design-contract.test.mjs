import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createEl, createSvgEl, prefersReducedMotion, triggerReveal } from "../../web/js/ui-motion.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..", "..");
const webDir = path.join(root, "web");

const HTML_PAGES = [
  "index.html",
  "review.html",
  "batch.html",
  "explore.html",
  "model.html",
  "about.html",
];

const PUBLIC_JS_FILES = [
  "product.js",
  "review.js",
  "batch.js",
  "explore.js",
  "model.js",
  "ui-motion.mjs",
];

test("all 6 Web App pages share unified 4-pillar navigation, self-hosted fonts, and zero inline styles", () => {
  for (const name of HTML_PAGES) {
    const html = fs.readFileSync(path.join(webDir, name), "utf8");
    assert.ok(html.includes('href="/css/fonts.css"'), `${name} missing /css/fonts.css`);
    assert.ok(html.includes('href="/css/app.css"'), `${name} missing /css/app.css`);
    assert.ok(html.includes('href="/index.html"'), `${name} missing Phân tích nav link`);
    assert.ok(html.includes('href="/explore.html"'), `${name} missing Khám phá AI nav link`);
    assert.ok(html.includes('href="/model.html"'), `${name} missing Nghiên cứu nav link`);
    assert.ok(html.includes('href="/about.html"'), `${name} missing Giới thiệu nav link`);
    assert.equal(/\sstyle\s*=/i.test(html), false, `${name} contains forbidden inline style attribute`);
  }
});

test("all public Web App HTML and UI JS files contain zero Em Dash (U+2014) and zero Middle Dot (U+00B7)", () => {
  for (const name of HTML_PAGES) {
    const html = fs.readFileSync(path.join(webDir, name), "utf8");
    assert.equal(html.includes("\u2014"), false, `${name} contains U+2014 Em Dash`);
    assert.equal(html.includes("\u00B7"), false, `${name} contains U+00B7 Middle Dot`);
  }
  for (const name of PUBLIC_JS_FILES) {
    const js = fs.readFileSync(path.join(webDir, "js", name), "utf8");
    assert.equal(js.includes("\u2014"), false, `js/${name} contains U+2014 Em Dash`);
    assert.equal(js.includes("\u00B7"), false, `js/${name} contains U+00B7 Middle Dot`);
    assert.equal(/\.style\./.test(js), false, `js/${name} contains forbidden inline .style mutation`);
  }
});

test("ui-motion helpers degrade cleanly in minimal headless DOM doubles", () => {
  assert.equal(prefersReducedMotion(), false);
  const mockEl = { className: "panel" };
  triggerReveal(mockEl);
  assert.equal(mockEl.className, "panel reveal-enter");

  const prevDoc = globalThis.document;
  try {
    globalThis.document = {
      createElement: (tag) => ({ tag, className: "", textContent: "" }),
      createElementNS: (ns, tag) => {
        const attrs = {};
        return { ns, tag, attrs, textContent: "", setAttribute(k, v) { attrs[k] = v; } };
      },
    };
    const div = createEl("div", "card", "Hello");
    assert.deepEqual(div, { tag: "div", className: "card", textContent: "Hello" });
    const rect = createSvgEl("rect", { x: 10, width: 20, skip: null });
    assert.equal(rect.attrs.x, "10");
    assert.equal(rect.attrs.width, "20");
    assert.equal("skip" in rect.attrs, false);
  } finally {
    globalThis.document = prevDoc;
  }
});

test("AI Explorer studio contract: 5 tabs, 7 single-concept labs, shared sim-math, postMessage, and scientific hygiene", () => {
  const exploreHtml = fs.readFileSync(path.join(webDir, "explore.html"), "utf8");
  const exploreJs = fs.readFileSync(path.join(webDir, "js", "explore.js"), "utf8");

  for (const tabId of ["tab-journey", "tab-arch", "tab-trace", "tab-playground", "tab-explain"]) {
    assert.ok(exploreHtml.includes(`id="${tabId}"`), `explore.html missing ${tabId}`);
  }
  for (const labId of ["norm", "temp", "route", "matchgate", "consensus", "ngram", "windows"]) {
    assert.ok(exploreHtml.includes(`data-lab="${labId}"`), `explore.html missing lab ${labId}`);
    assert.ok(exploreHtml.includes(`data-lab-panel="${labId}"`), `explore.html missing lab panel ${labId}`);
  }
  // Exact T = 1.212 slider alignment (1.212 - 0.4 = 0.812 = 406 * 0.002)
  assert.ok(
    exploreHtml.includes('id="lab-temp-range" type="range" min="0.4" max="2.8" step="0.002" value="1.212"'),
    "Temperature slider must align cleanly with T = 1.212",
  );
  // Shared sim-math import and opener trace handshake preserved
  assert.ok(exploreJs.includes('from "./sim-math.mjs"'), "explore.js must import shared sim-math.mjs");
  assert.ok(exploreJs.includes("viettrust-explore-ready"), "explore.js must preserve opener ready handshake");
  assert.ok(exploreJs.includes("viettrust-actual-trace"), "explore.js must preserve opener actual trace handler");
  // Interactive architecture SVG uses role="group" (not role="img") for ARIA 1.2 compliance
  assert.ok(exploreJs.includes('role: "group"'), "Architecture SVG with interactive child buttons must use role='group'");
  // Scientific overclaim & artificial bar floor guardrails
  for (const forbidden of [
    "không bao giờ lọt vào bằng chứng",
    "chọn đúng mệnh đề",
    "chính xác tuyệt đối",
    "Math.max(3,",
    "Math.max(4,",
  ]) {
    assert.equal(exploreJs.includes(forbidden), false, `explore.js contains forbidden phrase/pattern: ${forbidden}`);
    assert.equal(exploreHtml.includes(forbidden), false, `explore.html contains forbidden phrase/pattern: ${forbidden}`);
  }
});

test("Research reader contract: 8 focused chapters, dedicated RQ1 chapter, VT-09 separation, and about.html CSS preservation", () => {
  const modelHtml = fs.readFileSync(path.join(webDir, "model.html"), "utf8");
  const modelJs = fs.readFileSync(path.join(webDir, "js", "model.js"), "utf8");
  const researchCss = fs.readFileSync(path.join(webDir, "css", "research.css"), "utf8");

  const expectedChapters = [
    "overview",
    "method",
    "spam-filter",
    "product-context",
    "aspect-insight",
    "report-impact",
    "real-world-limits",
    "runtime-verify",
  ];
  for (const ch of expectedChapters) {
    assert.ok(modelHtml.includes(`data-chapter="${ch}"`), `model.html missing rail chapter ${ch}`);
    assert.ok(modelHtml.includes(`data-chapter-panel="${ch}"`), `model.html missing panel ${ch}`);
  }
  // Dedicated RQ1 chapter & VT-09 separated robustness containers
  assert.ok(modelHtml.includes('id="rq1-forest-chart"'), "model.html missing dedicated RQ1 forest chart");
  assert.ok(modelHtml.includes('id="robustness-macro-chart"'), "model.html missing Macro-F1 robustness chart");
  assert.ok(modelHtml.includes('id="robustness-recall-stage"'), "model.html missing separated NO-SPAM Recall robustness stage");
  // No observation-independence overclaims, no Claim Recall mislabeling, no artificial bar floors, no RQ1 overclaims
  for (const forbidden of [
    "đánh giá độc lập",
    "đánh giá kiểm tra độc lập",
    "30 sản phẩm độc lập",
    "chính xác tuyệt đối",
    "độ bao phủ",
    "biến mất ngay khi mô hình gặp sản phẩm chưa từng thấy",
    "Lợi thế dương chỉ xuất hiện khi sản phẩm lặp lại theo dòng",
    "Chênh lệch Macro-F1 của M5 so với M4 qua 4 điều kiện kiểm định",
    "Math.max(3,",
    "Math.max(4,",
  ]) {
    assert.equal(modelHtml.includes(forbidden), false, `model.html contains forbidden wording: ${forbidden}`);
    assert.equal(modelJs.includes(forbidden), false, `model.js contains forbidden wording: ${forbidden}`);
  }
  // Distinct RQ1 Forest Plot comparators & neutral zero-line label
  for (const required of [
    "Chênh lệch mức tăng (Row − Group)",
    "M5 (mô tả thật) − M5 (mô tả xáo)",
    "rowMinusGroup",
    "Không chênh lệch (Δ = 0)",
  ]) {
    assert.ok(modelJs.includes(required), `model.js missing required RQ1 Forest Plot label/key: ${required}`);
  }
  // Product page must not describe distinct reviews as independent observations
  const indexHtml = fs.readFileSync(path.join(webDir, "index.html"), "utf8");
  const productJs = fs.readFileSync(path.join(webDir, "js", "product.js"), "utf8");
  assert.equal(indexHtml.includes("đánh giá độc lập"), false, "index.html must not describe distinct reviews as independent observations");
  assert.equal(productJs.includes("đánh giá độc lập"), false, "product.js must not describe distinct reviews as independent observations");
  // Preserve web/about.html styling contract in web/css/research.css
  for (const selector of [".about-page", ".about-hero", ".commitment-grid", ".commitment-card--do", ".commitment-card--dont", ".taxonomy-grid"]) {
    assert.ok(researchCss.includes(selector), `research.css missing preserved about.html selector ${selector}`);
  }
});
