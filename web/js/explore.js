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

const byId = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";

function svgEl(tag, attrs = {}, text = null) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) el.setAttribute(k, String(v));
  }
  if (text !== null) el.textContent = text;
  return el;
}

function el(tag, className = "", text = null) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== null) node.textContent = text;
  return node;
}

/* =========================================================================
   1. TAB NAVIGATION (WAI-ARIA Tabs Pattern with roving tabindex + arrows)
   ========================================================================= */
const tabs = ["arch", "trace", "playground", "explain"];
function selectTab(active, moveFocus = false) {
  for (const name of tabs) {
    const btn = byId(`tab-${name}`);
    const panel = byId(`panel-${name}`);
    const isSel = name === active;
    if (btn) {
      btn.setAttribute("aria-selected", String(isSel));
      btn.tabIndex = isSel ? 0 : -1;
      if (isSel && moveFocus) btn.focus();
    }
    if (panel) panel.hidden = !isSel;
  }
}
tabs.forEach((name, idx) => {
  const btn = byId(`tab-${name}`);
  if (!btn) return;
  btn.addEventListener("click", () => selectTab(name));
  btn.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowRight") {
      ev.preventDefault();
      selectTab(tabs[(idx + 1) % tabs.length], true);
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      selectTab(tabs[(idx - 1 + tabs.length) % tabs.length], true);
    } else if (ev.key === "Home") {
      ev.preventDefault();
      selectTab(tabs[0], true);
    } else if (ev.key === "End") {
      ev.preventDefault();
      selectTab(tabs[tabs.length - 1], true);
    }
  });
});

/* =========================================================================
   2. EXECUTION TRACE EXPLORER (ACTUAL vs RECORDED, ZERO LABEL TRUNCATION)
   ========================================================================= */
let activeTrace = RECORDED_DEMO.recordedProductReport.trace;
let activeTraceTitle = `Bản chạy ghi sẵn - ${RECORDED_DEMO.demoProductPayload.product.name}`;
let activeStageIdx = 0;
let playTimer = null;

function stopPlayback() {
  if (playTimer !== null) {
    window.clearInterval(playTimer);
    playTimer = null;
  }
  const playBtn = byId("trace-play");
  if (playBtn) playBtn.textContent = "▶ Phát từng bước";
}

function splitStageLabel(stage) {
  const idMap = {
    validation: ["Kiểm tra đầu vào", "& giới hạn an toàn"],
    target_detection: ["Nhận diện loại SP", "(chạy 1 lần)"],
    preprocessing: ["Tiền xử lý /", "Kiểm tra độ dài"],
    guard_inference: ["Lọc spam 4 lớp", "ReviewGuard (M4)"],
    guard: ["Lọc spam 4 lớp", "ReviewGuard (M4)"],
    calibration: ["Hiệu chỉnh nhiệt độ", "(Tích hợp)"],
    routing: ["Định tuyến ban đầu", "(trước MatchGate)"],
    insight: ["Trích khía cạnh", "ReviewInsight (I2)"],
    matchgate: ["Kiểm tra khớp SP", "(MatchGate)"],
    aggregation: ["Tổng hợp báo cáo", "(Ngưỡng ≥ 2)"],
  };
  if (stage?.id && idMap[stage.id]) return idMap[stage.id];
  const clean = String(stage?.label || "").trim();
  if (clean.length <= 18) return [clean, ""];
  const words = clean.split(/\s+/);
  let line1 = "";
  let line2 = "";
  for (const w of words) {
    if ((`${line1} ${w}`).trim().length <= 18) line1 = (`${line1} ${w}`).trim();
    else if ((`${line2} ${w}`).trim().length <= 18) line2 = (`${line2} ${w}`).trim();
    else {
      line2 = `${line2.slice(0, 17)}…`;
      break;
    }
  }
  return [line1 || clean.slice(0, 18), line2];
}

function statusLabelVi(st) {
  if (st === "completed") return "Hoàn thành";
  if (st === "skipped") return "Bỏ qua (nhánh rẽ)";
  if (st === "conditional") return "Có điều kiện";
  return st;
}

function formatStageDuration(st, totalDuration = 0) {
  if (st.status === "skipped") return "Bỏ qua (0 ms)";
  if (st.duration_ms === null || st.duration_ms === undefined || st.timing_scope === "fused_unmeasured") {
    return "Tích hợp (không đo riêng)";
  }
  const dur = Number(st.duration_ms) || 0;
  const share = totalDuration > 0 ? Math.min(1, dur / totalDuration) : 0;
  if (st.timing_scope === "aggregated_per_review") {
    return `${dur} ms (cộng dồn)`;
  }
  return totalDuration > 0 ? `${dur} ms (${Math.round(share * 100)}%)` : `${dur} ms`;
}

function timingScopeLabelVi(scope) {
  if (scope === "aggregated_per_review") return "Tổng cộng dồn qua vòng lặp từng đánh giá";
  if (scope === "fused_unmeasured") return "Tích hợp trong bước suy luận, không đo riêng";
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
  const nodeW = 166;
  const nodeH = 96;
  const gap = 28;
  const padX = 16;
  const totalW = padX * 2 + count * nodeW + Math.max(0, count - 1) * gap;
  const isAggregated = activeTrace?.execution_model === "per_review_aggregated";
  const svg = svgEl("svg", {
    viewBox: `0 0 ${totalW} 126`,
    role: "img",
    "aria-label": isAggregated
      ? "Sơ đồ tổng hợp thời gian theo loại công việc của pipeline xử lý từng đánh giá"
      : "Sơ đồ các giai đoạn thực thi tuần tự cho một đánh giá",
  });
  const defs = svgEl("defs");
  const mk = svgEl("marker", { id: "tf-arrow", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" });
  mk.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#64748b" }));
  const mkHi = svgEl("marker", { id: "tf-arrow-hi", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" });
  mkHi.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#1a4cd8" }));
  defs.append(mk, mkHi);
  svg.append(defs);

  stages.forEach((st, idx) => {
    const x = padX + idx * (nodeW + gap);
    const y = 14;
    const isAct = idx === activeStageIdx;
    const isSkip = st.status === "skipped";
    const isDone = st.status === "completed";

    if (idx > 0) {
      const prevX = padX + (idx - 1) * (nodeW + gap) + nodeW;
      const edgeActive = idx === activeStageIdx && !isSkip;
      svg.append(svgEl("line", {
        x1: prevX,
        y1: y + nodeH / 2,
        x2: x - 4,
        y2: y + nodeH / 2,
        stroke: edgeActive ? "#1a4cd8" : isSkip ? "#cbd5e1" : "#94a3b8",
        "stroke-width": edgeActive ? 2.8 : 1.8,
        "stroke-dasharray": isSkip ? "5 4" : undefined,
        class: edgeActive ? "arch-edge-flow" : "",
        "marker-end": edgeActive ? "url(#tf-arrow-hi)" : "url(#tf-arrow)",
      }));
    }

    const g = svgEl("g", {
      class: "trace-flow-node",
      tabindex: "0",
      role: "button",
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

    const strokeColor = isAct ? "#1b4fd8" : isSkip ? "#94a3b8" : isDone ? "#0a8465" : "#d97706";
    const fillColor = isAct ? "#eff5ff" : isSkip ? "#f8fafd" : "#ffffff";
    const statusGlyph = isSkip ? "↷" : isDone ? "✓" : "●";
    g.append(svgEl("rect", {
      x,
      y,
      width: nodeW,
      height: nodeH,
      rx: 13,
      fill: fillColor,
      stroke: strokeColor,
      "stroke-width": isAct ? 2.8 : 1.6,
      "stroke-dasharray": isSkip ? "5 3" : "",
      opacity: isSkip && !isAct ? 0.78 : 1,
    }));

    g.append(svgEl("rect", {
      x: x + 1,
      y: y + 1,
      width: nodeW - 2,
      height: 5,
      rx: 3,
      fill: strokeColor,
    }));

    g.append(svgEl("text", {
      x: x + 12,
      y: y + 23,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 10.5,
      "font-weight": 800,
      fill: strokeColor,
    }, `${statusGlyph} BƯỚC ${idx + 1}`));

    const [line1, line2] = splitStageLabel(st);
    g.append(svgEl("text", {
      x: x + 12,
      y: y + 43,
      "font-family": "Plus Jakarta Sans, Inter, sans-serif",
      "font-size": 13,
      "font-weight": 700,
      fill: isSkip ? "#64748b" : "#0c172a",
    }, line1));
    if (line2) {
      g.append(svgEl("text", {
        x: x + 12,
        y: y + 60,
        "font-family": "Inter, sans-serif",
        "font-size": 12,
        "font-weight": 500,
        fill: isSkip ? "#64748b" : "#33455e",
      }, line2));
    }

    const isFused = st.duration_ms === null || st.duration_ms === undefined || st.timing_scope === "fused_unmeasured";
    const dur = typeof st.duration_ms === "number" ? st.duration_ms : 0;
    const share = isSkip || isFused ? 0 : Math.min(1, dur / totalDuration);
    const barW = nodeW - 24;
    g.append(svgEl("rect", {
      x: x + 12,
      y: y + 70,
      width: barW,
      height: 5,
      rx: 3,
      fill: "#e2e8f0",
    }));
    if (share > 0) {
      const fillW = barW * share;
      if (fillW > 0) {
        g.append(svgEl("rect", {
          x: x + 12,
          y: y + 70,
          width: fillW,
          height: 5,
          rx: 2.5,
          fill: strokeColor,
        }));
      }
      g.append(svgEl("circle", {
        cx: x + 12 + fillW,
        cy: y + 72.5,
        r: 2.5,
        fill: strokeColor,
      }));
    }

    const pillText = isSkip
      ? "Bỏ qua (0 ms)"
      : isFused
        ? "Tích hợp (không đo riêng)"
        : st.timing_scope === "aggregated_per_review"
          ? `${dur} ms (cộng dồn)`
          : `${dur} ms (${Math.round(share * 100)}%)`;
    g.append(svgEl("text", {
      x: x + 12,
      y: y + 88,
      "font-size": 11,
      "font-weight": 700,
      fill: isSkip ? "#64748b" : "#475569",
    }, pillText));

    svg.append(g);
  });

  flowHost.replaceChildren(svg);
}

function renderTraceView() {
  const badgeHost = byId("trace-source-badge");
  const listHost = byId("trace-stages-list");
  const detailHost = byId("trace-detail-pane");
  const stepInd = byId("trace-step-indicator");
  if (!badgeHost || !listHost || !detailHost || !activeTrace) return;

  badgeHost.replaceChildren();
  const isActual = activeTrace.source === "ACTUAL_EXECUTION";
  const badge = el("span", isActual ? "badge badge-actual mono" : "badge badge-recorded mono");
  const modelTag = activeTrace.execution_model === "per_review_aggregated"
    ? "Vòng lặp từng review (cộng dồn theo bước)"
    : "Tuần tự 1 đánh giá";
  badge.textContent = isActual
    ? `THỰC THI TRỰC TIẾP: ${activeTrace.total_ms} ms | ${modelTag}`
    : `BẢN GHI SẴN (M4 + I2): ${activeTrace.total_ms} ms | ${modelTag}`;
  badgeHost.append(badge);
  if (activeTrace.timing_note) {
    badgeHost.append(el("p", "hint", activeTrace.timing_note));
  }

  const stages = activeTrace.stages || [];
  const totalMeasured = stages.reduce((acc, s) => acc + (typeof s.duration_ms === "number" ? s.duration_ms : 0), 0);
  activeStageIdx = Math.max(0, Math.min(stages.length - 1, activeStageIdx));
  if (stepInd) stepInd.textContent = `Bước ${activeStageIdx + 1}/${stages.length} (${activeTrace.endpoint})`;
  renderTraceFlowSvg(stages);

  listHost.replaceChildren();
  stages.forEach((stage, idx) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = idx === activeStageIdx ? "trace-stage-item is-active" : "trace-stage-item";
    card.setAttribute("data-status", stage.status);
    card.addEventListener("click", () => {
      stopPlayback();
      activeStageIdx = idx;
      renderTraceView();
    });
    const title = el("span", "trace-stage-title", `${idx + 1}. ${stage.label}`);
    const meta = el("span", "trace-stage-meta mono", `${statusLabelVi(stage.status)}, ${formatStageDuration(stage, totalMeasured)}`);
    const summary = el("span", "trace-stage-summary", stage.summary);
    card.append(title, meta, summary);
    listHost.append(card);
  });

  const cur = stages[activeStageIdx];
  detailHost.replaceChildren();
  if (!cur) return;

  const titleP = el("p");
  titleP.append(el("strong", "", `${activeTraceTitle}: ${cur.label}`));

  const metaP = el(
    "p",
    "hint mono",
    `Trạng thái: ${statusLabelVi(cur.status)} | Thời lượng: ${formatStageDuration(cur, totalMeasured)} | Phạm vi đo: ${timingScopeLabelVi(cur.timing_scope)}`,
  );
  const sumP = el("p", "", cur.summary);

  const techDetails = el("details", "trace-tech-details");
  techDetails.append(el("summary", "", "Xem chi tiết thông số kỹ thuật (JSON & module)"));
  const modLine = el("p", "hint mono", `Thành phần mã nguồn: ${cur.component}`);
  const dl = el("dl", "definitions");
  for (const [k, v] of Object.entries(cur.details || {})) {
    dl.append(
      el("dt", "mono", k),
      el("dd", "mono", typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)),
    );
  }
  techDetails.append(modLine, dl);

  const privNote = el("p", "notice");
  privNote.textContent = isActual
    ? "Nguồn: ACTUAL EXECUTION, đo trực tiếp thời gian xử lý của yêu cầu API vừa gửi. Không lưu nội dung văn bản gốc."
    : `Nguồn: RECORDED EXECUTION, bản chạy mẫu đã ghi nhận sẵn (${RECORDED_DEMO.capturedFrom}). Nhấn «Chạy API trực tiếp» ở trên để đo ngay trên máy chủ đang hoạt động.`;

  detailHost.append(titleP, metaP, sumP, techDetails, privNote);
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
  if (btn) btn.textContent = "⏸ Tạm dừng";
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
  activeTraceTitle = `Bản chạy ghi sẵn - ${RECORDED_DEMO.demoProductPayload.product.name}`;
  activeStageIdx = 0;
  byId("trace-status").textContent = "Đang xem bản chạy ghi sẵn của báo cáo 12 đánh giá (M4 + I2).";
  renderTraceView();
});

byId("trace-load-recorded-single")?.addEventListener("click", () => {
  stopPlayback();
  activeTrace = RECORDED_DEMO.recordedSingleReview.trace;
  activeTraceTitle = "Bản chạy ghi sẵn - Kiểm tra 1 câu giao hàng (SPAM-2)";
  activeStageIdx = 0;
  byId("trace-status").textContent = "Đang xem bản chạy ghi sẵn cho 1 câu đơn lẻ (thấy rõ các bước trích khía cạnh & tổng hợp bị bỏ qua).";
  renderTraceView();
});

byId("trace-run-live")?.addEventListener("click", async () => {
  const btn = byId("trace-run-live");
  const statusEl = byId("trace-status");
  stopPlayback();
  btn.disabled = true;
  statusEl.textContent = "Đang gọi API trực tiếp trên 12 đánh giá mẫu…";
  try {
    const res = await requestJson("/api/v1/product/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(RECORDED_DEMO.demoProductPayload),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Chạy trực tiếp - ${RECORDED_DEMO.demoProductPayload.product.name}`;
      activeStageIdx = 0;
      statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms (mô hình ${res.versions.guard_model_id} + ${res.versions.insight_model_id}).`;
      renderTraceView();
    } else {
      statusEl.textContent = "API trả về thành công nhưng không có dữ liệu trace.";
    }
  } catch (error) {
    statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản chạy ghi sẵn.`;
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
    statusEl.textContent = "Hãy nhập nội dung một câu đánh giá trước khi đo.";
    inputEl?.focus();
    return;
  }
  stopPlayback();
  if (btn) btn.disabled = true;
  statusEl.textContent = "Đang gọi API trực tiếp cho câu đánh giá vừa nhập…";
  try {
    const res = await requestJson("/api/v1/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ review_text: text }),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Chạy trực tiếp 1 câu (${res.prediction.label})`;
      activeStageIdx = 0;
      statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms, nhãn ${res.prediction.label} (P(spam) = ${(res.prediction.spam_probability * 100).toFixed(1)}%).`;
      renderTraceView();
    } else {
      statusEl.textContent = "API trả về thành công nhưng không có dữ liệu trace.";
    }
  } catch (error) {
    statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản chạy ghi sẵn.`;
  } finally {
    if (btn) btn.disabled = false;
  }
});

// Receive live trace via postMessage from / or /review.html
const openerWin = globalThis.window?.opener;
if (openerWin) {
  function receiveTrace(event) {
    if (event.origin !== location.origin || event.source !== openerWin || event.data?.type !== "viettrust-actual-trace") return;
    window.removeEventListener("message", receiveTrace);
    if (event.data.trace && Array.isArray(event.data.trace.stages)) {
      activeTrace = event.data.trace;
      activeTraceTitle = `Chạy trực tiếp từ trang trước - ${event.data.title || "VietTrust"}`;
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
    nodes: [
      { id: "ui", label: "Giao diện Web", sub: "Trình duyệt người dùng", x: 16, y: 84, w: 150, h: 76, color: "#1a4cd8",
        module: "web/index.html, review.html, batch.html, explore.html",
        role: "Tiếp nhận danh sách nhận xét hoặc tệp CSV và hiển thị báo cáo điểm mạnh, điểm yếu gắn câu gốc. Không dùng tài nguyên bên thứ ba và không lưu lịch sử trong trình duyệt.",
        io: "Đầu vào: Văn bản nhận xét hoặc CSV. Đầu ra: Báo cáo phân nhóm, xác suất 4 lớp, giải thích độ nhạy từ.",
        failure: "Mất kết nối hoặc quá thời gian → báo lỗi rõ ràng và giữ nguyên nội dung người dùng đang nhập." },
      { id: "api", label: "Cổng API & An toàn", sub: "Kiểm tra & giới hạn tải", x: 202, y: 84, w: 158, h: 76, color: "#0d8a6a",
        module: "src/reviewtrust/serving/app.py & schemas.py",
        role: "Kiểm tra chặt định dạng đầu vào, giới hạn dung lượng và tần suất yêu cầu, quản lý hàng đợi suy luận và tuyệt đối không ghi nội dung nhận xét vào nhật ký hệ thống.",
        io: "Cung cấp các endpoint phân tích sản phẩm, phân tích 1 câu, giải thích từ và xử lý lô CSV.",
        failure: "Dữ liệu sai chuẩn → báo lỗi 422; quá tải → báo 429; quá thời gian → 504 có thể thử lại." },
      { id: "pre", label: "Chuẩn hóa & Tách từ", sub: "Tiếng Việt (RDRSegmenter)", x: 396, y: 84, w: 168, h: 76, color: "#0284c7",
        module: "src/reviewtrust/text/normalize.py & segment.py",
        role: "Chuẩn hóa ký tự tiếng Việt (Unicode NFC), giữ lại dấu câu và emoji có ý nghĩa, rồi tách từ ghép tiếng Việt (ví dụ: giao_hàng, pin_trâu) để mô hình hiểu đúng cụm nghĩa.",
        io: "Đầu vào: Chuỗi tối đa 3.000 ký tự. Đầu ra: Văn bản đã tách từ, giới hạn 256 token theo trọn đơn vị từ.",
        failure: "Câu trống sau chuẩn hóa → báo lỗi dòng trống; câu quá dài → cắt trọn từ và gắn cảnh báo." },
      { id: "guard", label: "Bộ lọc spam 4 lớp", sub: "ReviewGuard (M4)", x: 602, y: 24, w: 170, h: 74, color: "#1a4cd8",
        module: "src/reviewtrust/serving/neural.py (PhoBERT-base, T = 1,212)",
        role: "Phân loại mỗi nhận xét vào 4 nhóm (Bình thường, Quảng cáo, Giao hàng/Shop, Rác) rồi hiệu chỉnh xác suất bằng Temperature Scaling để phần trăm hiển thị sát thực tế.",
        io: "Đầu ra: 4 xác suất đã hiệu chỉnh, tổng xác suất spam và 1 trong 3 trạng thái rõ ràng / chưa rõ.",
        failure: "Nếu gói trọng số bị lỗi mã băm SHA-256 khi khởi động → hệ thống từ chối nhận yêu cầu thay vì chạy sai." },
      { id: "route", label: "Phân nhóm định tuyến", sub: "5 nhánh độc lập", x: 602, y: 140, w: 170, h: 74, color: "#d97706",
        module: "src/reviewtrust/aggregation/routing.py (routing_v1)",
        role: "Bộ luật tất định đưa từng câu vào đúng 1 trong 5 nhóm: Sản phẩm, Dịch vụ/Shop, Cần thận trọng, Chưa rõ ràng hoặc Nghi sai sản phẩm.",
        io: "Nhóm Sản phẩm và Dịch vụ đi tiếp sang bước trích khía cạnh; nhóm Rác và Chưa rõ dừng sớm.",
        failure: "Mọi quy tắc rẽ nhánh được kiểm thử tự động để không bao giờ trộn nội dung rác vào bằng chứng." },
      { id: "insight", label: "Trích khía cạnh", sub: "ReviewInsight (I2)", x: 810, y: 24, w: 172, h: 74, color: "#6d28d9",
        module: "src/reviewtrust/serving/neural.py (30 cặp khía cạnh × cảm xúc)",
        role: "Nhận diện 10 khía cạnh × 3 sắc thái (tích cực, trung tính, tiêu cực) và chọn đúng mệnh đề gốc trong câu nhận xét để gạch chân làm bằng chứng.",
        io: "Chỉ chạy trên nhánh Sản phẩm và nhánh Dịch vụ (riêng nhánh Dịch vụ chỉ lấy khía cạnh Dịch vụ & phụ kiện).",
        failure: "Khi gặp sản phẩm ngoài nhóm điện thoại, độ bao phủ có thể giảm nhưng độ chính xác vẫn giữ ổn định." },
      { id: "mg", label: "Khớp SP & Tổng hợp", sub: "MatchGate + Ngưỡng ≥ 2", x: 810, y: 140, w: 172, h: 74, color: "#0d8a6a",
        module: "src/reviewtrust/aggregation/relevance.py & aggregate.py",
        role: "MatchGate kiểm tra loại sản phẩm ở chế độ cảnh báo tham khảo (không sửa nhãn spam). Bộ tổng hợp chỉ lập điểm mạnh/yếu khi có từ 2 đánh giá trở lên cùng nêu.",
        io: "Đầu ra: Báo cáo sản phẩm với điểm mạnh, điểm yếu, bảng khía cạnh và mục Dịch vụ tách riêng.",
        failure: "Nếu không có khía cạnh nào đạt tối thiểu 2 người đồng thuận → báo rõ thay vì tự tạo tóm tắt." },
    ],
    edges: [
      ["ui", "api"], ["api", "pre"], ["pre", "guard"], ["guard", "route"],
      ["route", "insight"], ["route", "mg"], ["insight", "mg"],
    ],
  },
  deployment: {
    nodes: [
      { id: "client", label: "Trình duyệt người dùng", sub: "HTTPS, không CDN ngoài", x: 24, y: 84, w: 184, h: 78, color: "#1a4cd8",
        module: "Trình duyệt tĩnh (CSP strict 'self')",
        role: "Tải toàn bộ giao diện, font tiếng Việt và mã xử lý trực tiếp từ chính máy chủ VietTrust, không gửi dữ liệu người dùng sang dịch vụ LLM bên ngoài.",
        io: "Giao tiếp JSON qua HTTPS trên cùng nguồn (same-origin).",
        failure: "Khi mất mạng khi thuyết trình → có thể xem ngay bản chạy ghi sẵn tại tab Theo dõi xử lý." },
      { id: "aca", label: "Container ứng dụng", sub: "Azure 2 vCPU, 4 GiB RAM", x: 254, y: 84, w: 204, h: 78, color: "#0284c7",
        module: "Dockerfile non-root (FastAPI + Uvicorn + PyTorch CPU + OpenJDK 17)",
        role: "Đóng gói giao diện web, API và hai mô hình M4 + I2 trong một container CPU. Bản Azure công khai hiện chạy release-2 (bundle 2377ef1b19bb); giao diện khám phá mới trên nhánh phát triển hiện kiểm thử local, chưa triển khai lại lên Azure.",
        io: "Kiểm tải lịch sử 5 phút (release-1, 2 người dùng đồng thời, 2 vCPU / 4 GiB): khởi động nguội 26,4 giây; RAM đỉnh 2,70 GiB; báo cáo 50 đánh giá p95 6,7 giây (102 HTTP 200, 23 HTTP 429 chống quá tải, 0 lỗi HTTP 5xx/timeout); release-2 đã tái kiểm tải 5 phút riêng trước khi mở công khai.",
        failure: "Chế độ tự ngủ khi nhàn rỗi (minReplicas = 0) khiến yêu cầu đầu tiên cần ~26–28 giây khởi động; sẵn sàng nhận tải chỉ sau khi kiểm tra mã băm SHA-256." },
      { id: "bundle", label: "Gói mô hình đóng băng", sub: "Safetensors + Kiểm SHA-256", x: 506, y: 24, w: 210, h: 76, color: "#0d8a6a",
        module: "models/bundles/release-2-final-20261211",
        role: "Chứa trọng số mô hình lọc spam M4 và trích khía cạnh I2 ở định dạng safetensors an toàn cùng cấu hình luật MatchGate, nạp hoàn toàn từ đĩa cục bộ.",
        io: "Không tải trọng số từ Internet khi khởi động, giúp tái lập nhất quán trên cùng gói mô hình.",
        failure: "Nếu sai lệch dù chỉ 1 byte mã băm SHA-256 → cổng /readyz lập tức từ chối phục vụ." },
      { id: "stateless", label: "Không lưu dữ liệu", sub: "Stateless, không có DB", x: 506, y: 140, w: 210, h: 76, color: "#6d28d9",
        module: "Kiến trúc không trạng thái (không PostgreSQL / Redis)",
        role: "Không sử dụng cơ sở dữ liệu hay bộ nhớ lưu trữ nội dung bình luận. Cổng nhập link ngoài được tắt mặc định trên bản công khai để loại bỏ rủi ro SSRF.",
        io: "Nhật ký máy chủ chỉ ghi mã yêu cầu và thời gian chạy, không ghi văn bản đánh giá.",
        failure: "Không lưu văn bản đánh giá hay dữ liệu cá nhân trên máy chủ khi người dùng thử nghiệm." },
    ],
    edges: [["client", "aca"], ["aca", "bundle"], ["aca", "stateless"]],
  },
};

let currentArchLevel = 1;
let archView = "pipeline";
let selectedArchNode = "guard";

function makeLevelCard(kicker, title, body, variant = "") {
  const card = el("article", variant ? `level-info-card level-info-card--${variant}` : "level-info-card");
  card.append(el("span", "eyebrow", kicker), el("h3", "", title), el("p", "", body));
  return card;
}

function renderArchLevel(level) {
  currentArchLevel = level;
  for (const btn of document.querySelectorAll("[data-arch-level]")) {
    btn.setAttribute("aria-pressed", String(Number(btn.dataset.archLevel) === level));
  }
  const narrativeHost = byId("arch-level-narrative");
  const interactiveWrap = byId("arch-interactive-wrap");
  if (!narrativeHost || !interactiveWrap) return;
  narrativeHost.replaceChildren();

  if (level === 1) {
    interactiveWrap.hidden = true;
    narrativeHost.append(
      el("h3", "", "Cấp 1: VietTrust giải quyết vấn đề gì cho người mua?"),
      el("p", "lead", "Khi đọc hàng trăm bình luận trên sàn thương mại điện tử, người mua dễ bị nhiễu bởi nội dung rác, quảng cáo ảo và lời khen tốc độ giao hàng trộn lẫn với chất lượng thật của sản phẩm."),
    );
    const grid = el("div", "level-cards-grid");
    grid.append(
      makeLevelCard("VẤN ĐỀ 1", "Đánh giá rác & quảng cáo lấn át", "Chuỗi emoji nhận xu, lời khen sao chép mô tả sản phẩm hoặc nội dung không liên quan làm sai lệch cảm nhận ban đầu.", "rose"),
      makeLevelCard("VẤN ĐỀ 2", "Khen shop lẫn vào chất lượng hàng", "Rất nhiều bình luận 5 sao chỉ khen «giao nhanh, bọc kỹ» nhưng hoàn toàn không nói pin, màn hình hay độ bền sản phẩm có tốt không.", "amber"),
      makeLevelCard("VẤN ĐỀ 3", "Tóm tắt cảm tính thiếu bằng chứng", "Điểm số tổng hợp hay đoạn tóm tắt tự do không cho người mua biết kết luận đó dựa trên câu nhận xét nào và có bao nhiêu người đồng tình.", "violet"),
      makeLevelCard("GIẢI PHÁP VIETTRUST", "Lọc nhiễu + Tổng hợp có bằng chứng", "Đầu vào là 1 đến 100 nhận xét tiếng Việt; đầu ra là báo cáo điểm mạnh, điểm yếu gắn nguyên văn câu gốc (chỉ lập khi ≥ 2 người cùng nêu) và mục Dịch vụ tách riêng.", "emerald"),
    );
    const nextBar = el("div", "trace-controls");
    const nextBtn = el("button", "primary", "Đi tiếp sang Cấp 2: Xem 5 bước xử lý →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(2));
    nextBar.append(nextBtn);
    narrativeHost.append(grid, nextBar);
    return;
  }

  if (level === 2) {
    interactiveWrap.hidden = true;
    narrativeHost.append(
      el("h3", "", "Cấp 2: Năm bước xử lý theo vai trò thực tế"),
      el("p", "lead", "Mỗi thành phần đảm nhận một vai trò độc lập trước khi ghép thành báo cáo cuối cùng. Dưới đây là chức năng của từng bước (kèm tên gọi kỹ thuật trong ngoặc):"),
    );
    const grid = el("div", "level-cards-grid");
    grid.append(
      makeLevelCard("BƯỚC 1", "Chuẩn hóa & tách từ tiếng Việt", "Làm sạch ký tự lỗi, giữ nguyên dấu câu/emoji quan trọng và ghép từ tiếng Việt có nghĩa như «giao_hàng», «màn_hình»."),
      makeLevelCard("BƯỚC 2 (REVIEWGUARD)", "Lọc nội dung nhiễu 4 lớp", "Tính xác suất đã hiệu chỉnh cho 4 nhóm: Bình thường, Quảng cáo, Giao hàng/Shop và Không phải đánh giá.", "rose"),
      makeLevelCard("BƯỚC 3 (ĐỊNH TUYẾN)", "Phân nhóm rẽ nhánh có kiểm soát", "Đưa nhận xét sản phẩm vào tổng hợp, tách riêng khen/chê giao hàng sang mục Dịch vụ và chặn sớm rác hoặc câu chưa rõ ràng.", "amber"),
      makeLevelCard("BƯỚC 4 (REVIEWINSIGHT & MATCHGATE)", "Trích khía cạnh & kiểm tra độ khớp", "Tìm điểm khen/chê theo 10 khía cạnh, trích nguyên văn mệnh đề và gắn cờ cảnh báo tham khảo nếu câu có vẻ nói về sản phẩm khác.", "violet"),
      makeLevelCard("BƯỚC 5 (TỔNG HỢP)", "Lập báo cáo đạt ngưỡng đồng thuận", "Chỉ hiển thị điểm mạnh hoặc điểm yếu khi có ít nhất 2 đánh giá sản phẩm cùng nêu, kèm câu gốc được gạch chân.", "emerald"),
    );
    const nextBar = el("div", "trace-controls");
    const prevBtn = el("button", "", "← Quay lại Cấp 1");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(1));
    const nextBtn = el("button", "primary", "Đi tiếp sang Cấp 3: Bấm khám phá sơ đồ luồng dữ liệu →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(3));
    nextBar.append(prevBtn, nextBtn);
    narrativeHost.append(grid, nextBar);
    return;
  }

  if (level === 4) {
    interactiveWrap.hidden = true;
    narrativeHost.append(
      el("h3", "", "Cấp 4: Các mô hình học máy và quy tắc cốt lõi"),
      el("p", "lead", "VietTrust kết hợp hai mô hình ngôn ngữ tiếng Việt gọn nhẹ với các quy tắc tất định để giữ tốc độ cao, tái lập hoàn toàn và không phụ thuộc API bên ngoài."),
    );
    const grid = el("div", "level-cards-grid");
    grid.append(
      makeLevelCard("BỘ LỌC SPAM TRIỂN KHAI (M4)", "PhoBERT-base + Hiệu chỉnh nhiệt độ", "Gộp trung bình có mặt nạ qua đầu phân loại 768 → 256 → 4 lớp, rồi chia logit cho nhiệt độ T = 1,212 để giảm 68,7% sai số độ tin cậy (ECE) mà không làm đổi nhãn.", ""),
      makeLevelCard("TRÍCH KHÍA CẠNH (I2)", "PhoBERT-base đa nhãn 30 cặp", "Dự đoán đồng thời 10 khía cạnh × 3 sắc thái (ngưỡng 0,50) và chấm điểm từng mệnh đề con theo logit gốc để chọn đúng câu bằng chứng (đạt 90,43% độ trúng).", "violet"),
      makeLevelCard("QUY TẮC TẤT ĐỊNH", "MatchGate & Ngưỡng đồng thuận ≥ 2", "MatchGate kiểm tra loại sản phẩm theo cấu hình từ vựng ở chế độ cảnh báo tham khảo (không sửa nhãn spam). Bộ tổng hợp cấm lập nhận định từ 1 ý kiến đơn lẻ.", "emerald"),
      makeLevelCard("ĐỐI CHỨNG NGHIÊN CỨU (M5)", "Vì sao không triển khai mô hình kèm mô tả?", "Trên sản phẩm chưa từng thấy (gcv3_product), mô hình kèm mô tả (M5) chỉ chênh +0,30 điểm phần trăm so với M4 với khoảng tin cậy 95% chứa 0 (p = 0,673), chưa đủ bằng chứng cải thiện khả năng tổng quát hóa nên nhóm giữ M4 gọn nhẹ để triển khai.", "amber"),
    );
    const nextBar = el("div", "trace-controls");
    const prevBtn = el("button", "", "← Quay lại Cấp 3");
    prevBtn.type = "button";
    prevBtn.addEventListener("click", () => renderArchLevel(3));
    const nextBtn = el("button", "primary", "Đi tiếp sang Cấp 5: Kiến trúc triển khai thực tế →");
    nextBtn.type = "button";
    nextBtn.addEventListener("click", () => renderArchLevel(5));
    nextBar.append(prevBtn, nextBtn);
    narrativeHost.append(grid, nextBar);
    return;
  }

  // Levels 3 and 5 show the interactive clickable SVG architecture
  archView = level === 5 ? "deployment" : "pipeline";
  selectedArchNode = level === 5 ? "aca" : "guard";
  narrativeHost.append(
    el("h3", "", level === 3 ? "Cấp 3: Sơ đồ luồng dữ liệu tương tác (nhấn từng khối để xem chi tiết)" : "Cấp 5: Kiến trúc triển khai container thực tế (không vẽ thêm dịch vụ ảo)"),
    el("p", "hint", level === 3
      ? "Nhấn vào bất kỳ khối nào trên sơ đồ bên dưới để xem vai trò, đầu vào, đầu ra và cách xử lý lỗi của thành phần đó."
      : "Hệ thống chạy gọn trong một container không trạng thái (2 vCPU, 4 GiB RAM), nạp trực tiếp gói mô hình cục bộ đã kiểm tra mã băm SHA-256."),
  );
  interactiveWrap.hidden = false;
  renderArchitecture();
}

function renderArchitecture() {
  const host = byId("arch-svg-host");
  const inspector = byId("arch-inspector");
  if (!host || !inspector) return;
  const view = ARCH_VIEWS[archView];
  if (!view.nodes.some((n) => n.id === selectedArchNode)) selectedArchNode = view.nodes[0].id;

  const connected = new Set([selectedArchNode]);
  for (const [u, v] of view.edges) {
    if (u === selectedArchNode) connected.add(v);
    if (v === selectedArchNode) connected.add(u);
  }

  const maxX = Math.max(...view.nodes.map((n) => n.x + n.w)) + 24;
  const svg = svgEl("svg", { viewBox: `0 0 ${maxX} 240`, role: "img", "aria-label": "Sơ đồ kiến trúc VietTrust" });

  const defs = svgEl("defs");
  const marker = svgEl("marker", { id: "arch-arrow", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
  marker.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#64748b" }));
  const markerHi = svgEl("marker", { id: "arch-arrow-hi", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
  markerHi.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#1a4cd8" }));
  defs.append(marker, markerHi);
  svg.append(defs);

  const byIdNode = new Map(view.nodes.map((n) => [n.id, n]));
  for (const [uId, vId] of view.edges) {
    const u = byIdNode.get(uId);
    const v = byIdNode.get(vId);
    if (!u || !v) continue;
    const isHi = uId === selectedArchNode || vId === selectedArchNode;
    const x1 = u.x + u.w;
    const y1 = u.y + u.h / 2;
    const x2 = v.x;
    const y2 = v.y + v.h / 2;
    const midX = (x1 + x2) / 2;
    const pathD = Math.abs(y1 - y2) < 6
      ? `M ${x1} ${y1} L ${x2 - 4} ${y2}`
      : `M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2 - 4} ${y2}`;
    svg.append(svgEl("path", {
      d: pathD,
      fill: "none",
      stroke: isHi ? "#1a4cd8" : "#94a3b8",
      "stroke-width": isHi ? 2.8 : 1.7,
      class: isHi ? "arch-edge-flow" : "",
      "marker-end": isHi ? "url(#arch-arrow-hi)" : "url(#arch-arrow)",
      opacity: isHi ? 1 : 0.7,
    }));
  }

  for (const n of view.nodes) {
    const isSel = n.id === selectedArchNode;
    const g = svgEl("g", {
      class: `arch-node${isSel ? " is-selected" : connected.has(n.id) ? "" : " is-dimmed"}`,
      tabindex: "0",
      role: "button",
      "aria-label": `${n.label}: ${n.sub}`,
    });
    g.addEventListener("click", () => {
      selectedArchNode = n.id;
      renderArchitecture();
    });
    g.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selectedArchNode = n.id;
        renderArchitecture();
      }
    });
    g.append(svgEl("rect", {
      x: n.x, y: n.y, width: n.w, height: n.h, rx: 12,
      fill: isSel ? "#eef4ff" : "#ffffff",
      stroke: n.color,
      "stroke-width": isSel ? 3 : 1.8,
    }));
    g.append(svgEl("rect", {
      x: n.x + 1, y: n.y + 1, width: n.w - 2, height: 5, rx: 3, fill: n.color,
    }));
    g.append(svgEl("text", {
      x: n.x + n.w / 2, y: n.y + 34, "text-anchor": "middle", "font-family": "Plus Jakarta Sans, Inter, sans-serif", "font-size": 14, "font-weight": 800, fill: "#0c172a",
    }, n.label));
    g.append(svgEl("text", {
      x: n.x + n.w / 2, y: n.y + 56, "text-anchor": "middle", "font-family": "Inter, sans-serif", "font-size": 12, "font-weight": 500, fill: "#52637b",
    }, n.sub));
    svg.append(g);
  }
  host.replaceChildren(svg);

  const cur = byIdNode.get(selectedArchNode);
  inspector.replaceChildren();
  if (!cur) return;
  const h = el("h4", "", cur.label);
  const sub = el("p", "hint", cur.sub);
  const dl = el("dl", "definitions");
  for (const [k, v] of [
    ["Vai trò chính", cur.role],
    ["Đầu vào và đầu ra", cur.io],
    ["Xử lý lỗi & giới hạn", cur.failure],
  ]) {
    dl.append(el("dt", "", k), el("dd", "", v));
  }
  const tech = el("details", "trace-tech-details");
  tech.append(el("summary", "", "Thông tin mã nguồn & đóng gói"), el("p", "hint mono", cur.module));

  const jumpBtn = el("button", "primary", "Xem thành phần này trong luồng xử lý →");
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
  inspector.append(h, sub, dl, tech, jumpBtn);
}

for (const btn of document.querySelectorAll("[data-arch-level]")) {
  btn.addEventListener("click", () => {
    renderArchLevel(Number(btn.dataset.archLevel));
  });
}

/* =========================================================================
   4. INTERACTIVE MODEL PLAYGROUND (EDUCATIONAL SIMULATIONS)
   ========================================================================= */
let simLogits = [1.6, 0.25, 0.55, 0.35];

const SIM_LABEL_SHORT = {
  "NO-SPAM": "Bình thường",
  "SPAM-1": "Quảng cáo",
  "SPAM-2": "Giao hàng",
  "SPAM-3": "Rác",
};

function updateTempSim() {
  const slider = byId("sim-temp-range");
  const valEl = byId("sim-temp-val");
  const barsHost = byId("sim-temp-bars");
  const sumEl = byId("sim-temp-summary");
  if (!slider || !barsHost) return;
  const T = Number(slider.value);
  valEl.textContent = T.toFixed(3);
  const raw = softmaxWithTemp(simLogits, 1.0);
  const cal = softmaxWithTemp(simLogits, T);

  barsHost.replaceChildren();
  LABELS.forEach((lbl, i) => {
    const row = el("div", "sim-bar-row");
    const name = el("span", "", SIM_LABEL_SHORT[lbl] || lbl);
    const prog = document.createElement("progress");
    prog.max = 1;
    prog.value = cal.probs[i];
    prog.dataset.label = lbl;
    prog.setAttribute("aria-label", `${lbl}: ${(cal.probs[i] * 100).toFixed(1)}%`);
    const pct = el("strong", "num-display", `${(cal.probs[i] * 100).toFixed(1).replace(".", ",")}%`);
    row.append(name, prog, pct);
    barsHost.append(row);
  });

  renderTempCurveSvg(T, cal.probs[0], cal.decisionState);

  sumEl.textContent = `Nhãn đứng đầu: ${raw.label} → ${cal.label} (bất biến 100%). `
    + `Tổng P(spam): ${(raw.q * 100).toFixed(1)}% → ${(cal.q * 100).toFixed(1)}%. `
    + `Trạng thái: ${raw.decisionState} → ${cal.decisionState}.`;
}

function renderTempCurveSvg(currentT, currentPno, currentState) {
  const host = byId("sim-temp-curve-host");
  if (!host) return;
  const W = 400;
  const H = 152;
  const padL = 42;
  const padR = 16;
  const padT = 22;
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
    "aria-label": "Biểu đồ đường cong xác suất bình thường theo nhiệt độ T và ranh giới Chưa rõ ràng tại 0,50",
  });

  svg.append(svgEl("rect", {
    x: padL, y: yOf(0.5), width: plotW, height: yOf(0.25) - yOf(0.5), fill: "#fef3c7", opacity: 0.72,
  }));
  svg.append(svgEl("line", { x1: padL, y1: padT, x2: padL, y2: padT + plotH, stroke: "#94a3b8", "stroke-width": 1.3 }));
  svg.append(svgEl("line", { x1: padL, y1: padT + plotH, x2: padL + plotW, y2: padT + plotH, stroke: "#94a3b8", "stroke-width": 1.3 }));

  svg.append(svgEl("line", {
    x1: padL, y1: yOf(0.5), x2: padL + plotW, y2: yOf(0.5), stroke: "#d97706", "stroke-width": 1.6, "stroke-dasharray": "5 3",
  }));
  svg.append(svgEl("text", {
    x: padL + plotW - 2, y: yOf(0.5) - 5, "text-anchor": "end", "font-size": 11, "font-weight": 700, fill: "#b45309",
  }, "Biên Chưa rõ (50%)"));

  svg.append(svgEl("line", {
    x1: xOf(1.0), y1: padT, x2: xOf(1.0), y2: padT + plotH, stroke: "#cbd5e1", "stroke-width": 1.2, "stroke-dasharray": "3 3",
  }));

  const pts = [];
  for (let i = 0; i <= 48; i += 1) {
    const t = tMin + (i / 48) * (tMax - tMin);
    const pNo = softmaxWithTemp(simLogits, t).probs[0];
    pts.push(`${i === 0 ? "M" : "L"} ${xOf(t).toFixed(1)} ${yOf(pNo).toFixed(1)}`);
  }
  svg.append(svgEl("path", { d: pts.join(" "), fill: "none", stroke: "#1a4cd8", "stroke-width": 2.6 }));

  const dotColor = currentState === "MIXED_EVIDENCE" ? "#d97706" : currentState === "NO_SPAM_TOP" ? "#0d8a6a" : "#dc264f";
  svg.append(svgEl("circle", {
    cx: xOf(currentT), cy: yOf(currentPno), r: 6, fill: dotColor, stroke: "#ffffff", "stroke-width": 2,
  }));

  for (const pTick of [0, 0.5, 1]) {
    svg.append(svgEl("text", {
      x: padL - 6, y: yOf(pTick) + 4, "text-anchor": "end", "font-size": 11, fill: "#64748b",
    }, pTick.toFixed(1)));
  }
  for (const tTick of [0.5, 1.0, 1.5, 2.0, 2.5]) {
    svg.append(svgEl("text", {
      x: xOf(tTick), y: padT + plotH + 18, "text-anchor": "middle", "font-size": 11, fill: "#64748b",
    }, `T=${tTick.toFixed(1)}`));
  }
  svg.append(svgEl("text", {
    x: padL + 6, y: padT + 11, "font-size": 11.5, "font-weight": 800, fill: "#1a4cd8",
  }, `P(Bình thường) = ${(currentPno * 100).toFixed(1)}%`));

  host.replaceChildren(svg);
}

byId("sim-temp-range")?.addEventListener("input", updateTempSim);
byId("sim-t-borderline")?.addEventListener("click", () => {
  simLogits = [1.6, 0.25, 0.55, 0.35];
  updateTempSim();
});
byId("sim-t-confident")?.addEventListener("click", () => {
  simLogits = [3.2, -0.8, -0.4, -1.1];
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
  const jEl = byId("sim-win-j");
  const jVal = byId("sim-win-j-val");
  const winOut = byId("sim-win-out");
  if (!rawEl || !descEl || !normOut || !jEl) return;
  const norm = projectLightV2(rawEl.value);
  const codePointCount = Array.from(norm).length;
  const copy = copyContainment5Gram(rawEl.value, descEl.value);
  normOut.textContent = `Chuẩn hóa (${codePointCount} ký tự Unicode): "${norm}". Tỷ lệ sao chép 5-gram ký tự = ${(copy * 100).toFixed(1)}%.`;
  const J = Number(jEl.value);
  jVal.textContent = String(J);
  const indices = selectDescriptionWindows(J, 4);
  const cov = Math.min(J, 4) / J;
  winOut.textContent = `Các đoạn mô tả được chọn (tối đa 4): [${indices.join(", ")}], phủ ${(cov * 100).toFixed(1)}% độ dài mô tả.`;
  renderWindowStripSvg(J, indices);
}

function renderWindowStripSvg(J, selected) {
  const host = byId("sim-win-strip-host");
  if (!host) return;
  const selSet = new Set(selected);
  const W = 400;
  const H = 62;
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
      x, y: 12, width: boxW, height: 34, rx: 7,
      fill: isSel ? "#6d28d9" : "#e2e8f0",
      stroke: isSel ? "#5b21b6" : "#cbd5e1",
      "stroke-width": isSel ? 1.8 : 1,
      "stroke-dasharray": isSel ? "" : "3 2",
    }));
    svg.append(svgEl("text", {
      x: x + boxW / 2, y: 34, "text-anchor": "middle",
      "font-size": J > 9 ? 10.5 : 12, "font-weight": 800,
      fill: isSel ? "#ffffff" : "#475569",
    }, `W${i}`));
  }
  host.replaceChildren(svg);
}
byId("sim-raw-text")?.addEventListener("input", updatePreprocessSim);
byId("sim-desc-text")?.addEventListener("input", updatePreprocessSim);
byId("sim-win-j")?.addEventListener("input", updatePreprocessSim);

function updateRouteAndAggSim() {
  const caseSel = byId("sim-route-case");
  const mgSel = byId("sim-mg-status");
  const modeSel = byId("sim-mg-mode");
  const routeOut = byId("sim-route-out");
  const posEl = byId("sim-pos-count");
  const negEl = byId("sim-neg-count");
  const aggOut = byId("sim-agg-out");
  if (!caseSel || !mgSel || !modeSel || !routeOut) return;

  const presets = {
    product: [0.89, 0.03, 0.05, 0.03],
    mixed: [0.46, 0.14, 0.24, 0.16],
    service: [0.12, 0.04, 0.79, 0.05],
    flagged: [0.05, 0.06, 0.03, 0.86],
  };
  const r = routeReviewV1(presets[caseSel.value], mgSel.value, modeSel.value);
  const nextStep = r.bucket === "product" || r.bucket === "context_mismatch"
    ? "Đi tiếp sang Trích khía cạnh & Kiểm tra khớp sản phẩm"
    : r.bucket === "service"
      ? "Chuyển riêng sang mục Dịch vụ & người bán"
      : "Dừng sớm (loại khỏi bằng chứng sản phẩm)";
  routeOut.textContent = `Nhãn lọc spam: ${r.label} (MatchGate không bao giờ đổi nhãn spam). Nhóm định tuyến: ${r.bucket} → ${nextStep}.`;

  if (posEl && negEl && aggOut) {
    const pos = Number(posEl.value);
    const neg = Number(negEl.value);
    byId("sim-pos-val").textContent = String(pos);
    byId("sim-neg-val").textContent = String(neg);
    const agg = evaluateClaimSupport(pos, neg, 2);
    const parts = [];
    parts.push(agg.strengths ? `Đủ lập Điểm mạnh (${pos} ≥ 2)` : `Chưa đủ lập Điểm mạnh (${pos} < 2)`);
    parts.push(agg.weaknesses ? `Đủ lập Điểm yếu (${neg} ≥ 2)` : `Chưa đủ lập Điểm yếu (${neg} < 2)`);
    if (agg.mixed) parts.push("Gắn nhãn: Ý kiến trái chiều");
    if (agg.lowSupport) parts.push("Gắn lưu ý: Ít dữ liệu (< 5 đánh giá)");
    aggOut.textContent = `${parts.join(". ")}.`;
  }
}
for (const id of ["sim-route-case", "sim-mg-status", "sim-mg-mode", "sim-pos-count", "sim-neg-count"]) {
  byId(id)?.addEventListener("input", updateRouteAndAggSim);
  byId(id)?.addEventListener("change", updateRouteAndAggSim);
}

function selectPlaygroundStep(stepNum) {
  const num = String(stepNum);
  for (const btn of document.querySelectorAll("[data-pg-step]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.pgStep === num));
  }
  for (const panel of document.querySelectorAll("[data-pg-panel]")) {
    panel.hidden = panel.dataset.pgPanel !== num;
  }
}
for (const btn of document.querySelectorAll("[data-pg-step]")) {
  btn.addEventListener("click", () => selectPlaygroundStep(btn.dataset.pgStep));
}
for (const btn of document.querySelectorAll("[data-pg-jump]")) {
  btn.addEventListener("click", () => selectPlaygroundStep(btn.dataset.pgJump));
}

// Initial render
renderArchLevel(1);
renderTraceView();
selectPlaygroundStep(1);
updateTempSim();
updatePreprocessSim();
updateRouteAndAggSim();
