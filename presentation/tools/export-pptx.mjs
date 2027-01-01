#!/usr/bin/env node
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import PptxGenJS from "pptxgenjs";
import { MAIN_SLIDES, STATIC_SUBMISSION_PAGES } from "../src/data/slidesMeta.ts";
import {
  extractStepSpokenScript,
  getStaticPageTiming,
  resolvePresenterTransitionCue,
  stripStepMarkers,
} from "../src/lib/routeNav.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const distDir = path.join(rootDir, "dist");
const outDir = path.join(rootDir, "deliverables");
fs.mkdirSync(outDir, { recursive: true });

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".ttf": "font/ttf",
  ".json": "application/json; charset=utf-8",
};

function findBrowser() {
  const candidates = [
    process.env.CHROME_PATH,
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ].filter(Boolean);
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error("Could not locate Chrome or Edge executable.");
}

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || "/").split("?")[0];
      const relPath = urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, "");
      const safePath = path.resolve(distDir, relPath);
      if (!safePath.startsWith(distDir) || !fs.existsSync(safePath) || fs.statSync(safePath).isDirectory()) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      const ext = path.extname(safePath).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(safePath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

async function main() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({ executablePath: findBrowser(), headless: true });
  try {
    // 1600x900 logical stage at 1.2x deviceScaleFactor produces exact 1920x1080 crisp raster PNGs
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1.2 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    const pptx = new PptxGenJS();
    pptx.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in (16:9)
    pptx.author = "Thái Quang Huy & Nguyễn Văn Minh (24KHMT2, FIT-HCMUS)";
    pptx.title = `VietTrust: Static Submission Deck (${STATIC_SUBMISSION_PAGES.length} Content-Complete Pages)`;
    pptx.subject = "Machine Learning Final Project Defense";

    const url = `http://127.0.0.1:${port}/?print=submission`;
    await page.goto(url, { waitUntil: "networkidle" });
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
    await page.waitForTimeout(300);

    const byId = new Map(MAIN_SLIDES.map((s) => [s.id, s]));
    const pageLocators = page.locator(".print-page");
    const count = await pageLocators.count();
    if (count !== STATIC_SUBMISSION_PAGES.length) {
      throw new Error(`Expected ${STATIC_SUBMISSION_PAGES.length} static submission pages, found ${count}`);
    }

    for (let i = 0; i < STATIC_SUBMISSION_PAGES.length; i += 1) {
      const spec = STATIC_SUBMISSION_PAGES[i];
      const slideMeta = byId.get(spec.slideId);
      const pageEl = pageLocators.nth(i);
      await pageEl.scrollIntoViewIfNeeded();
      const pngBuffer = await pageEl.screenshot({ type: "png" });
      const slide = pptx.addSlide();
      slide.addImage({
        data: `image/png;base64,${pngBuffer.toString("base64")}`,
        x: 0,
        y: 0,
        w: "100%",
        h: "100%",
      });
      if (slideMeta) {
        const nextSpec = STATIC_SUBMISSION_PAGES[i + 1];
        const resolvedTransition = resolvePresenterTransitionCue({
          currentId: spec.slideId,
          currentStep: spec.step,
          currentSubStep: 0,
          routeId: "full",
          nextTarget: nextSpec ? { id: nextSpec.slideId, step: nextSpec.step, subStep: 0 } : null,
          isCurrentOnRoute: true,
        });
        const isUnified = spec.staticVariant === "unified";
        const pageScript = isUnified
          ? stripStepMarkers(slideMeta.deliveryScript)
          : extractStepSpokenScript(slideMeta, spec.step);
        const partInfo = isUnified
          ? "Bố cục tĩnh đầy đủ"
          : slideMeta.stepLabels.length > 1
            ? `Phần ${spec.step + 1}/${slideMeta.stepLabels.length}: ${slideMeta.stepLabels[spec.step]}`
            : "Trang đơn";
        const pageTiming = getStaticPageTiming(spec);
        const nextSlideMeta = nextSpec ? byId.get(nextSpec.slideId) : undefined;
        const navCueForStatic =
          nextSpec?.staticVariant === "unified" && nextSlideMeta
            ? `Slide ${nextSlideMeta.badge}: ${nextSlideMeta.title}.`
            : resolvedTransition.navCue;
        const spokenBridgeLine = resolvedTransition.spokenTransition
          ? `LỚP B - CÂU NỐI NÓI TỰ NHIÊN:\n${resolvedTransition.spokenTransition}\n\n`
          : "";
        slide.addNotes(
          `[Trang ${spec.pageLabel} (${partInfo}) | ${slideMeta.speaker} | ${pageTiming.label} | ${slideMeta.section}]\n`
          + `LỚP A - LỜI THOẠI TRANG NÀY:\n${pageScript}\n\n`
          + spokenBridgeLine
          + `LỚP C - ĐIỀU HƯỚNG (${resolvedTransition.heading}): ${navCueForStatic}\n`
          + `RÚT GỌN KHI CHẬM NHỊP: ${slideMeta.shortPathCue}\n\n`
          + `TÀI LIỆU TRA CỨU (PRESENTER REFERENCE):\n${slideMeta.presenterReference}\n\n`
          + `Takeaway: ${slideMeta.takeaway}\n`
          + `Evidence: ${slideMeta.evidenceRef}\n`
          + `(Tổng cộng dồn 34 trang tĩnh: lộ trình 15p = 820s [Huy 440s + Minh 380s; +80s dự phòng = 900s] | bản Full = 1.285s [Huy 695s + Minh 590s]; Live Demo & S18 tính riêng. Bản trình chiếu tương tác 18 slide chính + 17 phụ lục A–Q nằm ở VietTrust-Presentation-Offline.html.)`,
        );
      }
    }
    const stalePptx = path.join(outDir, "VietTrust-Defense-Main-16-Slides.pptx");
    if (fs.existsSync(stalePptx)) fs.unlinkSync(stalePptx);
    const outPath = path.join(outDir, "VietTrust-Submission-Static.pptx");
    await pptx.writeFile({ fileName: outPath });
    console.log(`Exported ${path.basename(outPath)} (${STATIC_SUBMISSION_PAGES.length} slides)`);
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
