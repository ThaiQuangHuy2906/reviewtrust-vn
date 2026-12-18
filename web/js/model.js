import { errorMessage, requestJson, validateIdentity } from "./contract.js";
import { VIETTRUST_EVIDENCE as EV } from "./evidence-data.mjs";

const byId = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";

const fmtPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${(v * 100).toFixed(2).replace(".", ",")}%` : "-");
const fmtDec = (v, digits = 4) => (typeof v === "number" && Number.isFinite(v)
  ? v.toFixed(digits).replace(".", ",") : "-");
const fmtInt = (v) => (typeof v === "number" && Number.isFinite(v)
  ? v.toLocaleString("vi-VN") : "-");
const fmtSignedPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(2).replace(".", ",")} đ%` : "-");

function svgEl(tag, attrs = {}, text = null) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  if (text !== null) el.textContent = text;
  return el;
}

function makeChartCard(title, subtitle) {
  const card = document.createElement("div");
  card.className = "chart-card";
  const h = document.createElement("h4");
  h.textContent = title;
  const p = document.createElement("p");
  p.className = "hint";
  p.textContent = subtitle;
  card.append(h, p);
  return card;
}

function drawHorizontalBars(items, maxVal = 1.0, width = 520) {
  const rowH = 36;
  const padL = 182;
  const padR = 78;
  const padT = 8;
  const height = padT + items.length * rowH + 8;
  const barW = width - padL - padR;
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  items.forEach((item, i) => {
    const y = padT + i * rowH;
    if (item.highlight) {
      svg.append(svgEl("rect", {
        x: 2, y: y + 1, width: width - 4, height: rowH - 4, rx: 8, fill: "#eff5ff", opacity: 0.72,
      }));
    }
    svg.append(svgEl("text", {
      x: padL - 10, y: y + 20, "text-anchor": "end",
      "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 12.5,
      "font-weight": item.highlight ? 800 : 600, fill: item.highlight ? "#0c172a" : "#33455e",
    }, item.label));
    svg.append(svgEl("rect", {
      x: padL, y: y + 8, width: barW, height: 16, rx: 8, fill: "#e6edf6",
    }));
    const w = item.value > 0 ? Math.min(barW, (item.value / maxVal) * barW) : 0;
    if (w > 0) {
      svg.append(svgEl("rect", {
        x: padL, y: y + 8, width: w, height: 16, rx: Math.min(8, w / 2), fill: item.color,
      }));
    } else {
      svg.append(svgEl("circle", {
        cx: padL + 4, cy: y + 16, r: 4, fill: item.color,
      }));
    }
    svg.append(svgEl("text", {
      x: padL + barW + 10, y: y + 20,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 13, "font-weight": 800, fill: item.color,
    }, fmtPct(item.value)));
  });
  return svg;
}

function drawReliabilitySvg(rawBins, calBins, rawEce, calEce) {
  const W = 500;
  const H = 296;
  const padL = 50;
  const padR = 20;
  const padT = 18;
  const padB = 38;
  const pw = W - padL - padR;
  const ph = H - padT - padB;
  const sx = (v) => padL + v * pw;
  const sy = (v) => padT + (1 - v) * ph;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Biểu đồ đường cong độ tin cậy xác suất 15 khoảng trên tập kiểm tra" });
  for (const t of [0, 0.2, 0.4, 0.6, 0.8, 1.0]) {
    svg.append(svgEl("line", { x1: padL, x2: W - padR, y1: sy(t), y2: sy(t), stroke: "#e4ecf5", "stroke-width": 1 }));
    svg.append(svgEl("line", { x1: sx(t), x2: sx(t), y1: padT, y2: padT + ph, stroke: "#f0f4fa", "stroke-width": 1 }));
    svg.append(svgEl("text", { x: padL - 8, y: sy(t) + 4, "text-anchor": "end", "font-size": 11.5, fill: "#52637b" }, t.toFixed(1).replace(".", ",")));
    svg.append(svgEl("text", { x: sx(t), y: H - 14, "text-anchor": "middle", "font-size": 11.5, fill: "#52637b" }, t.toFixed(1).replace(".", ",")));
  }
  const rawPts = rawBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);
  const calPts = calBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);
  if (rawPts.length >= 2) {
    const gapPts = [
      ...rawPts.map((b) => `${sx(b.meanConfidence).toFixed(1)},${sy(b.meanObserved).toFixed(1)}`),
      ...[...rawPts].reverse().map((b) => `${sx(b.meanConfidence).toFixed(1)},${sy(b.meanConfidence).toFixed(1)}`),
    ].join(" ");
    svg.append(svgEl("polygon", { points: gapPts, fill: "rgba(217, 119, 6, 0.13)" }));
  }
  svg.append(svgEl("line", {
    x1: sx(0), y1: sy(0), x2: sx(1), y2: sy(1), stroke: "#6c7c94", "stroke-width": 1.6, "stroke-dasharray": "5 4",
  }));
  svg.append(svgEl("text", {
    x: sx(0.26), y: sy(0.32), "font-size": 11, "font-weight": 600, fill: "#6c7c94",
    transform: `rotate(-28 ${sx(0.26)} ${sy(0.32)})`,
  }, "Đường lý tưởng"));
  const makePath = (pts) => pts
    .map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence).toFixed(1)} ${sy(b.meanObserved).toFixed(1)}`)
    .join(" ");
  svg.append(svgEl("path", { d: makePath(rawPts), fill: "none", stroke: "#d97706", "stroke-width": 2.4, "stroke-linejoin": "round" }));
  svg.append(svgEl("path", { d: makePath(calPts), fill: "none", stroke: "#0a8465", "stroke-width": 3, "stroke-linejoin": "round" }));
  for (const b of calPts) {
    svg.append(svgEl("circle", { cx: sx(b.meanConfidence), cy: sy(b.meanObserved), r: 4.2, fill: "#0a8465", stroke: "#ffffff", "stroke-width": 1.4 }));
  }
  svg.append(svgEl("rect", { x: padL + 10, y: padT + 8, width: 232, height: 52, rx: 10, fill: "#ffffff", stroke: "#dbe4f0" }));
  svg.append(svgEl("line", { x1: padL + 20, x2: padL + 36, y1: padT + 24, y2: padT + 24, stroke: "#d97706", "stroke-width": 2.8, "stroke-linecap": "round" }));
  svg.append(svgEl("text", { x: padL + 42, y: padT + 28, "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 12, "font-weight": 700, fill: "#b45309" }, `Chưa hiệu chỉnh (ECE ${fmtDec(rawEce, 4)})`));
  svg.append(svgEl("line", { x1: padL + 20, x2: padL + 36, y1: padT + 44, y2: padT + 44, stroke: "#0a8465", "stroke-width": 3, "stroke-linecap": "round" }));
  svg.append(svgEl("text", { x: padL + 42, y: padT + 48, "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 12, "font-weight": 700, fill: "#046c50" }, `Đã hiệu chỉnh (ECE ${fmtDec(calEce, 4)})`));
  return svg;
}

function drawForestSvg(items, minX, maxX, ticks, width = 520) {
  const rowH = 62;
  const padL = 154;
  const padR = 138;
  const padT = 28;
  const padB = 30;
  const height = padT + items.length * rowH + padB;
  const pw = width - padL - padR;
  const sx = (v) => padL + ((v - minX) / (maxX - minX)) * pw;
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": "Biểu đồ khoảng tin cậy 95% kiểm định bootstrap theo cụm sản phẩm" });
  items.forEach((_, idx) => {
    if (idx % 2 === 0) {
      svg.append(svgEl("rect", {
        x: padL, y: padT + idx * rowH + 4, width: pw, height: rowH - 8, rx: 8, fill: "#eef3fa", opacity: 0.72,
      }));
    }
  });
  svg.append(svgEl("text", {
    x: sx(0), y: padT - 10, "text-anchor": "middle", "font-family": "Plus Jakarta Sans, Inter, sans-serif",
    "font-size": 11, "font-weight": 700, fill: "#be123c",
  }, "Không chênh lệch (Δ = 0)"));
  for (const t of ticks) {
    const x = sx(t);
    const isZero = Math.abs(t) < 1e-9;
    svg.append(svgEl("line", {
      x1: x, x2: x, y1: padT - 2, y2: height - padB,
      stroke: isZero ? "#d91c48" : "#d0dae7", "stroke-width": isZero ? 1.8 : 1, "stroke-dasharray": isZero ? "5 3" : "2 3",
    }));
    svg.append(svgEl("text", {
      x, y: height - 8, "text-anchor": "middle", "font-size": 11.5,
      "font-weight": isZero ? 700 : 500, fill: isZero ? "#be123c" : "#52637b",
    }, `${t > 0 ? "+" : ""}${(t * 100).toFixed(0)} pp`));
  }
  items.forEach((item, idx) => {
    const cy = padT + idx * rowH + rowH / 2;
    const x1 = sx(Math.max(minX, item.lower));
    const x2 = sx(Math.min(maxX, item.upper));
    const xm = sx(item.estimate);
    svg.append(svgEl("text", {
      x: padL - 10, y: cy - 5, "text-anchor": "end", "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 13, "font-weight": 700, fill: "#0c172a",
    }, item.label));
    svg.append(svgEl("text", {
      x: padL - 10, y: cy + 12, "text-anchor": "end", "font-size": 11.5, fill: "#52637b",
    }, item.sublabel));
    svg.append(svgEl("line", { x1, x2, y1: cy, y2: cy, stroke: item.color, "stroke-width": 3.6, "stroke-linecap": "round" }));
    svg.append(svgEl("line", { x1, x2: x1, y1: cy - 8, y2: cy + 8, stroke: item.color, "stroke-width": 2.4, "stroke-linecap": "round" }));
    svg.append(svgEl("line", { x1: x2, x2, y1: cy - 8, y2: cy + 8, stroke: item.color, "stroke-width": 2.4, "stroke-linecap": "round" }));
    svg.append(svgEl("circle", { cx: xm, cy, r: 5.5, fill: item.color, stroke: "#ffffff", "stroke-width": 1.8 }));
    svg.append(svgEl("text", {
      x: width - padR + 10, y: cy - 5, "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 13, "font-weight": 800, fill: item.color,
    }, fmtSignedPct(item.estimate)));
    svg.append(svgEl("text", {
      x: width - padR + 10, y: cy + 12, "font-size": 11.5, fill: "#475569",
    }, item.tag));
  });
  svg.append(svgEl("line", { x1: padL, x2: width - padR, y1: height - padB, y2: height - padB, stroke: "#94a3b8", "stroke-width": 1.2 }));
  return svg;
}

function renderScientificCharts() {
  const guardHost = byId("guard-charts");
  if (guardHost) {
    guardHost.replaceChildren();
    const m4Test = EV.reviewguard.testLeaderboard.find((r) => r.model === "M4");
    const c1 = makeChartCard(
      `So sánh Macro-F1 trên tập kiểm tra độc lập (n = ${fmtInt(m4Test?.rows ?? 3963)})`,
      "Mô hình chỉ đọc đánh giá (M4) được chọn triển khai; mô hình kèm ngữ cảnh (M5) chỉ dùng làm đối chứng nghiên cứu.",
    );
    const barLabels = {
      M4: "PhoBERT triển khai (M4)",
      "M4-B": "BamiBERT đối chứng",
      M5: "Kèm mô tả SP (M5)",
      "M4-V": "ViSoBERT đối chứng",
      M2w: "SVM cân bằng (M2w)",
      R1: "Tái lập bài báo (R1)",
      M0: "Mốc sàn (M0)",
    };
    const wanted = ["M4", "M4-B", "M5", "M4-V", "M2w", "R1", "M0"];
    const bars = wanted.map((id) => {
      const rec = EV.reviewguard.testLeaderboard.find((r) => r.model === id);
      return {
        label: barLabels[id] || id,
        value: rec ? rec.macroF1 : 0,
        color: id === "M4" ? "#1a4cd8" : id === "M5" ? "#6d28d9" : id === "M2w" ? "#0d8a6a" : "#64748b",
        highlight: id === "M4",
      };
    });
    c1.append(drawHorizontalBars(bars, 0.9));

    const calTest = EV.reviewguard.calibration.testHeldOut.M4;
    const calTemp = EV.reviewguard.calibration.devInSample.M4.temperature;
    const eceDropPct = ((calTest.raw.ece15Top - calTest.calibrated.ece15Top) / calTest.raw.ece15Top) * 100;
    const c2 = makeChartCard(
      `Độ tin cậy xác suất trước và sau hiệu chỉnh (T = ${fmtDec(calTemp, 3)})`,
      `Hiệu chỉnh nhiệt độ giảm sai số ECE từ ${fmtDec(calTest.raw.ece15Top, 4)} xuống ${fmtDec(calTest.calibrated.ece15Top, 4)} (−${eceDropPct.toFixed(1).replace(".", ",")}%) và giữ nguyên 100% nhãn dự đoán.`,
    );
    c2.append(drawReliabilitySvg(
      calTest.raw.topClass,
      calTest.calibrated.topClass,
      calTest.raw.ece15Top,
      calTest.calibrated.ece15Top,
    ));

    const pc1 = EV.reviewguard.primaryComparisons.C1;
    const pc2 = EV.reviewguard.primaryComparisons.C2;
    const cForest = makeChartCard(
      `Kiểm định thống kê ghép cặp (${fmtInt(pc1.clusters)} cụm sản phẩm)`,
      "M4 vượt mô hình cổ điển mạnh nhất có ý nghĩa thống kê; M5 kèm mô tả không vượt M4 trên tập kiểm tra.",
    );
    cForest.append(drawForestSvg(
      [
        {
          label: "M4 vs SVM (M2w)",
          sublabel: "Học sâu vs Cổ điển",
          estimate: pc1.estimate,
          lower: pc1.ciLower,
          upper: pc1.ciUpper,
          color: "#0d8a6a",
          tag: `p = ${fmtDec(pc1.pHolm, 4)}`,
        },
        {
          label: "M5 vs M4",
          sublabel: "Kèm mô tả vs Chỉ đọc",
          estimate: pc2.estimate,
          lower: pc2.ciLower,
          upper: pc2.ciUpper,
          color: "#dc264f",
          tag: `p = ${fmtDec(pc2.pHolm, 4)} (n.s.)`,
        },
      ],
      -0.05,
      0.1,
      [-0.04, 0, 0.04, 0.08],
    ));

    const noDiac = EV.reviewguard.robustness.find((r) => r.perturbation === "no_diacritics");
    const cRob = makeChartCard(
      "Sức chịu đựng khi xóa toàn bộ dấu tiếng Việt (n = 3.963)",
      "ViSoBERT (học trên văn bản mạng xã hội) giữ điểm tốt hơn PhoBERT khi 100% đánh giá bị mất dấu.",
    );
    if (noDiac) {
      const robItems = [
        { label: "ViSoBERT (M4-V)", value: noDiac.models["M4-V"].perturbed, color: "#0d8a6a", highlight: true },
        { label: "BamiBERT (M4-B)", value: noDiac.models["M4-B"].perturbed, color: "#6d28d9", highlight: false },
        { label: "PhoBERT triển khai (M4)", value: noDiac.models.M4.perturbed, color: "#1a4cd8", highlight: true },
        { label: "Kèm mô tả SP (M5)", value: noDiac.models.M5.perturbed, color: "#dc264f", highlight: false },
      ];
      cRob.append(drawHorizontalBars(robItems, 0.7));
    }
    guardHost.append(c1, c2, cForest, cRob);
  }

  const insightHost = byId("insight-charts");
  if (insightHost) {
    insightHost.replaceChildren();
    const uitByModel = new Map(EV.reviewinsight.uitTest.map((r) => [r.model, r]));
    const evalByModel = new Map(EV.reviewinsight.evalPrimaryGoldNoSpam.map((r) => [r.model, r]));
    const shift = EV.reviewinsight.i2DomainShiftBreakdown;
    const card = makeChartCard(
      "Chuyển miền nhận diện khía cạnh: Điện thoại vs Sàn thương mại điện tử",
      `Mô hình PhoBERT đa nhãn (I2) đạt ${fmtPct(uitByModel.get("I2")?.pairMicroF1)} trên điện thoại và ${fmtPct(evalByModel.get("I2")?.pairMicroF1)} trên sàn TMĐT (Precision giữ vững ${fmtPct(shift.evalPrimaryPrecision)}, Recall ${fmtPct(shift.evalPrimaryRecall)}).`,
    );
    const items = [
      { label: "PhoBERT I2 (Điện thoại)", value: uitByModel.get("I2")?.pairMicroF1 ?? 0, color: "#1a4cd8", highlight: true },
      { label: "PhoBERT I2 (Sàn TMĐT)", value: evalByModel.get("I2")?.pairMicroF1 ?? 0, color: "#0d8a6a", highlight: true },
      { label: "TF-IDF I1 (Điện thoại)", value: uitByModel.get("I1")?.pairMicroF1 ?? 0, color: "#64748b", highlight: false },
      { label: "TF-IDF I1 (Sàn TMĐT)", value: evalByModel.get("I1")?.pairMicroF1 ?? 0, color: "#64748b", highlight: false },
      { label: "Từ điển I0 (Điện thoại)", value: uitByModel.get("I0")?.pairMicroF1 ?? 0, color: "#94a3b8", highlight: false },
      { label: "Từ điển I0 (Sàn TMĐT)", value: evalByModel.get("I0")?.pairMicroF1 ?? 0, color: "#94a3b8", highlight: false },
    ];
    card.append(drawHorizontalBars(items, 1.0));
    insightHost.append(card);
  }

  const e2eHost = byId("e2e-charts");
  if (e2eHost) {
    e2eHost.replaceChildren();
    const byPol = new Map(EV.endToEnd.spamReference.map((p) => [p.policy, p]));
    const p0 = byPol.get("P0");
    const p1 = byPol.get("P1");
    const pr = byPol.get("P_rand");
    const ps = byPol.get("P*");
    const polLabel = {
      P0: "Không lọc (P0)",
      P_rand: "Lọc ngẫu nhiên",
      P1: "Lọc bằng mô hình (P1)",
      "P*": "Lọc theo nhãn chuẩn",
    };
    const cContam = makeChartCard(
      "Tỷ lệ bằng chứng nhiễm spam trên báo cáo (càng thấp càng tốt)",
      `Lọc bằng ReviewGuard cắt tỷ lệ nhiễm từ ${fmtPct(p0?.contamination)} xuống ${fmtPct(p1?.contamination)} trên 30 sản phẩm độc lập, sạch hơn rõ rệt so với lọc ngẫu nhiên (${fmtPct(pr?.contamination)}).`,
    );
    const contamItems = EV.endToEnd.spamReference.slice(0, 4).map((p) => ({
      label: polLabel[p.policy] || p.policy,
      value: p.contamination,
      color: p.policy === "P0" ? "#dc264f" : p.policy === "P_rand" ? "#d97706" : p.policy === "P1" ? "#0d8a6a" : "#1a4cd8",
      highlight: p.policy === "P1",
    }));
    cContam.append(drawHorizontalBars(contamItems, 0.2));

    const cF1 = makeChartCard(
      "Độ chính xác nhận định trên báo cáo sản phẩm (Claim F1)",
      `Lọc bằng mô hình đạt ${fmtPct(p1?.f1)} (sát chuẩn lý tưởng ${fmtPct(ps?.f1)}) trong khi lọc ngẫu nhiên tụt mạnh xuống ${fmtPct(pr?.f1)}.`,
    );
    const f1Items = EV.endToEnd.spamReference.slice(0, 4).map((p) => ({
      label: polLabel[p.policy] || p.policy,
      value: p.f1,
      color: p.policy === "P1" ? "#1a4cd8" : p.policy === "P*" ? "#0d8a6a" : p.policy === "P_rand" ? "#d97706" : "#64748b",
      highlight: p.policy === "P1",
    }));
    cF1.append(drawHorizontalBars(f1Items, 1.0));
    e2eHost.append(cContam, cF1);
  }
}

function makeCell(text, tag = "td") {
  const cell = document.createElement(tag);
  cell.textContent = String(text);
  return cell;
}

function appendRow(tbody, values) {
  const tr = document.createElement("tr");
  for (const val of values) tr.append(makeCell(val));
  tbody.append(tr);
}

function addStatCard(container, label, value, detail = "") {
  const card = document.createElement("div");
  card.className = "stat-card";
  const cap = document.createElement("span");
  cap.className = "stat-label";
  cap.textContent = label;
  const strong = document.createElement("strong");
  strong.className = "stat-value";
  strong.textContent = value;
  card.append(cap, strong);
  if (detail) {
    const sub = document.createElement("span");
    sub.className = "hint";
    sub.textContent = detail;
    card.append(sub);
  }
  container.append(card);
}

function renderRuntime(model) {
  const grid = byId("runtime-grid");
  grid.replaceChildren();
  addStatCard(grid, "Bộ lọc spam (ReviewGuard)", model.model_id, model.inference_mode);
  addStatCard(grid, "Trích khía cạnh (ReviewInsight)", model.insight_model_id || "I0 (rule)",
    model.insight_threshold != null ? `Ngưỡng ${fmtDec(model.insight_threshold, 2)}` : "Từ điển luật");
  addStatCard(grid, "Mã gói mô hình (Bundle ID)", model.bundle_id, model.stage);
  addStatCard(grid, "Hiệu chỉnh xác suất", model.calibration.applied ? `T = ${fmtDec(model.calibration.temperature, 6)}` : "Chưa hiệu chỉnh",
    model.test_evaluated ? "Đã kiểm định trên tập kiểm tra độc lập" : "Chưa đánh giá Test");

  const details = byId("runtime-details");
  details.replaceChildren();
  const rows = [
    ["Tiền xử lý & tách từ", `${model.preprocessing}, ${model.segmenter}`],
    ["Mô hình nền (Backbone)", model.backbone
      ? `${model.backbone.hf_id || model.backbone.id || "-"} (${model.backbone.license ? `${model.backbone.license}, ` : ""}rev ${model.backbone.revision || "pinned"})`
      : "TF-IDF cổ điển (M1)"],
    ["Định tuyến / MatchGate / Tổng hợp", model.routing
      ? `${model.routing}, ${model.relevance} (${model.relevance_mode}), ${model.aggregation} (m_min = ${model.m_min})`
      : "Bản thử nghiệm M1"],
    ["Giới hạn tần suất", Object.entries(model.rate_limits || {}).map(([k, v]) => `${k}: ${v}`).join(", ")],
    ["Tính năng đang bật", Object.entries(model.capabilities || {})
      .map(([k, v]) => `${k}: ${v ? "bật" : "tắt"}`).join(", ") || "-"],
  ];
  for (const [k, v] of rows) {
    const p = document.createElement("p");
    const b = document.createElement("strong");
    b.textContent = `${k}: `;
    p.append(b, String(v));
    details.append(p);
  }
}

function renderDatasets(card) {
  const tbody = byId("datasets-body");
  tbody.replaceChildren();
  for (const ds of Object.values(card.datasets || {})) {
    const splits = Object.entries(ds.splits || {})
      .map(([k, v]) => `${k}: ${fmtInt(v)}`).join(", ");
    appendRow(tbody, [ds.name, splits, ds.task_vi]);
  }
  const defs = byId("metrics-def");
  defs.replaceChildren();
  const labels = {
    macro_f1: "Macro-F1 (ReviewGuard)",
    pair_micro_f1: "Pair Micro-F1 (ReviewInsight)",
    calibration: "Hiệu chỉnh xác suất",
    end_to_end: "Đánh giá đầu cuối báo cáo",
  };
  for (const [key, desc] of Object.entries(card.metric_definitions_vi || {})) {
    const dt = document.createElement("dt");
    dt.textContent = labels[key] || key;
    const dd = document.createElement("dd");
    dd.textContent = String(desc).replaceAll(" \u2014 ", ", ");
    defs.append(dt, dd);
  }
}

function renderGuard(guard) {
  const stats = byId("guard-stats");
  stats.replaceChildren();
  addStatCard(stats, "Macro-F1 (M4 triển khai)", fmtPct(guard.macro_f1), `${fmtInt(guard.rows)} đánh giá kiểm tra`);
  addStatCard(stats, "Accuracy", fmtPct(guard.accuracy), `Weighted-F1: ${fmtPct(guard.weighted_f1)}`);
  addStatCard(stats, "ECE-15 (Top, sau hiệu chỉnh)", fmtDec(guard.calibration.calibrated.ece15_top, 4),
    `Trước: ${fmtDec(guard.calibration.raw.ece15_top, 4)}`);
  addStatCard(stats, "Multiclass NLL (sau hiệu chỉnh)", fmtDec(guard.calibration.calibrated.multiclass_nll, 4),
    `Trước: ${fmtDec(guard.calibration.raw.multiclass_nll, 4)}`);

  const perClass = byId("guard-per-class");
  perClass.replaceChildren();
  for (const [label, row] of Object.entries(guard.per_class || {})) {
    appendRow(perClass, [label, fmtPct(row.precision), fmtPct(row.recall), fmtPct(row.f1), fmtInt(row.support)]);
  }

  const confHead = byId("confusion-head");
  const confBody = byId("confusion-body");
  confHead.replaceChildren();
  confBody.replaceChildren();
  const labels = guard.confusion_matrix?.labels || [];
  const headTr = document.createElement("tr");
  headTr.append(makeCell("Thật \\ Dự đoán", "th"));
  for (const lbl of labels) headTr.append(makeCell(lbl, "th"));
  confHead.append(headTr);
  for (let i = 0; i < labels.length; i += 1) {
    const tr = document.createElement("tr");
    tr.append(makeCell(labels[i], "th"));
    for (const count of guard.confusion_matrix.matrix[i] || []) tr.append(makeCell(fmtInt(count)));
    confBody.append(tr);
  }

  const calBody = byId("calibration-body");
  calBody.replaceChildren();
  const raw = guard.calibration.raw;
  const cal = guard.calibration.calibrated;
  appendRow(calBody, ["Trước hiệu chỉnh (raw)", fmtDec(raw.ece15_top), fmtDec(raw.ece15_q), fmtDec(raw.multiclass_nll), fmtDec(raw.multiclass_brier)]);
  appendRow(calBody, [`Sau hiệu chỉnh (T = ${fmtDec(guard.calibration.temperature, 6)})`, fmtDec(cal.ece15_top), fmtDec(cal.ece15_q), fmtDec(cal.multiclass_nll), fmtDec(cal.multiclass_brier)]);

  const compBody = byId("comparators-body");
  compBody.replaceChildren();
  for (const item of guard.comparators || []) {
    appendRow(compBody, [item.model, item.role, fmtPct(item.macro_f1), fmtPct(item.accuracy), fmtInt(item.rows)]);
  }

  const testsBody = byId("comparisons-body");
  testsBody.replaceChildren();
  for (const [cid, item] of Object.entries(guard.primary_comparisons || {})) {
    appendRow(testsBody, [
      `${cid}: ${item.model_a} vs ${item.model_b}`,
      fmtSignedPct(item.estimate),
      `[${fmtSignedPct(item.ci95[0])}; ${fmtSignedPct(item.ci95[1])}]`,
      fmtDec(item.p_value, 4),
      fmtDec(item.p_value_holm, 4),
      item.significant ? "Có ý nghĩa thống kê" : "Không có ý nghĩa / không thăng hạng",
    ]);
  }

  const seedsBody = byId("seeds-body");
  seedsBody.replaceChildren();
  for (const [name, s] of Object.entries(guard.seed_summaries || {})) {
    appendRow(seedsBody, [
      `${name} (n = ${s.n})`,
      fmtPct(s.mean),
      fmtDec(s.sd, 4),
      `${fmtPct(s.min)} - ${fmtPct(s.max)}`,
    ]);
  }

  const paper = guard.paper_comparison;
  if (paper) {
    byId("paper-summary").textContent =
      `Bài báo ViSpamReviews 2022 (PhoBERT): ${fmtPct(paper.authors_2022_phobert_macro_f1)}. `
      + `Bài báo 2024 (+metadata): ${fmtPct(paper.authors_2024_metadata_macro_f1)}. `
      + `VietTrust M4 (seed 42): ${fmtPct(paper.viettrust_m4_seed42_macro_f1)}. `
      + `Tham chiếu R1 (TB 3 seed): ${fmtPct(paper.viettrust_r1_3seed_mean_macro_f1)}.`;
    byId("paper-note").textContent = paper.note_vi;
  }

  const robBody = byId("robustness-body");
  robBody.replaceChildren();
  for (const item of guard.robustness || []) {
    const metricLabel = item.metric === "NO-SPAM recall"
      ? "NO-SPAM Recall (chỉ 2.911 mẫu gold NO-SPAM)"
      : "Macro-F1 (toàn bộ 3.963 mẫu Test)";
    appendRow(robBody, [
      item.label_vi,
      metricLabel,
      fmtPct(item.benchmark),
      fmtPct(item.perturbed),
      fmtSignedPct(item.delta),
      fmtInt(item.rows),
    ]);
  }

  const rqBody = byId("rq3c-body");
  rqBody.replaceChildren();
  const rq = guard.rq3c;
  if (rq) {
    appendRow(rqBody, ["A. ViSpamReviews Test", fmtPct(rq.a_test.macro_f1), "Gốc so sánh", fmtInt(rq.a_test.rows)]);
    appendRow(rqBody, ["B. VietTrust-Anchor (nhãn gốc)", fmtPct(rq.b_anchor_corpus.macro_f1), "-", fmtInt(rq.b_anchor_corpus.rows)]);
    appendRow(rqBody, ["C. VietTrust-Anchor (nhãn nhóm)", fmtPct(rq.c_anchor_team.macro_f1), `C − B: ${fmtSignedPct(rq.c_minus_b)}`, fmtInt(rq.c_anchor_team.rows)]);
    appendRow(rqBody, [
      `D. VietTrust-Live primary v1 (${fmtInt(rq.d_live_primary_v1.products)} sản phẩm)`,
      fmtPct(rq.d_live_primary_v1.macro_f1),
      `D − A: ${fmtSignedPct(rq.d_live_primary_v1.d_minus_a)}, D − C: ${fmtSignedPct(rq.d_live_primary_v1.d_minus_c)}`,
      fmtInt(rq.d_live_primary_v1.rows),
    ]);
    byId("rq3c-note").textContent =
      `Chỉ số đồng thuận Cohen's κ: Anchor = ${fmtDec(rq.annotation_kappa.anchor, 3)}, `
      + `Live primary v1 = ${fmtDec(rq.annotation_kappa.live_primary_v1, 3)}. Kết quả dữ liệu thực tế chỉ mang tính mô tả.`;
  }
}

function renderInsight(insight) {
  const primaryRows = insight.viettrust_eval_gold_no_spam || [];
  byId("insight-eval-primary").hidden = primaryRows.length === 0;
  for (const [id, rows] of [
    ["insight-uit-body", insight.uit_visd4sa],
    ["insight-eval-primary-body", primaryRows],
    ["insight-eval-body", insight.viettrust_eval],
  ]) {
    const tbody = byId(id);
    tbody.replaceChildren();
    for (const r of rows || []) {
      appendRow(tbody, [r.model, fmtInt(r.comments), fmtPct(r.pair_micro_f1), fmtPct(r.pair_macro_f1), fmtPct(r.aspect_micro_f1), fmtPct(r.aspect_macro_f1)]);
    }
  }
}

function renderEndToEnd(e2e) {
  byId("e2e-note").textContent = e2e.guard_source_note_vi || "";
  const tbody = byId("e2e-body");
  tbody.replaceChildren();
  for (const p of e2e.policies || []) {
    appendRow(tbody, [
      `${p.policy}: ${p.label_vi}`,
      fmtPct(p.precision),
      fmtPct(p.recall),
      fmtPct(p.f1),
      fmtPct(p.contamination),
      fmtPct(p.evidence_support),
      fmtPct(p.coverage),
      `${fmtDec(p.displayed, 1)} / ${fmtInt(p.reference)}`,
    ]);
  }
  const paired = byId("e2e-paired");
  paired.replaceChildren();
  const fmtInterval = (item) =>
    `${fmtSignedPct(item.estimate)} [${fmtSignedPct(item.ci95[0])}; ${fmtSignedPct(item.ci95[1])}]`;
  for (const [name, metrics] of Object.entries(e2e.paired_comparisons || {})) {
    const li = document.createElement("li");
    const c = metrics.contamination;
    const f = metrics.f1;
    const p = metrics.precision;
    const r = metrics.recall;
    const cNote = (c.ci95[0] > 0 || c.ci95[1] < 0) ? "95% CI không chứa 0" : "95% CI chứa 0";
    const pExtra = name === "P1-P0" ? " (29 SP có nhận định ở cả hai; hiệu Precision gộp 30 SP là +4,21 đ%)" : "";
    li.textContent = `${name} (chỉ ước lượng điểm & 95% bootstrap CI theo C4, không kiểm định giả thuyết): `
      + `Nhiễm spam ${fmtInterval(c)} (${cNote}), `
      + `Precision ghép cặp ${fmtInterval(p)}${pExtra}, `
      + `Recall ${fmtInterval(r)}, `
      + `Claim F1 ${fmtInterval(f)}.`;
    paired.append(li);
  }
}

function renderMatchGate(mg) {
  byId("matchgate-mode").textContent = mg.mode_note_vi || `Chế độ đang chạy: ${mg.runtime_mode}.`;
  const tbody = byId("matchgate-body");
  tbody.replaceChildren();
  const nat = mg.natural;
  if (nat) {
    appendRow(tbody, [
      "VietTrust-Eval Test (tự nhiên)",
      fmtInt(nat.items),
      fmtPct(nat.coverage),
      `FRR: ${fmtPct(nat.false_rejection)}`,
      "- (2 mẫu mismatch tự nhiên)",
    ]);
  }
  const sw = mg.swap;
  if (sw) {
    appendRow(tbody, [
      "VietTrust-Swap Test (hoán đổi sản phẩm)",
      fmtInt(sw.items),
      fmtPct(sw.coverage),
      `Precision: ${fmtPct(sw.precision)}, FRR: ${fmtPct(sw.false_rejection)}`,
      `Recall: ${fmtPct(sw.recall)} (khác loại: ${fmtPct(sw.different_type_recall)})`,
    ]);
  }
}

function renderLimitations(list) {
  const ul = byId("limitations-list");
  ul.replaceChildren();
  for (const text of list || []) {
    const li = document.createElement("li");
    li.textContent = text;
    ul.append(li);
  }
}

async function loadModelCard() {
  const statusEl = byId("model-load-status");
  const reloadBtn = byId("reload-model");
  const content = byId("model-content");
  statusEl.textContent = "Đang tải thông số mô hình từ /api/v1/model…";
  reloadBtn.hidden = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    renderRuntime(model);
    const card = model.model_card || {};
    renderDatasets(card);
    renderLimitations(model.limitations || []);

    const banner = byId("stage-banner");
    if (model.stage === "release_bundle_verified_g4") {
      banner.hidden = true;
      banner.textContent = "";
    } else if (model.stage === "candidate_pending_g4") {
      banner.textContent = "Gói mô hình ứng viên đang chạy thử, chưa hoàn tất kiểm định trên tập kiểm tra độc lập.";
      banner.hidden = false;
    } else {
      banner.textContent = `Đang chạy phiên bản ${model.model_id} (${model.stage}), chưa hiệu chỉnh và chưa kiểm định trên tập kiểm tra.`;
      banner.hidden = false;
    }

    const hasGuard = Boolean(card.reviewguard);
    byId("sec-guard-wrap").hidden = !hasGuard;
    if (hasGuard) renderGuard(card.reviewguard);

    const hasInsight = Boolean(card.reviewinsight);
    byId("sec-insight-wrap").hidden = !hasInsight;
    if (hasInsight) renderInsight(card.reviewinsight);

    const hasE2e = Boolean(card.end_to_end);
    byId("sec-e2e-wrap").hidden = !hasE2e;
    if (hasE2e) renderEndToEnd(card.end_to_end);

    const hasMg = Boolean(card.matchgate);
    byId("sec-matchgate-wrap").hidden = !hasMg;
    if (hasMg) renderMatchGate(card.matchgate);

    if (hasGuard || hasInsight || hasE2e) {
      renderScientificCharts();
    }

    content.hidden = false;
    statusEl.textContent = `Đã tải thông số gói mô hình ${model.bundle_id} (${model.model_id}${model.insight_model_id ? ` + ${model.insight_model_id}` : ""}).`;
  } catch (error) {
    content.hidden = true;
    statusEl.textContent = `Không thể tải /api/v1/model: ${errorMessage(error)}`;
    reloadBtn.hidden = false;
  } finally {
    clearTimeout(timeout);
  }
}

byId("reload-model").addEventListener("click", () => { void loadModelCard(); });
void loadModelCard();
