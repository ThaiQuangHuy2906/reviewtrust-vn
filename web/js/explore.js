import { errorMessage, requestJson } from "./contract.js";
import { RECORDED_DEMO } from "./recorded-demo.mjs";
import {
  copyContainment5Gram,
  evaluateClaimSupport,
  LABELS,
  projectLightV2,
  routeReviewV1,
  selectDescriptionWindows,
  softmaxWithTemp,
} from "./sim-math.mjs";
import { createEl as el, createSvgEl as svgEl, triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);

function fmtVi(value, digits = 1) {
  return Number(value).toFixed(digits).replace(".", ",");
}

/* =========================================================================
   1. TAB NAVIGATION (WAI-ARIA Tabs Pattern with roving tabindex + arrows)
   ========================================================================= */
const TABS = ["arch", "trace", "playground", "explain"];

function selectTab(active, moveFocus = false, animate = true) {
  const target = TABS.includes(active) ? active : "arch";
  for (const name of TABS) {
    const btn = byId(`tab-${name}`);
    const panel = byId(`panel-${name}`);
    const isSel = name === target;
    if (btn) {
      btn.setAttribute("aria-selected", String(isSel));
      btn.tabIndex = isSel ? 0 : -1;
      if (isSel && moveFocus) btn.focus();
    }
    if (panel) {
      panel.hidden = !isSel;
      if (isSel && animate) triggerReveal(panel);
    }
  }
}

TABS.forEach((name, idx) => {
  const btn = byId(`tab-${name}`);
  if (!btn) return;
  btn.addEventListener("click", () => selectTab(name));
  btn.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowRight") {
      ev.preventDefault();
      selectTab(TABS[(idx + 1) % TABS.length], true);
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      selectTab(TABS[(idx - 1 + TABS.length) % TABS.length], true);
    } else if (ev.key === "Home") {
      ev.preventDefault();
      selectTab(TABS[0], true);
    } else if (ev.key === "End") {
      ev.preventDefault();
      selectTab(TABS[TABS.length - 1], true);
    }
  });
});

/* =========================================================================
   2. EXECUTION TRACE EXPLORER (ACTUAL vs RECORDED, VT-06 TRUTHFULNESS)
   ========================================================================= */
let activeTrace = RECORDED_DEMO.recordedProductReport.trace;
let activeTraceTitle = `Bản ghi sẵn: ${RECORDED_DEMO.demoProductPayload.product.name}`;
let activeTraceMode = "recorded-prod";
let activeStageIdx = 0;
let playTimer = null;

function stopPlayback() {
  if (playTimer !== null) {
    window.clearInterval(playTimer);
    playTimer = null;
  }
  const playBtn = byId("trace-play");
  if (playBtn) playBtn.textContent = "▶ Phát";
}

function syncTraceSourceButtons() {
  const map = {
    "live-prod": byId("trace-run-live"),
    "recorded-prod": byId("trace-load-recorded-prod"),
    "recorded-single": byId("trace-load-recorded-single"),
  };
  for (const [mode, btn] of Object.entries(map)) {
    if (!btn) continue;
    if (mode === "live-prod") continue;
    btn.classList.toggle("is-source-active", activeTraceMode === mode);
    btn.setAttribute("aria-pressed", String(activeTraceMode === mode));
  }
}

function splitStageLabel(stage) {
  const idMap = {
    validation: ["Kiểm tra đầu vào", "và giới hạn tải"],
    target_detection: ["Nhận diện loại SP", "chạy 1 lần đầu"],
    preprocessing: ["Chuẩn hóa độ dài", "kiểm tra chuỗi"],
    guard_inference: ["Lọc spam 4 lớp", "ReviewGuard (M4)"],
    guard: ["Lọc spam 4 lớp", "ReviewGuard (M4)"],
    calibration: ["Hiệu chỉnh T", "tích hợp trong M4"],
    routing: ["Định tuyến rẽ", "trước MatchGate"],
    insight: ["Trích khía cạnh", "ReviewInsight (I2)"],
    matchgate: ["Kiểm tra khớp SP", "MatchGate"],
    aggregation: ["Tổng hợp báo cáo", "Ngưỡng ≥ 2"],
  };
  if (stage?.id && idMap[stage.id]) return idMap[stage.id];
  const clean = String(stage?.label || "").trim();
  if (clean.length <= 18) return [clean, ""];
  const words = clean.split(/\s+/);
  let line1 = "";
  let line2 = "";
  for (const w of words) {
    if ((`${line1} ${w}`).trim().length <= 18) {
      line1 = (`${line1} ${w}`).trim();
    } else if ((`${line2} ${w}`).trim().length <= 18) {
      line2 = (`${line2} ${w}`).trim();
    } else {
      line2 = `${line2.slice(0, 17)}...`;
      break;
    }
  }
  return [line1 || clean.slice(0, 18), line2];
}

function isFusedStage(st) {
  return (
    st.status !== "skipped"
    && (st.duration_ms === null || st.duration_ms === undefined || st.timing_scope === "fused_unmeasured")
  );
}

function statusLabelVi(st) {
  if (st === "completed") return "Hoàn thành";
  if (st === "skipped") return "Bỏ qua (nhánh rẽ)";
  if (st === "conditional") return "Có điều kiện";
  return st;
}

function formatStageDuration(st, totalDuration = 0, compact = false) {
  if (st.status === "skipped") return "Bỏ qua (0 ms)";
  if (isFusedStage(st)) {
    return compact ? "Tích hợp (không đo)" : "Tích hợp (không đo riêng)";
  }
  const dur = Number(st.duration_ms) || 0;
  const share = totalDuration > 0 ? Math.min(1, dur / totalDuration) : 0;
  if (st.timing_scope === "aggregated_per_review") {
    return `${dur} ms (cộng dồn)`;
  }
  return totalDuration > 0 ? `${dur} ms (${Math.round(share * 100)}%)` : `${dur} ms`;
}

function timingScopeLabelVi(scope) {
  if (scope === "aggregated_per_review") return "Cộng dồn qua vòng lặp từng đánh giá";
  if (scope === "fused_unmeasured") return "Tích hợp trong suy luận, không đo riêng";
  if (scope === "skipped") return "Bỏ qua theo nhánh rẽ";
  return "Đo một lần cho yêu cầu";
}

function renderTraceFlowSvg(stages) {
  const flowHost = byId("trace-flow-host");
  if (!flowHost) return;
  const count = stages.length;
  if (!count) {
    flowHost.replaceChildren();
    return;
  }

  const totalDuration = Math.max(
    1,
    stages.reduce((acc, s) => acc + (typeof s.duration_ms === "number" ? s.duration_ms : 0), 0),
  );
  const isAggregatedModel = activeTrace?.execution_model === "per_review_aggregated";
  const aggIndices = [];
  stages.forEach((st, i) => {
    if (st.timing_scope === "aggregated_per_review") aggIndices.push(i);
  });
  const hasAggGroup = isAggregatedModel && aggIndices.length > 0;

  const nodeW = 148;
  const nodeH = 92;
  const gap = 14;
  const padX = 16;
  const topY = hasAggGroup ? 32 : 14;
  const totalW = padX * 2 + count * nodeW + Math.max(0, count - 1) * gap;
  const totalH = topY + nodeH + 18;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${totalW} ${totalH}`,
    role: "img",
    "aria-label": isAggregatedModel
      ? "Sơ đồ tổng hợp thời gian cộng dồn theo loại công việc của pipeline xử lý từng đánh giá"
      : "Sơ đồ các giai đoạn thực thi tuần tự cho một đánh giá",
  });

  const defs = svgEl("defs");
  const mkNorm = svgEl("marker", {
    id: "tf-arrow", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6.5, markerHeight: 6.5, orient: "auto",
  });
  mkNorm.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#8C8577" }));
  const mkHi = svgEl("marker", {
    id: "tf-arrow-hi", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6.5, markerHeight: 6.5, orient: "auto",
  });
  mkHi.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#0E5A4C" }));
  defs.append(mkNorm, mkHi);
  svg.append(defs);

  // Visually wrap aggregated_per_review stages so readers never confuse per-review loop with sequential batch stages
  if (hasAggGroup) {
    const firstAgg = aggIndices[0];
    const lastAgg = aggIndices[aggIndices.length - 1];
    const gx = padX + firstAgg * (nodeW + gap) - 7;
    const gw = (lastAgg - firstAgg + 1) * nodeW + (lastAgg - firstAgg) * gap + 14;
    svg.append(svgEl("rect", {
      x: gx,
      y: 6,
      width: gw,
      height: nodeH + 34,
      rx: 12,
      fill: "#F2ECE0",
      stroke: "#C9C0B0",
      "stroke-width": 1.2,
      "stroke-dasharray": "5 3",
    }));
    svg.append(svgEl("text", {
      x: gx + 10,
      y: 22,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 10.5,
      "font-weight": 700,
      fill: "#56605D",
    }, "Vòng lặp từng đánh giá (thời gian cộng dồn theo loại việc, không phải chạy lô tuần tự)"));
  }

  stages.forEach((st, idx) => {
    const x = padX + idx * (nodeW + gap);
    const y = topY;
    const isAct = idx === activeStageIdx;
    const isSkip = st.status === "skipped";
    const isFused = isFusedStage(st);
    const isAggStage = st.timing_scope === "aggregated_per_review";

    if (idx > 0) {
      const prevSt = stages[idx - 1];
      const bothInsideAgg = isAggStage && prevSt.timing_scope === "aggregated_per_review";
      const prevX = padX + (idx - 1) * (nodeW + gap) + nodeW;
      const midY = y + nodeH / 2;
      if (bothInsideAgg) {
        // Subtle dotted connector inside the per-review loop (never implies batch stage completion before next stage)
        svg.append(svgEl("line", {
          x1: prevX + 2,
          y1: midY,
          x2: x - 2,
          y2: midY,
          stroke: isAct ? "#0E5A4C" : "#B5AD9E",
          "stroke-width": isAct ? 2 : 1.5,
          "stroke-dasharray": "2 3",
        }));
      } else {
        const edgeActive = isAct && !isSkip;
        svg.append(svgEl("line", {
          x1: prevX,
          y1: midY,
          x2: x - 3,
          y2: midY,
          stroke: edgeActive ? "#0E5A4C" : isSkip ? "#BEB7AA" : "#8C8577",
          "stroke-width": edgeActive ? 2.2 : 1.5,
          "stroke-dasharray": isSkip ? "4 3" : undefined,
          class: edgeActive ? "flow-animated" : undefined,
          "marker-end": edgeActive ? "url(#tf-arrow-hi)" : "url(#tf-arrow)",
        }));
      }
    }

    const g = svgEl("g", {
      class: "trace-flow-node",
      tabindex: "0",
      role: "button",
      "aria-pressed": String(isAct),
      "aria-label": `Bước ${idx + 1}: ${st.label} (${statusLabelVi(st.status)}, ${formatStageDuration(st, totalDuration)})`,
    });
    const pick = () => {
      stopPlayback();
      activeStageIdx = idx;
      renderTraceView();
    };
    g.addEventListener("click", pick);
    g.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        pick();
      }
    });

    const accentColor = isSkip ? "#9E9789" : isFused ? "#C2651C" : "#0E5A4C";
    const borderColor = isAct ? "#0E5A4C" : isSkip ? "#9E9789" : isFused ? "#C2651C" : "#D6CFC1";
    const fillColor = isAct
      ? (isFused ? "#FDF3E6" : isSkip ? "#EFEBE1" : "#E6F3EF")
      : (isSkip ? "#F4F0E8" : "#FFFFFF");
    const statusGlyph = isSkip ? "↷" : isFused ? "◎" : "✓";

    g.append(svgEl("rect", {
      class: "trace-node-box",
      x,
      y,
      width: nodeW,
      height: nodeH,
      rx: 10,
      fill: fillColor,
      stroke: borderColor,
      "stroke-width": isAct ? 2.2 : 1.3,
      "stroke-dasharray": isSkip ? "5 3" : undefined,
    }));

    g.append(svgEl("rect", {
      x: x + 1,
      y: y + 1,
      width: nodeW - 2,
      height: 3.5,
      rx: 2,
      fill: accentColor,
    }));

    g.append(svgEl("text", {
      x: x + 10,
      y: y + 20,
      "font-family": "JetBrains Mono, monospace",
      "font-size": 9.8,
      "font-weight": 700,
      fill: isSkip ? "#6E685D" : isFused ? "#944610" : "#0E5A4C",
    }, `${statusGlyph} BƯỚC ${idx + 1}`));

    const [line1, line2] = splitStageLabel(st);
    g.append(svgEl("text", {
      x: x + 10,
      y: y + 39,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 12.2,
      "font-weight": 700,
      fill: isSkip ? "#5C564C" : "#181B1A",
    }, line1));

    if (line2) {
      g.append(svgEl("text", {
        x: x + 10,
        y: y + 54,
        "font-family": "Inter, sans-serif",
        "font-size": 11,
        "font-weight": 500,
        fill: "#56605D",
      }, line2));
    }

    // Proportional duration bar with ZERO artificial minimum width floor (VT-06)
    const dur = typeof st.duration_ms === "number" ? st.duration_ms : 0;
    const share = isSkip || isFused ? 0 : Math.min(1, dur / totalDuration);
    const barW = nodeW - 20;
    g.append(svgEl("rect", {
      x: x + 10,
      y: y + 64,
      width: barW,
      height: 4.5,
      rx: 2.25,
      fill: "#E6E0D4",
    }));
    if (share > 0) {
      const fillW = barW * share;
      g.append(svgEl("rect", {
        x: x + 10,
        y: y + 64,
        width: fillW,
        height: 4.5,
        rx: 2.25,
        fill: "#0E5A4C",
      }));
    }

    const durText = formatStageDuration(st, totalDuration, true);
    g.append(svgEl("text", {
      x: x + 10,
      y: y + 83,
      "font-family": "JetBrains Mono, monospace",
      "font-size": 9.8,
      "font-weight": 600,
      fill: isSkip ? "#6E685D" : isFused ? "#944610" : "#363E3C",
    }, durText));

    svg.append(g);
  });

  flowHost.replaceChildren(svg);
}

function renderTraceView() {
  const badgeHost = byId("trace-source-badge");
  const timingNoteHost = byId("trace-timing-note");
  const listHost = byId("trace-stages-list");
  const detailHost = byId("trace-detail-pane");
  const stepInd = byId("trace-step-indicator");
  if (!badgeHost || !listHost || !detailHost || !activeTrace) return;

  syncTraceSourceButtons();

  badgeHost.replaceChildren();
  const isActual = activeTrace.source === "ACTUAL_EXECUTION";
  const modelTag = activeTrace.execution_model === "per_review_aggregated"
    ? "Cộng dồn từng review"
    : "Tuần tự 1 câu";
  const sourceBadge = el(
    "span",
    isActual ? "badge badge-actual mono" : "badge badge-recorded mono",
    isActual
      ? `THỰC THI TRỰC TIẾP: ${activeTrace.total_ms} ms`
      : `BẢN GHI SẴN: ${activeTrace.total_ms} ms`,
  );
  const modelBadge = el("span", "badge badge-skipped", modelTag);
  badgeHost.append(sourceBadge, modelBadge);

  if (timingNoteHost) {
    timingNoteHost.textContent = activeTrace.timing_note || "";
  }

  const stages = activeTrace.stages || [];
  const totalMeasured = stages.reduce((acc, s) => acc + (typeof s.duration_ms === "number" ? s.duration_ms : 0), 0);
  activeStageIdx = Math.max(0, Math.min(stages.length - 1, activeStageIdx));
  if (stepInd) {
    stepInd.textContent = `Bước ${activeStageIdx + 1}/${stages.length} (${activeTrace.endpoint})`;
  }
  renderTraceFlowSvg(stages);

  listHost.replaceChildren();
  stages.forEach((stage, idx) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = idx === activeStageIdx ? "trace-stage-item is-active" : "trace-stage-item";
    card.setAttribute("data-status", stage.status);
    if (stage.timing_scope) card.setAttribute("data-timing", stage.timing_scope);
    card.setAttribute("aria-pressed", String(idx === activeStageIdx));
    card.addEventListener("click", () => {
      stopPlayback();
      activeStageIdx = idx;
      renderTraceView();
    });

    const rowTop = el("span", "trace-stage-row-top");
    rowTop.append(
      el("span", "trace-stage-title", `${idx + 1}. ${stage.label}`),
      el("span", "trace-stage-dur", formatStageDuration(stage, totalMeasured)),
    );
    const summary = el("span", "trace-stage-summary", stage.summary);
    card.append(rowTop, summary);
    listHost.append(card);
  });

  const cur = stages[activeStageIdx];
  detailHost.replaceChildren();
  if (!cur) return;

  const heading = el("h3", "arch-inspector-title", cur.label);
  const traceCtx = el("p", "arch-inspector-sub", activeTraceTitle);

  const metaGrid = el("div", "trace-inspector-meta");
  for (const [label, value] of [
    ["Trạng thái", statusLabelVi(cur.status)],
    ["Thời lượng", formatStageDuration(cur, totalMeasured)],
    ["Phạm vi đo", timingScopeLabelVi(cur.timing_scope)],
  ]) {
    const cell = el("div", "trace-meta-cell");
    cell.append(el("span", "trace-meta-label", label), el("span", "trace-meta-val", value));
    metaGrid.append(cell);
  }

  const sumP = el("p", "", cur.summary);

  const techDetails = el("details", "explore-tech-details");
  techDetails.append(el("summary", "", "Thông số kỹ thuật (JSON và mô-đun)"));
  techDetails.append(el("p", "hint mono", `Mô-đun: ${cur.component}`));
  const dl = el("dl", "trace-kv-list mono");
  for (const [k, v] of Object.entries(cur.details || {})) {
    dl.append(
      el("dt", "", k),
      el("dd", "", typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)),
    );
  }
  techDetails.append(dl);

  const privNote = el("p", isActual ? "callout-verified trace-provenance" : "callout-quiet trace-provenance");
  privNote.textContent = isActual
    ? "Nguồn: ACTUAL_EXECUTION, đo trực tiếp thời gian xử lý của yêu cầu API vừa gửi. Hệ thống không lưu nội dung văn bản gốc."
    : `Nguồn: RECORDED_EXECUTION, bản chạy ghi sẵn (${RECORDED_DEMO.capturedFrom}). Chọn «Chạy trực tiếp (12 câu)» ở thanh trên để đo ngay trên máy chủ đang chạy.`;

  detailHost.append(heading, traceCtx, metaGrid, sumP, techDetails, privNote);
}

byId("trace-prev")?.addEventListener("click", () => {
  stopPlayback();
  activeStageIdx = Math.max(0, activeStageIdx - 1);
  renderTraceView();
});

byId("trace-next")?.addEventListener("click", () => {
  stopPlayback();
  activeStageIdx = Math.min((activeTrace.stages?.length || 1) - 1, activeStageIdx + 1);
  renderTraceView();
});

byId("trace-replay")?.addEventListener("click", () => {
  stopPlayback();
  activeStageIdx = 0;
  renderTraceView();
});

byId("trace-play")?.addEventListener("click", () => {
  if (playTimer !== null) {
    stopPlayback();
    return;
  }
  const btn = byId("trace-play");
  if (btn) btn.textContent = "⏸ Dừng";
  if (activeStageIdx >= (activeTrace.stages?.length || 1) - 1) activeStageIdx = 0;
  renderTraceView();
  playTimer = window.setInterval(() => {
    if (activeStageIdx < (activeTrace.stages?.length || 1) - 1) {
      activeStageIdx += 1;
      renderTraceView();
    } else {
      stopPlayback();
    }
  }, 1100);
});

byId("trace-load-recorded-prod")?.addEventListener("click", () => {
  stopPlayback();
  activeTrace = RECORDED_DEMO.recordedProductReport.trace;
  activeTraceTitle = `Bản ghi sẵn: ${RECORDED_DEMO.demoProductPayload.product.name}`;
  activeTraceMode = "recorded-prod";
  activeStageIdx = 0;
  const statusEl = byId("trace-status");
  if (statusEl) statusEl.textContent = "Đang xem bản ghi sẵn cho báo cáo 12 đánh giá (M4 + I2).";
  renderTraceView();
});

byId("trace-load-recorded-single")?.addEventListener("click", () => {
  stopPlayback();
  activeTrace = RECORDED_DEMO.recordedSingleReview.trace;
  activeTraceTitle = "Bản ghi sẵn: Kiểm tra 1 câu giao hàng (SPAM-2)";
  activeTraceMode = "recorded-single";
  activeStageIdx = 0;
  const statusEl = byId("trace-status");
  if (statusEl) {
    statusEl.textContent = "Đang xem bản ghi sẵn cho 1 câu đơn lẻ (các bước trích khía cạnh và MatchGate ở trạng thái bỏ qua).";
  }
  renderTraceView();
});

byId("trace-run-live")?.addEventListener("click", async () => {
  const btn = byId("trace-run-live");
  const statusEl = byId("trace-status");
  stopPlayback();
  btn.disabled = true;
  if (statusEl) statusEl.textContent = "Đang gọi API trực tiếp trên 12 đánh giá mẫu...";
  try {
    const res = await requestJson("/api/v1/product/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(RECORDED_DEMO.demoProductPayload),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Thực thi trực tiếp: ${RECORDED_DEMO.demoProductPayload.product.name}`;
      activeTraceMode = "live-prod";
      activeStageIdx = 0;
      if (statusEl) {
        statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms (mô hình ${res.versions.guard_model_id} + ${res.versions.insight_model_id}).`;
      }
      renderTraceView();
    } else if (statusEl) {
      statusEl.textContent = "API trả về thành công nhưng không kèm dữ liệu trace.";
    }
  } catch (error) {
    if (statusEl) {
      statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản ghi sẵn.`;
    }
  } finally {
    btn.disabled = false;
  }
});

byId("trace-single-form")?.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const inputEl = byId("trace-custom-review");
  const btn = byId("trace-run-custom");
  const statusEl = byId("trace-status");
  const text = (inputEl?.value || "").trim();
  if (!text) {
    if (statusEl) statusEl.textContent = "Hãy nhập nội dung một câu đánh giá trước khi đo.";
    inputEl?.focus();
    return;
  }
  stopPlayback();
  if (btn) btn.disabled = true;
  if (statusEl) statusEl.textContent = "Đang gọi API trực tiếp cho câu đánh giá vừa nhập...";
  try {
    const res = await requestJson("/api/v1/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ review_text: text }),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Thực thi trực tiếp 1 câu (${res.prediction.label})`;
      activeTraceMode = "live-single";
      activeStageIdx = 0;
      if (statusEl) {
        statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms, nhãn ${res.prediction.label} (P(spam) = ${fmtVi(res.prediction.spam_probability * 100)}%).`;
      }
      renderTraceView();
    } else if (statusEl) {
      statusEl.textContent = "API trả về thành công nhưng không kèm dữ liệu trace.";
    }
  } catch (error) {
    if (statusEl) {
      statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản ghi sẵn.`;
    }
  } finally {
    if (btn) btn.disabled = false;
  }
});

// Receive live trace via postMessage from / or /review.html
const openerWin = globalThis.window?.opener;
if (openerWin) {
  function receiveTrace(event) {
    if (
      event.origin !== location.origin
      || event.source !== openerWin
      || event.data?.type !== "viettrust-actual-trace"
    ) {
      return;
    }
    window.removeEventListener("message", receiveTrace);
    if (event.data.trace && Array.isArray(event.data.trace.stages)) {
      activeTrace = event.data.trace;
      activeTraceTitle = `Thực thi trực tiếp từ trang trước: ${event.data.title || "VietTrust"}`;
      activeTraceMode = "postmessage";
      activeStageIdx = 0;
      const statusEl = byId("trace-status");
      if (statusEl) statusEl.textContent = "Đã nhận nhật ký thực thi trực tiếp từ lượt phân tích bạn vừa chạy.";
      selectTab("trace");
      renderTraceView();
    }
  }
  window.addEventListener("message", receiveTrace);
  openerWin.postMessage({ type: "viettrust-explore-ready" }, location.origin);
}

/* =========================================================================
   3. PROGRESSIVE 5-LEVEL SYSTEM ARCHITECTURE EXPLORER
   ========================================================================= */
const ARCH_VIEWS = {
  pipeline: {
    viewBox: "0 0 820 306",
    bands: [
      { label: "1. Tiếp nhận và tiền xử lý", x: 16, y: 18 },
      { label: "2. Phân loại, định tuyến và tổng hợp bằng chứng", x: 16, y: 146 },
    ],
    nodes: [
      {
        id: "ui", label: "Giao diện Web", sub: "Trình duyệt người dùng", x: 20, y: 30, w: 224, h: 74, accent: "#2B5075",
        module: "web/index.html, review.html, batch.html, explore.html",
        role: "Tiếp nhận danh sách nhận xét hoặc tệp CSV và hiển thị báo cáo điểm mạnh, điểm yếu gắn nguyên văn câu gốc. Không dùng tài nguyên CDN ngoài và không lưu lịch sử trong trình duyệt.",
        io: "Đầu vào: Văn bản nhận xét hoặc tệp CSV. Đầu ra: Báo cáo phân nhóm, xác suất 4 lớp và độ nhạy từng từ.",
        failure: "Khi mất kết nối hoặc quá thời gian, giao diện thông báo lỗi rõ ràng và giữ nguyên dữ liệu bạn đang nhập.",
      },
      {
        id: "api", label: "Cổng API & An toàn", sub: "Kiểm tra & giới hạn tải", x: 294, y: 30, w: 228, h: 74, accent: "#0E5A4C",
        module: "src/reviewtrust/serving/app.py & schemas.py",
        role: "Kiểm tra chặt cấu trúc đầu vào (từ chối trường lạ), giới hạn kích thước và tần suất yêu cầu, quản lý hàng đợi suy luận và tuyệt đối không ghi nội dung nhận xét vào nhật ký máy chủ.",
        io: "Phục vụ các cổng phân tích sản phẩm, phân tích 1 câu, giải thích độ nhạy từ và phân tích lô CSV.",
        failure: "Dữ liệu sai định dạng trả mã 422; vượt giới hạn tần suất trả mã 429; quá thời gian trả mã 504 để thử lại.",
      },
      {
        id: "pre", label: "Chuẩn hóa & Tách từ", sub: "Tiếng Việt (RDRSegmenter)", x: 572, y: 30, w: 228, h: 74, accent: "#2B5075",
        module: "src/reviewtrust/text/normalize.py & segment.py",
        role: "Chuẩn hóa ký tự tiếng Việt (Unicode NFC, giải mã thực thể HTML), giữ lại dấu câu và emoji có nghĩa, rồi tách từ ghép tiếng Việt (ví dụ: giao_hàng, pin_trâu) trước khi mã hóa.",
        io: "Đầu vào: Chuỗi tối đa 3.000 ký tự. Đầu ra: Văn bản tách từ giới hạn 256 token theo nguyên tắc cắt trọn đơn vị từ.",
        failure: "Câu trống sau chuẩn hóa được báo lỗi dòng trống; câu vượt 256 token được cắt trọn từ và gắn cảnh báo.",
      },
      {
        id: "guard", label: "Bộ lọc spam 4 lớp", sub: "ReviewGuard (M4)", x: 20, y: 186, w: 174, h: 76, accent: "#0E5A4C",
        module: "src/reviewtrust/serving/neural.py (PhoBERT-base, T = 1,212)",
        role: "Phân loại mỗi nhận xét vào 4 nhóm (Bình thường, Quảng cáo, Giao hàng/Shop, Rác) rồi hiệu chỉnh xác suất bằng Temperature Scaling để phần trăm hiển thị sát thực tế.",
        io: "Đầu ra: 4 xác suất đã hiệu chỉnh, tổng xác suất spam và 1 trong 3 trạng thái rõ ràng hoặc chưa rõ.",
        failure: "Nếu gói trọng số sai mã băm SHA-256 lúc khởi động, hệ thống từ chối nhận tải (/readyz trả 503) thay vì chạy sai.",
      },
      {
        id: "route", label: "Phân nhóm định tuyến", sub: "5 nhánh tất định", x: 230, y: 186, w: 170, h: 76, accent: "#C2651C",
        module: "src/reviewtrust/aggregation/routing.py (routing_v1)",
        role: "Bộ quy tắc tất định đưa từng câu vào đúng 1 trong 5 nhóm: Sản phẩm, Dịch vụ/Shop, Cần thận trọng, Chưa rõ ràng hoặc Nghi sai sản phẩm.",
        io: "Nhánh Sản phẩm và Dịch vụ đi tiếp sang trích khía cạnh; nhánh Rác và Chưa rõ ràng dừng sớm.",
        failure: "Mọi nhánh rẽ được khóa kiểm thử tự động để nội dung rác không bao giờ lọt vào bằng chứng sản phẩm.",
      },
      {
        id: "insight", label: "Trích khía cạnh", sub: "ReviewInsight (I2)", x: 438, y: 154, w: 168, h: 70, accent: "#5B3D8A",
        module: "src/reviewtrust/serving/neural.py (30 cặp khía cạnh x sắc thái)",
        role: "Nhận diện 10 khía cạnh x 3 sắc thái (tích cực, trung tính, tiêu cực) và chọn đúng mệnh đề gốc trong câu nhận xét để gạch chân làm bằng chứng.",
        io: "Chỉ chạy trên nhánh Sản phẩm và nhánh Dịch vụ (nhánh Dịch vụ chỉ giữ cặp Dịch vụ & phụ kiện).",
        failure: "Với danh mục sản phẩm ngoài nhóm điện thoại, độ bao phủ khía cạnh có thể giảm nhưng độ chính xác vẫn giữ ổn định.",
      },
      {
        id: "mg", label: "Khớp SP & Tổng hợp", sub: "MatchGate + Ngưỡng ≥ 2", x: 636, y: 186, w: 164, h: 76, accent: "#0E5A4C",
        module: "src/reviewtrust/aggregation/relevance.py & aggregate.py",
        role: "MatchGate kiểm tra độ khớp loại sản phẩm ở chế độ cảnh báo tham khảo (không sửa nhãn spam). Bộ tổng hợp chỉ lập điểm mạnh hoặc điểm yếu khi có từ 2 đánh giá trở lên cùng nêu.",
        io: "Đầu ra: Báo cáo điểm mạnh, điểm yếu gắn câu trích gốc, bảng khía cạnh và mục Dịch vụ tách riêng.",
        failure: "Nếu không có khía cạnh nào đạt tối thiểu 2 người đồng thuận, hệ thống báo rõ thay vì tự viết tóm tắt.",
      },
    ],
    edges: [
      { from: "ui", to: "api", type: "straight" },
      { from: "api", to: "pre", type: "straight" },
      { from: "pre", to: "guard", type: "return" },
      { from: "guard", to: "route", type: "straight" },
      { from: "route", to: "insight", type: "curve-up" },
      { from: "insight", to: "mg", type: "curve-down" },
      { from: "route", to: "mg", type: "under-arc" },
    ],
  },
  deployment: {
    viewBox: "0 0 760 256",
    containerBox: {
      x: 244, y: 16, w: 498, h: 224,
      label: "Một container CPU không trạng thái (Azure Container Apps)",
    },
    nodes: [
      {
        id: "client", label: "Trình duyệt người dùng", sub: "HTTPS, không CDN ngoài", x: 20, y: 92, w: 186, h: 76, accent: "#2B5075",
        module: "Tài sản tĩnh phục vụ trực tiếp (CSP strict 'self')",
        role: "Tải toàn bộ giao diện, phông chữ tiếng Việt tự lưu trữ và mã xử lý trực tiếp từ máy chủ VietTrust, không gọi dịch vụ LLM hay CDN bên thứ ba.",
        io: "Giao tiếp JSON qua HTTPS trên cùng nguồn (same-origin).",
        failure: "Khi mất mạng trong lúc trình diễn, bạn vẫn có thể mở ngay bản ghi sẵn tại tab Luồng xử lý thực tế.",
      },
      {
        id: "aca", label: "Container ứng dụng", sub: "Azure 2 vCPU, 4 GiB RAM", x: 266, y: 92, w: 204, h: 76, accent: "#0E5A4C",
        module: "Dockerfile non-root (FastAPI + Uvicorn + PyTorch CPU + OpenJDK 17)",
        role: "Đóng gói giao diện web, API và hai mô hình M4 + I2 trong một container CPU duy nhất. Bản Azure công khai hiện chạy release-2 (bundle 2377ef1b19bb); giao diện v2 trên nhánh phát triển hiện kiểm thử cục bộ, chưa triển khai lại lên Azure.",
        io: "Kiểm tải lịch sử 5 phút (release-1, 2 người dùng đồng thời, 2 vCPU / 4 GiB): khởi động nguội 26,4 giây; RAM đỉnh 2,70 GiB; báo cáo 50 đánh giá p95 6,7 giây (102 HTTP 200, 23 HTTP 429, 0 lỗi HTTP 5xx hoặc timeout); release-2 đã tái kiểm tải 5 phút riêng trước khi mở công khai.",
        failure: "Chế độ tự ngủ khi nhàn rỗi (minReplicas = 0) khiến lượt đầu tiên cần khoảng 26–28 giây khởi động; chỉ nhận tải sau khi xác minh đủ mã băm SHA-256.",
      },
      {
        id: "bundle", label: "Gói mô hình đóng băng", sub: "Safetensors + Kiểm SHA-256", x: 516, y: 46, w: 208, h: 72, accent: "#0E5A4C",
        module: "models/bundles/release-2-final-20261211",
        role: "Chứa trọng số mô hình lọc spam M4 và trích khía cạnh I2 ở định dạng safetensors an toàn cùng tệp luật MatchGate, nạp trực tiếp từ đĩa cục bộ.",
        io: "Không tải trọng số từ Internet khi khởi động, đảm bảo tái lập nhất quán trên cùng gói mô hình.",
        failure: "Nếu sai lệch dù chỉ 1 byte mã băm SHA-256, cổng /readyz lập tức từ chối phục vụ.",
      },
      {
        id: "stateless", label: "Không lưu dữ liệu", sub: "Stateless, không có DB", x: 516, y: 146, w: 208, h: 72, accent: "#5B3D8A",
        module: "Kiến trúc không trạng thái (không PostgreSQL, không Redis)",
        role: "Không sử dụng cơ sở dữ liệu hay bộ nhớ đệm lưu nội dung nhận xét. Cổng nhập đường dẫn ngoài bị tắt mặc định trên bản công khai để loại bỏ rủi ro SSRF.",
        io: "Nhật ký máy chủ chỉ ghi mã yêu cầu và thời gian xử lý, không ghi nội dung bình luận.",
        failure: "Không lưu văn bản đánh giá hay dữ liệu cá nhân trên máy chủ trong suốt quá trình sử dụng.",
      },
    ],
    edges: [
      { from: "client", to: "aca", type: "straight" },
      { from: "aca", to: "bundle", type: "curve-up" },
      { from: "aca", to: "stateless", type: "curve-down" },
    ],
  },
};

let archView = "pipeline";
let selectedArchNode = "guard";

function makeEditorialCell(indexLabel, title, body, opts = {}) {
  const cell = el("article", opts.highlight ? "editorial-cell editorial-cell--highlight" : "editorial-cell");
  const top = el("div", "editorial-cell-top");
  const idxClass = opts.tone ? `editorial-index editorial-index--${opts.tone}` : "editorial-index";
  top.append(el("span", idxClass, indexLabel));
  if (opts.techTag) {
    top.append(el("span", "editorial-tech-tag", opts.techTag));
  }
  cell.append(top, el("h3", "", title), el("p", "", body));
  return cell;
}

function renderArchLevel(level) {
  for (const btn of document.querySelectorAll("[data-arch-level]")) {
    const stepVal = Number(btn.dataset.archLevel);
    btn.setAttribute("aria-pressed", String(stepVal === level));
    btn.setAttribute("data-state", stepVal < level ? "done" : stepVal === level ? "active" : "upcoming");
  }

  const narrativeHost = byId("arch-level-narrative");
  const interactiveWrap = byId("arch-interactive-wrap");
  const canvasCaption = byId("arch-canvas-caption");
  if (!narrativeHost || !interactiveWrap) return;
  narrativeHost.replaceChildren();

  if (level === 1) {
    interactiveWrap.hidden = true;
    const head = el("div", "arch-narrative-head");
    head.append(
      el("h2", "", "Bài toán: Vì sao người mua khó tin vào bình luận rời rạc?"),
      el("p", "lead", "Khi đọc hàng trăm bình luận trên sàn thương mại điện tử, người mua dễ bị nhiễu bởi nội dung rác, quảng cáo ảo và lời khen giao hàng trộn lẫn vào chất lượng thật của sản phẩm."),
    );
    const grid = el("div", "editorial-grid");
    grid.append(
      makeEditorialCell("01 / VẤN ĐỀ", "Đánh giá rác và quảng cáo lấn át", "Chuỗi emoji nhận xu, lời khen sao chép nguyên mô tả sản phẩm hoặc nội dung lạc đề làm méo mó ấn tượng ban đầu.", { tone: "flag" }),
      makeEditorialCell("02 / VẤN ĐỀ", "Khen giao hàng lẫn vào chất lượng sản phẩm", "Nhiều đánh giá 5 sao chỉ khen tốc độ giao hàng hoặc cách bọc gói nhưng không hề nhắc tới pin, màn hình hay độ bền.", { tone: "warn" }),
      makeEditorialCell("03 / VẤN ĐỀ", "Tóm tắt cảm tính thiếu câu bằng chứng", "Điểm số trung bình hay đoạn tóm tắt tự do không cho người đọc biết nhận định dựa trên câu nhận xét nào và bao nhiêu người đồng tình.", { tone: "context" }),
      makeEditorialCell("04 / GIẢI PHÁP", "Lọc nhiễu và tổng hợp gắn câu gốc", "Nhận từ 1 đến 100 bình luận tiếng Việt, tách riêng rác và dịch vụ, chỉ lập điểm mạnh hoặc điểm yếu khi có ít nhất 2 người cùng nêu kèm câu trích gốc.", { highlight: true }),
    );
    const nav = el("div", "step-footer-nav step-footer-nav--end");
    const nextBtn = el("button", "primary", "Tiếp theo: Năm bước xử lý →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(2));
    nav.append(nextBtn);
    narrativeHost.append(head, grid, nav);
    triggerReveal(narrativeHost);
    return;
  }

  if (level === 2) {
    interactiveWrap.hidden = true;
    const head = el("div", "arch-narrative-head");
    head.append(
      el("h2", "", "Năm bước xử lý độc lập trước khi lập báo cáo"),
      el("p", "lead", "Mỗi khâu đảm nhận một nhiệm vụ rạch ròi theo vai trò thực tế, tên kỹ thuật của thành phần được ghi gọn ở góc phải."),
    );
    const grid = el("div", "editorial-grid editorial-grid--five");
    grid.append(
      makeEditorialCell("BƯỚC 01", "Chuẩn hóa và tách từ tiếng Việt", "Làm sạch ký tự lỗi, giữ nguyên dấu câu và emoji có nghĩa, rồi ghép cụm từ tiếng Việt như «giao_hàng», «màn_hình».", { tone: "service", techTag: "RDRSegmenter" }),
      makeEditorialCell("BƯỚC 02", "Lọc nội dung nhiễu theo 4 nhóm", "Tính xác suất đã hiệu chỉnh cho 4 nhóm: Bình thường, Quảng cáo, Giao hàng/Shop và Không phải đánh giá.", { tone: "flag", techTag: "ReviewGuard M4" }),
      makeEditorialCell("BƯỚC 03", "Phân nhóm rẽ nhánh có kiểm soát", "Đưa nhận xét sản phẩm vào tổng hợp, tách riêng khen chê giao hàng sang mục Dịch vụ và chặn sớm câu rác hoặc chưa rõ ràng.", { tone: "warn", techTag: "routing_v1" }),
      makeEditorialCell("BƯỚC 04", "Trích khía cạnh và kiểm tra khớp sản phẩm", "Tìm điểm khen chê theo 10 khía cạnh, trích nguyên văn mệnh đề và gắn cờ cảnh báo tham khảo nếu câu có vẻ nói về sản phẩm khác.", { tone: "context", techTag: "ReviewInsight I2 + MatchGate" }),
      makeEditorialCell("BƯỚC 05", "Tổng hợp báo cáo đạt ngưỡng đồng thuận", "Chỉ hiển thị điểm mạnh hoặc điểm yếu khi có ít nhất 2 đánh giá sản phẩm cùng nêu, kèm đoạn trích gốc được gạch chân.", { highlight: true, techTag: "aggregate_v1 (m_min = 2)" }),
    );
    const nav = el("div", "step-footer-nav");
    const prevBtn = el("button", "", "← Quay lại: Bài toán");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(1));
    const nextBtn = el("button", "primary", "Tiếp theo: Sơ đồ luồng dữ liệu →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(3));
    nav.append(prevBtn, nextBtn);
    narrativeHost.append(head, grid, nav);
    triggerReveal(narrativeHost);
    return;
  }

  if (level === 4) {
    interactiveWrap.hidden = true;
    const head = el("div", "arch-narrative-head");
    head.append(
      el("h2", "", "Mô hình học máy và quy tắc tất định cốt lõi"),
      el("p", "lead", "VietTrust kết hợp hai mô hình ngôn ngữ tiếng Việt gọn nhẹ với các quy tắc tất định để chạy ổn định trên CPU, tái lập hoàn toàn và không phụ thuộc API ngoài."),
    );
    const grid = el("div", "editorial-grid");
    grid.append(
      makeEditorialCell("01 / LỌC SPAM", "Hiệu chỉnh độ tin cậy mà không làm đổi nhãn", "Bộ lọc spam triển khai dùng đầu phân loại 768 → 256 → 4 lớp trên nền PhoBERT-base, rồi chia điểm thô cho nhiệt độ T = 1,212 để giảm 68,7% sai số độ tin cậy (ECE) mà giữ nguyên 100% nhãn dự đoán.", { highlight: true, techTag: "M4 (PhoBERT-base)" }),
      makeEditorialCell("02 / KHÍA CẠNH", "Phân loại đa nhãn và chọn nguyên văn câu gốc", "Mô hình trích khía cạnh dự đoán đồng thời 30 cặp (10 khía cạnh x 3 sắc thái) với ngưỡng 0,50, sau đó chấm điểm từng mệnh đề con theo điểm thô để chọn đúng đoạn bằng chứng (độ trúng 90,43%).", { tone: "context", techTag: "I2 (30 nhãn)" }),
      makeEditorialCell("03 / QUY TẮC", "Cảnh báo tham khảo và ngưỡng đồng thuận tối thiểu 2", "MatchGate đối chiếu loại sản phẩm ở chế độ cảnh báo tham khảo và không bao giờ sửa nhãn spam. Bộ tổng hợp cấm tạo nhận định từ một bình luận đơn lẻ.", { tone: "service", techTag: "MatchGate + m_min = 2" }),
      makeEditorialCell("04 / ĐỐI CHỨNG", "Vì sao chưa triển khai mô hình đọc kèm mô tả?", "Trên nhóm sản phẩm chưa từng thấy (gcv3_product), mô hình đọc kèm mô tả (M5) chỉ chênh +0,30 điểm phần trăm so với M4 với khoảng tin cậy 95% chứa 0 (p = 0,673). Do chưa đủ bằng chứng cải thiện tổng quát hóa, hệ thống giữ M4 gọn nhẹ cho triển khai.", { tone: "warn", techTag: "Đối chứng M5" }),
    );
    const nav = el("div", "step-footer-nav");
    const prevBtn = el("button", "", "← Quay lại: Luồng dữ liệu");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(3));
    const nextBtn = el("button", "primary", "Tiếp theo: Kiến trúc triển khai →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(5));
    nav.append(prevBtn, nextBtn);
    narrativeHost.append(head, grid, nav);
    triggerReveal(narrativeHost);
    return;
  }

  // Levels 3 and 5: Interactive Architecture SVG Canvas
  archView = level === 5 ? "deployment" : "pipeline";
  selectedArchNode = level === 5 ? "aca" : "guard";
  const head = el("div", "arch-narrative-head");
  head.append(
    el("h2", "", level === 3 ? "Sơ đồ luồng dữ liệu tương tác" : "Kiến trúc triển khai container thực tế"),
    el(
      "p",
      "lead",
      level === 3
        ? "Bấm vào từng khối để xem vai trò, dữ liệu vào ra, điều kiện dừng và mở trực tiếp bước tương ứng trong Luồng xử lý."
        : "Toàn bộ hệ thống chạy trong một container CPU không trạng thái (2 vCPU, 4 GiB RAM), nạp gói mô hình đóng băng từ đĩa cục bộ sau khi xác minh SHA-256.",
    ),
  );
  narrativeHost.append(head);
  if (canvasCaption) {
    canvasCaption.textContent = level === 3
      ? "Sơ đồ phản ánh đúng mã nguồn đang chạy, không thêm dịch vụ trung gian ảo."
      : "Không có cơ sở dữ liệu ngoài hay lời gọi LLM bên thứ ba.";
  }
  interactiveWrap.hidden = false;
  renderArchitecture();
  triggerReveal(interactiveWrap);
}

function buildArchEdgePath(u, v, type) {
  if (type === "return") {
    const startX = u.x + u.w / 2;
    const startY = u.y + u.h;
    const endX = v.x + v.w / 2;
    const endY = v.y;
    const midY = 128;
    const r = 10;
    return `M ${startX} ${startY} L ${startX} ${midY - r} Q ${startX} ${midY} ${startX - r} ${midY} L ${endX + r} ${midY} Q ${endX} ${midY} ${endX} ${midY + r} L ${endX} ${endY - 5}`;
  }
  if (type === "under-arc") {
    const x1 = u.x + u.w;
    const y1 = u.y + u.h - 16;
    const x2 = v.x - 5;
    const y2 = v.y + u.h - 16;
    return `M ${x1} ${y1} C ${x1 + 65} ${y1 + 26}, ${x2 - 65} ${y2 + 26}, ${x2} ${y2}`;
  }
  const x1 = u.x + u.w;
  const y1 = u.y + u.h / 2;
  const x2 = v.x - 5;
  const y2 = v.y + v.h / 2;
  if (Math.abs(y1 - y2) < 4) {
    return `M ${x1} ${y1} L ${x2} ${y2}`;
  }
  const midX = (x1 + x2) / 2;
  return `M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`;
}

function renderArchitecture() {
  const host = byId("arch-svg-host");
  const inspector = byId("arch-inspector");
  if (!host || !inspector) return;
  const view = ARCH_VIEWS[archView];
  if (!view.nodes.some((n) => n.id === selectedArchNode)) selectedArchNode = view.nodes[0].id;

  const connected = new Set([selectedArchNode]);
  for (const edge of view.edges) {
    if (edge.from === selectedArchNode) connected.add(edge.to);
    if (edge.to === selectedArchNode) connected.add(edge.from);
  }

  const svg = svgEl("svg", {
    viewBox: view.viewBox,
    role: "img",
    "aria-label": archView === "pipeline" ? "Sơ đồ luồng dữ liệu VietTrust" : "Sơ đồ triển khai container VietTrust",
  });

  const defs = svgEl("defs");
  const mkNorm = svgEl("marker", {
    id: "arch-arrow", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6.5, markerHeight: 6.5, orient: "auto",
  });
  mkNorm.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#8C8577" }));
  const mkHi = svgEl("marker", {
    id: "arch-arrow-hi", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto",
  });
  mkHi.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#0E5A4C" }));
  defs.append(mkNorm, mkHi);
  svg.append(defs);

  if (view.bands) {
    for (const band of view.bands) {
      svg.append(svgEl("text", {
        x: band.x,
        y: band.y,
        "font-family": "Plus Jakarta Sans, Inter, sans-serif",
        "font-size": 10.5,
        "font-weight": 700,
        fill: "#646E6B",
        "letter-spacing": "0.04em",
      }, band.label.toUpperCase()));
    }
  }

  if (view.containerBox) {
    const b = view.containerBox;
    svg.append(svgEl("rect", {
      x: b.x,
      y: b.y,
      width: b.w,
      height: b.h,
      rx: 14,
      fill: "#F4F0E7",
      stroke: "#C9C0B0",
      "stroke-width": 1.3,
      "stroke-dasharray": "6 4",
    }));
    svg.append(svgEl("text", {
      x: b.x + 14,
      y: b.y + 20,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 10.5,
      "font-weight": 700,
      fill: "#56605D",
    }, b.label));
  }

  const byIdNode = new Map(view.nodes.map((n) => [n.id, n]));
  for (const edge of view.edges) {
    const u = byIdNode.get(edge.from);
    const v = byIdNode.get(edge.to);
    if (!u || !v) continue;
    const isHi = edge.from === selectedArchNode || edge.to === selectedArchNode;
    svg.append(svgEl("path", {
      d: buildArchEdgePath(u, v, edge.type),
      fill: "none",
      stroke: isHi ? "#0E5A4C" : "#ABA395",
      "stroke-width": isHi ? 2.2 : 1.5,
      class: isHi ? "flow-animated" : undefined,
      "marker-end": isHi ? "url(#arch-arrow-hi)" : "url(#arch-arrow)",
      opacity: isHi ? 1 : 0.72,
    }));
  }

  for (const n of view.nodes) {
    const isSel = n.id === selectedArchNode;
    const g = svgEl("g", {
      class: `arch-node${isSel ? " is-selected" : connected.has(n.id) ? "" : " is-dimmed"}`,
      tabindex: "0",
      role: "button",
      "aria-pressed": String(isSel),
      "aria-label": `${n.label}: ${n.sub}`,
    });
    const activate = () => {
      selectedArchNode = n.id;
      renderArchitecture();
    };
    g.addEventListener("click", activate);
    g.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        activate();
      }
    });

    g.append(svgEl("rect", {
      class: "arch-node-box",
      x: n.x,
      y: n.y,
      width: n.w,
      height: n.h,
      rx: 10,
      fill: isSel ? "#E6F3EF" : "#FFFFFF",
      stroke: isSel ? "#0E5A4C" : "#D6CFC1",
      "stroke-width": isSel ? 2.2 : 1.3,
    }));
    g.append(svgEl("rect", {
      x: n.x + 1,
      y: n.y + 1,
      width: n.w - 2,
      height: 3.5,
      rx: 2,
      fill: isSel ? "#0E5A4C" : n.accent,
    }));
    g.append(svgEl("text", {
      x: n.x + n.w / 2,
      y: n.y + Math.round(n.h * 0.44),
      "text-anchor": "middle",
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 13.2,
      "font-weight": 700,
      fill: "#181B1A",
    }, n.label));
    g.append(svgEl("text", {
      x: n.x + n.w / 2,
      y: n.y + Math.round(n.h * 0.72),
      "text-anchor": "middle",
      "font-family": "Inter, sans-serif",
      "font-size": 11.2,
      "font-weight": 500,
      fill: "#56605D",
    }, n.sub));
    svg.append(g);
  }
  host.replaceChildren(svg);

  const cur = byIdNode.get(selectedArchNode);
  inspector.replaceChildren();
  if (!cur) return;

  const h = el("h3", "arch-inspector-title", cur.label);
  const sub = el("p", "arch-inspector-sub", cur.sub);
  const dl = el("dl", "inspector-dl");
  for (const [k, v] of [
    ["Vai trò chính", cur.role],
    ["Đầu vào và đầu ra", cur.io],
    ["Điều kiện chạy và giới hạn", cur.failure],
  ]) {
    dl.append(el("dt", "", k), el("dd", "", v));
  }

  const tech = el("details", "explore-tech-details");
  tech.append(el("summary", "", "Thông tin mô-đun kỹ thuật"), el("p", "hint mono", cur.module));

  const jumpBtn = el("button", "primary primary-full", "Xem bước này trong Luồng xử lý →");
  jumpBtn.type = "button";
  jumpBtn.addEventListener("click", () => {
    const stages = activeTrace?.stages || [];
    const targetStageIdMap = {
      ui: "validation",
      api: "validation",
      pre: "preprocessing",
      guard: "guard_inference",
      route: "routing",
      insight: "insight",
      mg: "matchgate",
      client: "validation",
      aca: "validation",
      bundle: "guard_inference",
      stateless: "validation",
    };
    const targetId = targetStageIdMap[cur.id] || "validation";
    const foundIdx = stages.findIndex((s) => s.id === targetId);
    activeStageIdx = foundIdx >= 0 ? foundIdx : 0;
    selectTab("trace");
    renderTraceView();
  });

  const navRow = el("div", "step-footer-nav");
  if (archView === "pipeline") {
    const prevBtn = el("button", "", "← Năm bước");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(2));
    const nextBtn = el("button", "", "Mô hình & Quy tắc →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(4));
    navRow.append(prevBtn, nextBtn);
  } else {
    const prevBtn = el("button", "", "← Mô hình & Quy tắc");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(4));
    navRow.append(prevBtn);
  }

  inspector.append(h, sub, dl, tech, jumpBtn, navRow);
}

for (const btn of document.querySelectorAll("[data-arch-level]")) {
  btn.addEventListener("click", () => {
    renderArchLevel(Number(btn.dataset.archLevel));
  });
}

/* =========================================================================
   4. ALGORITHM PLAYGROUND (BROWSER EDUCATIONAL SIMULATIONS - sim-math.mjs)
   ========================================================================= */
let simLogits = [1.6, 0.25, 0.55, 0.35];

const SIM_LABEL_SHORT = {
  "NO-SPAM": "Bình thường",
  "SPAM-1": "Quảng cáo",
  "SPAM-2": "Giao hàng",
  "SPAM-3": "Rác",
};

const STATE_LABEL_VI = {
  NO_SPAM_TOP: "Bình thường rõ (NO_SPAM_TOP)",
  MIXED_EVIDENCE: "Chưa rõ ràng (MIXED_EVIDENCE)",
  SPAM_TOP: "Nghiêng về spam (SPAM_TOP)",
};

function updateTempSim() {
  const slider = byId("sim-temp-range");
  const valEl = byId("sim-temp-val");
  const barsHost = byId("sim-temp-bars");
  const sumEl = byId("sim-temp-summary");
  if (!slider || !barsHost) return;

  const T = Number(slider.value);
  if (valEl) valEl.textContent = fmtVi(T, 3);
  const raw = softmaxWithTemp(simLogits, 1.0);
  const cal = softmaxWithTemp(simLogits, T);

  barsHost.replaceChildren();
  LABELS.forEach((lbl, i) => {
    const row = el("div", "sim-bar-row");
    const name = el("span", "sim-bar-label", SIM_LABEL_SHORT[lbl] || lbl);
    const prog = document.createElement("progress");
    prog.max = 1;
    prog.value = cal.probs[i];
    prog.dataset.label = lbl;
    prog.setAttribute("aria-label", `${SIM_LABEL_SHORT[lbl] || lbl}: ${fmtVi(cal.probs[i] * 100)}%`);
    const pct = el("strong", "num-display sim-bar-pct", `${fmtVi(cal.probs[i] * 100)}%`);
    row.append(name, prog, pct);
    barsHost.append(row);
  });

  renderTempCurveSvg(T, cal.probs[0], cal.decisionState);

  if (sumEl) {
    const switched = raw.decisionState !== cal.decisionState;
    const explainState = cal.decisionState === "MIXED_EVIDENCE"
      ? "Do P(Bình thường) đã hạ xuống dưới 50%, định tuyến kích hoạt nhánh Chưa rõ ràng để giữ thận trọng."
      : "P(Bình thường) vẫn vượt ngưỡng 50% nên giữ trạng thái rõ ràng.";
    sumEl.textContent = `Nhãn đứng đầu (argmax): ${raw.label} → ${cal.label} (bất biến với mọi T > 0). `
      + `Tổng P(spam): ${fmtVi(raw.q * 100)}% → ${fmtVi(cal.q * 100)}%. `
      + `Trạng thái: ${STATE_LABEL_VI[cal.decisionState]}${switched ? " (vừa đổi trạng thái khi qua biên 50%). " : ". "}`
      + explainState;
  }
}

function renderTempCurveSvg(currentT, currentPno, currentState) {
  const host = byId("sim-temp-curve-host");
  if (!host) return;

  const W = 420;
  const H = 166;
  const padL = 44;
  const padR = 16;
  const padT = 26;
  const padB = 30;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const tMin = 0.4;
  const tMax = 2.8;
  const xOf = (t) => padL + ((t - tMin) / (tMax - tMin)) * plotW;
  const yOf = (p) => padT + (1 - p) * plotH;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": "Đồ thị xác suất Bình thường theo nhiệt độ T và vùng Chưa rõ ràng dưới 50%",
  });

  // Uncertainty zone band: 0.25 <= P(NO-SPAM) < 0.50
  svg.append(svgEl("rect", {
    x: padL,
    y: yOf(0.5),
    width: plotW,
    height: yOf(0.25) - yOf(0.5),
    fill: "#FDF3E6",
  }));

  // Horizontal subtle gridlines
  for (const pGrid of [0.25, 0.75, 1.0]) {
    svg.append(svgEl("line", {
      x1: padL, y1: yOf(pGrid), x2: padL + plotW, y2: yOf(pGrid), stroke: "#ECE7DC", "stroke-width": 1,
    }));
  }

  // Axes
  svg.append(svgEl("line", { x1: padL, y1: padT, x2: padL, y2: padT + plotH, stroke: "#B5AD9E", "stroke-width": 1.2 }));
  svg.append(svgEl("line", { x1: padL, y1: padT + plotH, x2: padL + plotW, y2: padT + plotH, stroke: "#B5AD9E", "stroke-width": 1.2 }));

  // Reference vertical lines: T = 1.0 and T = 1.212 (M4 production)
  svg.append(svgEl("line", {
    x1: xOf(1.0), y1: padT, x2: xOf(1.0), y2: padT + plotH, stroke: "#D2CBBF", "stroke-width": 1.1, "stroke-dasharray": "3 3",
  }));
  svg.append(svgEl("line", {
    x1: xOf(1.212), y1: padT, x2: xOf(1.212), y2: padT + plotH, stroke: "#B0D6C9", "stroke-width": 1.1, "stroke-dasharray": "2 2",
  }));

  // 50% uncertainty boundary line
  svg.append(svgEl("line", {
    x1: padL, y1: yOf(0.5), x2: padL + plotW, y2: yOf(0.5), stroke: "#C2651C", "stroke-width": 1.6, "stroke-dasharray": "5 3",
  }));
  svg.append(svgEl("text", {
    x: padL + plotW - 4,
    y: yOf(0.5) - 5,
    "text-anchor": "end",
    "font-family": "Plus Jakarta Sans, Inter, sans-serif",
    "font-size": 10.5,
    "font-weight": 700,
    fill: "#944610",
  }, "Vùng Chưa rõ ràng: P(Bình thường) < 50%"));

  // Curve
  const pts = [];
  for (let i = 0; i <= 48; i += 1) {
    const t = tMin + (i / 48) * (tMax - tMin);
    const pNo = softmaxWithTemp(simLogits, t).probs[0];
    pts.push(`${i === 0 ? "M" : "L"} ${xOf(t).toFixed(1)} ${yOf(pNo).toFixed(1)}`);
  }
  svg.append(svgEl("path", {
    d: pts.join(" "),
    fill: "none",
    stroke: "#0E5A4C",
    "stroke-width": 2.4,
    "stroke-linecap": "round",
  }));

  // Vertical guide to current T + marker dot
  const cx = xOf(currentT);
  const cy = yOf(currentPno);
  const dotColor = currentState === "MIXED_EVIDENCE" ? "#C2651C" : currentState === "NO_SPAM_TOP" ? "#0E5A4C" : "#B83A4B";
  svg.append(svgEl("line", {
    x1: cx, y1: cy, x2: cx, y2: padT + plotH, stroke: dotColor, "stroke-width": 1.2, "stroke-dasharray": "2 2",
  }));
  svg.append(svgEl("circle", {
    cx, cy, r: 5.5, fill: dotColor, stroke: "#FFFFFF", "stroke-width": 2,
  }));

  // Axis ticks
  for (const pTick of [0, 0.5, 1]) {
    svg.append(svgEl("text", {
      x: padL - 7, y: yOf(pTick) + 3.5, "text-anchor": "end", "font-family": "JetBrains Mono, monospace", "font-size": 10.5, fill: "#56605D",
    }, `${Math.round(pTick * 100)}%`));
  }
  for (const tTick of [0.5, 1.0, 1.5, 2.0, 2.5]) {
    svg.append(svgEl("text", {
      x: xOf(tTick), y: padT + plotH + 17, "text-anchor": "middle", "font-family": "JetBrains Mono, monospace", "font-size": 10.5, fill: "#56605D",
    }, `T=${fmtVi(tTick, 1)}`));
  }

  // Top readout
  svg.append(svgEl("text", {
    x: padL,
    y: 14,
    "font-family": "Plus Jakarta Sans, Inter, sans-serif",
    "font-size": 11.5,
    "font-weight": 700,
    fill: dotColor,
  }, `Tại T = ${fmtVi(currentT, 3)}: P(Bình thường) = ${fmtVi(currentPno * 100)}%`));

  host.replaceChildren(svg);
}

function setTempPresetActive(activeId) {
  for (const id of ["sim-t-borderline", "sim-t-confident"]) {
    const btn = byId(id);
    if (btn) btn.classList.toggle("is-preset-active", id === activeId);
  }
}

byId("sim-temp-range")?.addEventListener("input", updateTempSim);
byId("sim-t-borderline")?.addEventListener("click", () => {
  simLogits = [1.6, 0.25, 0.55, 0.35];
  setTempPresetActive("sim-t-borderline");
  updateTempSim();
});
byId("sim-t-confident")?.addEventListener("click", () => {
  simLogits = [3.2, -0.8, -0.4, -1.1];
  setTempPresetActive("sim-t-confident");
  updateTempSim();
});
byId("sim-t-reset")?.addEventListener("click", () => {
  const s = byId("sim-temp-range");
  if (s) s.value = "1.212";
  updateTempSim();
});

function updatePreprocessSim() {
  const rawEl = byId("sim-raw-text");
  const descEl = byId("sim-desc-text");
  const normOut = byId("sim-norm-out");
  const copyBar = byId("sim-copy-bar");
  const copyPct = byId("sim-copy-pct");
  const jEl = byId("sim-win-j");
  const jVal = byId("sim-win-j-val");
  const winOut = byId("sim-win-out");
  if (!rawEl || !descEl || !normOut || !jEl) return;

  const norm = projectLightV2(rawEl.value);
  const codePointCount = Array.from(norm).length;
  const copy = copyContainment5Gram(rawEl.value, descEl.value);
  normOut.textContent = `Chuỗi sau project_light_v2 (${codePointCount} ký tự Unicode): "${norm}"`;
  if (copyBar) copyBar.value = copy;
  if (copyPct) copyPct.textContent = `${fmtVi(copy * 100)}%`;

  const J = Number(jEl.value);
  if (jVal) jVal.textContent = String(J);
  const indices = selectDescriptionWindows(J, 4);
  const cov = Math.min(J, 4) / J;
  if (winOut) {
    winOut.textContent = `Chỉ số cửa sổ chọn (tối đa 4 trên ${J}): [${indices.join(", ")}], bao phủ ${fmtVi(cov * 100)}% số đoạn mô tả.`;
  }
  renderWindowStripSvg(J, indices);
}

function renderWindowStripSvg(J, selected) {
  const host = byId("sim-win-strip-host");
  if (!host) return;
  const selSet = new Set(selected);
  const W = 420;
  const H = 68;
  const pad = 8;
  const gap = 5;
  const boxW = (W - pad * 2 - (J - 1) * gap) / J;
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": `Minh họa chọn ${selected.length} trên ${J} đoạn mô tả`,
  });
  for (let i = 0; i < J; i += 1) {
    const x = pad + i * (boxW + gap);
    const isSel = selSet.has(i);
    svg.append(svgEl("rect", {
      x,
      y: 12,
      width: boxW,
      height: 36,
      rx: 7,
      fill: isSel ? "#0E5A4C" : "#EFEBE1",
      stroke: isSel ? "#0A463B" : "#C9C0B0",
      "stroke-width": isSel ? 1.5 : 1,
      "stroke-dasharray": isSel ? undefined : "3 2",
    }));
    svg.append(svgEl("text", {
      x: x + boxW / 2,
      y: 34,
      "text-anchor": "middle",
      "font-family": "JetBrains Mono, monospace",
      "font-size": J > 9 ? 10 : 11.5,
      "font-weight": 700,
      fill: isSel ? "#FFFFFF" : "#56605D",
    }, `W${i}`));
    if (isSel) {
      svg.append(svgEl("circle", {
        cx: x + boxW / 2,
        cy: 56,
        r: 2.5,
        fill: "#0E5A4C",
      }));
    }
  }
  host.replaceChildren(svg);
}

byId("sim-raw-text")?.addEventListener("input", updatePreprocessSim);
byId("sim-desc-text")?.addEventListener("input", updatePreprocessSim);
byId("sim-win-j")?.addEventListener("input", updatePreprocessSim);

function renderConsensusBarSvg(pos, neg, mMin = 2) {
  const host = byId("sim-agg-viz-host");
  if (!host) return;

  const W = 420;
  const H = 128;
  const padL = 74;
  const padR = 54;
  const padT = 26;
  const plotW = W - padL - padR;
  const maxVal = 10;
  const xOf = (v) => padL + (Math.max(0, Math.min(maxVal, v)) / maxVal) * plotW;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": `So sánh ${pos} lượt khen và ${neg} lượt chê với ngưỡng đồng thuận tối thiểu ${mMin}`,
  });

  // Below-threshold shaded band [0, mMin]
  svg.append(svgEl("rect", {
    x: xOf(0),
    y: padT,
    width: xOf(mMin) - xOf(0),
    height: 70,
    fill: "#EFEBE1",
    opacity: 0.72,
  }));

  // Grid ticks
  for (const tick of [0, 2, 4, 6, 8, 10]) {
    const tx = xOf(tick);
    svg.append(svgEl("line", {
      x1: tx,
      y1: padT,
      x2: tx,
      y2: padT + 70,
      stroke: tick === mMin ? "#944610" : "#E2DCD0",
      "stroke-width": tick === mMin ? 1.8 : 1,
      "stroke-dasharray": tick === mMin ? "4 3" : undefined,
    }));
    svg.append(svgEl("text", {
      x: tx,
      y: padT + 86,
      "text-anchor": "middle",
      "font-family": "JetBrains Mono, monospace",
      "font-size": 10,
      "font-weight": tick === mMin ? 700 : 500,
      fill: tick === mMin ? "#944610" : "#56605D",
    }, String(tick)));
  }

  // Consensus threshold label
  svg.append(svgEl("text", {
    x: xOf(mMin) + 4,
    y: 16,
    "font-family": "Plus Jakarta Sans, Inter, sans-serif",
    "font-size": 10.5,
    "font-weight": 700,
    fill: "#944610",
  }, `Ngưỡng đồng thuận m_min = ${mMin}`));

  // Rows: Khen (pos) and Chê (neg) with exact proportional width (zero artificial min floor)
  const rows = [
    { label: "Khen", val: pos, y: padT + 12, activeColor: "#0E5A4C" },
    { label: "Chê", val: neg, y: padT + 44, activeColor: "#B83A4B" },
  ];

  for (const r of rows) {
    const reached = r.val >= mMin;
    const barFill = reached ? r.activeColor : "#A8A194";
    const barWidth = xOf(r.val) - xOf(0);
    svg.append(svgEl("text", {
      x: padL - 10,
      y: r.y + 13,
      "text-anchor": "end",
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 11.5,
      "font-weight": 700,
      fill: reached ? r.activeColor : "#56605D",
    }, r.label));

    svg.append(svgEl("rect", {
      x: xOf(0),
      y: r.y,
      width: plotW,
      height: 18,
      rx: 4,
      fill: "#F4F0E7",
      stroke: "#E2DCD0",
      "stroke-width": 0.8,
    }));

    if (barWidth > 0) {
      svg.append(svgEl("rect", {
        x: xOf(0),
        y: r.y,
        width: barWidth,
        height: 18,
        rx: 4,
        fill: barFill,
      }));
    }

    svg.append(svgEl("text", {
      x: xOf(maxVal) + 8,
      y: r.y + 13,
      "font-family": "JetBrains Mono, monospace",
      "font-size": 11,
      "font-weight": 700,
      fill: reached ? r.activeColor : "#56605D",
    }, `${r.val}/${mMin}`));
  }

  host.replaceChildren(svg);
}

function updateRouteAndAggSim() {
  const caseSel = byId("sim-route-case");
  const mgSel = byId("sim-mg-status");
  const modeSel = byId("sim-mg-mode");
  const routeOut = byId("sim-route-out");
  const posEl = byId("sim-pos-count");
  const negEl = byId("sim-neg-count");
  const aggOut = byId("sim-agg-out");
  const aggBadges = byId("sim-agg-badges");
  if (!caseSel || !mgSel || !modeSel || !routeOut) return;

  const presets = {
    product: [0.89, 0.03, 0.05, 0.03],
    mixed: [0.46, 0.14, 0.24, 0.16],
    service: [0.12, 0.04, 0.79, 0.05],
    flagged: [0.05, 0.06, 0.03, 0.86],
  };
  const r = routeReviewV1(presets[caseSel.value], mgSel.value, modeSel.value);
  const nextStep = r.bucket === "product"
    ? "Đi tiếp sang Trích khía cạnh và tổng hợp sản phẩm"
    : r.bucket === "context_mismatch"
      ? "Tách sang nhóm nghi sai sản phẩm (chế độ active)"
      : r.bucket === "service"
        ? "Tách riêng sang mục Dịch vụ và người bán"
        : "Dừng sớm (không đưa vào bằng chứng sản phẩm)";
  routeOut.textContent = `Nhãn lọc spam: ${r.label} (MatchGate không bao giờ đổi nhãn spam). Nhóm định tuyến: ${r.bucket} → ${nextStep}.`;

  if (posEl && negEl && aggOut) {
    const pos = Number(posEl.value);
    const neg = Number(negEl.value);
    const posVal = byId("sim-pos-val");
    const negVal = byId("sim-neg-val");
    if (posVal) posVal.textContent = String(pos);
    if (negVal) negVal.textContent = String(neg);

    const agg = evaluateClaimSupport(pos, neg, 2);
    renderConsensusBarSvg(pos, neg, 2);

    if (aggBadges) {
      aggBadges.replaceChildren();
      aggBadges.append(
        el("span", agg.strengths ? "badge badge-actual" : "badge badge-skipped", agg.strengths ? "Điểm mạnh: Kích hoạt" : "Điểm mạnh: Chưa đủ (< 2)"),
        el("span", agg.weaknesses ? "badge badge-warn" : "badge badge-skipped", agg.weaknesses ? "Điểm yếu: Kích hoạt" : "Điểm yếu: Chưa đủ (< 2)"),
      );
      if (agg.mixed) {
        aggBadges.append(el("span", "badge badge-sim", "Ý kiến trái chiều"));
      }
      if (agg.lowSupport) {
        aggBadges.append(el("span", "badge badge-recorded", "Ít dữ liệu (< 5 đánh giá)"));
      }
    }

    const parts = [];
    parts.push(agg.strengths ? `Đủ lập Điểm mạnh (${pos} ≥ 2)` : `Chưa đủ lập Điểm mạnh (${pos} < 2)`);
    parts.push(agg.weaknesses ? `Đủ lập Điểm yếu (${neg} ≥ 2)` : `Chưa đủ lập Điểm yếu (${neg} < 2)`);
    if (agg.mixed) parts.push("Gắn cảnh báo Ý kiến trái chiều");
    if (agg.lowSupport) parts.push("Gắn lưu ý Ít dữ liệu (< 5 đánh giá)");
    aggOut.textContent = `${parts.join(". ")}.`;
  }
}

for (const id of ["sim-route-case", "sim-mg-status", "sim-mg-mode", "sim-pos-count", "sim-neg-count"]) {
  byId(id)?.addEventListener("input", updateRouteAndAggSim);
  byId(id)?.addEventListener("change", updateRouteAndAggSim);
}

function selectPlaygroundStep(stepNum, animate = true) {
  const num = String(stepNum);
  for (const btn of document.querySelectorAll("[data-pg-step]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.pgStep === num));
  }
  for (const panel of document.querySelectorAll("[data-pg-panel]")) {
    const isMatch = panel.dataset.pgPanel === num;
    panel.hidden = !isMatch;
    if (isMatch && animate) triggerReveal(panel);
  }
}

for (const btn of document.querySelectorAll("[data-pg-step]")) {
  btn.addEventListener("click", () => selectPlaygroundStep(btn.dataset.pgStep));
}
for (const btn of document.querySelectorAll("[data-pg-jump]")) {
  btn.addEventListener("click", () => selectPlaygroundStep(btn.dataset.pgJump));
}

// Initial render
const initialHash = globalThis.location?.hash?.replace(/^#/, "") || "";
if (TABS.includes(initialHash) && !openerWin) {
  selectTab(initialHash, false, false);
}
renderArchLevel(1);
renderTraceView();
selectPlaygroundStep(1, false);
updateTempSim();
updatePreprocessSim();
updateRouteAndAggSim();
