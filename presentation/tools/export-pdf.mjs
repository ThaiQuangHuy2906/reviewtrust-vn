#!/usr/bin/env node
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import { PDFDocument } from "pdf-lib";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const distDir = path.join(rootDir, "dist");
const offlineSrc = path.join(rootDir, "dist-offline", "index.html");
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

async function printUrlToPdf(browser, url, outPath) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  try {
    await page.goto(url, { waitUntil: "networkidle" });
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
    await page.waitForTimeout(250);
    await page.pdf({
      path: outPath,
      width: "1920px",
      height: "1080px",
      printBackground: true,
      preferCSSPageSize: true,
      margin: { top: 0, right: 0, bottom: 0, left: 0 },
    });
    const doc = await PDFDocument.load(fs.readFileSync(outPath));
    return doc.getPageCount();
  } finally {
    await page.close();
  }
}

async function main() {
  if (!fs.existsSync(path.join(distDir, "index.html"))) {
    throw new Error("Missing presentation/dist/index.html. Run npm run build first.");
  }
  if (fs.existsSync(offlineSrc)) {
    fs.copyFileSync(offlineSrc, path.join(outDir, "VietTrust-Presentation-Offline.html"));
    console.log("Copied VietTrust-Presentation-Offline.html");
  }

  // Remove legacy incomplete exports so old files are never mistaken for current deliverables (VT-07)
  for (const stale of [
    "VietTrust-Defense-Main-16-Slides.pdf",
    "VietTrust-Defense-Main-16-Slides.pptx",
    "VietTrust-Defense-Steps.pdf",
    "VietTrust-Defense-Complete.pdf",
  ]) {
    const stalePath = path.join(outDir, stale);
    if (fs.existsSync(stalePath)) fs.unlinkSync(stalePath);
  }

  const { server, port } = await startServer();
  const browser = await chromium.launch({ executablePath: findBrowser(), headless: true });
  try {
    const base = `http://127.0.0.1:${port}/`;
    const submissionPdf = path.join(outDir, "VietTrust-Submission-Static.pdf");
    const appPdf = path.join(outDir, "VietTrust-Defense-Appendix-A-P.pdf");
    const fullPdf = path.join(outDir, "VietTrust-Submission-Complete.pdf");

    const subPages = await printUrlToPdf(browser, `${base}?print=submission`, submissionPdf);
    console.log(`Exported ${path.basename(submissionPdf)} (${subPages} content-complete pages)`);

    const appPages = await printUrlToPdf(browser, `${base}?print=appendix`, appPdf);
    console.log(`Exported ${path.basename(appPdf)} (${appPages} pages)`);

    // Merge static submission + technical appendices cleanly with pdf-lib
    const merged = await PDFDocument.create();
    for (const srcPath of [submissionPdf, appPdf]) {
      const srcDoc = await PDFDocument.load(fs.readFileSync(srcPath));
      const copied = await merged.copyPages(srcDoc, srcDoc.getPageIndices());
      for (const p of copied) merged.addPage(p);
    }
    fs.writeFileSync(fullPdf, await merged.save());
    console.log(`Exported ${path.basename(fullPdf)} (${merged.getPageCount()} pages)`);
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
