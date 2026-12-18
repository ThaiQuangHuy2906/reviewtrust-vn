import { errorMessage, requestJson, validateIdentity } from "./contract.js";
import { VIETTRUST_EVIDENCE as EV } from "./evidence-data.mjs";
import { createEl, createSvgEl, triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);

const PALETTE = Object.freeze({
  spruce: "#0E5A4C",
  spruceSoft: "#E6F3EF",
  spruceDark: "#0A463B",
  plum: "#5B3D8A",
  slateBlue: "#2B5075",
  ochre: "#C2651C",
  ochreDark: "#944610",
  crimson: "#9B2C3B",
  ink: "#181B1A",
  ink2: "#363E3C",
  muted: "#56605D",
  subtle: "#646E6B",
  track: "#EAE4D8",
  grid: "#ECE7DC",
  gridStrong: "#D6CEC0",
  surface: "#FFFFFF",
  tint: "#FBF9F5",
});

const FONT_DISPLAY = "Plus Jakarta Sans, Inter, sans-serif";
const FONT_SANS = "Inter, sans-serif";

const fmtPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${(v * 100).toFixed(2).replace(".", ",")}%` : "-");
const fmtPct1 = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${(v * 100).toFixed(1).replace(".", ",")}%` : "-");
const fmtDec = (v, digits = 4) => (typeof v === "number" && Number.isFinite(v)
  ? v.toFixed(digits).replace(".", ",") : "-");
const fmtInt = (v) => (typeof v === "number" && Number.isFinite(v)
  ? v.toLocaleString("vi-VN") : "-");
const fmtSignedPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(2).replace(".", ",")} đ%` : "-");

function cleanProse(value) {
  return String(value ?? "")
    .replaceAll(" \u2014 ", ", ")
    .replaceAll("\u2014", " - ")
    .replaceAll(" \u00b7 ", ", ")
    .replaceAll("\u00b7", ",");
}

function makeChartCard(title, subtitle, options = {}) {
  const card = createEl("div", options.wide ? "chart-card chart-card--wide" : "chart-card");
  const head = createEl("div", "chart-card-head");
  head.append(createEl("h4", "", title));
  if (options.badge) {
    head.append(createEl("span", `tag ${options.badgeClass || "tag-muted"}`, options.badge));
  }
  const p = createEl("p", "hint", subtitle);
  card.append(head, p);
  return card;
}

/**
 * Strictly proportional horizontal bar chart with zero artificial minimum width floors.
 * Zero values render as a clean dot marker; positive values use exact (value / maxVal) * barW.
 */
function drawHorizontalBars(items, maxVal = 1.0, options = {}) {
  const width = options.width || 560;
  const rowH = 38;
  const padL = options.padL || 190;
  const padR = options.padR || 92;
  const padT = options.refLine ? 24 : 10;
  const padB = options.ticks ? 24 : 10;
  const barH = 15;
  const height = padT + items.length * rowH + padB;
  const barW = width - padL - padR;
  const sx = (v) => padL + (v / maxVal) * barW;

  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": options.ariaLabel || "Biểu đồ cột ngang so sánh chỉ số định lượng",
  });

  if (Array.isArray(options.ticks)) {
    for (const tick of options.ticks) {
      const x = sx(tick);
      svg.append(createSvgEl("line", {
        x1: x, x2: x, y1: padT, y2: height - padB,
        stroke: tick === 0 ? PALETTE.gridStrong : PALETTE.grid,
        "stroke-width": tick === 0 ? 1.2 : 1,
        "stroke-dasharray": tick === 0 ? "none" : "2 3",
      }));
      svg.append(createSvgEl("text", {
        x, y: height - 7, "text-anchor": "middle",
        "font-family": FONT_SANS, "font-size": 10.5, fill: PALETTE.muted,
      }, `${Math.round(tick * 100)}%`));
    }
  }

  items.forEach((item, i) => {
    const y = padT + i * rowH;
    const barY = y + Math.round((rowH - barH) / 2);
    const midY = y + Math.round(rowH / 2);

    if (item.highlight) {
      svg.append(createSvgEl("rect", {
        x: 2, y: y + 2, width: width - 4, height: rowH - 4, rx: 7,
        fill: PALETTE.spruceSoft, opacity: 0.72,
      }));
      svg.append(createSvgEl("rect", {
        x: 2, y: y + 5, width: 3, height: rowH - 10, rx: 1.5,
        fill: PALETTE.spruce,
      }));
    }

    svg.append(createSvgEl("text", {
      x: padL - 10, y: midY + 4, "text-anchor": "end",
      "font-family": FONT_DISPLAY, "font-size": 12.2,
      "font-weight": item.highlight ? 700 : 500,
      fill: item.highlight ? PALETTE.ink : PALETTE.ink2,
    }, item.label));

    svg.append(createSvgEl("rect", {
      x: padL, y: barY, width: barW, height: barH, rx: 7,
      fill: PALETTE.track,
    }));

    const clamped = item.value > 0 ? Math.min(maxVal, item.value) : 0;
    const w = clamped > 0 ? (clamped / maxVal) * barW : 0;
    if (w > 0) {
      svg.append(createSvgEl("rect", {
        x: padL, y: barY, width: w, height: barH,
        rx: Math.min(7, w / 2),
        fill: item.color,
      }));
    } else {
      svg.append(createSvgEl("circle", {
        cx: padL + 3.5, cy: midY, r: 3.5,
        fill: item.color,
      }));
    }

    const valLabel = item.valueText || fmtPct(item.value);
    svg.append(createSvgEl("text", {
      x: padL + barW + 10, y: midY + 4,
      "font-family": FONT_DISPLAY, "font-size": 12.2,
      "font-weight": 700, fill: item.color,
    }, valLabel));
  });

  if (options.refLine && typeof options.refLine.value === "number") {
    const rx = sx(Math.min(maxVal, options.refLine.value));
    svg.append(createSvgEl("line", {
      x1: rx, x2: rx, y1: padT - 4, y2: height - padB,
      stroke: PALETTE.spruceDark, "stroke-width": 1.6, "stroke-dasharray": "4 3",
    }));
    svg.append(createSvgEl("text", {
      x: rx, y: padT - 9, "text-anchor": "middle",
      "font-family": FONT_DISPLAY, "font-size": 10.5, "font-weight": 700,
      fill: PALETTE.spruceDark,
    }, options.refLine.label));
  }

  return svg;
}

function drawReliabilitySvg(rawBins, calBins, rawEce, calEce) {
  const W = 500;
  const H = 312;
  const padL = 52;
  const padR = 20;
  const padT = 18;
  const padB = 46;
  const pw = W - padL - padR;
  const ph = H - padT - padB;
  const sx = (v) => padL + v * pw;
  const sy = (v) => padT + (1 - v) * ph;

  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": "Biểu đồ đường cong độ tin cậy xác suất 15 khoảng trước và sau Temperature Scaling trên tập kiểm tra",
  });

  for (const t of [0, 0.2, 0.4, 0.6, 0.8, 1.0]) {
    svg.append(createSvgEl("line", {
      x1: padL, x2: W - padR, y1: sy(t), y2: sy(t),
      stroke: t === 0 ? PALETTE.gridStrong : PALETTE.grid, "stroke-width": 1,
    }));
    svg.append(createSvgEl("line", {
      x1: sx(t), x2: sx(t), y1: padT, y2: padT + ph,
      stroke: t === 0 ? PALETTE.gridStrong : "#F3EFE6", "stroke-width": 1,
    }));
    svg.append(createSvgEl("text", {
      x: padL - 8, y: sy(t) + 4, "text-anchor": "end",
      "font-family": FONT_SANS, "font-size": 11, fill: PALETTE.muted,
    }, t.toFixed(1).replace(".", ",")));
    svg.append(createSvgEl("text", {
      x: sx(t), y: H - 24, "text-anchor": "middle",
      "font-family": FONT_SANS, "font-size": 11, fill: PALETTE.muted,
    }, t.toFixed(1).replace(".", ",")));
  }

  svg.append(createSvgEl("text", {
    x: padL + pw / 2, y: H - 6, "text-anchor": "middle",
    "font-family": FONT_DISPLAY, "font-size": 11, "font-weight": 600, fill: PALETTE.ink2,
  }, "Xác suất dự đoán trung bình"));

  const rawPts = rawBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);
  const calPts = calBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);

  if (rawPts.length >= 2) {
    const gapPts = [
      ...rawPts.map((b) => `${sx(b.meanConfidence).toFixed(1)},${sy(b.meanObserved).toFixed(1)}`),
      ...[...rawPts].reverse().map((b) => `${sx(b.meanConfidence).toFixed(1)},${sy(b.meanConfidence).toFixed(1)}`),
    ].join(" ");
    svg.append(createSvgEl("polygon", {
      points: gapPts,
      fill: "rgba(194, 101, 28, 0.14)",
    }));
  }

  svg.append(createSvgEl("line", {
    x1: sx(0), y1: sy(0), x2: sx(1), y2: sy(1),
    stroke: PALETTE.subtle, "stroke-width": 1.5, "stroke-dasharray": "5 4",
  }));
  svg.append(createSvgEl("text", {
    x: sx(0.24), y: sy(0.31), "font-family": FONT_SANS, "font-size": 10.5, "font-weight": 600,
    fill: PALETTE.subtle, transform: `rotate(-29 ${sx(0.24)} ${sy(0.31)})`,
  }, "Đường lý tưởng"));

  const makePath = (pts) => pts
    .map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence).toFixed(1)} ${sy(b.meanObserved).toFixed(1)}`)
    .join(" ");

  svg.append(createSvgEl("path", {
    d: makePath(rawPts), fill: "none",
    stroke: PALETTE.ochre, "stroke-width": 2.3, "stroke-linejoin": "round",
  }));
  svg.append(createSvgEl("path", {
    d: makePath(calPts), fill: "none",
    stroke: PALETTE.spruce, "stroke-width": 3, "stroke-linejoin": "round",
  }));

  for (const b of calPts) {
    svg.append(createSvgEl("circle", {
      cx: sx(b.meanConfidence), cy: sy(b.meanObserved), r: 4.1,
      fill: PALETTE.spruce, stroke: PALETTE.surface, "stroke-width": 1.5,
    }));
  }

  svg.append(createSvgEl("rect", {
    x: padL + 10, y: padT + 8, width: 244, height: 52, rx: 8,
    fill: PALETTE.surface, stroke: PALETTE.gridStrong,
  }));
  svg.append(createSvgEl("line", {
    x1: padL + 20, x2: padL + 36, y1: padT + 25, y2: padT + 25,
    stroke: PALETTE.ochre, "stroke-width": 2.6, "stroke-linecap": "round",
  }));
  svg.append(createSvgEl("text", {
    x: padL + 42, y: padT + 29,
    "font-family": FONT_DISPLAY, "font-size": 11.5, "font-weight": 700, fill: PALETTE.ochreDark,
  }, `Chưa hiệu chỉnh (ECE ${fmtDec(rawEce, 4)})`));
  svg.append(createSvgEl("line", {
    x1: padL + 20, x2: padL + 36, y1: padT + 45, y2: padT + 45,
    stroke: PALETTE.spruce, "stroke-width": 3, "stroke-linecap": "round",
  }));
  svg.append(createSvgEl("text", {
    x: padL + 42, y: padT + 49,
    "font-family": FONT_DISPLAY, "font-size": 11.5, "font-weight": 700, fill: PALETTE.spruce,
  }, `Đã hiệu chỉnh (ECE ${fmtDec(calEce, 4)})`));

  return svg;
}

function drawForestSvg(items, minX, maxX, ticks, width = 520) {
  const rowH = 68;
  const padL = 152;
  const padR = 136;
  const padT = 30;
  const padB = 32;
  const height = padT + items.length * rowH + padB;
  const pw = width - padL - padR;
  const sx = (v) => padL + ((v - minX) / (maxX - minX)) * pw;

  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": "Biểu đồ khoảng tin cậy 95% kiểm định ghép cặp bootstrap theo cụm sản phẩm",
  });

  items.forEach((_, idx) => {
    if (idx % 2 === 0) {
      svg.append(createSvgEl("rect", {
        x: padL, y: padT + idx * rowH + 4, width: pw, height: rowH - 8, rx: 7,
        fill: PALETTE.tint,
      }));
    }
  });

  svg.append(createSvgEl("text", {
    x: sx(0), y: padT - 11, "text-anchor": "middle",
    "font-family": FONT_DISPLAY, "font-size": 10.8, "font-weight": 700, fill: PALETTE.crimson,
  }, "Không chênh lệch (Δ = 0)"));

  for (const t of ticks) {
    const x = sx(t);
    const isZero = Math.abs(t) < 1e-9;
    svg.append(createSvgEl("line", {
      x1: x, x2: x, y1: padT - 2, y2: height - padB,
      stroke: isZero ? PALETTE.crimson : PALETTE.gridStrong,
      "stroke-width": isZero ? 1.8 : 1,
      "stroke-dasharray": isZero ? "5 3" : "2 3",
    }));
    svg.append(createSvgEl("text", {
      x, y: height - 9, "text-anchor": "middle",
      "font-family": FONT_SANS, "font-size": 11,
      "font-weight": isZero ? 700 : 500,
      fill: isZero ? PALETTE.crimson : PALETTE.muted,
    }, `${t > 0 ? "+" : ""}${(t * 100).toFixed(0)} đ%`));
  }

  items.forEach((item, idx) => {
    const cy = padT + idx * rowH + rowH / 2;
    const x1 = sx(Math.max(minX, item.lower));
    const x2 = sx(Math.min(maxX, item.upper));
    const xm = sx(item.estimate);

    svg.append(createSvgEl("text", {
      x: padL - 10, y: cy - 5, "text-anchor": "end",
      "font-family": FONT_DISPLAY, "font-size": 12.5, "font-weight": 700, fill: PALETTE.ink,
    }, item.label));
    svg.append(createSvgEl("text", {
      x: padL - 10, y: cy + 12, "text-anchor": "end",
      "font-family": FONT_SANS, "font-size": 11, fill: PALETTE.muted,
    }, item.sublabel));

    svg.append(createSvgEl("line", {
      x1, x2, y1: cy, y2: cy,
      stroke: item.color, "stroke-width": 3.4, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("line", {
      x1, x2: x1, y1: cy - 8, y2: cy + 8,
      stroke: item.color, "stroke-width": 2.2, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("line", {
      x1: x2, x2, y1: cy - 8, y2: cy + 8,
      stroke: item.color, "stroke-width": 2.2, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("circle", {
      cx: xm, cy, r: 5.2,
      fill: item.color, stroke: PALETTE.surface, "stroke-width": 1.8,
    }));

    svg.append(createSvgEl("text", {
      x: width - padR + 10, y: cy - 5,
      "font-family": FONT_DISPLAY, "font-size": 12.5, "font-weight": 700, fill: item.color,
    }, fmtSignedPct(item.estimate)));
    svg.append(createSvgEl("text", {
      x: width - padR + 10, y: cy + 12,
      "font-family": FONT_SANS, "font-size": 11, fill: PALETTE.ink2,
    }, item.tag));
  });

  svg.append(createSvgEl("line", {
    x1: padL, x2: width - padR, y1: height - padB, y2: height - padB,
    stroke: PALETTE.gridStrong, "stroke-width": 1.2,
  }));

  return svg;
}

function renderRobustnessStage() {
  const host = byId("robustness-charts");
  if (!host) return;
  host.replaceChildren();

  const macroRows = EV.reviewguard.robustness.filter((r) => r.metric === "macro_f1");
  const recallRow = EV.reviewguard.robustness.find((r) => r.metric === "NO-SPAM recall");

  // Left stack: strictly Metric 1 (Macro-F1, n = 3.963)
  const macroStack = createEl("div", "robustness-macro-stack");

  if (macroRows.length > 0) {
    const m4Bench = macroRows[0].models.M4.benchmark;
    const orderedKeys = ["teencode", "spacing_punctuation", "no_diacritics"];
    const orderedMacro = orderedKeys
      .map((key) => macroRows.find((r) => r.perturbation === key))
      .filter(Boolean);

    const cardM4 = makeChartCard(
      `Ba phép nhiễu đo bằng Macro-F1 trên M4 (n = ${fmtInt(macroRows[0].evaluationRows)})`,
      `Đường nét đứt là điểm gốc của M4 (${fmtPct(m4Bench)}). Teencode và sai dấu câu chỉ giảm quanh 1 đ%, còn mất toàn bộ dấu kéo điểm xuống sâu.`,
      { badge: "Δ Macro-F1 (n = 3.963)", badgeClass: "tag-ok" },
    );

    const m4Bars = orderedMacro.map((row) => {
      const m4 = row.models.M4;
      const severe = Math.abs(m4.delta) > 0.1;
      return {
        label: row.labelVi,
        value: m4.perturbed,
        valueText: `${fmtPct(m4.perturbed)} (${fmtSignedPct(m4.delta)})`,
        color: severe ? PALETTE.crimson : PALETTE.spruce,
        highlight: severe,
      };
    });
    cardM4.append(drawHorizontalBars(m4Bars, 0.9, {
      width: 560,
      padL: 184,
      padR: 152,
      ticks: [0, 0.2, 0.4, 0.6, 0.8],
      refLine: { value: m4Bench, label: `M4 gốc ${fmtPct(m4Bench)}` },
      ariaLabel: "So sánh Macro-F1 của M4 trên ba phép nhiễu văn bản tiếng Việt",
    }));

    const noDiac = macroRows.find((r) => r.perturbation === "no_diacritics");
    if (noDiac) {
      const cardNoDiac = makeChartCard(
        `Đối chiếu 4 mô hình khi bỏ toàn bộ dấu tiếng Việt (n = ${fmtInt(noDiac.evaluationRows)})`,
        "ViSoBERT (tiền huấn luyện trên văn bản mạng xã hội) giữ điểm tốt hơn PhoBERT khi 100% đánh giá bị mất dấu.",
        { badge: "Macro-F1 sau nhiễu", badgeClass: "tag-muted" },
      );
      const compBars = [
        { label: "ViSoBERT (M4-V)", value: noDiac.models["M4-V"].perturbed, color: PALETTE.slateBlue, highlight: false },
        { label: "BamiBERT (M4-B)", value: noDiac.models["M4-B"].perturbed, color: PALETTE.muted, highlight: false },
        { label: "Kèm mô tả SP (M5)", value: noDiac.models.M5.perturbed, color: PALETTE.plum, highlight: false },
        { label: "PhoBERT triển khai (M4)", value: noDiac.models.M4.perturbed, color: PALETTE.spruce, highlight: true },
      ];
      cardNoDiac.append(drawHorizontalBars(compBars, 0.7, {
        width: 560,
        padL: 184,
        padR: 78,
        ticks: [0, 0.2, 0.4, 0.6],
        ariaLabel: "So sánh Macro-F1 giữa bốn mô hình khi bỏ toàn bộ dấu tiếng Việt",
      }));
      macroStack.append(cardM4, cardNoDiac);
    } else {
      macroStack.append(cardM4);
    }
  }

  // Right card: strictly separated Metric 2 (NO-SPAM Recall, n = 2.911 gold NO-SPAM)
  const recallCard = createEl("aside", "robustness-recall-card");
  recallCard.setAttribute("aria-label", "Chỉ số tách riêng cho phép nhiễu ký tự lặp trên gold NO-SPAM");

  if (recallRow) {
    const m4r = recallRow.models.M4;
    recallCard.append(
      createEl("span", "tag tag-service", "Chỉ số tách riêng (không gộp trục Macro-F1)"),
      createEl("h4", "recall-card-title", "Ký tự lặp cảm xúc trên nhóm gold NO-SPAM"),
      createEl(
        "p",
        "recall-card-explain",
        `Phép thử kéo dài ký tự cảm xúc chỉ áp dụng trên ${fmtInt(recallRow.evaluationRows)} mẫu gold NO-SPAM để đo nguy cơ gắn nhầm nhãn spam, vì vậy được báo cáo riêng theo NO-SPAM Recall thay vì Macro-F1 bốn lớp.`,
      ),
    );

    const hero = createEl("div", "recall-hero-metric");
    hero.append(
      createEl("span", "recall-hero-label", "M4 triển khai (NO-SPAM Recall)"),
      createEl("span", "recall-hero-value", `${fmtPct(m4r.benchmark)} → ${fmtPct(m4r.perturbed)}`),
      createEl(
        "span",
        "recall-hero-delta",
        `Biến thiên: ${fmtSignedPct(m4r.delta)} (n = ${fmtInt(m4r.rows)} mẫu gold NO-SPAM)`,
      ),
    );
    recallCard.append(hero);

    const list = createEl("ul", "recall-model-list");
    const specs = [
      ["M4", "PhoBERT triển khai (M4)", true],
      ["M4-B", "BamiBERT (M4-B)", false],
      ["M4-V", "ViSoBERT (M4-V)", false],
      ["M5", "Kèm mô tả SP (M5)", false],
    ];
    for (const [id, label, isDeployed] of specs) {
      const st = recallRow.models[id];
      if (!st) continue;
      const li = createEl("li", isDeployed ? "recall-model-row recall-model-row--deployed" : "recall-model-row");
      li.append(
        createEl("span", "recall-model-name", label),
        createEl("span", "recall-model-nums", `${fmtPct(st.perturbed)} (${fmtSignedPct(st.delta)})`),
      );
      list.append(li);
    }
    recallCard.append(list);
  }

  host.append(macroStack, recallCard);
}

function renderScientificCharts() {
  const guardHost = byId("guard-charts");
  if (guardHost) {
    guardHost.replaceChildren();
    const m4Test = EV.reviewguard.testLeaderboard.find((r) => r.model === "M4");
    const m5Test = EV.reviewguard.testLeaderboard.find((r) => r.model === "M5");

    // Chart 1 (Wide): Test Leaderboard
    const c1 = makeChartCard(
      `Bảng xếp hạng Macro-F1 trên tập kiểm tra độc lập (n = ${fmtInt(m4Test?.rows ?? 3963)})`,
      `Mô hình chỉ đọc đánh giá M4 (${fmtPct(m4Test?.macroF1)}) được chọn triển khai trước G2 (D-116); M5 kèm mô tả sản phẩm (${fmtPct(m5Test?.macroF1)}) chỉ dùng làm đối chứng nghiên cứu.`,
      { wide: true, badge: "G4 Frozen Test", badgeClass: "tag-ok" },
    );
    const barLabels = {
      M4: "PhoBERT triển khai (M4)",
      "M4-B": "BamiBERT đối chứng",
      M5: "Kèm mô tả SP (M5)",
      "M4-V": "ViSoBERT đối chứng",
      M2w: "SVM cân bằng (M2w)",
      R1: "Tái lập bài báo (R1)",
      M0: "Mốc sàn đa số (M0)",
    };
    const barColors = {
      M4: PALETTE.spruce,
      "M4-B": PALETTE.slateBlue,
      M5: PALETTE.plum,
      "M4-V": PALETTE.subtle,
      M2w: PALETTE.slateBlue,
      R1: PALETTE.muted,
      M0: "#8A928E",
    };
    const wanted = ["M4", "M4-B", "M5", "M4-V", "M2w", "R1", "M0"];
    const bars = wanted.map((id) => {
      const rec = EV.reviewguard.testLeaderboard.find((r) => r.model === id);
      return {
        label: barLabels[id] || id,
        value: rec ? rec.macroF1 : 0,
        color: barColors[id] || PALETTE.muted,
        highlight: id === "M4",
      };
    });
    c1.append(drawHorizontalBars(bars, 0.9, {
      width: 680,
      padL: 196,
      padR: 82,
      ticks: [0, 0.2, 0.4, 0.6, 0.8],
      ariaLabel: "So sánh Macro-F1 của bảy mô hình trên tập kiểm tra độc lập ViSpamReviews Test",
    }));

    // Chart 2: Reliability Curve
    const calTest = EV.reviewguard.calibration.testHeldOut.M4;
    const calTemp = EV.reviewguard.calibration.devInSample.M4.temperature;
    const eceDropPct = ((calTest.raw.ece15Top - calTest.calibrated.ece15Top) / calTest.raw.ece15Top) * 100;
    const c2 = makeChartCard(
      `Độ tin cậy xác suất trước và sau hiệu chỉnh (T = ${fmtDec(calTemp, 3)})`,
      `Hiệu chỉnh nhiệt độ khớp một lần trên Dev giúp giảm ECE-15 từ ${fmtDec(calTest.raw.ece15Top, 4)} xuống ${fmtDec(calTest.calibrated.ece15Top, 4)} (−${eceDropPct.toFixed(1).replace(".", ",")}%) và giữ nguyên 100% nhãn.`,
      { badge: "Dev → Test", badgeClass: "tag-ok" },
    );
    c2.append(drawReliabilitySvg(
      calTest.raw.topClass,
      calTest.calibrated.topClass,
      calTest.raw.ece15Top,
      calTest.calibrated.ece15Top,
    ));

    // Chart 3: Paired Bootstrap 95% CI Forest Plot
    const pc1 = EV.reviewguard.primaryComparisons.C1;
    const pc2 = EV.reviewguard.primaryComparisons.C2;
    const cForest = makeChartCard(
      `Kiểm định ghép cặp bootstrap (${fmtInt(pc1.clusters)} cụm sản phẩm)`,
      "Khoảng tin cậy 95% của M4 so với SVM nằm hoàn toàn trên 0; M5 kèm mô tả không cải thiện so với M4 trên tập kiểm tra.",
      { badge: "95% Cluster CI", badgeClass: "tag-service" },
    );
    cForest.append(drawForestSvg(
      [
        {
          label: "C1: M4 vs SVM (M2w)",
          sublabel: "Học sâu vs Cổ điển",
          estimate: pc1.estimate,
          lower: pc1.ciLower,
          upper: pc1.ciUpper,
          color: PALETTE.spruce,
          tag: `Holm p = ${fmtDec(pc1.pHolm, 4)}`,
        },
        {
          label: "C2: M5 vs M4",
          sublabel: "Kèm mô tả vs Chỉ đọc",
          estimate: pc2.estimate,
          lower: pc2.ciLower,
          upper: pc2.ciUpper,
          color: PALETTE.crimson,
          tag: `Holm p = ${fmtDec(pc2.pHolm, 4)} (n.s.)`,
        },
      ],
      -0.05,
      0.1,
      [-0.04, 0, 0.04, 0.08],
    ));

    guardHost.append(c1, c2, cForest);
  }

  renderRobustnessStage();

  const insightHost = byId("insight-charts");
  if (insightHost) {
    insightHost.replaceChildren();
    const uitByModel = new Map(EV.reviewinsight.uitTest.map((r) => [r.model, r]));
    const evalByModel = new Map(EV.reviewinsight.evalPrimaryGoldNoSpam.map((r) => [r.model, r]));
    const shift = EV.reviewinsight.i2DomainShiftBreakdown;

    const card = makeChartCard(
      "Chuyển miền nhận diện 30 cặp khía cạnh và cảm xúc (Pair Micro-F1)",
      `Mô hình PhoBERT đa nhãn I2 đạt ${fmtPct(uitByModel.get("I2")?.pairMicroF1)} trên điện thoại (UIT-ViSD4SA Test) và ${fmtPct(evalByModel.get("I2")?.pairMicroF1)} trên nhóm đánh giá bình thường sàn TMĐT (Precision giữ mức ${fmtPct(shift.evalPrimaryPrecision)}, Recall ${fmtPct(shift.evalPrimaryRecall)}).`,
      { wide: true, badge: "I2 Domain Shift", badgeClass: "tag-ok" },
    );
    const items = [
      { label: "PhoBERT I2 (Điện thoại)", value: uitByModel.get("I2")?.pairMicroF1 ?? 0, color: PALETTE.slateBlue, highlight: false },
      { label: "PhoBERT I2 (Sàn TMĐT, chính)", value: evalByModel.get("I2")?.pairMicroF1 ?? 0, color: PALETTE.spruce, highlight: true },
      { label: "TF-IDF I1 (Điện thoại)", value: uitByModel.get("I1")?.pairMicroF1 ?? 0, color: PALETTE.muted, highlight: false },
      { label: "TF-IDF I1 (Sàn TMĐT, chính)", value: evalByModel.get("I1")?.pairMicroF1 ?? 0, color: PALETTE.muted, highlight: false },
      { label: "Từ điển I0 (Điện thoại)", value: uitByModel.get("I0")?.pairMicroF1 ?? 0, color: "#8A928E", highlight: false },
      { label: "Từ điển I0 (Sàn TMĐT, chính)", value: evalByModel.get("I0")?.pairMicroF1 ?? 0, color: "#8A928E", highlight: false },
    ];
    card.append(drawHorizontalBars(items, 1.0, {
      width: 680,
      padL: 214,
      padR: 82,
      ticks: [0, 0.25, 0.5, 0.75, 1.0],
      ariaLabel: "So sánh Pair Micro-F1 của I2, I1 và I0 giữa miền điện thoại và miền sàn thương mại điện tử",
    }));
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
      P1: "Lọc bằng M4 OOF (P1)",
      "P*": "Nhãn chuẩn (P*)",
    };

    const cContam = makeChartCard(
      "Tỷ lệ bằng chứng nhiễm spam (càng thấp càng tốt)",
      `Lọc bằng M4 OOF cắt tỷ lệ nhiễm từ ${fmtPct(p0?.contamination)} xuống ${fmtPct(p1?.contamination)} trên 30 sản phẩm, sạch hơn rõ rệt so với lọc ngẫu nhiên (${fmtPct(pr?.contamination)}).`,
      { badge: "Giảm nhiễm spam", badgeClass: "tag-ok" },
    );
    const contamItems = EV.endToEnd.spamReference.slice(0, 4).map((p) => ({
      label: polLabel[p.policy] || p.policy,
      value: p.contamination,
      color: p.policy === "P0"
        ? PALETTE.crimson
        : p.policy === "P_rand"
          ? PALETTE.ochre
          : p.policy === "P1"
            ? PALETTE.spruce
            : PALETTE.slateBlue,
      highlight: p.policy === "P1",
    }));
    cContam.append(drawHorizontalBars(contamItems, 0.2, {
      width: 520,
      padL: 168,
      padR: 76,
      ticks: [0, 0.05, 0.1, 0.15, 0.2],
      ariaLabel: "So sánh tỷ lệ bằng chứng nhiễm spam giữa bốn chiến lược lọc",
    }));

    const cF1 = makeChartCard(
      "Độ chính xác nhận định báo cáo (Claim F1)",
      `Lọc bằng M4 OOF đạt ${fmtPct(p1?.f1)} (tiệm cận chuẩn nhãn vàng ${fmtPct(ps?.f1)}) trong khi lọc ngẫu nhiên tụt xuống ${fmtPct(pr?.f1)}.`,
      { badge: "Giữ độ bao phủ", badgeClass: "tag-service" },
    );
    const f1Items = EV.endToEnd.spamReference.slice(0, 4).map((p) => ({
      label: polLabel[p.policy] || p.policy,
      value: p.f1,
      color: p.policy === "P1"
        ? PALETTE.spruce
        : p.policy === "P*"
          ? PALETTE.slateBlue
          : p.policy === "P_rand"
            ? PALETTE.ochre
            : PALETTE.muted,
      highlight: p.policy === "P1",
    }));
    cF1.append(drawHorizontalBars(f1Items, 1.0, {
      width: 520,
      padL: 168,
      padR: 76,
      ticks: [0, 0.25, 0.5, 0.75, 1.0],
      ariaLabel: "So sánh Claim F1 giữa bốn chiến lược lọc trên 30 sản phẩm",
    }));

    e2eHost.append(cContam, cF1);
  }
}

function makeCell(text, tag = "td", className = "") {
  const cell = createEl(tag, className, cleanProse(text));
  return cell;
}

function appendRow(tbody, values, options = {}) {
  const tr = createEl("tr", options.highlight ? "row-highlight" : "");
  values.forEach((val, idx) => {
    const cls = options.cellClasses?.[idx] || "";
    tr.append(makeCell(val, "td", cls));
  });
  tbody.append(tr);
}

function addLedgerCell(container, label, value, detail = "", tone = "") {
  const cell = createEl("div", tone ? `ledger-cell ledger-cell--${tone}` : "ledger-cell");
  cell.append(
    createEl("span", "ledger-label", label),
    createEl("strong", "ledger-value", value),
  );
  if (detail) {
    cell.append(createEl("span", "ledger-sub", cleanProse(detail)));
  }
  container.append(cell);
}

function renderRuntime(model, card) {
  const grid = byId("runtime-grid");
  grid.replaceChildren();
  addLedgerCell(grid, "Bộ lọc spam (ReviewGuard)", model.model_id, model.inference_mode, "ok");
  addLedgerCell(
    grid,
    "Trích khía cạnh (ReviewInsight)",
    model.insight_model_id || "I0 (rule)",
    model.insight_threshold != null ? `Ngưỡng ${fmtDec(model.insight_threshold, 2)}` : "Từ điển luật",
    "service",
  );
  addLedgerCell(grid, "Mã gói mô hình (Bundle ID)", model.bundle_id, model.stage);
  addLedgerCell(
    grid,
    "Hiệu chỉnh xác suất",
    model.calibration.applied ? `T = ${fmtDec(model.calibration.temperature, 6)}` : "Chưa hiệu chỉnh",
    model.test_evaluated ? "Đã kiểm định trên tập Test G4" : "Chưa đánh giá Test",
    model.calibration.applied ? "ok" : "",
  );

  const details = byId("runtime-details");
  details.replaceChildren();
  const rows = [
    ["Tiền xử lý & tách từ", `${model.preprocessing}, ${model.segmenter}`],
    [
      "Mô hình nền (Backbone)",
      model.backbone
        ? `${model.backbone.hf_id || model.backbone.id || "-"} (${model.backbone.license ? `${model.backbone.license}, ` : ""}rev ${model.backbone.revision || "pinned"})`
        : "TF-IDF cổ điển (M1)",
    ],
    [
      "Định tuyến / MatchGate / Tổng hợp",
      model.routing
        ? `${model.routing}, ${model.relevance} (${model.relevance_mode}), ${model.aggregation} (m_min = ${model.m_min})`
        : "Bản thử nghiệm M1",
    ],
    ["Giới hạn tần suất", Object.entries(model.rate_limits || {}).map(([k, v]) => `${k}: ${v}`).join(", ") || "-"],
    [
      "Tính năng đang bật",
      Object.entries(model.capabilities || {}).map(([k, v]) => `${k}: ${v ? "bật" : "tắt"}`).join(", ") || "-",
    ],
  ];

  const te = card?.test_event;
  if (te && (te.completed_utc || te.code_commit)) {
    const commitShort = te.code_commit ? String(te.code_commit).slice(0, 12) : "-";
    rows.push([
      "Niêm phong sự kiện G4",
      `Hoàn tất ${te.completed_utc || "-"}, mã commit ${commitShort}`,
    ]);
  }

  for (const [k, v] of rows) {
    const item = createEl("div", "runtime-kv-item");
    item.append(
      createEl("span", "runtime-kv-label", k),
      createEl("span", "runtime-kv-value mono", cleanProse(v)),
    );
    details.append(item);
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
    const box = createEl("div", "definition-item");
    box.append(
      createEl("dt", "", labels[key] || key),
      createEl("dd", "", cleanProse(desc)),
    );
    defs.append(box);
  }
}

function confusionCellClass(isDiagonal, count, ratio) {
  if (isDiagonal) {
    if (ratio >= 0.85) return "cm-cell cm-diag-strong";
    if (ratio >= 0.6) return "cm-cell cm-diag-mid";
    return "cm-cell cm-diag-soft";
  }
  if (count === 0) return "cm-cell cm-off-zero";
  if (ratio < 0.05) return "cm-cell cm-off-low";
  if (ratio < 0.2) return "cm-cell cm-off-mid";
  return "cm-cell cm-off-high";
}

function renderGuard(guard) {
  const stats = byId("guard-stats");
  stats.replaceChildren();
  addLedgerCell(stats, "Macro-F1 (M4 triển khai)", fmtPct(guard.macro_f1), `${fmtInt(guard.rows)} đánh giá kiểm tra`, "ok");
  addLedgerCell(stats, "Accuracy", fmtPct(guard.accuracy), `Weighted-F1: ${fmtPct(guard.weighted_f1)}`, "service");
  addLedgerCell(
    stats,
    "ECE-15 (Top, sau hiệu chỉnh)",
    fmtDec(guard.calibration.calibrated.ece15_top, 4),
    `Trước: ${fmtDec(guard.calibration.raw.ece15_top, 4)}`,
    "ok",
  );
  addLedgerCell(
    stats,
    "Multiclass NLL (sau hiệu chỉnh)",
    fmtDec(guard.calibration.calibrated.multiclass_nll, 4),
    `Trước: ${fmtDec(guard.calibration.raw.multiclass_nll, 4)}`,
  );

  const perClass = byId("guard-per-class");
  perClass.replaceChildren();
  for (const [label, row] of Object.entries(guard.per_class || {})) {
    appendRow(
      perClass,
      [label, fmtPct(row.precision), fmtPct(row.recall), fmtPct(row.f1), fmtInt(row.support)],
      { highlight: label === "NO-SPAM" },
    );
  }

  const confHead = byId("confusion-head");
  const confBody = byId("confusion-body");
  confHead.replaceChildren();
  confBody.replaceChildren();
  const labels = guard.confusion_matrix?.labels || [];
  const headTr = createEl("tr");
  headTr.append(makeCell("Nhãn thật \\ Dự đoán", "th"));
  for (const lbl of labels) headTr.append(makeCell(lbl, "th"));
  confHead.append(headTr);

  for (let i = 0; i < labels.length; i += 1) {
    const tr = createEl("tr");
    tr.append(makeCell(labels[i], "th"));
    const rowCounts = guard.confusion_matrix.matrix[i] || [];
    const rowTotal = rowCounts.reduce((acc, n) => acc + Number(n || 0), 0);
    rowCounts.forEach((count, j) => {
      const ratio = rowTotal > 0 ? count / rowTotal : 0;
      const td = createEl("td", confusionCellClass(i === j, count, ratio));
      td.append(
        createEl("span", "cm-count", fmtInt(count)),
        createEl("span", "cm-share", fmtPct1(ratio)),
      );
      tr.append(td);
    });
    confBody.append(tr);
  }

  const calBody = byId("calibration-body");
  calBody.replaceChildren();
  const raw = guard.calibration.raw;
  const cal = guard.calibration.calibrated;
  appendRow(calBody, [
    "Trước hiệu chỉnh (raw)",
    fmtDec(raw.ece15_top),
    fmtDec(raw.ece15_q),
    fmtDec(raw.multiclass_nll),
    fmtDec(raw.multiclass_brier),
  ]);
  appendRow(
    calBody,
    [
      `Sau hiệu chỉnh (T = ${fmtDec(guard.calibration.temperature, 6)})`,
      fmtDec(cal.ece15_top),
      fmtDec(cal.ece15_q),
      fmtDec(cal.multiclass_nll),
      fmtDec(cal.multiclass_brier),
    ],
    { highlight: true },
  );

  const compBody = byId("comparators-body");
  compBody.replaceChildren();
  for (const item of guard.comparators || []) {
    appendRow(
      compBody,
      [item.model, item.role, fmtPct(item.macro_f1), fmtPct(item.accuracy), fmtInt(item.rows)],
      { highlight: item.model === "M4" },
    );
  }

  const testsBody = byId("comparisons-body");
  testsBody.replaceChildren();
  for (const [cid, item] of Object.entries(guard.primary_comparisons || {})) {
    const deltaClass = item.significant ? "delta-pos" : "delta-neg";
    appendRow(
      testsBody,
      [
        `${cid}: ${item.model_a} vs ${item.model_b}`,
        fmtSignedPct(item.estimate),
        `[${fmtSignedPct(item.ci95[0])}; ${fmtSignedPct(item.ci95[1])}]`,
        fmtDec(item.p_value, 4),
        fmtDec(item.p_value_holm, 4),
        item.significant ? "Có ý nghĩa thống kê" : "Không có ý nghĩa / không thăng hạng",
      ],
      { cellClasses: { 1: deltaClass } },
    );
  }

  const seedsBody = byId("seeds-body");
  seedsBody.replaceChildren();
  for (const [name, s] of Object.entries(guard.seed_summaries || {})) {
    appendRow(
      seedsBody,
      [
        `${name} (n = ${s.n})`,
        fmtPct(s.mean),
        fmtDec(s.sd, 4),
        `${fmtPct(s.min)} - ${fmtPct(s.max)}`,
      ],
      { highlight: name === "M4" },
    );
  }

  const paper = guard.paper_comparison;
  if (paper) {
    byId("paper-summary").textContent = cleanProse(
      `Bài báo ViSpamReviews 2022 (PhoBERT): ${fmtPct(paper.authors_2022_phobert_macro_f1)}. `
      + `Bài báo 2024 (+metadata): ${fmtPct(paper.authors_2024_metadata_macro_f1)}. `
      + `VietTrust M4 (seed 42): ${fmtPct(paper.viettrust_m4_seed42_macro_f1)}. `
      + `Tham chiếu R1 (TB 3 seed): ${fmtPct(paper.viettrust_r1_3seed_mean_macro_f1)}.`,
    );
    byId("paper-note").textContent = cleanProse(paper.note_vi);
  }

  const robBody = byId("robustness-body");
  robBody.replaceChildren();
  for (const item of guard.robustness || []) {
    const isRecall = item.metric === "NO-SPAM recall";
    const metricLabel = isRecall
      ? "NO-SPAM Recall (chỉ 2.911 mẫu gold NO-SPAM)"
      : "Macro-F1 (toàn bộ 3.963 mẫu Test)";
    const deltaCls = item.delta < -0.05 ? "delta-neg" : "delta-neutral";
    appendRow(
      robBody,
      [
        item.label_vi,
        metricLabel,
        fmtPct(item.benchmark),
        fmtPct(item.perturbed),
        fmtSignedPct(item.delta),
        fmtInt(item.rows),
      ],
      { cellClasses: { 4: deltaCls } },
    );
  }

  const rqBody = byId("rq3c-body");
  rqBody.replaceChildren();
  const rq = guard.rq3c;
  if (rq) {
    appendRow(rqBody, ["A. ViSpamReviews Test", fmtPct(rq.a_test.macro_f1), "Gốc so sánh", fmtInt(rq.a_test.rows)]);
    appendRow(rqBody, ["B. VietTrust-Anchor (nhãn gốc)", fmtPct(rq.b_anchor_corpus.macro_f1), "Cùng tập với C", fmtInt(rq.b_anchor_corpus.rows)]);
    appendRow(
      rqBody,
      [
        "C. VietTrust-Anchor (nhãn nhóm)",
        fmtPct(rq.c_anchor_team.macro_f1),
        `Dịch chuyển người gán nhãn (C − B): ${fmtSignedPct(rq.c_minus_b)}`,
        fmtInt(rq.c_anchor_team.rows),
      ],
      { cellClasses: { 2: "delta-neg" } },
    );
    appendRow(
      rqBody,
      [
        `D. VietTrust-Live primary v1 (${fmtInt(rq.d_live_primary_v1.products)} sản phẩm)`,
        fmtPct(rq.d_live_primary_v1.macro_f1),
        `Dịch chuyển 2026 (D − C): ${fmtSignedPct(rq.d_live_primary_v1.d_minus_c)}; D − A: ${fmtSignedPct(rq.d_live_primary_v1.d_minus_a)}`,
        fmtInt(rq.d_live_primary_v1.rows),
      ],
      { cellClasses: { 2: "delta-neg" } },
    );
    byId("rq3c-note").textContent = cleanProse(
      `Chỉ số đồng thuận Cohen's κ: Anchor = ${fmtDec(rq.annotation_kappa.anchor, 3)}, `
      + `Live primary v1 = ${fmtDec(rq.annotation_kappa.live_primary_v1, 3)}. Kết quả dữ liệu thực tế chỉ mang tính mô tả.`,
    );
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
      appendRow(
        tbody,
        [
          r.model,
          fmtInt(r.comments),
          fmtPct(r.pair_micro_f1),
          fmtPct(r.pair_macro_f1),
          fmtPct(r.aspect_micro_f1),
          fmtPct(r.aspect_macro_f1),
        ],
        { highlight: r.model === "I2" },
      );
    }
  }
}

function renderEndToEnd(e2e) {
  byId("e2e-note").textContent = cleanProse(e2e.guard_source_note_vi || "");
  const tbody = byId("e2e-body");
  tbody.replaceChildren();
  for (const p of e2e.policies || []) {
    appendRow(
      tbody,
      [
        `${p.policy}: ${p.label_vi}`,
        fmtPct(p.precision),
        fmtPct(p.recall),
        fmtPct(p.f1),
        fmtPct(p.contamination),
        fmtPct(p.evidence_support),
        fmtPct(p.coverage),
        `${fmtDec(p.displayed, 1)} / ${fmtInt(p.reference)}`,
      ],
      { highlight: p.policy === "P1" },
    );
  }

  const paired = byId("e2e-paired");
  paired.replaceChildren();
  const fmtInterval = (item) =>
    `${fmtSignedPct(item.estimate)} [${fmtSignedPct(item.ci95[0])}; ${fmtSignedPct(item.ci95[1])}]`;

  for (const [name, metrics] of Object.entries(e2e.paired_comparisons || {})) {
    const li = createEl("li", "c4-interval-item");
    const c = metrics.contamination;
    const f = metrics.f1;
    const p = metrics.precision;
    const r = metrics.recall;
    const cNote = (c.ci95[0] > 0 || c.ci95[1] < 0) ? "95% CI không chứa 0" : "95% CI chứa 0";
    const pExtra = name === "P1-P0"
      ? " (29 SP có nhận định ở cả hai; hiệu Precision gộp 30 SP là +4,21 đ%)"
      : "";

    li.append(
      createEl("strong", "", `${name} (C4 bootstrap 95% CI, không kiểm định giả thuyết): `),
      document.createTextNode(cleanProse(
        `Nhiễm spam ${fmtInterval(c)} (${cNote}), `
        + `Precision ghép cặp ${fmtInterval(p)}${pExtra}, `
        + `Recall ${fmtInterval(r)}, `
        + `Claim F1 ${fmtInterval(f)}.`,
      )),
    );
    paired.append(li);
  }
}

function renderMatchGate(mg) {
  byId("matchgate-mode").textContent = cleanProse(
    mg.mode_note_vi
    || `Chế độ đang chạy: ${mg.runtime_mode}. MatchGate chỉ gắn cờ cảnh báo tham khảo khi đánh giá có dấu hiệu khác loại sản phẩm, không thay đổi nhãn spam và không tự loại nhận xét khỏi báo cáo tổng hợp.`,
  );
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
  const ol = byId("limitations-list");
  ol.replaceChildren();
  for (const text of list || []) {
    ol.append(createEl("li", "", cleanProse(text)));
  }
}

let chapterObserver = null;

function syncChapterRail() {
  const links = Array.from(document.querySelectorAll(".rail-link[data-target]"));
  if (links.length === 0) return;

  const setActive = (targetId) => {
    for (const link of links) {
      const match = link.getAttribute("data-target") === targetId;
      link.classList.toggle("is-active", match);
      if (match) {
        link.setAttribute("aria-current", "true");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  };

  const sectionToRail = new Map();
  const visibleSections = [];
  for (const link of links) {
    const id = link.getAttribute("data-target");
    const target = id ? byId(id) : null;
    const isHidden = !target || target.hidden;
    if (link.parentElement) {
      link.parentElement.hidden = isHidden;
    }
    if (!isHidden) {
      visibleSections.push(target);
      sectionToRail.set(id, id);
    }
    link.onclick = () => {
      if (id) setActive(id);
    };
  }

  for (const [subId, parentRailId] of [
    ["sec-e2e-wrap", "sec-insight-wrap"],
    ["sec-matchgate-wrap", "sec-insight-wrap"],
    ["sec-runtime", "sec-limits"],
  ]) {
    const subEl = byId(subId);
    if (subEl && !subEl.hidden && sectionToRail.has(parentRailId)) {
      visibleSections.push(subEl);
      sectionToRail.set(subId, parentRailId);
    }
  }

  if (chapterObserver) {
    chapterObserver.disconnect();
    chapterObserver = null;
  }

  if (typeof IntersectionObserver !== "function" || visibleSections.length === 0) {
    return;
  }

  chapterObserver = new IntersectionObserver(
    (entries) => {
      const topEntry = entries
        .filter((e) => e.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      const mapped = topEntry?.target?.id ? sectionToRail.get(topEntry.target.id) : null;
      if (mapped) {
        setActive(mapped);
      }
    },
    { rootMargin: "-90px 0px -65% 0px", threshold: 0.01 },
  );

  for (const section of visibleSections) {
    chapterObserver.observe(section);
  }
}

async function loadModelCard() {
  const statusEl = byId("model-load-status");
  const statusDot = byId("status-dot");
  const reloadBtn = byId("reload-model");
  const jumpRuntime = byId("jump-runtime-link");
  const content = byId("model-content");

  statusEl.textContent = "Đang tải số liệu xác minh từ gói mô hình tại /api/v1/model…";
  statusEl.removeAttribute("data-kind");
  if (statusDot) statusDot.hidden = false;
  reloadBtn.hidden = true;
  if (jumpRuntime) jumpRuntime.hidden = true;

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    const card = model.model_card || {};

    renderRuntime(model, card);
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
    byId("sec-robustness-wrap").hidden = !hasGuard;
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
    triggerReveal(content);
    syncChapterRail();

    if (statusDot) statusDot.hidden = true;
    if (jumpRuntime) jumpRuntime.hidden = false;
    statusEl.setAttribute("data-kind", "ready");
    statusEl.textContent = `Đã xác minh gói mô hình ${model.bundle_id} (${model.model_id}${model.insight_model_id ? ` + ${model.insight_model_id}` : ""}).`;
  } catch (error) {
    content.hidden = true;
    if (statusDot) statusDot.hidden = true;
    statusEl.setAttribute("data-kind", "error");
    statusEl.textContent = `Không thể tải /api/v1/model: ${errorMessage(error)}`;
    reloadBtn.hidden = false;
  } finally {
    clearTimeout(timeout);
  }
}

byId("reload-model").addEventListener("click", () => { void loadModelCard(); });
void loadModelCard();
