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
