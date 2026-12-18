import { errorMessage, requestJson, validateIdentity } from "./contract.js";
import { VIETTRUST_EVIDENCE as EV } from "./evidence-data.mjs";
import { createEl, createSvgEl, prefersReducedMotion, triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);

const EM_DASH = String.fromCharCode(0x2014);
const MID_DOT = String.fromCharCode(0x00b7);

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
const FONT_MONO = "JetBrains Mono, ui-monospace, Consolas, monospace";

const CHAPTER_META = Object.freeze([
  { id: "overview", num: "01", title: "Tổng quan" },
  { id: "method", num: "02", title: "Thiết kế & kiểm chứng" },
  { id: "spam-filter", num: "03", title: "Bộ lọc spam & độ tin cậy" },
  { id: "product-context", num: "04", title: "Vai trò mô tả sản phẩm" },
  { id: "aspect-insight", num: "05", title: "Trích khía cạnh & bằng chứng" },
  { id: "report-impact", num: "06", title: "Tác động báo cáo & MatchGate" },
  { id: "real-world-limits", num: "07", title: "Độ bền nhiễu & giới hạn" },
  { id: "runtime-verify", num: "08", title: "Xác minh kỹ thuật trực tiếp" },
]);

const LEGACY_HASH_MAP = Object.freeze({
  "sec-overview": "overview",
  "sec-guard-wrap": "spam-filter",
  "sec-robustness-wrap": "real-world-limits",
  "sec-insight-wrap": "aspect-insight",
  "sec-e2e-wrap": "report-impact",
  "sec-matchgate-wrap": "report-impact",
  "sec-limits": "real-world-limits",
  "sec-runtime": "runtime-verify",
});

const ASPECT_VI = Object.freeze({
  SCREEN: "Màn hình (SCREEN)",
  CAMERA: "Camera (CAMERA)",
  FEATURES: "Tính năng (FEATURES)",
  BATTERY: "Pin & sạc (BATTERY)",
  PERFORMANCE: "Hiệu năng (PERFORMANCE)",
  STORAGE: "Lưu trữ (STORAGE)",
  DESIGN: "Thiết kế (DESIGN)",
  PRICE: "Giá cả (PRICE)",
  GENERAL: "Tổng quan (GENERAL)",
  "SER&ACC": "Dịch vụ & phụ kiện (SER&ACC)",
});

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
const fmtSignedNum = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(2).replace(".", ",")}` : "-");

function cleanProse(value) {
  return String(value ?? "")
    .replaceAll(` ${EM_DASH} `, ", ")
    .replaceAll(EM_DASH, " - ")
    .replaceAll(` ${MID_DOT} `, ", ")
    .replaceAll(MID_DOT, ",");
}

function makeFigureHeader(title, subtitle, badge = "", badgeClass = "tag-muted") {
  const wrap = createEl("div", "figure-head");
  const top = createEl("div", "figure-head-row");
  top.append(createEl("h4", "figure-title", title));
  if (badge) {
    top.append(createEl("span", `tag ${badgeClass}`, badge));
  }
  wrap.append(top);
  if (subtitle) {
    wrap.append(createEl("p", "figure-subtitle", subtitle));
  }
  return wrap;
}

/**
 * Strictly proportional horizontal bar chart with zero artificial minimum width floors.
 * Zero values render as a clean dot marker; positive values use exact (value / maxVal) * barW.
 */
function drawHorizontalBars(items, maxVal = 1.0, options = {}) {
  const width = options.width || 780;
  const rowH = options.rowH || 42;
  const padL = options.padL || 220;
  const padR = options.padR || 110;
  const padT = options.refLine ? 28 : 12;
  const padB = options.ticks ? 28 : 12;
  const barH = 16;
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
        x, y: height - 8, "text-anchor": "middle",
        "font-family": FONT_SANS, "font-size": 11, fill: PALETTE.muted,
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
        x: 2, y: y + 6, width: 3.5, height: rowH - 12, rx: 1.5,
        fill: PALETTE.spruce,
      }));
    }

    svg.append(createSvgEl("text", {
      x: padL - 12, y: midY + 4, "text-anchor": "end",
      "font-family": FONT_DISPLAY, "font-size": 12.6,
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
      x: padL + barW + 12, y: midY + 4,
      "font-family": FONT_DISPLAY, "font-size": 12.4,
      "font-weight": 700, fill: item.valueColor || item.color,
    }, valLabel));
  });

  if (options.refLine && typeof options.refLine.value === "number") {
    const rx = sx(Math.min(maxVal, options.refLine.value));
    svg.append(createSvgEl("line", {
      x1: rx, x2: rx, y1: padT - 4, y2: height - padB,
      stroke: PALETTE.spruceDark, "stroke-width": 1.6, "stroke-dasharray": "4 3",
    }));
    svg.append(createSvgEl("text", {
      x: rx, y: padT - 10, "text-anchor": "middle",
      "font-family": FONT_DISPLAY, "font-size": 11, "font-weight": 700,
      fill: PALETTE.spruceDark,
    }, options.refLine.label));
  }

  return svg;
}

function drawProtocolDiagramSvg() {
  const W = 800;
  const H = 204;
  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": "Sơ đồ ba giai đoạn kiểm chứng độc lập chống rò rỉ dữ liệu của VietTrust",
  });

  const stages = [
    {
      x: 14,
      kicker: "GIAI ĐOẠN 1 - TRAIN CV",
      title: "Chọn kiến trúc & chống rò rỉ",
      stat: "14.284 đánh giá (1.637 cụm SP)",
      lines: ["CV theo dòng và theo nhóm sản phẩm", "Khóa chọn M4 gọn nhẹ trước Dev"],
      accent: PALETTE.spruce,
      pill: "Khóa thiết kế",
      pillBg: PALETTE.spruceSoft,
      pillColor: PALETTE.spruceDark,
    },
    {
      x: 287,
      kicker: "GIAI ĐOẠN 2 - DEV CALIBRATION",
      title: "Hiệu chỉnh độ tin cậy xác suất",
      stat: "1.589 đánh giá (ViSpamReviews Dev)",
      lines: ["Khớp 1 lần tham số T = 1,212031", "Không tinh chỉnh lại trọng số mô hình"],
      accent: PALETTE.slateBlue,
      pill: "Khớp T một lần",
      pillBg: "#EBF2F8",
      pillColor: PALETTE.slateBlue,
    },
    {
      x: 560,
      kicker: "GIAI ĐOẠN 3 - TEST NIÊM PHONG",
      title: "Đo hiệu năng & kiểm định",
      stat: "3.963 đánh giá (1.484 cụm SP)",
      lines: ["Mở khóa duy nhất một lần (seed 42)", "Bootstrap 2.000 lần theo cụm SP"],
      accent: PALETTE.plum,
      pill: "Niêm phong sau đo",
      pillBg: "#F3EFFA",
      pillColor: PALETTE.plum,
    },
  ];

  const boxW = 226;
  const boxH = 172;
  const boxY = 16;

  stages.forEach((st, idx) => {
    svg.append(createSvgEl("rect", {
      x: st.x, y: boxY, width: boxW, height: boxH, rx: 12,
      fill: PALETTE.surface, stroke: PALETTE.gridStrong, "stroke-width": 1.2,
    }));
    svg.append(createSvgEl("rect", {
      x: st.x, y: boxY, width: boxW, height: 5, rx: 2,
      fill: st.accent,
    }));

    svg.append(createSvgEl("text", {
      x: st.x + 14, y: boxY + 27,
      "font-family": FONT_MONO, "font-size": 10.2, "font-weight": 700,
      fill: st.accent,
    }, st.kicker));

    svg.append(createSvgEl("text", {
      x: st.x + 14, y: boxY + 51,
      "font-family": FONT_DISPLAY, "font-size": 13.5, "font-weight": 700,
      fill: PALETTE.ink,
    }, st.title));

    svg.append(createSvgEl("text", {
      x: st.x + 14, y: boxY + 73,
      "font-family": FONT_DISPLAY, "font-size": 12, "font-weight": 600,
      fill: st.accent,
    }, st.stat));

    st.lines.forEach((line, li) => {
      svg.append(createSvgEl("text", {
        x: st.x + 14, y: boxY + 99 + li * 19,
        "font-family": FONT_SANS, "font-size": 11.2, fill: PALETTE.ink2,
      }, line));
    });

    svg.append(createSvgEl("rect", {
      x: st.x + 14, y: boxY + 136, width: 126, height: 24, rx: 12,
      fill: st.pillBg,
    }));
    svg.append(createSvgEl("text", {
      x: st.x + 77, y: boxY + 152, "text-anchor": "middle",
      "font-family": FONT_DISPLAY, "font-size": 10.8, "font-weight": 700,
      fill: st.pillColor,
    }, st.pill));

    if (idx < stages.length - 1) {
      const ax1 = st.x + boxW + 6;
      const ax2 = stages[idx + 1].x - 8;
      const ay = boxY + boxH / 2;
      svg.append(createSvgEl("line", {
        x1: ax1, x2: ax2 - 6, y1: ay, y2: ay,
        stroke: PALETTE.muted, "stroke-width": 2,
      }));
      svg.append(createSvgEl("polygon", {
        points: `${ax2},${ay} ${ax2 - 9},${ay - 5.5} ${ax2 - 9},${ay + 5.5}`,
        fill: PALETTE.muted,
      }));
    }
  });

  return svg;
}

function drawReliabilitySvg(rawBins, calBins, rawEce, calEce) {
  const W = 760;
  const H = 344;
  const padL = 62;
  const padR = 28;
  const padT = 22;
  const padB = 52;
  const pw = W - padL - padR;
  const ph = H - padT - padB;
  const sx = (v) => padL + v * pw;
  const sy = (v) => padT + (1 - v) * ph;

  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": "Biểu đồ đường cong độ tin cậy xác suất 15 khoảng trước và sau hiệu chỉnh nhiệt độ trên tập kiểm tra",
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
      x: padL - 10, y: sy(t) + 4, "text-anchor": "end",
      "font-family": FONT_SANS, "font-size": 11.5, fill: PALETTE.muted,
    }, t.toFixed(1).replace(".", ",")));
    svg.append(createSvgEl("text", {
      x: sx(t), y: H - 28, "text-anchor": "middle",
      "font-family": FONT_SANS, "font-size": 11.5, fill: PALETTE.muted,
    }, t.toFixed(1).replace(".", ",")));
  }

  svg.append(createSvgEl("text", {
    x: padL + pw / 2, y: H - 7, "text-anchor": "middle",
    "font-family": FONT_DISPLAY, "font-size": 12, "font-weight": 600, fill: PALETTE.ink2,
  }, "Xác suất dự đoán trung bình của lớp đứng đầu"));

  svg.append(createSvgEl("text", {
    x: 18, y: padT + ph / 2, "text-anchor": "middle",
    "font-family": FONT_DISPLAY, "font-size": 12, "font-weight": 600, fill: PALETTE.ink2,
    transform: `rotate(-90 18 ${padT + ph / 2})`,
  }, "Tỷ lệ đúng thực tế"));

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
    stroke: PALETTE.subtle, "stroke-width": 1.6, "stroke-dasharray": "5 4",
  }));
  svg.append(createSvgEl("text", {
    x: sx(0.28), y: sy(0.35), "font-family": FONT_SANS, "font-size": 11.5, "font-weight": 600,
    fill: PALETTE.subtle, transform: `rotate(-21 ${sx(0.28)} ${sy(0.35)})`,
  }, "Đường lý tưởng (xác suất = thực tế)"));

  const makePath = (pts) => pts
    .map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence).toFixed(1)} ${sy(b.meanObserved).toFixed(1)}`)
    .join(" ");

  svg.append(createSvgEl("path", {
    d: makePath(rawPts), fill: "none",
    stroke: PALETTE.ochre, "stroke-width": 2.4, "stroke-linejoin": "round",
  }));
  svg.append(createSvgEl("path", {
    d: makePath(calPts), fill: "none",
    stroke: PALETTE.spruce, "stroke-width": 3.2, "stroke-linejoin": "round",
  }));

  for (const b of calPts) {
    svg.append(createSvgEl("circle", {
      cx: sx(b.meanConfidence), cy: sy(b.meanObserved), r: 4.5,
      fill: PALETTE.spruce, stroke: PALETTE.surface, "stroke-width": 1.6,
    }));
  }

  svg.append(createSvgEl("rect", {
    x: padL + 16, y: padT + 12, width: 292, height: 60, rx: 10,
    fill: PALETTE.surface, stroke: PALETTE.gridStrong,
  }));
  svg.append(createSvgEl("line", {
    x1: padL + 28, x2: padL + 50, y1: padT + 31, y2: padT + 31,
    stroke: PALETTE.ochre, "stroke-width": 2.8, "stroke-linecap": "round",
  }));
  svg.append(createSvgEl("text", {
    x: padL + 58, y: padT + 35,
    "font-family": FONT_DISPLAY, "font-size": 12.2, "font-weight": 700, fill: PALETTE.ochreDark,
  }, `Trước hiệu chỉnh (ECE-15 = ${fmtDec(rawEce, 4)})`));
  svg.append(createSvgEl("line", {
    x1: padL + 28, x2: padL + 50, y1: padT + 53, y2: padT + 53,
    stroke: PALETTE.spruce, "stroke-width": 3.2, "stroke-linecap": "round",
  }));
  svg.append(createSvgEl("text", {
    x: padL + 58, y: padT + 57,
    "font-family": FONT_DISPLAY, "font-size": 12.2, "font-weight": 700, fill: PALETTE.spruce,
  }, `Sau hiệu chỉnh (ECE-15 = ${fmtDec(calEce, 4)})`));

  return svg;
}

function drawForestSvg(items, minX, maxX, ticks, options = {}) {
  const width = options.width || 860;
  const rowH = options.rowH || 64;
  const sepGap = 18;
  const padL = options.padL || 276;
  const padR = options.padR || 236;
  const padT = 38;
  const hasAxisLabel = Boolean(options.xAxisLabel);
  const padB = hasAxisLabel ? 54 : 34;

  const rowTops = [];
  let cursorY = padT;
  items.forEach((item, idx) => {
    if (idx > 0 && item.separatorBefore) {
      cursorY += sepGap;
    }
    rowTops.push(cursorY);
    cursorY += rowH;
  });

  const plotBottom = cursorY;
  const height = plotBottom + padB;
  const pw = width - padL - padR;
  const sx = (v) => padL + ((v - minX) / (maxX - minX)) * pw;

  const svg = createSvgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": options.ariaLabel || "Biểu đồ khoảng tin cậy 95% kiểm định ghép cặp bootstrap",
  });

  if (options.ariaDesc) {
    svg.append(createSvgEl("desc", {}, options.ariaDesc));
  }

  items.forEach((item, idx) => {
    const yTop = rowTops[idx];
    if (idx > 0 && item.separatorBefore) {
      const sepY = yTop - sepGap / 2;
      svg.append(createSvgEl("line", {
        x1: 12, x2: width - 12, y1: sepY, y2: sepY,
        stroke: PALETTE.gridStrong, "stroke-width": 1.2, "stroke-dasharray": "4 4",
      }));
    }
    if (idx % 2 === 0) {
      svg.append(createSvgEl("rect", {
        x: padL, y: yTop + 4, width: pw, height: rowH - 8, rx: 7,
        fill: PALETTE.tint,
      }));
    }
  });

  svg.append(createSvgEl("text", {
    x: sx(0), y: padT - 14, "text-anchor": "middle",
    "font-family": FONT_DISPLAY, "font-size": 11.4, "font-weight": 700, fill: PALETTE.crimson,
  }, options.zeroLabel || "Không chênh lệch (Δ = 0)"));

  for (const t of ticks) {
    const x = sx(t);
    const isZero = Math.abs(t) < 1e-9;
    const sign = t > 0 ? "+" : t < 0 ? "−" : "";
    svg.append(createSvgEl("line", {
      x1: x, x2: x, y1: padT - 2, y2: plotBottom,
      stroke: isZero ? PALETTE.crimson : PALETTE.gridStrong,
      "stroke-width": isZero ? 1.8 : 1,
      "stroke-dasharray": isZero ? "5 3" : "2 3",
    }));
    svg.append(createSvgEl("text", {
      x, y: plotBottom + 20, "text-anchor": "middle",
      "font-family": FONT_SANS, "font-size": 11.2,
      "font-weight": isZero ? 700 : 500,
      fill: isZero ? PALETTE.crimson : PALETTE.muted,
    }, `${sign}${Math.abs(t * 100).toFixed(0)} đ%`));
  }

  if (hasAxisLabel) {
    svg.append(createSvgEl("text", {
      x: padL + pw / 2, y: height - 10, "text-anchor": "middle",
      "font-family": FONT_DISPLAY, "font-size": 11.4, "font-weight": 600, fill: PALETTE.ink2,
    }, options.xAxisLabel));
  }

  items.forEach((item, idx) => {
    const cy = rowTops[idx] + rowH / 2;
    const x1 = sx(Math.max(minX, item.lower));
    const x2 = sx(Math.min(maxX, item.upper));
    const xm = sx(item.estimate);

    svg.append(createSvgEl("text", {
      x: padL - 12, y: cy - 5, "text-anchor": "end",
      "font-family": FONT_DISPLAY, "font-size": 12.2, "font-weight": 700, fill: PALETTE.ink,
    }, item.label));
    svg.append(createSvgEl("text", {
      x: padL - 12, y: cy + 13, "text-anchor": "end",
      "font-family": FONT_SANS, "font-size": 10.8, fill: PALETTE.muted,
    }, item.sublabel));

    svg.append(createSvgEl("line", {
      x1, x2, y1: cy, y2: cy,
      stroke: item.color, "stroke-width": 3.6, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("line", {
      x1, x2: x1, y1: cy - 8, y2: cy + 8,
      stroke: item.color, "stroke-width": 2.3, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("line", {
      x1: x2, x2, y1: cy - 8, y2: cy + 8,
      stroke: item.color, "stroke-width": 2.3, "stroke-linecap": "round",
    }));
    svg.append(createSvgEl("circle", {
      cx: xm, cy, r: 5.5,
      fill: item.color, stroke: PALETTE.surface, "stroke-width": 1.8,
    }));

    svg.append(createSvgEl("text", {
      x: width - padR + 12, y: cy - 5,
      "font-family": FONT_DISPLAY, "font-size": 11.8, "font-weight": 700, fill: item.color,
    }, item.valueLine || fmtSignedPct(item.estimate)));
    svg.append(createSvgEl("text", {
      x: width - padR + 12, y: cy + 13,
      "font-family": FONT_SANS, "font-size": 10.8, fill: PALETTE.ink2,
    }, item.tag));
  });

  svg.append(createSvgEl("line", {
    x1: padL, x2: width - padR, y1: plotBottom, y2: plotBottom,
    stroke: PALETTE.gridStrong, "stroke-width": 1.2,
  }));

  return svg;
}

function buildSwitchableFigure(host, views, options = {}) {
  if (!host || !Array.isArray(views) || views.length === 0) return;
  host.replaceChildren();

  let activeIdx = 0;
  const controls = createEl("div", "chart-view-switcher");
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", options.groupLabel || "Chọn góc nhìn biểu đồ");

  const headerSlot = createEl("div", "figure-header-slot");
  const svgSlot = createEl("div", "figure-svg-slot");

  const buttons = views.map((view, idx) => {
    const btn = createEl("button", idx === 0 ? "chart-view-btn is-active" : "chart-view-btn", view.buttonLabel);
    btn.type = "button";
    btn.setAttribute("aria-pressed", idx === 0 ? "true" : "false");
    btn.addEventListener("click", () => {
      if (activeIdx === idx) return;
      activeIdx = idx;
      renderActive();
    });
    controls.append(btn);
    return btn;
  });

  function renderActive() {
    const view = views[activeIdx];
    buttons.forEach((btn, i) => {
      const selected = i === activeIdx;
      btn.classList.toggle("is-active", selected);
      btn.setAttribute("aria-pressed", selected ? "true" : "false");
    });
    headerSlot.replaceChildren(makeFigureHeader(view.title, view.subtitle, view.badge, view.badgeClass));
    svgSlot.replaceChildren(view.renderSvg());
  }

  host.append(controls, headerSlot, svgSlot);
  renderActive();
}

function renderMethodDiagram() {
  const host = byId("method-protocol-diagram");
  if (!host) return;
  host.replaceChildren(
    makeFigureHeader(
      "Quy trình kiểm chứng ba giai đoạn chống rò rỉ dữ liệu",
      "Mọi lựa chọn kiến trúc kết thúc tại tập Train; tập Dev chỉ khớp một tham số nhiệt độ; tập Test mở duy nhất một lần.",
      "3 giai đoạn tách cứng",
      "tag-ok",
    ),
    drawProtocolDiagramSvg(),
  );
}

function renderGuardCharts() {
  const lbHost = byId("guard-leaderboard-chart");
  if (lbHost) {
    lbHost.replaceChildren();
    const m4Test = EV.reviewguard.testLeaderboard.find((r) => r.model === "M4");
    const m5Test = EV.reviewguard.testLeaderboard.find((r) => r.model === "M5");

    const barLabels = {
      M4: "PhoBERT triển khai (M4)",
      "M4-B": "BamiBERT đối chứng",
      M5: "Kèm mô tả SP (M5, đối chứng)",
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

    lbHost.append(
      makeFigureHeader(
        `Bảng xếp hạng Macro-F1 trên tập kiểm tra tách riêng (n = ${fmtInt(m4Test?.rows ?? 3963)})`,
        `M4 chỉ đọc đánh giá (${fmtPct(m4Test?.macroF1)}) được chọn triển khai trước khi mở Test; M5 kèm mô tả sản phẩm (${fmtPct(m5Test?.macroF1)}) chỉ giữ làm đối chứng nghiên cứu.`,
        "ViSpamReviews Test",
        "tag-ok",
      ),
      drawHorizontalBars(bars, 0.9, {
        width: 780,
        padL: 230,
        padR: 92,
        ticks: [0, 0.2, 0.4, 0.6, 0.8],
        ariaLabel: "So sánh Macro-F1 của bảy mô hình trên tập kiểm tra tách riêng ViSpamReviews Test",
      }),
    );
  }

  const calHost = byId("guard-calibration-chart");
  if (calHost) {
    calHost.replaceChildren();
    const calTest = EV.reviewguard.calibration.testHeldOut.M4;
    const calTemp = EV.reviewguard.calibration.devInSample.M4.temperature;
    const eceDropPct = ((calTest.raw.ece15Top - calTest.calibrated.ece15Top) / calTest.raw.ece15Top) * 100;
    calHost.append(
      makeFigureHeader(
        `Đường cong độ tin cậy xác suất 15 khoảng (T = ${fmtDec(calTemp, 3)})`,
        `Hiệu chỉnh nhiệt độ giảm ECE-15 từ ${fmtDec(calTest.raw.ece15Top, 4)} xuống ${fmtDec(calTest.calibrated.ece15Top, 4)} (−${eceDropPct.toFixed(1).replace(".", ",")}%) và giữ nguyên 100% nhãn dự đoán.`,
        "Dev → Test (n = 3.963)",
        "tag-ok",
      ),
      drawReliabilitySvg(
        calTest.raw.topClass,
        calTest.calibrated.topClass,
        calTest.raw.ece15Top,
        calTest.calibrated.ece15Top,
      ),
    );
  }
}

function renderRq1Section() {
  const host = byId("rq1-forest-chart");
  const rq1 = EV.reviewguard.rq1ContextCv;
  const pc2 = EV.reviewguard.primaryComparisons.C2;

  if (host && rq1?.bootstrapUnbiasedSeeds && pc2) {
    host.replaceChildren();
    const bs = rq1.bootstrapUnbiasedSeeds;
    const fmtCi = (lo, hi) => `95% CI [${fmtSignedNum(lo)}; ${fmtSignedNum(hi)}] đ%`;
    const rows = [
      {
        label: "M5 − M4 (CV theo dòng, cv3_row)",
        sublabel: "Train, 2 seed {13, 2026}, sản phẩm lặp lại",
        estimate: bs.m5MinusM4Row.estimate,
        lower: bs.m5MinusM4Row.ciLower,
        upper: bs.m5MinusM4Row.ciUpper,
        color: PALETTE.spruce,
        valueLine: `${fmtSignedPct(bs.m5MinusM4Row.estimate)} (p = ${fmtDec(bs.m5MinusM4Row.pValue, 3)})`,
        tag: fmtCi(bs.m5MinusM4Row.ciLower, bs.m5MinusM4Row.ciUpper),
      },
      {
        label: "M5 − M4 (CV nhóm SP, gcv3_product)",
        sublabel: "Train, 2 seed {13, 2026}, tách cụm sản phẩm",
        estimate: bs.m5MinusM4Group.estimate,
        lower: bs.m5MinusM4Group.ciLower,
        upper: bs.m5MinusM4Group.ciUpper,
        color: PALETTE.ochre,
        valueLine: `${fmtSignedPct(bs.m5MinusM4Group.estimate)} (p = ${fmtDec(bs.m5MinusM4Group.pValue, 3)})`,
        tag: fmtCi(bs.m5MinusM4Group.ciLower, bs.m5MinusM4Group.ciUpper),
      },
      {
        label: "Chênh lệch mức tăng (Row − Group)",
        sublabel: "(M5 − M4) dòng − (M5 − M4) nhóm, 2 seed",
        estimate: bs.rowMinusGroup.estimate,
        lower: bs.rowMinusGroup.ciLower,
        upper: bs.rowMinusGroup.ciUpper,
        color: PALETTE.plum,
        valueLine: `${fmtSignedPct(bs.rowMinusGroup.estimate)} (p = ${fmtDec(bs.rowMinusGroup.pValue, 3)})`,
        tag: fmtCi(bs.rowMinusGroup.ciLower, bs.rowMinusGroup.ciUpper),
      },
      {
        label: "M5 (mô tả thật) − M5 (mô tả xáo)",
        sublabel: "Train cv3_row, 2 seed {13, 2026}, xáo mô tả",
        estimate: bs.m5MinusShuffled.estimate,
        lower: bs.m5MinusShuffled.ciLower,
        upper: bs.m5MinusShuffled.ciUpper,
        color: PALETTE.slateBlue,
        valueLine: `${fmtSignedPct(bs.m5MinusShuffled.estimate)} (p = ${fmtDec(bs.m5MinusShuffled.pValue, 3)})`,
        tag: fmtCi(bs.m5MinusShuffled.ciLower, bs.m5MinusShuffled.ciUpper),
      },
      {
        label: "M5 − M4 trên tập Test (C2)",
        sublabel: `ViSpamReviews Test, seed 42, ${fmtInt(pc2.clusters)} cụm SP`,
        estimate: pc2.estimate,
        lower: pc2.ciLower,
        upper: pc2.ciUpper,
        color: PALETTE.crimson,
        valueLine: `${fmtSignedPct(pc2.estimate)} (Holm p = ${fmtDec(pc2.pHolm, 4)})`,
        tag: fmtCi(pc2.ciLower, pc2.ciUpper),
        separatorBefore: true,
      },
    ];

    const ariaDesc = rows
      .map((r) => `${r.label} (${r.sublabel}): ${r.valueLine}, ${r.tag}.`)
      .join(" ");
    const pc2UpperExact = `${pc2.ciUpper < 0 ? "−" : "+"}${Math.abs(pc2.ciUpper * 100).toFixed(4).replace(".", ",")} đ%`;

    host.append(
      makeFigureHeader(
        "Các so sánh bootstrap 95% CI cho RQ1 theo chênh lệch Macro-F1 (đ%)",
        "Mỗi hàng là một phép so sánh riêng: ba hàng so sánh M5 − M4 (cv3_row, gcv3_product và Test C2), một hàng đo chênh lệch mức tăng giữa hai chế độ CV (Row − Group) và một hàng đối chứng M5 (mô tả thật) − M5 (mô tả xáo). Bốn hàng trên dùng 2 hạt giống không chọn siêu tham số ({13, 2026}, bootstrap 2.000 lần theo cụm sản phẩm, seed 2026); hàng dưới là C2 trên ViSpamReviews Test (seed 42).",
        "5 so sánh RQ1 (95% CI)",
        "tag-context",
      ),
      drawForestSvg(rows, -0.045, 0.032, [-0.04, -0.02, 0, 0.02], {
        width: 860,
        padL: 276,
        padR: 236,
        zeroLabel: "Không chênh lệch (Δ = 0)",
        xAxisLabel: "Chênh lệch Macro-F1 (điểm phần trăm, đ%)",
        ariaLabel: "Biểu đồ khoảng tin cậy 95% bootstrap ghép cặp theo cụm sản phẩm cho năm so sánh RQ1 đo bằng chênh lệch Macro-F1 (điểm phần trăm): M5 trừ M4 trên cv3_row, M5 trừ M4 trên gcv3_product, chênh lệch mức tăng Row trừ Group, M5 mô tả thật trừ M5 mô tả xáo trên cv3_row, và M5 trừ M4 trên ViSpamReviews Test (C2)",
        ariaDesc,
      }),
      createEl(
        "p",
        "figure-note",
        `Lưu ý diễn giải: khoảng tin cậy không chứa 0 ở cv3_row (${fmtSignedPct(bs.m5MinusM4Row.estimate)}, p = ${fmtDec(bs.m5MinusM4Row.pValue, 3)}) đi cùng khoảng tin cậy chứa 0 ở gcv3_product (${fmtSignedPct(bs.m5MinusM4Group.estimate)}, p = ${fmtDec(bs.m5MinusM4Group.pValue, 3)}) không chứng minh hai mức tăng khác nhau có ý nghĩa thống kê; kiểm định trực tiếp chênh lệch mức tăng (Row − Group) đạt ${fmtSignedPct(bs.rowMinusGroup.estimate)} (${fmtCi(bs.rowMinusGroup.ciLower, bs.rowMinusGroup.ciUpper)}, p = ${fmtDec(bs.rowMinusGroup.pValue, 3)}), chưa được xác lập về mặt thống kê. Kết quả gcv3_product cũng không đủ bằng chứng khẳng định hiệu ứng thực bằng 0. Ở hàng Test C2, cận trên của 95% CI là ${pc2UpperExact} (làm tròn ${fmtSignedPct(pc2.ciUpper)}) với Holm p = ${fmtDec(pc2.pHolm, 4)}, chưa đạt ngưỡng ý nghĩa α = 0,05.`,
      ),
    );
  }

  const cvBody = byId("rq1-cv-body");
  if (cvBody && rq1) {
    cvBody.replaceChildren();
    const rowPromo = rq1.promotionCvInputs.cv3_row;
    const grpPromo = rq1.promotionCvInputs.gcv3_product;
    appendRow(cvBody, [
      "Train CV theo dòng (cv3_row, 3 hạt giống {42, 13, 2026})",
      `${fmtPct(rq1.m4Cv3RowMean)} ± ${fmtPct(rq1.m4Cv3RowSd)}`,
      `${fmtPct(rq1.m5Cv3RowMean)} ± ${fmtPct(rq1.m5Cv3RowSd)}`,
      fmtSignedPct(rowPromo.macro_f1_gain),
      fmtSignedPct(rowPromo.spam2_f1_change),
      rowPromo.cv_rule_met ? "Đạt" : "Không đạt (< +1,00 đ%)",
    ], { cellClasses: { 3: "delta-neutral", 4: "delta-pos" } });
    appendRow(cvBody, [
      "Train CV nhóm sản phẩm (gcv3_product, 3 hạt giống {42, 13, 2026})",
      `${fmtPct(rq1.m4Gcv3ProductMean)} ± ${fmtPct(rq1.m4Gcv3ProductSd)}`,
      `${fmtPct(rq1.m5Gcv3ProductMean)} ± ${fmtPct(rq1.m5Gcv3ProductSd)}`,
      fmtSignedPct(grpPromo.macro_f1_gain),
      fmtSignedPct(grpPromo.spam2_f1_change),
      grpPromo.cv_rule_met ? "Đạt" : "Không đạt (< +1,00 đ% và SPAM-2 < −3,00 đ%)",
    ], { highlight: true, cellClasses: { 3: "delta-neg", 4: "delta-neg" } });
  }

  const abBody = byId("rq1-ablation-body");
  if (abBody && rq1?.contextProbeN16?.controlsCv3Seed42) {
    abBody.replaceChildren();
    const ctrl = rq1.contextProbeN16.controlsCv3Seed42;
    const abRows = [
      ["M4 (chuẩn triển khai)", "Chỉ văn bản đánh giá", ctrl.M4, true],
      ["M5 đầy đủ (M5_full)", "Đánh giá + mô tả đóng băng + danh mục + tín hiệu sao chép", ctrl.M5_full, false],
      ["Chỉ mô tả (description_only)", "Đánh giá + vector mô tả đóng băng", ctrl.description_only, false],
      ["Chỉ danh mục (category_only)", "Đánh giá + nhãn danh mục sản phẩm", ctrl.category_only, false],
      ["Bỏ tín hiệu sao chép (no_copy_signal)", "M5 loại bỏ đặc trưng trùng khớp mô tả", ctrl.no_copy_signal, false],
    ];
    for (const [name, desc, score, hl] of abRows) {
      appendRow(abBody, [name, desc, fmtPct(score)], { highlight: hl });
    }
  }
}

function renderInsightCharts() {
  const strip = byId("insight-shift-strip");
  const evalI2 = EV.reviewinsight.evalPrimaryGoldNoSpam.find((r) => r.model === "I2");
  const shift = EV.reviewinsight.i2DomainShiftBreakdown;

  if (strip && shift && evalI2) {
    strip.replaceChildren();
    let totalHits = 0;
    let totalSupport = 0;
    for (const bucket of Object.values(evalI2.evidenceHit || {})) {
      totalHits += Number(bucket.hits || 0);
      totalSupport += Number(bucket.support || 0);
    }
    const hitRate = totalSupport > 0 ? totalHits / totalSupport : 0;

    addLedgerCell(
      strip,
      "Precision khi chuyển miền",
      `${fmtPct(shift.uitPrecision)} → ${fmtPct(shift.evalPrimaryPrecision)}`,
      "Giữ độ chính xác cao, hạn chế gán nhầm khía cạnh",
      "ok",
    );
    addLedgerCell(
      strip,
      "Recall khi chuyển miền",
      `${fmtPct(shift.uitRecall)} → ${fmtPct(shift.evalPrimaryRecall)}`,
      "F1 giảm chủ yếu do bỏ sót khía cạnh văn phong sàn",
      "context",
    );
    addLedgerCell(
      strip,
      "Trích trúng mệnh đề gốc",
      fmtPct(hitRate),
      `${fmtInt(totalHits)}/${fmtInt(totalSupport)} cặp trên nhóm đánh giá bình thường`,
      "service",
    );
  }

  const host = byId("insight-domain-chart");
  if (!host) return;
  const uitByModel = new Map(EV.reviewinsight.uitTest.map((r) => [r.model, r]));
  const evalByModel = new Map(EV.reviewinsight.evalPrimaryGoldNoSpam.map((r) => [r.model, r]));

  const perAspectSorted = [...(shift?.perAspect || [])]
    .sort((a, b) => b.evalF1 - a.evalF1 || b.evalSupport - a.evalSupport);

  buildSwitchableFigure(host, [
    {
      buttonLabel: "3 mô hình qua 2 miền",
      title: "So sánh Pair Micro-F1 giữa miền điện thoại và miền sàn thương mại điện tử",
      subtitle: `I2 đạt ${fmtPct(uitByModel.get("I2")?.pairMicroF1)} trên UIT-ViSD4SA Test (2.225 câu) và ${fmtPct(evalByModel.get("I2")?.pairMicroF1)} trên nhóm đánh giá bình thường sàn TMĐT (214 câu).`,
      badge: "Pair Micro-F1",
      badgeClass: "tag-ok",
      renderSvg: () => drawHorizontalBars([
        { label: "PhoBERT I2 (Điện thoại)", value: uitByModel.get("I2")?.pairMicroF1 ?? 0, color: PALETTE.slateBlue, highlight: false },
        { label: "PhoBERT I2 (Sàn TMĐT, chính)", value: evalByModel.get("I2")?.pairMicroF1 ?? 0, color: PALETTE.spruce, highlight: true },
        { label: "TF-IDF I1 (Điện thoại)", value: uitByModel.get("I1")?.pairMicroF1 ?? 0, color: PALETTE.muted, highlight: false },
        { label: "TF-IDF I1 (Sàn TMĐT, chính)", value: evalByModel.get("I1")?.pairMicroF1 ?? 0, color: PALETTE.muted, highlight: false },
        { label: "Từ điển I0 (Điện thoại)", value: uitByModel.get("I0")?.pairMicroF1 ?? 0, color: "#8A928E", highlight: false },
        { label: "Từ điển I0 (Sàn TMĐT, chính)", value: evalByModel.get("I0")?.pairMicroF1 ?? 0, color: "#8A928E", highlight: false },
      ], 1.0, {
        width: 780,
        padL: 242,
        padR: 92,
        ticks: [0, 0.25, 0.5, 0.75, 1.0],
        ariaLabel: "So sánh Pair Micro-F1 của I2, I1 và I0 giữa miền điện thoại và miền sàn thương mại điện tử",
      }),
    },
    {
      buttonLabel: "F1 từng khía cạnh trên sàn",
      title: "Hiệu năng I2 theo từng khía cạnh trên bình luận sàn thương mại điện tử (n = 214)",
      subtitle: "Các nhóm phổ thông (Dịch vụ & phụ kiện, Thiết kế, Giá cả) giữ điểm cao; Tính năng và Hiệu năng giảm mạnh nhất khi chuyển miền, còn Lưu trữ đạt 0% ở cả hai miền (giá trị 0% vẽ bằng điểm chấm gốc).",
      badge: "10 khía cạnh I2",
      badgeClass: "tag-service",
      renderSvg: () => drawHorizontalBars(
        perAspectSorted.map((row) => ({
          label: ASPECT_VI[row.aspect] || row.aspect,
          value: row.evalF1,
          valueText: `${fmtPct(row.evalF1)} (n = ${fmtInt(row.evalSupport)})`,
          color: row.evalF1 >= 0.75
            ? PALETTE.spruce
            : row.evalF1 >= 0.5
              ? PALETTE.slateBlue
              : PALETTE.crimson,
          highlight: row.aspect === "SER&ACC" || row.aspect === "DESIGN",
        })),
        1.0,
        {
          width: 780,
          rowH: 36,
          padL: 242,
          padR: 158,
          ticks: [0, 0.25, 0.5, 0.75, 1.0],
          ariaLabel: "Hiệu năng F1 theo từng khía cạnh của mô hình I2 trên nhóm đánh giá bình thường sàn thương mại điện tử",
        },
      ),
    },
  ], { groupLabel: "Chọn góc nhìn biểu đồ ReviewInsight" });
}

function renderE2eChart() {
  const host = byId("e2e-primary-chart");
  if (!host) return;
  const byPol = new Map(EV.endToEnd.spamReference.map((p) => [p.policy, p]));
  const p0 = byPol.get("P0");
  const p1 = byPol.get("P1");
  const pr = byPol.get("P_rand");
  const ps = byPol.get("P*");

  const polLabel = {
    P0: "Không lọc (P0)",
    P_rand: "Lọc ngẫu nhiên (P_rand)",
    P1: "Lọc bằng M4 OOF (P1)",
    "P*": "Nhãn chuẩn tham chiếu (P*)",
  };
  const top4 = EV.endToEnd.spamReference.slice(0, 4);

  buildSwitchableFigure(host, [
    {
      buttonLabel: "Tỷ lệ bằng chứng nhiễm spam",
      title: "Tỷ lệ bằng chứng nhiễm spam trong báo cáo 30 sản phẩm (càng thấp càng tốt)",
      subtitle: `Lọc bằng M4 OOF cắt tỷ lệ nhiễm từ ${fmtPct(p0?.contamination)} xuống ${fmtPct(p1?.contamination)} (−9,15 đ%), sạch hơn rõ rệt so với lọc ngẫu nhiên cùng tỷ lệ (${fmtPct(pr?.contamination)}).`,
      badge: "Giảm hai phần ba nhiễu",
      badgeClass: "tag-ok",
      renderSvg: () => drawHorizontalBars(
        top4.map((p) => ({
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
        })),
        0.2,
        {
          width: 780,
          padL: 230,
          padR: 96,
          ticks: [0, 0.05, 0.1, 0.15, 0.2],
          ariaLabel: "So sánh tỷ lệ bằng chứng nhiễm spam giữa bốn chiến lược lọc trên 30 sản phẩm",
        },
      ),
    },
    {
      buttonLabel: "Chất lượng nhận định (Claim F1)",
      title: "Chất lượng nhận định sản phẩm theo Claim F1, Precision và Claim Recall (30 sản phẩm)",
      subtitle: `P1 đạt Claim F1 ${fmtPct(p1?.f1)} (tiệm cận chuẩn nhãn vàng ${fmtPct(ps?.f1)}) và giữ nguyên Claim Recall ở ${fmtPct(p1?.recall)}, còn lọc ngẫu nhiên làm tụt Claim Recall xuống ${fmtPct(pr?.recall)}.`,
      badge: "Claim F1 / P / Recall",
      badgeClass: "tag-service",
      renderSvg: () => drawHorizontalBars(
        top4.map((p) => ({
          label: polLabel[p.policy] || p.policy,
          value: p.f1,
          valueText: `${fmtPct(p.f1)} (P ${fmtPct1(p.precision)}, R ${fmtPct1(p.recall)})`,
          color: p.policy === "P1"
            ? PALETTE.spruce
            : p.policy === "P*"
              ? PALETTE.slateBlue
              : p.policy === "P_rand"
                ? PALETTE.ochre
                : PALETTE.muted,
          highlight: p.policy === "P1",
        })),
        1.0,
        {
          width: 780,
          padL: 222,
          padR: 214,
          ticks: [0, 0.25, 0.5, 0.75, 1.0],
          ariaLabel: "So sánh Claim F1, Claim Precision và Claim Recall giữa bốn chiến lược lọc trên 30 sản phẩm",
        },
      ),
    },
  ], { groupLabel: "Chọn góc nhìn biểu đồ tác động báo cáo" });
}

function renderRobustnessAndRq3cCharts() {
  const macroHost = byId("robustness-macro-chart");
  const recallHost = byId("robustness-recall-stage");
  const macroRows = EV.reviewguard.robustness.filter((r) => r.metric === "macro_f1");
  const recallRow = EV.reviewguard.robustness.find((r) => r.metric === "NO-SPAM recall");

  if (macroHost && macroRows.length > 0) {
    const m4Bench = macroRows[0].models.M4.benchmark;
    const orderedKeys = ["teencode", "spacing_punctuation", "no_diacritics"];
    const orderedMacro = orderedKeys
      .map((key) => macroRows.find((r) => r.perturbation === key))
      .filter(Boolean);
    const noDiac = macroRows.find((r) => r.perturbation === "no_diacritics");

    const views = [
      {
        buttonLabel: "M4 trên 3 phép nhiễu (Macro-F1)",
        title: `Hiệu năng M4 trên ba phép nhiễu chữ viết đo bằng Macro-F1 (n = ${fmtInt(macroRows[0].evaluationRows)})`,
        subtitle: `Đường nét đứt là mốc gốc M4 (${fmtPct(m4Bench)}). Teencode và sai dấu câu chỉ giảm quanh 1 đ%, còn mất toàn bộ dấu kéo Macro-F1 tụt −32,31 đ%.`,
        badge: "Macro-F1 (n = 3.963)",
        badgeClass: "tag-ok",
        renderSvg: () => drawHorizontalBars(
          orderedMacro.map((row) => {
            const m4 = row.models.M4;
            const severe = Math.abs(m4.delta) > 0.1;
            return {
              label: row.labelVi,
              value: m4.perturbed,
              valueText: `${fmtPct(m4.perturbed)} (${fmtSignedPct(m4.delta)})`,
              color: severe ? PALETTE.crimson : PALETTE.spruce,
              highlight: severe,
            };
          }),
          0.9,
          {
            width: 780,
            padL: 226,
            padR: 180,
            ticks: [0, 0.2, 0.4, 0.6, 0.8],
            refLine: { value: m4Bench, label: `M4 gốc ${fmtPct(m4Bench)}` },
            ariaLabel: "So sánh Macro-F1 của M4 trên ba phép nhiễu chữ viết tiếng Việt",
          },
        ),
      },
    ];

    if (noDiac) {
      views.push({
        buttonLabel: "4 mô hình khi mất toàn bộ dấu",
        title: `Đối chiếu 4 mô hình khi bỏ toàn bộ dấu tiếng Việt (Macro-F1, n = ${fmtInt(noDiac.evaluationRows)})`,
        subtitle: "ViSoBERT (tiền huấn luyện trên văn bản mạng xã hội) chịu đựng tốt nhất khi 100% câu mất dấu, nhưng vẫn thấp hơn M4 trên văn bản có dấu chuẩn.",
        badge: "Macro-F1 mất dấu",
        badgeClass: "tag-muted",
        renderSvg: () => drawHorizontalBars(
          [
            { label: "ViSoBERT (M4-V)", value: noDiac.models["M4-V"].perturbed, valueText: `${fmtPct(noDiac.models["M4-V"].perturbed)} (${fmtSignedPct(noDiac.models["M4-V"].delta)})`, color: PALETTE.slateBlue, highlight: false },
            { label: "BamiBERT (M4-B)", value: noDiac.models["M4-B"].perturbed, valueText: `${fmtPct(noDiac.models["M4-B"].perturbed)} (${fmtSignedPct(noDiac.models["M4-B"].delta)})`, color: PALETTE.muted, highlight: false },
            { label: "Kèm mô tả SP (M5)", value: noDiac.models.M5.perturbed, valueText: `${fmtPct(noDiac.models.M5.perturbed)} (${fmtSignedPct(noDiac.models.M5.delta)})`, color: PALETTE.plum, highlight: false },
            { label: "PhoBERT triển khai (M4)", value: noDiac.models.M4.perturbed, valueText: `${fmtPct(noDiac.models.M4.perturbed)} (${fmtSignedPct(noDiac.models.M4.delta)})`, color: PALETTE.crimson, highlight: true },
          ],
          0.7,
          {
            width: 780,
            padL: 226,
            padR: 180,
            ticks: [0, 0.2, 0.4, 0.6],
            ariaLabel: "So sánh Macro-F1 của bốn mô hình khi bỏ toàn bộ dấu tiếng Việt",
          },
        ),
      });
    }

    buildSwitchableFigure(macroHost, views, { groupLabel: "Chọn góc nhìn biểu đồ độ bền nhiễu Macro-F1" });
  }

  // Strictly separated Metric 2 panel: NO-SPAM Recall on 2.911 gold NO-SPAM rows (VT-09)
  if (recallHost && recallRow) {
    recallHost.replaceChildren();
    const card = createEl("aside", "robustness-recall-card");
    card.setAttribute("aria-label", "Chỉ số tách riêng cho phép nhiễu ký tự lặp cảm xúc trên gold NO-SPAM");

    const m4r = recallRow.models.M4;
    const head = createEl("div", "recall-card-head");
    head.append(
      createEl("h4", "recall-card-title", "Phép nhiễu tách riêng: Ký tự lặp cảm xúc trên 2.911 mẫu gold NO-SPAM"),
      createEl("span", "tag tag-service", "Không gộp trục Macro-F1"),
    );

    const explain = createEl(
      "p",
      "recall-card-explain",
      `Phép kéo dài ký tự cảm xúc (ví dụ: "đẹpppp quáaaa") chỉ áp dụng lên ${fmtInt(recallRow.evaluationRows)} mẫu gold NO-SPAM để đo nguy cơ gắn nhầm thành spam. Vì khác cả chỉ số lẫn tập mẫu, kết quả được báo cáo riêng bằng NO-SPAM Recall thay vì vẽ chung trục với Macro-F1 4 lớp.`,
    );

    const grid = createEl("div", "recall-split-grid");

    const hero = createEl("div", "recall-hero-metric");
    hero.append(
      createEl("span", "recall-hero-label", "M4 triển khai (NO-SPAM Recall)"),
      createEl("span", "recall-hero-value", `${fmtPct(m4r.benchmark)} → ${fmtPct(m4r.perturbed)}`),
      createEl("span", "recall-hero-delta", `Biến thiên: ${fmtSignedPct(m4r.delta)} (n = ${fmtInt(m4r.rows)} mẫu)`),
    );

    const list = createEl("ul", "recall-model-list");
    const specs = [
      ["M4", "PhoBERT triển khai (M4)", true],
      ["M5", "Kèm mô tả SP (M5)", false],
      ["M4-B", "BamiBERT (M4-B)", false],
      ["M4-V", "ViSoBERT (M4-V)", false],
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

    grid.append(hero, list);
    card.append(head, explain, grid);
    recallHost.append(card);
  }

  // 7B: 4-Step Decomposition Chart for RQ3c
  const rq3cHost = byId("rq3c-decomp-chart");
  const rq3c = EV.reviewguard.rq3c;
  if (rq3cHost && rq3c) {
    rq3cHost.replaceChildren();
    const bars = [
      {
        label: `A. Tập kiểm tra gốc (${fmtInt(rq3c.aTest.rows)})`,
        value: rq3c.aTest.macroF1,
        valueText: `${fmtPct(rq3c.aTest.macroF1)} (mốc chuẩn)`,
        color: PALETTE.spruce,
        highlight: false,
      },
      {
        label: `B. Anchor nhãn gốc (${fmtInt(rq3c.bAnchorCorpus.rows)})`,
        value: rq3c.bAnchorCorpus.macroF1,
        valueText: `${fmtPct(rq3c.bAnchorCorpus.macroF1)} (cùng tập với C)`,
        color: PALETTE.slateBlue,
        highlight: false,
      },
      {
        label: `C. Anchor nhãn nhóm (${fmtInt(rq3c.cAnchorTeam.rows)})`,
        value: rq3c.cAnchorTeam.macroF1,
        valueText: `${fmtPct(rq3c.cAnchorTeam.macroF1)} (C − B: ${fmtSignedPct(rq3c.cMinusB.delta)})`,
        color: PALETTE.ochre,
        highlight: false,
      },
      {
        label: `D. Live Tiki 2026 (${fmtInt(rq3c.dLiveV1.rows)})`,
        value: rq3c.dLiveV1.macroF1,
        valueText: `${fmtPct(rq3c.dLiveV1.macroF1)} (D − C: ${fmtSignedPct(rq3c.dLiveV1.dMinusC)})`,
        color: PALETTE.crimson,
        highlight: true,
      },
    ];

    rq3cHost.append(
      makeFigureHeader(
        "Phân tách mức giảm Macro-F1 của M4 sang dữ liệu Tiki năm 2026 (4 bước)",
        `Tổng mức giảm từ A sang D (${fmtSignedPct(rq3c.dLiveV1.dMinusA)}) tách gần như đều giữa khác biệt người gán nhãn (C − B = ${fmtSignedPct(rq3c.cMinusB.delta)}) và dịch chuyển miền năm 2026 (D − C = ${fmtSignedPct(rq3c.dLiveV1.dMinusC)}).`,
        "Chỉ mô tả định lượng",
        "tag-warn",
      ),
      drawHorizontalBars(bars, 0.9, {
        width: 780,
        padL: 230,
        padR: 224,
        ticks: [0, 0.2, 0.4, 0.6, 0.8],
        ariaLabel: "Biểu đồ phân tách bốn bước mức giảm Macro-F1 của M4 từ tập kiểm tra gốc sang dữ liệu Tiki năm 2026",
      }),
    );
  }
}

function makeCell(text, tag = "td", className = "") {
  return createEl(tag, className, cleanProse(text));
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

function appendKvItem(container, label, value) {
  const item = createEl("div", "runtime-kv-item");
  item.append(
    createEl("span", "runtime-kv-label", label),
    createEl("span", "runtime-kv-value mono", cleanProse(value)),
  );
  container.append(item);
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
    model.test_evaluated ? "Đã kiểm định trên tập Test niêm phong" : "Chưa đánh giá tập Test",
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
    appendKvItem(details, k, v);
  }

  const provHost = byId("provenance-details");
  if (provHost) {
    provHost.replaceChildren();
    const prov = EV.provenance;
    const provRows = [
      ["Tag design-freeze", te?.freeze_tags?.["design-freeze"] || prov?.freezeTags?.["design-freeze"] || "-"],
      ["Tag insight-freeze", te?.freeze_tags?.["insight-freeze"] || prov?.freezeTags?.["insight-freeze"] || "-"],
      ["G4 Test commit", te?.code_commit || prov?.g4Commit || "-"],
      ["Thời điểm hoàn tất G4 (UTC)", te?.completed_utc || prov?.g4CompletedUtc || "-"],
      ["G4 Receipt SHA-256", te?.event_receipt_sha256 || prov?.g4ReceiptSha256 || "-"],
      [
        "Checksum nguồn JSON (16 hex đầu)",
        Object.entries(prov?.sourceFilesSha16 || {}).map(([k, v]) => `${k}: ${v}`).join(", ") || "-",
      ],
    ];
    for (const [k, v] of provRows) {
      appendKvItem(provHost, k, v);
    }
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
        item.significant ? "Có ý nghĩa thống kê" : "Chưa đạt ý nghĩa thống kê (α = 0,05)",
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
    const parts = [];
    if (metrics.contamination) {
      const c = metrics.contamination;
      const cNote = (c.ci95[0] > 0 || c.ci95[1] < 0) ? "95% CI không chứa 0" : "95% CI chứa 0";
      parts.push(`Nhiễm spam ${fmtInterval(c)} (${cNote})`);
    }
    if (metrics.precision) {
      const pExtra = name === "P1-P0"
        ? " (29 SP có nhận định ở cả hai; hiệu Precision gộp 30 SP là +4,21 đ%)"
        : "";
      parts.push(`Precision ghép cặp ${fmtInterval(metrics.precision)}${pExtra}`);
    }
    if (metrics.recall) {
      parts.push(`Claim Recall ${fmtInterval(metrics.recall)}`);
    }
    if (metrics.f1) {
      parts.push(`Claim F1 ${fmtInterval(metrics.f1)}`);
    }

    li.append(
      createEl("strong", "", `${name} (C4 bootstrap 95% CI, không kiểm định giả thuyết): `),
      document.createTextNode(cleanProse(`${parts.join(", ")}.`)),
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
    const swapFrr = typeof sw.false_rejection === "number"
      ? sw.false_rejection
      : EV.matchgate?.swap?.false_rejection;
    const precCell = typeof swapFrr === "number"
      ? `Precision: ${fmtPct(sw.precision)}, FRR: ${fmtPct(swapFrr)}`
      : `Precision: ${fmtPct(sw.precision)}`;
    appendRow(tbody, [
      "VietTrust-Swap Test (hoán đổi sản phẩm)",
      fmtInt(sw.items),
      fmtPct(sw.coverage),
      precCell,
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

/* ==========================================================================
 * FOCUSED SINGLE-CHAPTER READER CONTROLLER
 * ========================================================================== */

let availableChapterIds = CHAPTER_META.map((c) => c.id);
let activeChapterId = "overview";
let readAllMode = false;
let readAllObserver = null;
let navInitialized = false;

function resolveChapterFromHash(rawHash) {
  const clean = String(rawHash || "").replace(/^#/, "").trim();
  if (!clean) return "overview";
  const mapped = LEGACY_HASH_MAP[clean] || clean;
  return availableChapterIds.includes(mapped) ? mapped : "overview";
}

function updateRailHighlight(chapterId) {
  const links = Array.from(document.querySelectorAll(".rail-link[data-chapter]"));
  for (const link of links) {
    const id = link.getAttribute("data-chapter");
    const isMatch = id === chapterId;
    link.classList.toggle("is-active", isMatch);
    if (isMatch) {
      link.setAttribute("aria-current", "true");
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

function updatePager(chapterId) {
  const pager = byId("chapter-pager");
  const prevLink = byId("pager-prev");
  const nextLink = byId("pager-next");
  const prevTitle = byId("pager-prev-title");
  const nextTitle = byId("pager-next-title");
  if (!pager || !prevLink || !nextLink) return;

  if (readAllMode || availableChapterIds.length <= 1) {
    pager.hidden = true;
    return;
  }

  const idx = availableChapterIds.indexOf(chapterId);
  const prevId = idx > 0 ? availableChapterIds[idx - 1] : null;
  const nextId = idx >= 0 && idx < availableChapterIds.length - 1 ? availableChapterIds[idx + 1] : null;

  pager.hidden = false;
  if (prevId) {
    const meta = CHAPTER_META.find((c) => c.id === prevId);
    prevLink.hidden = false;
    prevLink.setAttribute("href", `#${prevId}`);
    prevLink.setAttribute("data-chapter-jump", prevId);
    if (prevTitle && meta) prevTitle.textContent = `${meta.num} - ${meta.title}`;
  } else {
    prevLink.hidden = true;
  }

  if (nextId) {
    const meta = CHAPTER_META.find((c) => c.id === nextId);
    nextLink.hidden = false;
    nextLink.setAttribute("href", `#${nextId}`);
    nextLink.setAttribute("data-chapter-jump", nextId);
    if (nextTitle && meta) nextTitle.textContent = `${meta.num} - ${meta.title}`;
  } else {
    nextLink.hidden = true;
  }
}

function syncReadAllToggleUi() {
  const deskBtn = byId("toggle-read-all");
  const mobBtn = byId("toggle-read-all-mobile");
  if (deskBtn) {
    deskBtn.setAttribute("aria-pressed", readAllMode ? "true" : "false");
    deskBtn.textContent = readAllMode ? "Quay lại chế độ từng chương" : "Xem tất cả trên 1 trang";
  }
  if (mobBtn) {
    mobBtn.setAttribute("aria-pressed", readAllMode ? "true" : "false");
    mobBtn.textContent = readAllMode ? "Từng chương" : "Xem tất cả";
  }
  const stage = byId("research-stage");
  if (stage) {
    stage.classList.toggle("is-read-all", readAllMode);
  }
}

function disconnectObserver() {
  if (readAllObserver) {
    readAllObserver.disconnect();
    readAllObserver = null;
  }
}

function connectReadAllObserver() {
  disconnectObserver();
  if (!readAllMode || typeof IntersectionObserver !== "function") return;
  const visiblePanels = availableChapterIds
    .map((id) => byId(id))
    .filter((el) => el && !el.hidden);
  if (visiblePanels.length === 0) return;

  readAllObserver = new IntersectionObserver(
    (entries) => {
      const top = entries
        .filter((e) => e.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      if (top?.target?.id) {
        activeChapterId = top.target.id;
        updateRailHighlight(activeChapterId);
      }
    },
    { rootMargin: "-90px 0px -65% 0px", threshold: 0.01 },
  );

  for (const panel of visiblePanels) {
    readAllObserver.observe(panel);
  }
}

function scrollReaderTop() {
  const layout = document.querySelector(".research-layout");
  if (!layout || typeof layout.getBoundingClientRect !== "function") return;
  const rect = layout.getBoundingClientRect();
  if (rect.top < 70) {
    const targetY = Math.max(0, window.scrollY + rect.top - 78);
    window.scrollTo({
      top: targetY,
      behavior: prefersReducedMotion() ? "auto" : "smooth",
    });
  }
}

function activateChapter(chapterId, options = {}) {
  const resolved = availableChapterIds.includes(chapterId) ? chapterId : availableChapterIds[0] || "overview";
  activeChapterId = resolved;

  const links = Array.from(document.querySelectorAll(".rail-link[data-chapter]"));
  for (const link of links) {
    const id = link.getAttribute("data-chapter");
    const avail = availableChapterIds.includes(id);
    if (link.parentElement) link.parentElement.hidden = !avail;
  }

  for (const meta of CHAPTER_META) {
    const panel = byId(meta.id);
    if (!panel) continue;
    const avail = availableChapterIds.includes(meta.id);
    if (!avail) {
      panel.hidden = true;
    } else if (readAllMode) {
      panel.hidden = false;
    } else {
      panel.hidden = meta.id !== resolved;
    }
  }

  updateRailHighlight(resolved);
  updatePager(resolved);
  syncReadAllToggleUi();

  if (options.pushHash && typeof history !== "undefined" && typeof history.pushState === "function") {
    const targetHash = `#${resolved}`;
    if (window.location.hash !== targetHash) {
      history.pushState(null, "", targetHash);
    }
  }

  const activePanel = byId(resolved);
  if (readAllMode) {
    connectReadAllObserver();
    if (options.scroll && activePanel && typeof activePanel.scrollIntoView === "function") {
      activePanel.scrollIntoView({
        behavior: prefersReducedMotion() ? "auto" : "smooth",
        block: "start",
      });
    }
  } else {
    disconnectObserver();
    if (activePanel && options.animate !== false) {
      triggerReveal(activePanel);
    }
    if (options.scroll) {
      scrollReaderTop();
    }
  }

  // Keep active pill scrolled into view inside horizontal mobile nav
  const activeLink = document.querySelector(`.rail-link[data-chapter="${resolved}"]`);
  if (activeLink && typeof activeLink.scrollIntoView === "function" && window.innerWidth <= 1040) {
    activeLink.scrollIntoView({
      behavior: prefersReducedMotion() ? "auto" : "smooth",
      inline: "center",
      block: "nearest",
    });
  }

  if (options.focusHeading && activePanel) {
    const heading = activePanel.querySelector("h2");
    if (heading) {
      heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
    }
  }
}

function setupChapterNavigation() {
  if (navInitialized) return;
  navInitialized = true;

  const navList = byId("chapter-nav-list");
  if (navList) {
    navList.addEventListener("click", (event) => {
      const link = event.target.closest(".rail-link[data-chapter]");
      if (!link) return;
      event.preventDefault();
      const targetId = link.getAttribute("data-chapter");
      if (targetId) {
        activateChapter(targetId, { pushHash: true, scroll: true });
      }
    });

    navList.addEventListener("keydown", (event) => {
      const keys = ["ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Home", "End"];
      if (!keys.includes(event.key)) return;
      const visibleLinks = Array.from(navList.querySelectorAll(".rail-link[data-chapter]"))
        .filter((el) => !el.parentElement?.hidden);
      if (visibleLinks.length === 0) return;

      const currentIdx = visibleLinks.indexOf(document.activeElement);
      if (currentIdx < 0) return;

      event.preventDefault();
      let nextIdx = currentIdx;
      if (event.key === "ArrowDown" || event.key === "ArrowRight") {
        nextIdx = (currentIdx + 1) % visibleLinks.length;
      } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
        nextIdx = (currentIdx - 1 + visibleLinks.length) % visibleLinks.length;
      } else if (event.key === "Home") {
        nextIdx = 0;
      } else if (event.key === "End") {
        nextIdx = visibleLinks.length - 1;
      }
      visibleLinks[nextIdx].focus();
    });
  }

  document.addEventListener("click", (event) => {
    const jumpEl = event.target.closest("[data-chapter-jump]");
    if (!jumpEl) return;
    const targetId = jumpEl.getAttribute("data-chapter-jump");
    if (!targetId) return;
    event.preventDefault();
    const isPager = Boolean(jumpEl.closest("#chapter-pager"));
    activateChapter(targetId, { pushHash: true, scroll: true, focusHeading: isPager });
  });

  const handleToggleReadAll = () => {
    readAllMode = !readAllMode;
    activateChapter(activeChapterId, { pushHash: false, scroll: false, animate: !readAllMode });
  };

  byId("toggle-read-all")?.addEventListener("click", handleToggleReadAll);
  byId("toggle-read-all-mobile")?.addEventListener("click", handleToggleReadAll);

  const handleHashSync = () => {
    const resolved = resolveChapterFromHash(window.location.hash);
    if (resolved !== activeChapterId || !readAllMode) {
      activateChapter(resolved, { pushHash: false, scroll: true });
    }
  };
  window.addEventListener("hashchange", handleHashSync);
  window.addEventListener("popstate", handleHashSync);
}

/* ==========================================================================
 * MODEL CARD DATA LOADING
 * ========================================================================== */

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
    renderMethodDiagram();

    const banner = byId("stage-banner");
    if (model.stage === "release_bundle_verified_g4") {
      banner.hidden = true;
      banner.textContent = "";
    } else if (model.stage === "candidate_pending_g4") {
      banner.textContent = "Gói mô hình ứng viên đang chạy thử, chưa hoàn tất kiểm định trên tập kiểm tra tách riêng.";
      banner.hidden = false;
    } else {
      banner.textContent = `Đang chạy phiên bản ${model.model_id} (${model.stage}), chưa hiệu chỉnh và chưa kiểm định trên tập kiểm tra.`;
      banner.hidden = false;
    }

    const hasGuard = Boolean(card.reviewguard);
    const hasInsight = Boolean(card.reviewinsight);
    const hasE2e = Boolean(card.end_to_end);
    const hasMg = Boolean(card.matchgate);

    if (hasGuard) {
      renderGuard(card.reviewguard);
      renderGuardCharts();
      renderRq1Section();
      renderRobustnessAndRq3cCharts();
    }

    const subRob = byId("sub-robustness");
    const subRq3c = byId("sub-rq3c");
    if (subRob) subRob.hidden = !hasGuard;
    if (subRq3c) subRq3c.hidden = !hasGuard;

    if (hasInsight) {
      renderInsight(card.reviewinsight);
      renderInsightCharts();
    }

    const subE2e = byId("sub-e2e");
    const subMg = byId("sub-matchgate");
    if (subE2e) subE2e.hidden = !hasE2e;
    if (subMg) subMg.hidden = !hasMg;

    if (hasE2e) {
      renderEndToEnd(card.end_to_end);
      renderE2eChart();
    }
    if (hasMg) {
      renderMatchGate(card.matchgate);
    }

    availableChapterIds = CHAPTER_META.map((c) => c.id).filter((id) => {
      if (id === "spam-filter" || id === "product-context") return hasGuard;
      if (id === "aspect-insight") return hasInsight;
      if (id === "report-impact") return hasE2e || hasMg;
      return true;
    });

    for (const jumpBtn of document.querySelectorAll(".overview-finding-action [data-chapter-jump]")) {
      const targetId = jumpBtn.getAttribute("data-chapter-jump");
      jumpBtn.hidden = Boolean(targetId && !availableChapterIds.includes(targetId));
    }

    content.hidden = false;
    setupChapterNavigation();
    const initialChapter = resolveChapterFromHash(window.location.hash);
    activateChapter(initialChapter, { pushHash: false, scroll: false, animate: true });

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
