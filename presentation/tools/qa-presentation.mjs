#!/usr/bin/env node
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import { ADAPTIVE_DELIVERY_PATHS, APPENDICES, MAIN_SLIDES, STATIC_SUBMISSION_PAGES } from "../src/data/slidesMeta.ts";
import { getDefaultSummarySubStep, getStopSubStep, getSubStepCount } from "../src/lib/routeNav.ts";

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

const FORBIDDEN_AUDIENCE_STRINGS = [
  "Cao trào",
  "/readyz",
  "azurecontainerapps",
  "0f54d7e49fa0",
  "2 vCPU",
  "B1:",
  "B2:",
  "B3:",
  "B4:",
  "B5:",
  "00:00",
  "Presenter Console",
  ".json",
  "PROJECT_SPEC",
  "DATA_SPEC",
  "ML_SPEC",
  "SYSTEM_SPEC",
  "src/reviewtrust",
  "D-116",
  "D-114",
  "D-103",
  "Gate G2",
  "Gate G4",
  "P_bench",
  "SHA-256",
  "139/139",
  "chống lệch lớp",
  "học vẹt",
  "\u2014",
  "\u00b7",
];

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

async function checkFrameGeometry(page, checkAudienceIsolation = false) {
  return page.evaluate(
    ({ forbidden, isolate }) => {
      const frame = document.querySelector(".slide-frame");
      const body = document.querySelector(".slide-body");
      if (!frame || !body) return { ok: false, reason: "missing .slide-frame or .slide-body" };
      const fRect = frame.getBoundingClientRect();
      const bRect = body.getBoundingClientRect();
      const overflowY = body.scrollHeight - body.clientHeight;
      const overflowX = body.scrollWidth - body.clientWidth;
      const frameOverflowY = frame.scrollHeight - frame.clientHeight;
      const katexErrors = document.querySelectorAll(".katex-error").length;

      // Check SVG <text> bounds against SVG viewport and tight enclosing card rects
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
          if (tb.left < sRect.left - 4 || tb.right > sRect.right + 4 || tb.top < sRect.top - 4 || tb.bottom > sRect.bottom + 4) {
            svgClipping.push(`SVG-CLIP "${txt.slice(0, 32)}"`);
            continue;
          }
          const cx = (tb.left + tb.right) / 2;
          const cy = (tb.top + tb.bottom) / 2;
          const containers = rects
            .filter((r) => cx >= r.b.left && cx <= r.b.right && cy >= r.b.top && cy <= r.b.bottom)
            .sort((a, b) => a.b.width * a.b.height - b.b.width * b.b.height);
          if (containers.length > 0) {
            const box = containers[0].b;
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

      // Check every SVG <foreignObject class="vt-svg-math"> for KaTeX clipping or SVG viewport escape
      const svgMathIssues = [];
      for (const fo of document.querySelectorAll(".slide-body foreignObject.vt-svg-math")) {
        const svg = fo.closest("svg");
        const kEl = fo.querySelector(".katex");
        if (!kEl) {
          svgMathIssues.push("SVGMATH-EMPTY");
          continue;
        }
        const fB = fo.getBoundingClientRect();
        const kB = kEl.getBoundingClientRect();
        if (kB.width > fB.width + 6 || kB.height > fB.height + 6) {
          svgMathIssues.push(
            `SVGMATH-CLIP "${(kEl.textContent || "").slice(0, 24)}" (${Math.round(kB.width)}x${Math.round(kB.height)} > ${Math.round(fB.width)}x${Math.round(fB.height)})`,
          );
        }
        if (svg) {
          const sB = svg.getBoundingClientRect();
          if (kB.left < sB.left - 4 || kB.right > sB.right + 4 || kB.top < sB.top - 4 || kB.bottom > sB.bottom + 4) {
            svgMathIssues.push(`SVGMATH-ESCAPE "${(kEl.textContent || "").slice(0, 24)}"`);
          }
        }
      }

      // Check zero raw unrendered LaTeX commands in visible slide text
      const rawLatexTokens = ["\\frac", "\\sum", "\\mathbb", "\\operatorname", "\\arg\\max", "\\mathbf", "\\boldsymbol", "\\odot", "\\left\\lfloor"];
      const unrenderedLatex = [];
      const fullVisibleText = frame.innerText || "";
      for (const tok of rawLatexTokens) {
        if (fullVisibleText.includes(tok)) unrenderedLatex.push(`RAW-LATEX "${tok}"`);
      }

      // Audience/Presenter isolation & anti-pattern scan on main slides
      const isolationLeaks = [];
      if (isolate) {
        for (const term of forbidden) {
          if (fullVisibleText.includes(term)) {
            isolationLeaks.push(`LEAK "${term}"`);
          }
        }
        if (document.querySelector(".evidence-sheet")) {
          isolationLeaks.push("FORBIDDEN .evidence-sheet");
        }
        if (document.querySelector(".control-dock")) {
          isolationLeaks.push("UNREQUESTED .control-dock");
        }
      }

      return {
        ok:
          overflowY <= 4
          && overflowX <= 4
          && frameOverflowY <= 4
          && katexErrors === 0
          && svgClipping.length === 0
          && formulaOverflow.length === 0
          && svgMathIssues.length === 0
          && unrenderedLatex.length === 0
          && isolationLeaks.length === 0,
        overflowY,
        overflowX,
        frameOverflowY,
        katexErrors,
        svgClipping: [...svgClipping, ...formulaOverflow, ...svgMathIssues, ...unrenderedLatex],
        isolationLeaks,
        frameW: Math.round(fRect.width),
        frameH: Math.round(fRect.height),
        bodyH: Math.round(bRect.height),
      };
    },
    { forbidden: FORBIDDEN_AUDIENCE_STRINGS, isolate: checkAudienceIsolation },
  );
}

async function main() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({ executablePath: findBrowser(), headless: true });
  const issues = [];
  const report = { mainSlides: [], appendices: [], viewports: [], features: {} };

  try {
    // Render 1600x900 logical stage at 1.2x scale -> exact 1920x1080 crisp screenshots
    const context = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1.2 });
    const page = await context.newPage();
    const consoleErrors = [];
    page.on("pageerror", (e) => consoleErrors.push(`pageerror: ${e.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(`console.error: ${msg.text()}`);
    });

    const base = `http://127.0.0.1:${port}/`;

    // 1. Check all 18 main slides across every progressive reveal state AND every internal visualization sub-step
    const captureAll = process.env.QA_ALL === "1";
    const captureSet = new Set([
      "s01-0", "s02-0", "s04-0", "s04-1", "s05-0", "s05-1", "s06-0", "s06-1", "s07-0", "s08-1",
      "s09-0", "s09-1", "s10-0", "s11-0", "s11-1", "s12-0", "s13-0",
      "s14-0", "s14-1", "s15-0", "s15-1", "s16-0", "s16-1", "s17-0", "s18-0",
    ]);
    for (const s of MAIN_SLIDES) {
      for (let st = 0; st < s.stepLabels.length; st += 1) {
        const subCount = getSubStepCount(s.id, st);
        const summarySub = getDefaultSummarySubStep(s.id, st);
        for (let sub = 0; sub < subCount; sub += 1) {
          const subParam = subCount > 1 ? `&sub=${sub}` : "";
          await page.goto(`${base}#slide=${s.id}&step=${st}${subParam}`, { waitUntil: "networkidle" });
          await page.evaluate(() => document.fonts.ready);
          await page.waitForTimeout(480);
          const geom = await checkFrameGeometry(page, true);
          report.mainSlides.push({ id: s.id, step: st, subStep: sub, ...geom });
          if (!geom.ok) {
            issues.push(
              `LAYOUT/ISOLATION ${s.id} step ${st} sub ${sub}: bodyY=${geom.overflowY} bodyX=${geom.overflowX} frameY=${geom.frameOverflowY} katex=${geom.katexErrors} svg=${JSON.stringify(geom.svgClipping)} leaks=${JSON.stringify(geom.isolationLeaks)}`,
            );
          }
          if (subCount > 1) {
            await page.locator(".stage-viewport").screenshot({ path: path.join(qaDir, `${s.id}-step${st}-sub${sub}.png`) });
          }
          if (sub === summarySub && (captureAll || captureSet.has(`${s.id}-${st}`))) {
            await page.locator(".stage-viewport").screenshot({ path: path.join(qaDir, `${s.id}-step${st}.png`) });
          }
        }
      }
    }

    // 2. Check all 17 appendices A-Q
    const captureApp = new Set(["aA", "aF", "aG", "aH", "aK", "aP", "aQ"]);
    for (const a of APPENDICES) {
      await page.goto(`${base}#slide=${a.id}&step=0`, { waitUntil: "networkidle" });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(520);
      const geom = await checkFrameGeometry(page, false);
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

    // 3. Check Zero Pointer-Triggered Chrome, Explicit U Dock Toggle, & Audience-Safe Dock
    await page.goto(`${base}#slide=s10&step=0`, { waitUntil: "networkidle" });
    await page.mouse.move(800, 860);
    await page.mouse.move(400, 450);
    await page.waitForTimeout(220);
    const dockHiddenOnPointer = (await page.locator(".control-dock").count()) === 0;
    await page.keyboard.press("u");
    await page.waitForTimeout(160);
    const dockShownOnU = await page.locator(".control-dock").isVisible();
    const dockPrivateBtnCount = await page.locator(".control-dock").evaluate((el) => {
      const text = el.innerText || "";
      return ["Q&A", "Demo", "Notes"].filter((lbl) => text.includes(lbl)).length;
    });
    await page.keyboard.press("u");
    await page.waitForTimeout(160);
    const dockHiddenAfterU = (await page.locator(".control-dock").count()) === 0;
    report.features.quietAudienceChrome = dockHiddenOnPointer && dockShownOnU && dockHiddenAfterU && dockPrivateBtnCount === 0;
    if (!report.features.quietAudienceChrome) {
      issues.push(
        `Quiet chrome failed: hiddenOnPointer=${dockHiddenOnPointer}, shownOnU=${dockShownOnU}, hiddenAfterU=${dockHiddenAfterU}, privateBtns=${dockPrivateBtnCount}`,
      );
    }

    // 4. STRICT AUDIENCE ISOLATION: L, V, N MUST be no-ops on default Audience Mode (/); only O (Overview) is audience-safe
    const isolationAttr = await page.locator(".stage-viewport").getAttribute("data-presenter-isolation");
    await page.keyboard.press("l");
    await page.waitForTimeout(140);
    const lBlocked = (await page.locator(".modal-panel").count()) === 0;
    await page.keyboard.press("v");
    await page.waitForTimeout(140);
    const vBlocked = (await page.locator(".modal-panel").count()) === 0;
    await page.keyboard.press("n");
    await page.waitForTimeout(140);
    const nBlocked = (await page.locator(".notes-drawer").count()) === 0;

    await page.keyboard.press("o");
    await page.waitForTimeout(160);
    const ovVisible = await page.getByText(`${MAIN_SLIDES.length} Slide chính`).first().isVisible();
    await page.screenshot({ path: path.join(qaDir, "modal-overview.png") });
    await page.keyboard.press("Escape");

    report.features.strictAudienceIsolation = isolationAttr === "audience-strict" && lBlocked && vBlocked && nBlocked;
    report.features.overviewModal = ovVisible;
    if (!report.features.strictAudienceIsolation || !ovVisible) {
      issues.push(
        `Audience isolation failed: attr=${isolationAttr}, lBlocked=${lBlocked}, vBlocked=${vBlocked}, nBlocked=${nBlocked}, O=${ovVisible}`,
      );
    }

    // 4b. DELIBERATE SINGLE-WINDOW FALLBACK (?fallback=single + B01 Alt+Shift+P regression across ALL private overlays!)
    const fallbackPage = await context.newPage();
    await fallbackPage.goto(`${base}#slide=s08&step=0`, { waitUntil: "networkidle" });
    await fallbackPage.waitForTimeout(180);

    // Exact B01 repro sequence: Alt+Shift+P -> L (Demo overlay) -> Alt+Shift+P MUST immediately close overlay & return to audience-strict
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(140);
    const b01Entered = (await fallbackPage.locator(".stage-viewport").getAttribute("data-presenter-isolation")) === "single-window-fallback";
    await fallbackPage.keyboard.press("l");
    await fallbackPage.waitForTimeout(160);
    const fbDemoVisible =
      (await fallbackPage.getByText("Kịch bản Live Demo linh hoạt").first().isVisible())
      && (await fallbackPage.getByText("Mở đầu & sẵn sàng").first().isVisible());
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(160);
    const b01DemoClosed =
      (await fallbackPage.locator(".stage-viewport").getAttribute("data-presenter-isolation")) === "audience-strict"
      && (await fallbackPage.locator(".modal-panel").count()) === 0;

    // B01 sibling regression 1: Alt+Shift+P -> V (Defense Navigator with search input auto-focused!) -> Alt+Shift+P
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(140);
    await fallbackPage.keyboard.press("v");
    await fallbackPage.waitForTimeout(160);
    const fbQaVisible = await fallbackPage.locator("input[type='search']").isVisible();
    await fallbackPage.screenshot({ path: path.join(qaDir, "modal-defense-navigator.png") });
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(160);
    const b01QaClosed =
      (await fallbackPage.locator(".stage-viewport").getAttribute("data-presenter-isolation")) === "audience-strict"
      && (await fallbackPage.locator(".modal-panel").count()) === 0;

    // B01 sibling regression 2: Alt+Shift+P -> N (Notes drawer) + L (Demo modal simultaneously) -> Alt+Shift+P closes BOTH
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(140);
    await fallbackPage.keyboard.press("n");
    await fallbackPage.waitForTimeout(140);
    const fbNotesVisible = await fallbackPage.locator(".notes-drawer").isVisible();
    await fallbackPage.keyboard.press("l");
    await fallbackPage.waitForTimeout(140);
    await fallbackPage.keyboard.press("Alt+Shift+P");
    await fallbackPage.waitForTimeout(160);
    const b01BothClosed =
      (await fallbackPage.locator(".stage-viewport").getAttribute("data-presenter-isolation")) === "audience-strict"
      && (await fallbackPage.locator(".notes-drawer").count()) === 0
      && (await fallbackPage.locator(".modal-panel").count()) === 0;

    // Also confirm query flag ?fallback=single starts in single-window-fallback
    await fallbackPage.goto(`${base}?fallback=single#slide=s08&step=0`, { waitUntil: "networkidle" });
    await fallbackPage.waitForTimeout(150);
    const fbAttr = await fallbackPage.locator(".stage-viewport").getAttribute("data-presenter-isolation");
    await fallbackPage.close();

    report.features.singleWindowFallback =
      fbAttr === "single-window-fallback" && b01Entered && fbQaVisible && fbDemoVisible && fbNotesVisible && b01DemoClosed && b01QaClosed && b01BothClosed;
    report.features.b01RegressionPassed = b01Entered && fbDemoVisible && b01DemoClosed && b01QaClosed && b01BothClosed;
    if (!report.features.singleWindowFallback) {
      issues.push(
        `Single-window fallback / B01 failed: attr=${fbAttr}, entered=${b01Entered}, V=${fbQaVisible}, L=${fbDemoVisible}, N=${fbNotesVisible}, demoClosed=${b01DemoClosed}, qaClosed=${b01QaClosed}, bothClosed=${b01BothClosed}`,
      );
    }

    // 5. DUAL-WINDOW PRESENTER CONSOLE: BroadcastChannel sync + Demo tab + Q&A jump + internal sub-steps + explore sync
    const presenterPage = await context.newPage();
    await presenterPage.setViewportSize({ width: 1440, height: 860 });
    await presenterPage.goto(`${base}?mode=presenter#slide=s06&step=1&sub=2`, { waitUntil: "networkidle" });
    await presenterPage.waitForTimeout(260);
    await presenterPage.screenshot({ path: path.join(qaDir, "presenter-console-s06b.png") });
    await presenterPage.goto(`${base}?mode=presenter#slide=s10&step=0&sub=0`, { waitUntil: "networkidle" });
    await presenterPage.waitForTimeout(260);
    await presenterPage.screenshot({ path: path.join(qaDir, "presenter-console.png") });

    // Route switching MUST NOT auto-change the current slide (B02 safety invariant)
    const slideBeforeSwitch = await page.locator(".stage-viewport").getAttribute("data-slide-id");
    await presenterPage.getByRole("button", { name: "5p", exact: true }).click();
    await presenterPage.waitForTimeout(160);
    const presenterPath5mOk = await presenterPage.getByText("Lộ trình điều hướng (12 chặng)").first().isVisible();
    const noAutoJumpOn5m = (await page.locator(".stage-viewport").getAttribute("data-slide-id")) === slideBeforeSwitch;

    await presenterPage.getByRole("button", { name: "Full", exact: true }).click();
    await presenterPage.waitForTimeout(160);
    const presenterPathFullOk = await presenterPage.getByText("Lộ trình điều hướng (46 chặng)").first().isVisible();
    const noAutoJumpOnFull = (await page.locator(".stage-viewport").getAttribute("data-slide-id")) === slideBeforeSwitch;

    await presenterPage.getByRole("button", { name: "15p", exact: true }).click();
    await presenterPage.waitForTimeout(160);
    await presenterPage.getByRole("button", { name: /Live Demo \(Minh\)/ }).click();
    await presenterPage.waitForTimeout(180);
    const presenterDemoTabOk = await presenterPage.getByText("B1. Mở đầu & sẵn sàng").first().isVisible();
    await presenterPage.screenshot({ path: path.join(qaDir, "presenter-console-demo.png") });

    // Test Q&A search on Presenter Console syncing an Appendix jump to Audience window + synced Return-to-Origin
    await presenterPage.getByRole("button", { name: /31 Q&A/ }).click();
    await presenterPage.waitForTimeout(160);
    await presenterPage.locator("input[type='search']").fill("1057");
    await presenterPage.waitForTimeout(160);
    await presenterPage.getByRole("button", { name: "PL F" }).first().click();
    await page.waitForTimeout(260);
    const audienceSyncedToAppendix = await page.locator(".stage-viewport").getAttribute("data-slide-id");
    await presenterPage.getByRole("button", { name: /Về slide chính/ }).click();
    await page.waitForTimeout(260);
    const audienceReturnedFromAppendix = await page.locator(".stage-viewport").getAttribute("data-slide-id");

    // On 15p route, S10a has 2 internal sub-steps (sub=0 -> sub=1 -> s11:0:0), so clicking Tiến from s10:0:0 advances to s10:0:1 then s11:0:0!
    await presenterPage.getByRole("button", { name: /Kịch bản/ }).click();
    await presenterPage.getByRole("button", { name: "Tiến" }).click();
    await page.waitForTimeout(220);
    const syncedS10Sub1 = `${await page.locator(".stage-viewport").getAttribute("data-slide-id")}:${await page.locator(".stage-viewport").getAttribute("data-step")}:${await page.locator(".stage-viewport").getAttribute("data-sub-step")}`;
    await presenterPage.getByRole("button", { name: "Tiến" }).click();
    await page.waitForTimeout(220);
    const syncedS11 = `${await page.locator(".stage-viewport").getAttribute("data-slide-id")}:${await page.locator(".stage-viewport").getAttribute("data-step")}:${await page.locator(".stage-viewport").getAttribute("data-sub-step")}`;

    report.features.presenterSync =
      syncedS10Sub1 === "s10:0:1"
      && syncedS11 === "s11:0:0"
      && presenterPath5mOk
      && presenterPathFullOk
      && noAutoJumpOn5m
      && noAutoJumpOnFull
      && presenterDemoTabOk
      && audienceSyncedToAppendix === "aF"
      && audienceReturnedFromAppendix === "s10";
    if (!report.features.presenterSync) {
      issues.push(
        `Presenter sync/Q&A/demo failed: s10Sub1=${syncedS10Sub1}, s11=${syncedS11}, path5m=${presenterPath5mOk}, pathFull=${presenterPathFullOk}, noJump=${noAutoJumpOn5m}/${noAutoJumpOnFull}, demoTab=${presenterDemoTabOk}, qaJump=${audienceSyncedToAppendix}, qaReturn=${audienceReturnedFromAppendix}`,
      );
    }

    // 5b. MANDATORY 3-LEVEL B02 + B03 ACTUAL BROWSER VERIFICATION ACROSS ALL 5 ADAPTIVE ROUTES
    const routeVerification = {
      b02ExactRepro: null,
      routes: [],
      allPassed: true,
    };

    // (a) Exact B02 repro: select 5p -> jump directly to S06 -> click Tiến 7 times -> walks all 7 S06 states, skips S07, and rejoins s08:0:0!
    await presenterPage.getByRole("button", { name: "5p", exact: true }).click();
    await presenterPage.waitForTimeout(160);
    await presenterPage.locator("[data-slide-jump='s06']").click();
    await page.waitForTimeout(220);
    const b02Trace = [];
    const readPos = async () => ({
      presenterRoute: await presenterPage.locator(".presenter-shell").getAttribute("data-active-route"),
      audienceId: await page.locator(".stage-viewport").getAttribute("data-slide-id"),
      audienceStep: Number(await page.locator(".stage-viewport").getAttribute("data-step")),
      audienceSubStep: Number(await page.locator(".stage-viewport").getAttribute("data-sub-step")),
      audienceRoute: await page.locator(".stage-viewport").getAttribute("data-delivery-route"),
      nextPreview: await presenterPage.locator("[data-next-target]").getAttribute("data-next-target"),
      offRouteVisible: (await presenterPage.locator("[data-off-route-banner='true']").count()) > 0,
    });
    b02Trace.push(await readPos());
    for (let clickIdx = 0; clickIdx < 7; clickIdx++) {
      await presenterPage.getByRole("button", { name: "Tiến" }).click();
      await page.waitForTimeout(150);
      b02Trace.push(await readPos());
    }
    // Also test explicit "Về lộ trình" return button from an off-route slide (S07)
    await presenterPage.locator("[data-slide-jump='s07']").click();
    await page.waitForTimeout(180);
    const offRouteS07 = (await presenterPage.locator("[data-off-route-banner='true']").count()) > 0;
    await presenterPage.locator("[data-return-route='true']").click();
    await page.waitForTimeout(200);
    const returnedAfterS07 = `${await page.locator(".stage-viewport").getAttribute("data-slide-id")}:${await page.locator(".stage-viewport").getAttribute("data-step")}:${await page.locator(".stage-viewport").getAttribute("data-sub-step")}`;

    const b02Seq = b02Trace.map((t) => `${t.audienceId}:${t.audienceStep}:${t.audienceSubStep}`);
    const b02Expected = ["s06:0:0", "s06:0:1", "s06:0:2", "s06:1:0", "s06:1:1", "s06:1:2", "s06:2:0", "s08:0:0"];
    const b02Passed =
      JSON.stringify(b02Seq) === JSON.stringify(b02Expected)
      && b02Trace[0].offRouteVisible === true
      && b02Trace[6].nextPreview === "s08:0:0"
      && b02Trace[7].offRouteVisible === false
      && offRouteS07 === true
      && returnedAfterS07 === "s08:0:0";
    routeVerification.b02ExactRepro = {
      sequence: b02Seq,
      expected: b02Expected,
      step6NextPreview: b02Trace[6].nextPreview,
      offRouteBannerOnS06: b02Trace[0].offRouteVisible,
      offRouteBannerOnS07: offRouteS07,
      returnFromS07: returnedAfterS07,
      passed: b02Passed,
    };
    if (!b02Passed) {
      routeVerification.allPassed = false;
      issues.push(`B02 exact repro failed: ${JSON.stringify(routeVerification.b02ExactRepro)}`);
    }

    // (b) Traverse ALL 5 routes (5p:12, 10p:20, 15p:38, 20p:43, Full:46) forward + reverse in live Chromium with Presenter <-> Audience sync
    for (const routeDef of ADAPTIVE_DELIVERY_PATHS) {
      await presenterPage.getByRole("button", { name: routeDef.shortLabel, exact: true }).click();
      await presenterPage.waitForTimeout(150);
      await presenterPage.locator("[data-slide-jump='s01']").click();
      await page.waitForTimeout(160);

      const expectedSeq = routeDef.stops.map((st) => `${st.slideId}:${st.step}:${getStopSubStep(st)}`);
      const observedFwd = [];
      let previewMatches = true;
      let syncMatches = true;

      for (let i = 0; i < expectedSeq.length; i++) {
        const audId = await page.locator(".stage-viewport").getAttribute("data-slide-id");
        const audStep = Number(await page.locator(".stage-viewport").getAttribute("data-step"));
        const audSub = Number(await page.locator(".stage-viewport").getAttribute("data-sub-step"));
        const audRoute = await page.locator(".stage-viewport").getAttribute("data-delivery-route");
        const previewAttr = await presenterPage.locator("[data-next-target]").getAttribute("data-next-target");
        observedFwd.push(`${audId}:${audStep}:${audSub}`);
        if (audRoute !== routeDef.id) syncMatches = false;
        const expectedNext = i < expectedSeq.length - 1 ? expectedSeq[i + 1] : "end";
        if (previewAttr !== expectedNext) previewMatches = false;
        if (i < expectedSeq.length - 1) {
          await presenterPage.getByRole("button", { name: "Tiến" }).click();
          await page.waitForTimeout(85);
        }
      }

      const observedRev = [];
      for (let i = expectedSeq.length - 1; i >= 0; i--) {
        const audId = await page.locator(".stage-viewport").getAttribute("data-slide-id");
        const audStep = Number(await page.locator(".stage-viewport").getAttribute("data-step"));
        const audSub = Number(await page.locator(".stage-viewport").getAttribute("data-sub-step"));
        observedRev.push(`${audId}:${audStep}:${audSub}`);
        if (i > 0) {
          await presenterPage.getByRole("button", { name: "Lùi" }).click();
          await page.waitForTimeout(85);
        }
      }
      const fwdExact = JSON.stringify(observedFwd) === JSON.stringify(expectedSeq);
      const revExact = JSON.stringify([...observedRev].reverse()) === JSON.stringify(expectedSeq);
      const routePassed = fwdExact && revExact && previewMatches && syncMatches;
      routeVerification.routes.push({
        routeId: routeDef.id,
        label: routeDef.shortLabel,
        expectedStops: expectedSeq.length,
        observedForwardStops: observedFwd.length,
        forwardExact: fwdExact,
        reverseExact: revExact,
        nextPreviewExact: previewMatches,
        audienceSyncExact: syncMatches,
        passed: routePassed,
        sequence: observedFwd,
      });
      if (!routePassed) {
        routeVerification.allPassed = false;
        issues.push(
          `Route ${routeDef.id} browser verification failed: fwd=${fwdExact}, rev=${revExact}, preview=${previewMatches}, sync=${syncMatches}`,
        );
      }
    }

    // Restore 15p and verify live Presenter <-> Audience spoken cue consistency across all 4 S06b queries + Reset
    await presenterPage.getByRole("button", { name: "15p", exact: true }).click();
    await presenterPage.waitForTimeout(140);
    await presenterPage.locator("[data-slide-jump='s06']").click();
    await page.waitForTimeout(140);
    // Navigate to s06:1:2 (S06b Step 3: output vector d)
    for (let s = 0; s < 5; s++) {
      await presenterPage.getByRole("button", { name: "Tiến" }).click();
      await page.waitForTimeout(90);
    }
    const queryChecks = [
      { label: "Nhắc Pin", expD: "+0,79" },
      { label: "Nhắc Chống ồn", expD: "+0,50" },
      { label: "Nhắc Bảo hành", expD: "+0,47" },
      { label: "Pin + Chống ồn", expD: "+0,66" },
    ];
    let cueConsistencyOk = true;
    for (const qc of queryChecks) {
      await presenterPage.locator("[data-presenter-explore-strip='true']").getByRole("button", { name: qc.label, exact: true }).click();
      await page.waitForTimeout(150);
      const pCue = await presenterPage.locator("[data-presenter-spoken-cue='true']").innerText();
      const aTxt = await page.locator(".stage-viewport").innerText();
      const ok = pCue.includes(qc.label) && pCue.includes(qc.expD) && aTxt.includes(qc.expD)
        && (qc.label === "Nhắc Pin" || !pCue.includes("+0,79"));
      if (!ok) {
        cueConsistencyOk = false;
        issues.push(`Presenter spoken cue mismatch on S06b query "${qc.label}": cue="${pCue.slice(0, 140)}"`);
      }
    }
    // Verify 3-layer Contextual Presenter UX & natural spoken transitions on S06b, S06c, and 5p S09 -> S12 handoff
    const s06bTrKind = await presenterPage.locator("[data-presenter-transition-kind]").first().getAttribute("data-presenter-transition-kind");
    const s06bSpokenTr = await presenterPage.locator("[data-presenter-transition-cue='true']").innerText();
    const s06bNavTr = await presenterPage.locator("[data-presenter-nav-cue='true']").innerText();
    await presenterPage.getByRole("button", { name: "Tiến" }).click();
    await page.waitForTimeout(140);
    const s06cSpokenScript = await presenterPage.locator("[data-presenter-spoken-cue='true']").innerText();
    const s06cTrKind = await presenterPage.locator("[data-presenter-transition-kind]").first().getAttribute("data-presenter-transition-kind");
    const s06cSpokenTr = await presenterPage.locator("[data-presenter-transition-cue='true']").innerText();
    await presenterPage.getByRole("button", { name: "5p", exact: true }).click();
    await page.waitForTimeout(120);
    await presenterPage.locator("[data-slide-jump='s09']").click();
    await page.waitForTimeout(150);
    const r5S09TrKind = await presenterPage.locator("[data-presenter-transition-kind]").first().getAttribute("data-presenter-transition-kind");
    const r5S09SpokenTr = await presenterPage.locator("[data-presenter-transition-cue='true']").innerText();
    const r5S09NavTr = await presenterPage.locator("[data-presenter-nav-cue='true']").innerText();
    const transitionConsistencyOk =
      s06bTrKind === "reveal"
      && s06bSpokenTr.includes("hợp nhất")
      && !s06bSpokenTr.includes("huấn luyện")
      && !s06bSpokenTr.includes("Bước 3/3")
      && s06bNavTr.includes("Bước 3/3")
      && !s06cSpokenScript.includes("[Bước")
      && !s06cSpokenScript.includes("Masked Mean Pooling")
      && s06cTrKind === "next-slide"
      && s06cSpokenTr.includes("huấn luyện")
      && r5S09TrKind === "handoff"
      && r5S09SpokenTr.includes("Minh")
      && !r5S09SpokenTr.includes("Slide 12")
      && !r5S09SpokenTr.includes("5p")
      && r5S09NavTr.includes("Slide 12")
      && !r5S09NavTr.includes("Slide 10");
    if (!transitionConsistencyOk) {
      issues.push(
        `Presenter 3-layer transition cue mismatch: s06b=(${s06bTrKind}: B=${s06bSpokenTr} | C=${s06bNavTr}), s06c=(${s06cTrKind}: A=${s06cSpokenScript.slice(0, 60)} | B=${s06cSpokenTr}), 5p-s09=(${r5S09TrKind}: B=${r5S09SpokenTr} | C=${r5S09NavTr})`,
      );
    }
    report.features.presenterTransitionCueConsistency = transitionConsistencyOk;
    await presenterPage.getByRole("button", { name: "15p", exact: true }).click();
    await presenterPage.waitForTimeout(120);
    await presenterPage.locator("[data-slide-jump='s06']").click();
    await page.waitForTimeout(140);
    // Verify Reset restores default query (Nhắc Pin) on both windows
    await presenterPage.getByRole("button", { name: "Reset", exact: true }).click();
    await page.waitForTimeout(160);
    const resetSub = await page.locator(".stage-viewport").getAttribute("data-sub-step");
    if (resetSub !== "0") {
      cueConsistencyOk = false;
      issues.push(`Presenter Reset failed to restore subStep 0 (got ${resetSub})`);
    }
    report.features.presenterSpokenCueConsistency = cueConsistencyOk;
    fs.writeFileSync(path.join(qaDir, "route-verification-report.json"), JSON.stringify(routeVerification, null, 2));
    report.features.allFiveAdaptiveRoutesVerified = routeVerification.allPassed;
    report.features.b02RouteNavFixed = b02Passed;
    await presenterPage.close();

    // 6. Check Multi-Viewport Scaling & 1280x720 Projection Readability Captures
    const viewports = [
      { name: "1920x1080", width: 1920, height: 1080 },
      { name: "1600x900", width: 1600, height: 900 },
      { name: "1366x768", width: 1366, height: 768 },
      { name: "1280x720", width: 1280, height: 720 },
      { name: "1440x900", width: 1440, height: 900 },
    ];
    for (const vp of viewports) {
      const vpPage = await browser.newPage({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: 1 });
      await vpPage.goto(`${base}#slide=s10&step=0`, { waitUntil: "networkidle" });
      await vpPage.evaluate(() => document.fonts.ready);
      await vpPage.waitForTimeout(480);
      const fit = await vpPage.evaluate(() => {
        const st = document.querySelector(".stage-viewport");
        if (!st) return { ok: false };
        const r = st.getBoundingClientRect();
        return {
          ok: r.left >= -2 && r.top >= -2 && r.right <= window.innerWidth + 2 && r.bottom <= window.innerHeight + 2 && r.width > 600,
          w: Math.round(r.width),
          h: Math.round(r.height),
          vw: window.innerWidth,
          vh: window.innerHeight,
        };
      });
      report.viewports.push({ name: vp.name, ...fit });
      if (!fit.ok) issues.push(`VIEWPORT ${vp.name} clipping: ${JSON.stringify(fit)}`);
      if (captureAll) {
        await vpPage.screenshot({ path: path.join(qaDir, `viewport-${vp.name}-s10.png`) });
      }
      await vpPage.close();
    }

    // 6b. Dedicated 1280x720 captures for all readability-critical & redesigned slides
    const readability720Targets = [
      { id: "s02", step: 0 },
      { id: "s03", step: 0 },
      { id: "s04", step: 0 },
      { id: "s05", step: 0 },
      { id: "s05", step: 2 },
      { id: "s06", step: 0 },
      { id: "s06", step: 1 },
      { id: "s06", step: 2 },
      { id: "s07", step: 0 },
      { id: "s07", step: 1 },
      { id: "s07", step: 2 },
      { id: "s08", step: 0 },
      { id: "s09", step: 0 },
      { id: "s09", step: 1 },
      { id: "s10", step: 0 },
      { id: "s10", step: 1 },
      { id: "s11", step: 0 },
      { id: "s12", step: 0 },
      { id: "s12", step: 1 },
      { id: "s12", step: 2 },
      { id: "s13", step: 0 },
      { id: "s13", step: 1 },
      { id: "s13", step: 2 },
      { id: "s14", step: 0 },
      { id: "s14", step: 1 },
      { id: "s14", step: 2 },
      { id: "s15", step: 0 },
      { id: "s15", step: 1 },
      { id: "s16", step: 0 },
      { id: "s16", step: 1 },
      { id: "s17", step: 0 },
    ];
    const page720 = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
    for (const target of readability720Targets) {
      await page720.goto(`${base}#slide=${target.id}&step=${target.step}`, { waitUntil: "networkidle" });
      await page720.evaluate(() => document.fonts.ready);
      await page720.waitForTimeout(420);
      await page720.screenshot({ path: path.join(qaDir, `readability-720p-${target.id}-step${target.step}.png`) });
    }
    await page720.close();

    // 7. Check Offline singlefile HTML has ZERO external requests and loads Inter font
    if (fs.existsSync(offlineHtml)) {
      const offlinePage = await context.newPage();
      const extReqs = [];
      offlinePage.on("request", (req) => {
        if (req.url().startsWith("http://") || req.url().startsWith("https://")) extReqs.push(req.url());
      });
      await offlinePage.goto(`file:///${offlineHtml.replace(/\\/g, "/")}`, { waitUntil: "load" });
      await offlinePage.evaluate(() => document.fonts.ready);
      await offlinePage.waitForTimeout(260);
      const loadedTitle = await offlinePage.locator(".stage-viewport").getAttribute("data-slide-id");
      const offlineIsolation = await offlinePage.locator(".stage-viewport").getAttribute("data-presenter-isolation");
      await offlinePage.keyboard.press("l");
      await offlinePage.keyboard.press("v");
      await offlinePage.waitForTimeout(140);
      const offlineBlockedLV = (await offlinePage.locator(".modal-panel").count()) === 0;
      const interLoaded = await offlinePage.evaluate(() =>
        Array.from(document.fonts).some((f) => f.family.replace(/["']/g, "") === "Inter" && f.status === "loaded"),
      );
      await offlinePage.goto(`file:///${offlineHtml.replace(/\\/g, "/")}#slide=s06&step=0`, { waitUntil: "load" });
      await offlinePage.evaluate(() => document.fonts.ready);
      await offlinePage.waitForTimeout(260);
      const offlineMathCheck = await offlinePage.evaluate(() => {
        const loadedFamilies = Array.from(document.fonts)
          .filter((f) => f.status === "loaded")
          .map((f) => f.family.replace(/["']/g, ""));
        return {
          katexMainLoaded: loadedFamilies.some((f) => f.startsWith("KaTeX_Main")),
          katexMathLoaded: loadedFamilies.some((f) => f.startsWith("KaTeX_Math")),
          katexCount: document.querySelectorAll(".katex").length,
          katexErrors: document.querySelectorAll(".katex-error").length,
        };
      });
      report.features.offlineZeroExternalRequests =
        extReqs.length === 0
        && loadedTitle === "s01"
        && interLoaded
        && offlineIsolation === "audience-strict"
        && offlineBlockedLV
        && offlineMathCheck.katexMainLoaded
        && offlineMathCheck.katexMathLoaded
        && offlineMathCheck.katexCount >= 10
        && offlineMathCheck.katexErrors === 0;
      report.features.offlineKatexFontsLoaded = offlineMathCheck;
      if (!report.features.offlineZeroExternalRequests) {
        issues.push(
          `Offline check failed: extReqs=${extReqs.length}, slide=${loadedTitle}, interLoaded=${interLoaded}, iso=${offlineIsolation}, blockedLV=${offlineBlockedLV}, katex=${JSON.stringify(offlineMathCheck)}`,
        );
      }
      await offlinePage.close();
    }

    // 8. Verify all static submission pages (?print=submission) for zero overflow/clipping/isolation leaks
    const subPage = await context.newPage();
    await subPage.goto(`${base}?print=submission`, { waitUntil: "networkidle" });
    await subPage.evaluate(() => document.fonts.ready);
    await subPage.waitForTimeout(320);
    const staticCheck = await subPage.evaluate((forbidden) => {
      const pages = Array.from(document.querySelectorAll(".print-page"));
      const rawLatexTokens = ["\\frac", "\\sum", "\\mathbb", "\\operatorname", "\\arg\\max", "\\mathbf", "\\boldsymbol", "\\odot", "\\left\\lfloor"];
      const errs = [];
      let totalKatexNodes = 0;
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
        const katexErr = p.querySelectorAll(".katex-error").length;
        totalKatexNodes += p.querySelectorAll(".katex").length;
        if (oy > 4 || ox > 4 || fy > 4 || katexErr > 0) {
          errs.push(`STATIC ${label}: bodyY=${oy} bodyX=${ox} frameY=${fy} katex=${katexErr}`);
        }
        const txt = frame.innerText || "";
        for (const term of forbidden) {
          if (txt.includes(term)) errs.push(`STATIC ${label} LEAK "${term}"`);
        }
        for (const tok of rawLatexTokens) {
          if (txt.includes(tok)) errs.push(`STATIC ${label} RAW-LATEX "${tok}"`);
        }
      }
      return { count: pages.length, totalKatexNodes, errs };
    }, FORBIDDEN_AUDIENCE_STRINGS);
    report.features.staticSubmissionPages = staticCheck.count === STATIC_SUBMISSION_PAGES.length && staticCheck.errs.length === 0;
    report.features.staticKatexRenderedCount = staticCheck.totalKatexNodes;
    if (staticCheck.count !== STATIC_SUBMISSION_PAGES.length) {
      issues.push(`Static submission page count mismatch: got ${staticCheck.count}, expected ${STATIC_SUBMISSION_PAGES.length}`);
    }
    for (const e of staticCheck.errs) issues.push(e);
    await subPage.close();

    // 9. Verify A (show-all), R (replay), Shift+R (reset), ArrowLeft (reverse), Backspace (appendix return), reduced-motion
    await page.goto(`${base}#slide=s12&step=0`, { waitUntil: "networkidle" });
    await page.keyboard.press("a");
    await page.waitForTimeout(150);
    const showAllStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.keyboard.press("ArrowLeft");
    await page.waitForTimeout(150);
    const revStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.keyboard.press("r");
    await page.waitForTimeout(150);
    const replayStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.keyboard.press("Shift+R");
    await page.waitForTimeout(150);
    const resetStep = await page.locator(".stage-viewport").getAttribute("data-step");
    await page.goto(`${base}#slide=s08&step=0`, { waitUntil: "networkidle" });
    await page.keyboard.press("o");
    await page.waitForTimeout(150);
    await page.getByText("Phụ lục F").first().click();
    await page.waitForTimeout(180);
    const inAppendix = await page.locator(".stage-viewport").getAttribute("data-slide-id");
    await page.keyboard.press("Backspace");
    await page.waitForTimeout(180);
    const backFromAppendix = await page.locator(".stage-viewport").getAttribute("data-slide-id");

    await page.emulateMedia({ reducedMotion: "reduce" });
    const reducedOk = await page.evaluate(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    report.features.motionAndKeyboardControls =
      showAllStep === "2"
      && revStep === "1"
      && replayStep === "1"
      && resetStep === "0"
      && inAppendix === "aF"
      && backFromAppendix === "s08"
      && reducedOk;
    if (!report.features.motionAndKeyboardControls) {
      issues.push(
        `Keyboard/motion controls failed: showAll=${showAllStep}, rev=${revStep}, replay=${replayStep}, reset=${resetStep}, inApp=${inAppendix}, back=${backFromAppendix}, reduced=${reducedOk}`,
      );
    }

    // 9b. Verify unified keyboard internal-step navigation + clean Audience stage + opt-in I exploration bar
    await page.goto(`${base}#slide=s05&step=0&sub=0`, { waitUntil: "networkidle" });
    await page.waitForTimeout(180);
    const s05CleanDefault = (await page.locator("[data-explore-controls]").count()) === 0;
    await page.keyboard.press("ArrowRight");
    await page.waitForTimeout(220);
    const s05MorphOk =
      s05CleanDefault
      && (await page.locator(".stage-viewport").getAttribute("data-sub-step")) === "1"
      && (await page.getByText("Group CV: Khóa trọn cụm").first().isVisible());

    // Keyboard-only walkthrough of entire S06 (7 states -> S07)
    await page.goto(`${base}#slide=s06&step=0&sub=0`, { waitUntil: "networkidle" });
    await page.waitForTimeout(180);
    const s06CleanDefault = (await page.locator("[data-explore-controls]").count()) === 0;
    const s06KeyboardSeq = [];
    for (let k = 0; k < 8; k++) {
      const id = await page.locator(".stage-viewport").getAttribute("data-slide-id");
      const st = await page.locator(".stage-viewport").getAttribute("data-step");
      const sub = await page.locator(".stage-viewport").getAttribute("data-sub-step");
      s06KeyboardSeq.push(`${id}:${st}:${sub}`);
      if (k === 0 || k === 1) {
        // S06a Steps 1 & 2 must NOT spoil the final pooled sum/output before Step 3
        const mmpCheck = await page.evaluate(() => ({
          outputRevealed: document.querySelectorAll("[data-mmp-output-revealed='true']").length,
          guidePresent: document.querySelectorAll("[data-mmp-stage-guide]").length,
          text: document.querySelector(".stage-viewport")?.innerText || "",
        }));
        if (mmpCheck.outputRevealed !== 0 || mmpCheck.guidePresent !== 1 || mmpCheck.text.includes("+1,80") || mmpCheck.text.includes("+0,40")) {
          issues.push(`S06a sub ${k} premature output leak: revealed=${mmpCheck.outputRevealed}, guide=${mmpCheck.guidePresent}`);
        }
      }
      if (k === 2) {
        const mmpFinal = await page.evaluate(() => ({
          outputRevealed: document.querySelectorAll("[data-mmp-output-revealed='true']").length,
          text: document.querySelector(".stage-viewport")?.innerText || "",
        }));
        if (mmpFinal.outputRevealed !== 1 || !mmpFinal.text.includes("+0,60") || !mmpFinal.text.includes("+0,40")) {
          issues.push(`S06a sub 2 expected final output revealed, got ${mmpFinal.outputRevealed}`);
        }
      }
      if (k === 3 || k === 4) {
        // S06b Step 1 & Step 2 keep 3D panel at full opacity 1.0 (NO 0.38 dimming!) and enforce strict progressive disclosure
        const panelCheck = await page.evaluate(() => {
          const p = document.querySelector("[data-s06b-3d-panel='true']");
          const dVec = document.querySelector("[data-attn-d-vector='true']");
          const alphaBars = document.querySelectorAll("[data-s06b-alpha-revealed='true']").length;
          const txt = document.querySelector(".stage-viewport")?.innerText || "";
          return { opacity: p ? Number(getComputedStyle(p).opacity) : 0, hasD: Boolean(dVec), alphaBars, hasDText: txt.includes("+0,79"), hasAlphaText: txt.includes("0,51") };
        });
        if (panelCheck.opacity < 0.99 || panelCheck.hasD || panelCheck.hasDText) {
          issues.push(`S06b sub ${k - 3} contrast/progressive reveal failed: ${JSON.stringify(panelCheck)}`);
        }
        if (k === 3 && (panelCheck.alphaBars !== 0 || panelCheck.hasAlphaText)) {
          issues.push(`S06b sub 0 prematurely revealed Softmax weights alpha_k: ${JSON.stringify(panelCheck)}`);
        }
        if (k === 4 && (panelCheck.alphaBars !== 4 || !panelCheck.hasAlphaText)) {
          issues.push(`S06b sub 1 expected alpha_k weights revealed: ${JSON.stringify(panelCheck)}`);
        }
      }
      if (k === 5) {
        // Check S06b Step 3 reveals output vector d at full opacity
        const hasD = (await page.locator("[data-attn-d-vector='true']").count()) > 0;
        if (!hasD) issues.push("S06b sub 2 expected output vector d to appear");
      }
      if (k < 7) {
        await page.keyboard.press("ArrowRight");
        await page.waitForTimeout(160);
      }
    }
    const s06KeyboardOk =
      s06CleanDefault
      && JSON.stringify(s06KeyboardSeq) === JSON.stringify([
        "s06:0:0", "s06:0:1", "s06:0:2", "s06:1:0", "s06:1:1", "s06:1:2", "s06:2:0", "s07:0:0",
      ]);

    // Verify opt-in I exploration bar on S06b: query presets + camera angles + Shift+R reset
    await page.goto(`${base}#slide=s06&step=1&sub=2`, { waitUntil: "networkidle" });
    await page.waitForTimeout(180);
    await page.keyboard.press("i");
    await page.waitForTimeout(180);
    const exploreOpened = (await page.locator("[data-explore-controls='s06b']").count()) === 1;
    const dBefore = await page.locator(".stage-viewport").innerText();
    const hullBefore = await page.locator(".stage-viewport svg polygon").nth(1).getAttribute("points");
    await page.getByRole("button", { name: "Nhắc Chống ồn" }).click();
    await page.waitForTimeout(180);
    const dAfter = await page.locator(".stage-viewport").innerText();
    await page.getByRole("button", { name: "Nhắc Bảo hành" }).click();
    await page.waitForTimeout(160);
    const dAfterW3 = await page.locator(".stage-viewport").innerText();
    await page.getByRole("button", { name: "Nhìn đỉnh" }).click();
    await page.waitForTimeout(160);
    const hullTop = await page.locator(".stage-viewport svg polygon").nth(1).getAttribute("points");
    await page.getByRole("button", { name: "Góc bên" }).click();
    await page.waitForTimeout(160);
    const hullSide = await page.locator(".stage-viewport svg polygon").nth(1).getAttribute("points");
    await page.keyboard.press("i");
    await page.waitForTimeout(150);
    const exploreClosed = (await page.locator("[data-explore-controls='s06b']").count()) === 0;
    const s06AttnInteractiveOk =
      exploreOpened
      && exploreClosed
      && dBefore !== dAfter
      && dAfter !== dAfterW3
      && dAfter.includes("Bao lồi")
      && dAfter.includes("conv")
      && Boolean(hullBefore && hullTop && hullSide && hullBefore !== hullTop && hullTop !== hullSide);

    report.features.interactiveMathSimulations = s05MorphOk && s06KeyboardOk && s06AttnInteractiveOk;
    report.features.keyboardInternalNavigation = s06KeyboardOk && s05MorphOk;
    if (!report.features.interactiveMathSimulations) {
      issues.push(
        `Interactive math simulation / keyboard internal nav failed: s05Morph=${s05MorphOk}, s06Keyboard=${s06KeyboardOk} (${JSON.stringify(s06KeyboardSeq)}), s06Attn=${s06AttnInteractiveOk}`,
      );
    }

    report.consoleErrors = consoleErrors;
    if (consoleErrors.length) issues.push(...consoleErrors);

    fs.writeFileSync(path.join(qaDir, "qa-summary.json"), JSON.stringify({ issues, report }, null, 2));
    console.log(`Checked ${report.mainSlides.length} main slide states + ${report.appendices.length} appendices + ${report.viewports.length} viewports.`);
    console.log("Features:", report.features);
    if (issues.length) {
      console.error("ISSUES FOUND:");
      for (const i of issues) console.error(" -", i);
      process.exitCode = 1;
    } else {
      console.log("ALL PRESENTATION QA CHECKS PASSED (0 overflow, 0 isolation leaks, 0 console errors, sync + offline + multi-viewport verified)!");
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
