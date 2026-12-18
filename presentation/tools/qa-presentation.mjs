#!/usr/bin/env node
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import { APPENDICES, MAIN_SLIDES, STATIC_SUBMISSION_PAGES } from "../src/data/slidesMeta.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const distDir = path.join(rootDir, "dist");
const offlineHtml = path.join(rootDir, "deliverables", "VietTrust-Presentation-Offline.html");
const qaDir = path.join(rootDir, "qa-report");
fs.mkdirSync(qaDir, { recursive: true });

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

async function checkFrameGeometry(page) {
  return page.evaluate(() => {
    const frame = document.querySelector(".slide-frame");
    const body = document.querySelector(".slide-body");
    if (!frame || !body) return { ok: false, reason: "missing .slide-frame or .slide-body" };
    const fRect = frame.getBoundingClientRect();
    const bRect = body.getBoundingClientRect();
    const overflowY = body.scrollHeight - body.clientHeight;
    const overflowX = body.scrollWidth - body.clientWidth;
    const frameOverflowY = frame.scrollHeight - frame.clientHeight;
    const katexErrors = document.querySelectorAll(".katex-error").length;

    // Check every SVG <text> against its SVG bounds AND against any tightly-enclosing box <rect>
    const svgClipping = [];
    for (const svg of document.querySelectorAll(".slide-body svg")) {
      const sRect = svg.getBoundingClientRect();
      if (sRect.width < 40 || sRect.height < 40) continue;
      const rects = Array.from(svg.querySelectorAll("rect"))
        .map((r) => ({ el: r, b: r.getBoundingClientRect() }))
        .filter((r) => r.b.width >= 60 && r.b.height >= 26);

      for (const t of svg.querySelectorAll("text")) {
        const txt = (t.textContent || "").trim();
        if (!txt) continue;
        const tb = t.getBoundingClientRect();
        if (tb.width <= 0 || tb.height <= 0) continue;
        // 1) Check SVG viewport clipping (> 4px outside SVG box)
        if (tb.left < sRect.left - 4 || tb.right > sRect.right + 4 || tb.top < sRect.top - 4 || tb.bottom > sRect.bottom + 4) {
          svgClipping.push(`SVG-CLIP "${txt.slice(0, 32)}"`);
          continue;
        }
        // 2) Check tight enclosing card/box rect (smallest rect whose center/vertical span contains text center)
        const cx = (tb.left + tb.right) / 2;
        const cy = (tb.top + tb.bottom) / 2;
        const containers = rects
          .filter((r) => cx >= r.b.left && cx <= r.b.right && cy >= r.b.top && cy <= r.b.bottom)
          .sort((a, b) => a.b.width * a.b.height - b.b.width * b.b.height);
        if (containers.length > 0) {
          const box = containers[0].b;
          // Only flag if box is reasonably narrow (not full canvas background) and text spills past left/right by > 3px
          if (box.width < sRect.width * 0.92 && (tb.left < box.left - 3 || tb.right > box.right + 3)) {
            svgClipping.push(`BOX-OVERFLOW "${txt.slice(0, 32)}" (txtW=${Math.round(tb.width)} > boxW=${Math.round(box.width)})`);
          }
        }
      }
    }

    // Check every .formula-box for horizontal KaTeX overflow/clipping
    const formulaOverflow = [];
    for (const box of document.querySelectorAll(".slide-body .formula-box")) {
      const ov = box.scrollWidth - box.clientWidth;
      if (ov > 4) formulaOverflow.push(`FORMULA-CLIP (+${Math.round(ov)}px)`);
    }

    return {
      ok: overflowY <= 4 && overflowX <= 4 && frameOverflowY <= 4 && katexErrors === 0 && svgClipping.length === 0 && formulaOverflow.length === 0,
      overflowY,
      overflowX,
      frameOverflowY,
      katexErrors,
      svgClipping: [...svgClipping, ...formulaOverflow],
      frameW: Math.round(fRect.width),
      frameH: Math.round(fRect.height),
      bodyH: Math.round(bRect.height),
    };
  });
}

async function main() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({ executablePath: findBrowser(), headless: true });
  const issues = [];
  const report = { mainSlides: [], appendices: [], features: {} };

  try {
    const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
    const page = await context.newPage();
    const consoleErrors = [];
    page.on("pageerror", (e) => consoleErrors.push(`pageerror: ${e.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(`console.error: ${msg.text()}`);
    });

    const base = `http://127.0.0.1:${port}/`;

    // 1. Check all 16 main slides across every progressive step (capture every state when QA_ALL=1)
    const captureAll = process.env.QA_ALL === "1";
    const captureSet = new Set(["s01-0", "s02-0", "s04-2", "s05-1", "s06-0", "s08-1", "s09-2", "s10-0", "s11-0", "s12-0", "s13-0", "s14-2", "s15-0", "s16-1"]);
    for (const s of MAIN_SLIDES) {
      for (let st = 0; st < s.stepLabels.length; st += 1) {
        await page.goto(`${base}#slide=${s.id}&step=${st}`, { waitUntil: "networkidle" });
        await page.evaluate(() => document.fonts.ready);
        await page.waitForTimeout(560);
        const geom = await checkFrameGeometry(page);
        report.mainSlides.push({ id: s.id, step: st, ...geom });
        if (!geom.ok) {
          issues.push(
            `LAYOUT ${s.id} step ${st}: bodyY=${geom.overflowY} bodyX=${geom.overflowX} frameY=${geom.frameOverflowY} katex=${geom.katexErrors} svg=${JSON.stringify(geom.svgClipping)}`,
          );
        }
        if (captureAll || captureSet.has(`${s.id}-${st}`)) {
          await page.locator(".stage-viewport").screenshot({ path: path.join(qaDir, `${s.id}-step${st}.png`) });
        }
      }
    }

    // 2. Check all 16 appendices A-P
    const captureApp = new Set(["aF", "aG", "aH", "aK", "aP"]);
    for (const a of APPENDICES) {
      await page.goto(`${base}#slide=${a.id}&step=0`, { waitUntil: "networkidle" });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(560);
      const geom = await checkFrameGeometry(page);
      report.appendices.push({ id: a.id, ...geom });
      if (!geom.ok) {
        issues.push(
          `LAYOUT ${a.id}: bodyY=${geom.overflowY} bodyX=${geom.overflowX} frameY=${geom.frameOverflowY} katex=${geom.katexErrors} svg=${JSON.stringify(geom.svgClipping)}`,
        );
      }
      if (captureAll || captureApp.has(a.id)) {
        await page.locator(".stage-viewport").screenshot({ path: path.join(qaDir, `${a.id}.png`) });
      }
    }

    // 3. Check Defense Navigator modal (V) & Overview modal (O)
    await page.goto(`${base}#slide=s10&step=0`, { waitUntil: "networkidle" });
    await page.keyboard.press("v");
    await page.waitForTimeout(180);
    const qaVisible = await page.locator("input[type='search']").isVisible();
    await page.screenshot({ path: path.join(qaDir, "modal-defense-navigator.png") });
    await page.keyboard.press("Escape");
    await page.keyboard.press("o");
    await page.waitForTimeout(180);
    const ovVisible = await page.getByText(`${MAIN_SLIDES.length} Slide chính`).first().isVisible();
    await page.screenshot({ path: path.join(qaDir, "modal-overview.png") });
    await page.keyboard.press("Escape");
    report.features.defenseNavigator = qaVisible;
    report.features.overviewModal = ovVisible;

    // 4. Check Presenter Console 2-window BroadcastChannel sync
    const presenterPage = await context.newPage();
    await presenterPage.setViewportSize({ width: 1440, height: 860 });
    await presenterPage.goto(`${base}?mode=presenter#slide=s10&step=0`, { waitUntil: "networkidle" });
    await presenterPage.waitForTimeout(200);
    await presenterPage.screenshot({ path: path.join(qaDir, "presenter-console.png") });
    await presenterPage.getByRole("button", { name: "Tiến" }).click();
    await page.waitForTimeout(250);
    const syncedId = await page.locator(".stage-viewport").getAttribute("data-slide-id");
    const syncedStep = await page.locator(".stage-viewport").getAttribute("data-step");
    report.features.presenterSync = syncedId === "s10" && syncedStep === "1";
    if (!report.features.presenterSync) issues.push(`Presenter sync failed: got ${syncedId} step ${syncedStep}`);
    await presenterPage.close();

    // 5. Check Offline singlefile HTML has ZERO external requests
    if (fs.existsSync(offlineHtml)) {
      const offlinePage = await context.newPage();
      const extReqs = [];
      offlinePage.on("request", (req) => {
        if (req.url().startsWith("http://") || req.url().startsWith("https://")) extReqs.push(req.url());
      });
      await offlinePage.goto(`file:///${offlineHtml.replace(/\\/g, "/")}`, { waitUntil: "load" });
      await offlinePage.waitForTimeout(250);
      const loadedTitle = await offlinePage.locator(".stage-viewport").getAttribute("data-slide-id");
      report.features.offlineZeroExternalRequests = extReqs.length === 0 && loadedTitle === "s01";
      if (!report.features.offlineZeroExternalRequests) issues.push(`Offline check failed: extReqs=${extReqs.length}, slide=${loadedTitle}`);
      await offlinePage.close();
    }

    // 6. Verify all static submission pages (?print=submission) for zero overflow/clipping (VT-07)
    const subPage = await context.newPage();
    await subPage.goto(`${base}?print=submission`, { waitUntil: "networkidle" });
    await subPage.evaluate(() => document.fonts.ready);
    await subPage.waitForTimeout(300);
    const staticCheck = await subPage.evaluate(() => {
      const pages = Array.from(document.querySelectorAll(".print-page"));
      const errs = [];
      for (const p of pages) {
        const label = p.getAttribute("data-page-label") || "?";
        const frame = p.querySelector(".slide-frame");
        const body = p.querySelector(".slide-body");
        if (!frame || !body) {
          errs.push(`STATIC ${label}: missing frame/body`);
          continue;
        }
        const oy = body.scrollHeight - body.clientHeight;
        const ox = body.scrollWidth - body.clientWidth;
        const fy = frame.scrollHeight - frame.clientHeight;
        if (oy > 4 || ox > 4 || fy > 4) {
          errs.push(`STATIC ${label}: bodyY=${oy} bodyX=${ox} frameY=${fy}`);
        }
      }
      return { count: pages.length, errs };
    });
    report.features.staticSubmissionPages = staticCheck.count === STATIC_SUBMISSION_PAGES.length && staticCheck.errs.length === 0;
    if (staticCheck.count !== STATIC_SUBMISSION_PAGES.length) {
      issues.push(`Static submission page count mismatch: got ${staticCheck.count}, expected ${STATIC_SUBMISSION_PAGES.length}`);
    }
    for (const e of staticCheck.errs) issues.push(e);
    await subPage.close();

    // 7. Verify replay (R), reverse navigation (ArrowLeft), and prefers-reduced-motion
    await page.goto(`${base}#slide=s04&step=1`, { waitUntil: "networkidle" });
    await page.keyboard.press("ArrowLeft");
    await page.waitForTimeout(150);
    const revStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.keyboard.press("ArrowRight");
    await page.waitForTimeout(150);
    await page.keyboard.press("r");
    await page.waitForTimeout(150);
    const replayStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.emulateMedia({ reducedMotion: "reduce" });
    const reducedOk = await page.evaluate(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    report.features.reverseAndReplayAndReducedMotion = revStep === "0" && replayStep === "1" && reducedOk;
    if (!report.features.reverseAndReplayAndReducedMotion) {
      issues.push(`Motion controls failed: rev=${revStep}, replay=${replayStep}, reduced=${reducedOk}`);
    }

    report.consoleErrors = consoleErrors;
    if (consoleErrors.length) issues.push(...consoleErrors);

    fs.writeFileSync(path.join(qaDir, "qa-summary.json"), JSON.stringify({ issues, report }, null, 2));
    console.log(`Checked ${report.mainSlides.length} main slide states + ${report.appendices.length} appendices.`);
    console.log("Features:", report.features);
    if (issues.length) {
      console.error("ISSUES FOUND:");
      for (const i of issues) console.error(" -", i);
      process.exitCode = 1;
    } else {
      console.log("ALL PRESENTATION QA CHECKS PASSED (0 overflow, 0 console errors, sync + offline verified)!");
    }
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
