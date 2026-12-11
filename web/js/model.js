import { errorMessage, requestJson, validateIdentity } from "./contract.js";

const byId = (id) => document.getElementById(id);

const fmtPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${(v * 100).toFixed(2).replace(".", ",")}%` : "—");
const fmtDec = (v, digits = 4) => (typeof v === "number" && Number.isFinite(v)
  ? v.toFixed(digits).replace(".", ",") : "—");
const fmtInt = (v) => (typeof v === "number" && Number.isFinite(v)
  ? v.toLocaleString("vi-VN") : "—");
const fmtSignedPct = (v) => (typeof v === "number" && Number.isFinite(v)
  ? `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(2).replace(".", ",")} đ%` : "—");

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
  addStatCard(grid, "ReviewGuard", model.model_id, model.inference_mode);
  addStatCard(grid, "ReviewInsight", model.insight_model_id || "I0 (rule)",
    model.insight_threshold != null ? `Ngưỡng ${fmtDec(model.insight_threshold, 2)}` : "Từ điển luật");
  addStatCard(grid, "Bundle ID", model.bundle_id, model.stage);
  addStatCard(grid, "Hiệu chỉnh", model.calibration.applied ? `T = ${fmtDec(model.calibration.temperature, 6)}` : "Chưa hiệu chỉnh",
    model.test_evaluated ? "Đã đánh giá G4" : "Chưa đánh giá Test");

  const details = byId("runtime-details");
  details.replaceChildren();
  const rows = [
    ["Tiền xử lý & tách từ", `${model.preprocessing} · ${model.segmenter}`],
    ["Backbone", model.backbone
      ? `${model.backbone.hf_id || model.backbone.id || "—"} (${model.backbone.license ? `${model.backbone.license}, ` : ""}rev ${model.backbone.revision || "pinned"})`
      : "TF-IDF cổ điển (M1)"],
    ["Định tuyến / MatchGate / Tổng hợp", model.routing
      ? `${model.routing} · ${model.relevance} (${model.relevance_mode}) · ${model.aggregation} (m_min = ${model.m_min})`
      : "Bản thử nghiệm M1"],
    ["Giới hạn tần suất", Object.entries(model.rate_limits || {}).map(([k, v]) => `${k}: ${v}`).join(" | ")],
    ["Tính năng bật", Object.entries(model.capabilities || {})
      .map(([k, v]) => `${k}: ${v ? "bật" : "tắt"}`).join(" · ") || "—"],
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
      .map(([k, v]) => `${k}: ${fmtInt(v)}`).join(" · ");
    appendRow(tbody, [ds.name, splits, ds.task_vi]);
  }
  const defs = byId("metrics-def");
  defs.replaceChildren();
  const labels = {
    macro_f1: "Macro-F1 (ReviewGuard)",
    pair_micro_f1: "Pair Micro-F1 (ReviewInsight)",
    calibration: "Hiệu chỉnh xác suất",
    end_to_end: "Đánh giá End-to-End",
  };
  for (const [key, desc] of Object.entries(card.metric_definitions_vi || {})) {
    const dt = document.createElement("dt");
    dt.textContent = labels[key] || key;
    const dd = document.createElement("dd");
    dd.textContent = desc;
    defs.append(dt, dd);
  }
}

function renderGuard(guard) {
  const stats = byId("guard-stats");
  stats.replaceChildren();
  addStatCard(stats, "Macro-F1 (M4 seed 42)", fmtPct(guard.macro_f1), `${fmtInt(guard.rows)} review Test`);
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
      `${fmtPct(s.min)} – ${fmtPct(s.max)}`,
    ]);
  }

  const paper = guard.paper_comparison;
  if (paper) {
    byId("paper-summary").textContent =
      `Bài báo ViSpamReviews 2022 (PhoBERT): ${fmtPct(paper.authors_2022_phobert_macro_f1)} · `
      + `Bài báo 2024 (+metadata): ${fmtPct(paper.authors_2024_metadata_macro_f1)} · `
      + `VietTrust M4 (seed 42): ${fmtPct(paper.viettrust_m4_seed42_macro_f1)} · `
      + `Tham chiếu R1 (TB 3 seed): ${fmtPct(paper.viettrust_r1_3seed_mean_macro_f1)}.`;
    byId("paper-note").textContent = paper.note_vi;
  }

  const robBody = byId("robustness-body");
  robBody.replaceChildren();
  for (const item of guard.robustness || []) {
    appendRow(robBody, [
      item.label_vi,
      item.metric,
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
    appendRow(rqBody, ["A · ViSpamReviews Test", fmtPct(rq.a_test.macro_f1), "Gốc so sánh", fmtInt(rq.a_test.rows)]);
    appendRow(rqBody, ["B · VietTrust-Anchor (nhãn gốc)", fmtPct(rq.b_anchor_corpus.macro_f1), "—", fmtInt(rq.b_anchor_corpus.rows)]);
    appendRow(rqBody, ["C · VietTrust-Anchor (nhãn nhóm)", fmtPct(rq.c_anchor_team.macro_f1), `C − B: ${fmtSignedPct(rq.c_minus_b)}`, fmtInt(rq.c_anchor_team.rows)]);
    appendRow(rqBody, [
      `D · VietTrust-Live primary v1 (${fmtInt(rq.d_live_primary_v1.products)} sản phẩm)`,
      fmtPct(rq.d_live_primary_v1.macro_f1),
      `D − A: ${fmtSignedPct(rq.d_live_primary_v1.d_minus_a)} | D − C: ${fmtSignedPct(rq.d_live_primary_v1.d_minus_c)}`,
      fmtInt(rq.d_live_primary_v1.rows),
    ]);
    byId("rq3c-note").textContent =
      `Chỉ số đồng thuận Cohen's κ: Anchor = ${fmtDec(rq.annotation_kappa.anchor, 3)}, `
      + `Live primary v1 = ${fmtDec(rq.annotation_kappa.live_primary_v1, 3)}. Kết quả RQ3c chỉ mang tính mô tả.`;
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
      `${p.policy} · ${p.label_vi}`,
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
  for (const [name, metrics] of Object.entries(e2e.paired_comparisons || {})) {
    const li = document.createElement("li");
    const c = metrics.contamination;
    const pr = metrics.precision;
    li.textContent = `${name}: chênh lệch contamination ${fmtSignedPct(c?.estimate)} `
      + `[${fmtSignedPct(c?.ci95?.[0])}; ${fmtSignedPct(c?.ci95?.[1])}], `
      + `chênh lệch precision ${fmtSignedPct(pr?.estimate)} `
      + `[${fmtSignedPct(pr?.ci95?.[0])}; ${fmtSignedPct(pr?.ci95?.[1])}].`;
    paired.append(li);
  }
}

function renderMatchGate(mg) {
  byId("matchgate-mode").textContent =
    `Chế độ vận hành hiện tại: ${mg.runtime_mode} (hiển thị trạng thái khớp sản phẩm cho người dùng, không tự động loại review khỏi tổng hợp).`;
  const tbody = byId("matchgate-body");
  tbody.replaceChildren();
  const nat = mg.natural;
  const sw = mg.swap;
  if (nat) {
    appendRow(tbody, [
      "Tự nhiên (VietTrust-Eval Test)",
      fmtInt(nat.items),
      fmtPct(nat.coverage),
      `Loại nhầm (false rejection): ${fmtPct(nat.false_rejection)}`,
      `Gold match: ${fmtInt(nat.gold_match)}, mismatch: ${fmtInt(nat.gold_mismatch)}`,
    ]);
  }
  if (sw) {
    appendRow(tbody, [
      "Ghép chéo (VietTrust-Swap Test)",
      fmtInt(sw.items),
      fmtPct(sw.coverage),
      `Precision: ${fmtPct(sw.precision)}`,
      `Recall: ${fmtPct(sw.recall)} (khác loại: ${fmtPct(sw.different_type_recall)})`,
    ]);
  }
}

function renderModel(model) {
  renderRuntime(model);
  const card = model.model_card || {};
  renderDatasets(card);

  const banner = byId("stage-banner");
  if (model.stage === "release_bundle_verified_g4") {
    banner.hidden = true;
    banner.textContent = "";
  } else if (model.stage === "candidate_pending_g4") {
    banner.textContent = "Bundle ứng viên đang chạy thử — chưa có kết quả đánh giá G4 trên tập Test.";
    banner.hidden = false;
  } else {
    banner.textContent = `Đang chạy phiên bản ${model.model_id} (${model.stage}) — chưa hiệu chỉnh và chưa đánh giá Test.`;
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

  const limits = byId("limitations-list");
  limits.replaceChildren();
  for (const item of model.limitations || []) {
    const li = document.createElement("li");
    li.textContent = item;
    limits.append(li);
  }
  byId("model-content").hidden = false;
}

async function loadModelPage() {
  const statusEl = byId("model-load-status");
  const reloadBtn = byId("reload-model");
  statusEl.textContent = "Đang tải metadata mô hình từ /api/v1/model…";
  statusEl.dataset.kind = "loading";
  reloadBtn.hidden = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    renderModel(model);
    statusEl.textContent = `Đã tải metadata từ bundle ${model.bundle_id} (${model.stage}).`;
    statusEl.dataset.kind = "success";
  } catch (error) {
    byId("model-content").hidden = true;
    statusEl.textContent = `Không thể tải metadata mô hình: ${errorMessage(error)}`;
    statusEl.dataset.kind = "error";
    reloadBtn.hidden = false;
  } finally {
    clearTimeout(timeout);
  }
}

byId("reload-model").addEventListener("click", () => { void loadModelPage(); });
void loadModelPage();
