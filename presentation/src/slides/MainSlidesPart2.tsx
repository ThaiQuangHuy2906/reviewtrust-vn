import { useState } from "react";
import { ConfusionHeatmap, DeltaDotPlot, ForestPlot, LearningCurveChart } from "../components/Charts";
import { MathTex } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import { LABELS, projectLightV2, routeReviewV1, softmaxWithTemp } from "../lib/math";

const fmtVi = (v: number, digits = 2) => `${(v * 100).toFixed(digits).replace(".", ",")}%`;

/* ============================================================================
   SLIDE 07: MODEL LADDER & LOSS STUDY (TRAIN 3-FOLD CV)
   Unboxed Editorial Bar Ladder + Word Segmentation Visual + Loss Threshold Chart
   ============================================================================ */
export function Slide07ModelSelection({ step }: { step: number }) {
  const bs = EV.reviewguard.backboneScreen;
  const findBackbone = (bk: string) =>
    bs.candidates.find((c) => c.backbone === bk && c.selected);
  const findClassical = (model: string, manifest: string) =>
    EV.reviewguard.classicalCv.find((r) => r.model === model && r.manifest === manifest);

  const m4Row = findBackbone("phobert");
  const m4bRow = findBackbone("bamibert");
  const m4vRow = findBackbone("visobert");
  const m2wCv3 = findClassical("M2w", "cv3_row");
  const m2wCv5 = findClassical("M2w", "cv5_row");
  const m1Cv5 = findClassical("M1", "cv5_row");
  const m3Cv5 = findClassical("M3", "cv5_row");
  const m0Cv5 = findClassical("M0", "cv5_row");

  const m4Val = m4Row?.macroF1 ?? 0;
  const m4bVal = m4bRow?.macroF1 ?? 0;
  const m2w3Val = m2wCv3?.macroF1 ?? 0;
  const m4vVal = m4vRow?.macroF1 ?? 0;
  const fmtPp = (delta: number) => `${(delta * 100).toFixed(2).replace(".", ",")}`;

  const cv3Group = [
    {
      name: "PhoBERT-base (chọn làm lõi)",
      code: "M4",
      val: m4Val,
      meta: `lr = 2e-5, L0 (3-seed TB ${fmtVi(bs.mean3SeedsL0)})`,
      color: "var(--blue-brand)",
      highlight: true,
    },
    {
      name: "BamiBERT (2026, văn bản thô)",
      code: "M4-B",
      val: m4bVal,
      meta: "lr = 5e-6, L0 (seed 42)",
      color: "var(--violet-600)",
      highlight: false,
    },
    {
      name: "SVM tuyến tính cân bằng lớp",
      code: "M2w",
      val: m2w3Val,
      meta: `TF-IDF C = 0,5 (chọn trên cv5_row; TB fold ${fmtVi(m2wCv3?.foldMean ?? 0)})`,
      color: "var(--emerald-600)",
      highlight: false,
    },
    {
      name: "ViSoBERT (mạng xã hội)",
      code: "M4-V",
      val: m4vVal,
      meta: "lr = 1e-5, L0 (seed 42)",
      color: "#5c708e",
      highlight: false,
    },
  ];

  const cv5Group = [
    {
      name: "Logistic Regression TF-IDF",
      code: "M1",
      val: m1Cv5?.macroF1 ?? 0,
      meta: `TF-IDF C = 2,0 (TB fold ${fmtVi(m1Cv5?.foldMean ?? 0)})`,
      color: "#8a9bb3",
      highlight: false,
    },
    {
      name: "LightGBM (12 đặc trưng phong cách)",
      code: "M3",
      val: m3Cv5?.macroF1 ?? 0,
      meta: `Độ dài, emoji, dấu câu, lặp ký tự (TB fold ${fmtVi(m3Cv5?.foldMean ?? 0)})`,
      color: "#a3b1c4",
      highlight: false,
    },
    {
      name: "Luôn đoán Bình thường (mốc sàn)",
      code: "M0",
      val: m0Cv5?.macroF1 ?? 0,
      meta: `Không học đặc trưng (TB fold ${fmtVi(m0Cv5?.foldMean ?? 0)})`,
      color: "#cbd5e1",
      highlight: false,
    },
  ];

  const ls = EV.reviewguard.lossStudy;
  const lossRows = [
    { code: "L0", short: "Cross-Entropy chuẩn", name: "Cross-Entropy chuẩn (giữ nguyên)", macro: ls.L0.macroF1, s1: ls.L0.spam1F1, s2: ls.L0.spam2F1, color: "#1b4fd8", selected: true },
    { code: "L1", short: "Trọng số cân bằng", name: "Trọng số cân bằng theo lớp", macro: ls.L1.macroF1, s1: ls.L1.spam1F1, s2: ls.L1.spam2F1, color: "#d97706", selected: false },
    { code: "L2", short: "Hiệu chỉnh logit", name: "Hiệu chỉnh logit theo tần suất", macro: ls.L2.macroF1, s1: ls.L2.spam1F1, s2: ls.L2.spam2F1, color: "#6d28d9", selected: false },
  ];

  const renderBarRow = (
    row: { name: string; code: string; val: number; meta: string; color: string; highlight: boolean },
    idx: number,
  ) => (
    <div
      key={row.code}
      className={`stagger-${Math.min(idx + 1, 5)}`}
      style={{ display: "grid", gridTemplateColumns: "348px 1fr 98px", gap: 16, alignItems: "center" }}
    >
      <div>
        <div
          style={{
            fontFamily: "var(--font-display)",
            fontSize: 18,
            fontWeight: row.highlight ? 800 : 600,
            color: row.highlight ? "var(--blue-700)" : "var(--ink-900)",
            lineHeight: 1.2,
          }}
        >
          {row.name}
        </div>
        <div className="mono" style={{ fontSize: 12.5, color: "var(--ink-500)", marginTop: 2 }}>
          {row.code} ({row.meta})
        </div>
      </div>
      <div style={{ height: row.highlight ? 26 : 20, borderRadius: 8, background: "#e8eef6", overflow: "hidden" }}>
        <div
          className="bar-grow"
          style={{
            width: `${(row.val / 0.82) * 100}%`,
            height: "100%",
            borderRadius: 8,
            background: row.highlight ? "linear-gradient(90deg, #1b4fd8 0%, #3b71f6 100%)" : row.color,
          }}
        />
      </div>
      <div
        className="num-display"
        style={{ textAlign: "right", fontSize: row.highlight ? 24 : 20.5, color: row.highlight ? "var(--blue-700)" : "var(--ink-800)" }}
      >
        {fmtVi(row.val)}
      </div>
    </div>
  );

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.22fr 0.78fr", gap: 40, height: "100%", alignItems: "stretch" }}>
        {/* Left: Protocol-Separated Editorial Ladder (sourced from EV) */}
        <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 14, padding: "4px 0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 10, borderBottom: "1px solid var(--slate-line)" }}>
            <p className="editorial-kicker">POOLED OOF MACRO-F1 TRÊN TRAIN (14.284 DÒNG, SEED {bs.productionSeed})</p>
            <span className="pill pill-blue" style={{ fontSize: 13.5 }}>Sàng lọc N03: {bs.totalFits} lượt fit (3 Transformer)</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 12.5, fontWeight: 800, color: "var(--blue-700)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Nhóm 1: Cùng giao thức cv3_row (3-fold, so trực tiếp)
              </span>
              <span className="mono" style={{ fontSize: 12, color: "var(--ink-500)" }}>M4 &gt; M4-B &gt; M2w &gt; M4-V</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {cv3Group.map((row, idx) => renderBarRow(row, idx))}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 10, paddingTop: 10, borderTop: "1px dashed var(--slate-border)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 12.5, fontWeight: 800, color: "var(--ink-600)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Nhóm 2: Tham chiếu cổ điển cv5_row (5-fold, tách riêng khỏi cv3_row)
              </span>
              <span className="mono" style={{ fontSize: 12, color: "var(--emerald-700)", fontWeight: 700 }}>
                M2w cv5_row = {fmtVi(m2wCv5?.macroF1 ?? 0)}
              </span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {cv5Group.map((row, idx) => renderBarRow(row, idx + 4))}
            </div>
          </div>

          <p className="editorial-sub" style={{ marginTop: "auto", fontSize: 15, paddingTop: 10, borderTop: "1px solid var(--slate-line)", lineHeight: 1.45 }}>
            Số liệu là Pooled OOF Macro-F1 (khác trung bình fold), có selection bias trên Train CV (Dev và Test chưa mở). Đủ 4 chế độ cv5/gcv5/cv3/gcv3 tại Phụ lục C.
          </p>
        </div>

        {/* Right: Learning Curve (How the Model Learns & Stops Overfitting) + Compact RDRSegmenter Strip */}
        <div className="stage-canvas stage-canvas--tinted" style={{ justifyContent: "space-between", gap: 14, padding: "20px 24px" }}>
          <div>
            <p className="editorial-kicker editorial-kicker--emerald">QUÁ TRÌNH HỌC &amp; NGĂN OVERFITTING (M4)</p>
            <h2 className="editorial-heading" style={{ fontSize: 25, marginTop: 4 }}>
              Validation NLL chạm đáy ở epoch 2 → khóa final_epochs = 2
            </h2>
          </div>

          <div style={{ background: "#ffffff", borderRadius: 14, border: "1px solid var(--slate-border)", padding: "10px 12px" }}>
            <LearningCurveChart
              points={EV.reviewguard.learningCurves.M4_cv3_row}
              title="Đường cong học M4 trên cv3_row (Ep 1–4, đủ 9/9 lượt)"
              bestEpoch={EV.reviewguard.architectureParams.M4FinalEpochs}
              height={244}
            />
          </div>

          {/* Compact RDRSegmenter visual cue explaining why PhoBERT leads */}
          <div style={{ background: "#ffffff", borderRadius: 12, border: "1px solid var(--blue-border)", padding: "10px 14px", display: "flex", flexDirection: "column", gap: 7 }}>
            <div style={{ fontSize: 12, fontWeight: 800, color: "var(--blue-700)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
              Lợi thế ngôn ngữ của PhoBERT-base: Tách từ ghép RDRSegmenter
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", fontSize: 14.5 }}>
              <span style={{ color: "var(--ink-600)", fontWeight: 600 }}>“giao hàng nhanh, màn hình đẹp” →</span>
              <span className="mono" style={{ padding: "2px 8px", borderRadius: 6, background: "var(--blue-bg)", border: "1px solid var(--blue-border)", color: "var(--blue-700)", fontWeight: 700 }}>giao_hàng</span>
              <span style={{ color: "var(--ink-700)" }}>nhanh ,</span>
              <span className="mono" style={{ padding: "2px 8px", borderRadius: 6, background: "var(--blue-bg)", border: "1px solid var(--blue-border)", color: "var(--blue-700)", fontWeight: 700 }}>màn_hình</span>
              <span style={{ color: "var(--ink-700)" }}>đẹp</span>
            </div>
          </div>

          <ul className="clean-list clean-list--compact" style={{ gap: 10 }}>
            <li style={{ fontSize: 15.5 }}>
              <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
              <span><strong>Tối ưu hóa:</strong> AdamW (<code>lr = 2e-5</code>, warmup 10%, batch 16), dừng sớm trên 10% tập nội bộ (<code>patience = 2</code>; 2/9 lượt chạy tới Ep 5 không gộp vào TB để tránh thiên lệch sống sót) → refit 2 epoch.</span>
            </li>
            <li style={{ fontSize: 15.5 }}>
              <span className="list-dot" style={{ background: "var(--blue-brand)" }} />
              <span><strong>Vượt BamiBERT (+{fmtPp(m4Val - m4bVal)} pp) &amp; M2w (+{fmtPp(m4Val - m2w3Val)} pp):</strong> giấy phép MIT, chạy ổn định trên 2 vCPU offline.</span>
            </li>
          </ul>
        </div>
      </div>
    );
  }

  // Step 1: Honest Difference Dot Plot (Δ Macro-F1 relative to L0), zero truncated-axis bar distortion!
  const deltaItems = [
    {
      label: "L0: Cross-Entropy chuẩn",
      sublabel: "Mốc đối chứng (giữ nguyên)",
      deltaPp: 0.0,
      absolutePct: ls.L0.macroF1 * 100,
      color: "#1b4fd8",
      statusTag: "Giữ nguyên (D-103)",
    },
    {
      label: "L1: Trọng số cân bằng",
      sublabel: "w_k = N / (4 × n_k)",
      deltaPp: (ls.L1.macroF1 - ls.L0.macroF1) * 100,
      absolutePct: ls.L1.macroF1 * 100,
      color: "#d97706",
      statusTag: "Thấp hơn L0, không đạt +1,10 pp",
    },
    {
      label: "L2: Hiệu chỉnh logit",
      sublabel: "Menon et al. (τ = 1,0)",
      deltaPp: (ls.L2.macroF1 - ls.L0.macroF1) * 100,
      absolutePct: ls.L2.macroF1 * 100,
      color: "#6d28d9",
      statusTag: "Thấp hơn L0, tụt SPAM-2",
    },
  ];

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.22fr 0.78fr", gap: 38, height: "100%", alignItems: "stretch" }}>
      <div className="stage-canvas" style={{ padding: "26px 30px", justifyContent: "space-between", gap: 18, background: "#ffffff" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
          <p className="editorial-kicker">CHÊNH LỆCH MACRO-F1 SO VỚI L0 (PHOBERT-BASE, TRAIN 3-FOLD)</p>
          <span className="pill pill-emerald" style={{ fontSize: 14.5 }}>Ngưỡng đổi loss: ≥ +1,10 pp</span>
        </div>

        <DeltaDotPlot items={deltaItems} thresholdPp={1.10} minPp={-1.5} maxPp={1.5} />

        {/* Detail Table for Macro-F1, SPAM-1, SPAM-2 & NLL */}
        <table className="vt-table vt-table--compact">
          <thead>
            <tr>
              <th>Hàm mất mát</th>
              <th className="num">Macro-F1</th>
              <th className="num">Δ so với L0</th>
              <th className="num">SPAM-1 F1</th>
              <th className="num">SPAM-2 F1</th>
            </tr>
          </thead>
          <tbody>
            {lossRows.map((r) => {
              const dPp = (r.macro - ls.L0.macroF1) * 100;
              const dLabel = Math.abs(dPp) < 0.005 ? "0,00 pp" : `${dPp > 0 ? "+" : "−"}${Math.abs(dPp).toFixed(2).replace(".", ",")} pp`;
              return (
                <tr key={r.code} className={r.selected ? "row-highlight" : ""}>
                  <td><strong>{r.name}</strong> <span className="mono" style={{ color: "var(--ink-500)", fontSize: 14.5 }}>({r.code})</span></td>
                  <td className="num" style={{ fontWeight: 800, color: r.color, fontSize: 19.5 }}>{fmtVi(r.macro)}</td>
                  <td className="num mono" style={{ fontWeight: 700, color: r.selected ? "var(--blue-700)" : "var(--rose-700)", fontSize: 16.5 }}>{dLabel}</td>
                  <td className="num">{fmtVi(r.s1)}</td>
                  <td className="num">{fmtVi(r.s2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="editorial-col" style={{ justifyContent: "space-between", gap: 22, padding: "8px 0" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div>
            <p className="editorial-kicker editorial-kicker--amber">QUY TẮC QUYẾT ĐỊNH ĐĂNG KÝ TRƯỚC</p>
            <h2 className="editorial-heading" style={{ fontSize: 32, marginTop: 8 }}>Ép trọng số lớp làm tăng báo động giả</h2>
          </div>

          <p className="editorial-body" style={{ fontSize: 20 }}>
            Để thay đổi hàm mất mát chuẩn, ứng viên phải vượt ngưỡng dao động giữa các lần chạy:{" "}
            <strong style={{ color: "var(--emerald-700)" }}>≥ +1,10 điểm phần trăm</strong> (trục biểu đồ hiển thị trực tiếp chênh lệch so với mốc 0 của L0).
          </p>

          <ul className="clean-list" style={{ gap: 16 }}>
            <li style={{ fontSize: 19 }}>
              <span className="list-dot" style={{ background: "var(--amber-600)" }} />
              <span><strong>L1 (trọng số cân bằng):</strong> giảm <strong>−0,82 pp</strong> vì đẩy nhiều đánh giá bình thường (NO-SPAM) sang SPAM-1, làm tụt Precision và tăng NLL (0,299 → 0,333).</span>
            </li>
            <li style={{ fontSize: 19 }}>
              <span className="list-dot" style={{ background: "var(--violet-600)" }} />
              <span><strong>L2 (hiệu chỉnh logit):</strong> giảm <strong>−1,10 pp</strong>, hạ cả SPAM-1 (−2,24 pp) lẫn SPAM-2 (−1,90 pp).</span>
            </li>
          </ul>
        </div>

        <div className="callout-strip callout-strip--emerald" style={{ fontSize: 19 }}>
          <strong>Quyết định chốt trước Test (D-103):</strong> Giữ nguyên Cross-Entropy chuẩn (L0) và dùng Temperature Scaling để hiệu chỉnh xác suất.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 08: NEURAL ARCHITECTURES M4 & M5 (TRUE SCIENTIFIC VISUALIZATION)
   Shows Token Masking, 12-Layer Transformer, Masked Mean Pooling, Attention & 6-Block Fusion
   ============================================================================ */
export function Slide08NeuralArchitecture({ step }: { step: number }) {
  if (step === 0) {
    const tokens = [
      { t: "<s>", keep: false },
      { t: "Pin", keep: true },
      { t: "dùng", keep: true },
      { t: "ổn", keep: true },
      { t: "màn_hình", keep: true },
      { t: "</s>", keep: false },
      { t: "<pad>", keep: false },
    ];
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 18 }}>
        <div className="stage-canvas" style={{ flex: 1, justifyContent: "space-between", padding: "22px 28px", background: "#ffffff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <p className="editorial-kicker">MÔ HÌNH CHỈ ĐỌC ĐÁNH GIÁ (M4, ĐANG TRIỂN KHAI)</p>
            <span className="pill pill-blue mono" style={{ fontSize: 14.5 }}>135.196.676 tham số (2 epoch, AdamW lr = 2e-5)</span>
          </div>

          {/* Rich Layered Neural Architecture SVG (NOT 5 plain rectangles!) */}
          <svg viewBox="0 0 1680 420" width="100%" style={{ flex: 1 }} role="img" aria-label="Sơ đồ mạng nơ-ron M4 thể hiện chuỗi token PhoBERT, 12 tầng Transformer, Masked Mean Pooling, tầng chiếu và Softmax hiệu chỉnh">
            <defs>
              <marker id="arN" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
                <path d="M0 1 L10 5 L0 9 Z" fill="#1b4fd8" />
              </marker>
              <marker id="arNV" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
                <path d="M0 1 L10 5 L0 9 Z" fill="#6d28d9" />
              </marker>
              <marker id="arNE" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
                <path d="M0 1 L10 5 L0 9 Z" fill="#0a8465" />
              </marker>
              <linearGradient id="projFunnel" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#eff5ff" />
                <stop offset="100%" stopColor="#dbeafe" />
              </linearGradient>
            </defs>

            {/* Stage headers */}
            <text x="128" y="24" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#55657e">1. CHUỖI TOKEN (N ≤ 256)</text>
            <text x="448" y="24" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#1540b8">2. BỘ MÃ HÓA NGÔN NGỮ</text>
            <text x="840" y="24" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#5b21b6">3. MASKED MEAN POOLING</text>
            <text x="1222" y="24" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#1540b8">4. TẦNG CHIẾU &amp; LOGIT</text>
            <text x="1541" y="24" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#046c50">5. XÁC SUẤT HIỆU CHỈNH</text>

            {/* 1. Tokenized Sequence Column */}
            <rect x="14" y="42" width="228" height="352" rx="16" fill="#f8fafd" stroke="#cbd5e1" strokeWidth="1.6" />
            {tokens.map((tok, i) => {
              const y = 60 + i * 44;
              return (
                <g key={tok.t}>
                  <rect
                    x="32"
                    y={y}
                    width="192"
                    height="34"
                    rx="8"
                    fill={tok.keep ? "#ffffff" : "#eef2f7"}
                    stroke={tok.keep ? "#93c5fd" : "#cbd5e1"}
                    strokeDasharray={tok.keep ? "" : "4 3"}
                    strokeWidth="1.5"
                  />
                  <text
                    x="128"
                    y={y + 22}
                    textAnchor="middle"
                    fontFamily="var(--font-mono)"
                    fontSize="14.5"
                    fontWeight={tok.keep ? "700" : "500"}
                    fill={tok.keep ? "#0c172a" : "#8090a8"}
                  >
                    {tok.t}
                  </text>
                </g>
              );
            })}
            <text x="128" y="382" textAnchor="middle" fontSize="13.5" fontWeight="600" fill="#4c5f79">Cắt nguyên đơn vị từ</text>

            <line x1="246" y1="214" x2="294" y2="214" stroke="#1b4fd8" strokeWidth="3" markerEnd="url(#arN)" />

            {/* 2. 12-Layer Stacked Transformer Visual */}
            <g>
              {/* Back depth layers */}
              <rect x="320" y="54" width="268" height="296" rx="16" fill="#dbeafe" stroke="#93c5fd" strokeWidth="1.5" />
              <rect x="311" y="64" width="268" height="296" rx="16" fill="#eff5ff" stroke="#60a5fa" strokeWidth="1.8" />
              <rect x="302" y="74" width="268" height="296" rx="16" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.8" />
              <text x="436" y="114" textAnchor="middle" fontFamily="var(--font-display)" fontSize="24" fontWeight="800" fill="#0c172a">PhoBERT-base</text>
              <text x="436" y="142" textAnchor="middle" fontSize="16" fontWeight="600" fill="#1540b8">12 tầng Transformer</text>
              {/* Mini layer stripes */}
              {[0, 1, 2, 3, 4].map((l) => (
                <g key={l}>
                  <rect x="330" y={162 + l * 26} width="212" height="19" rx="5" fill={l === 4 ? "#1b4fd8" : "#eff5ff"} stroke="#93c5fd" strokeWidth="1" />
                  <text x="436" y={175 + l * 26} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="11.5" fontWeight="700" fill={l === 4 ? "#ffffff" : "#1540b8"}>
                    {l === 0 ? "Layer 1: Self-Attention" : l === 1 ? "Layer 2: Feed-Forward" : l === 2 ? "⋯" : l === 3 ? "Layer 11: Context" : "Layer 12 → H ∈ ℝ^(N×768)"}
                  </text>
                </g>
              ))}
              <text x="436" y="324" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="700" fill="#1b4fd8">Tensor [B, N, 768]</text>
              <text x="436" y="352" textAnchor="middle" fontSize="14.5" fontWeight="600" fill="#4c5f79">Tinh chỉnh toàn bộ trọng số</text>
            </g>

            <line x1="592" y1="214" x2="640" y2="214" stroke="#6d28d9" strokeWidth="3" markerEnd="url(#arNV)" />

            {/* 3. Visual Masked Mean Pooling Matrix (shows m_i = 0 vs m_i = 1!) */}
            <rect x="648" y="42" width="384" height="352" rx="16" fill="#faf8ff" stroke="#c4b5fd" strokeWidth="2.2" />
            {tokens.map((tok, i) => {
              const y = 64 + i * 44;
              return (
                <g key={`m-${tok.t}`}>
                  {/* Hidden vector H_i bar */}
                  <rect x="668" y={y} width="128" height="28" rx="6" fill={tok.keep ? "#ede9fe" : "#f1f5f9"} stroke={tok.keep ? "#7c3aed" : "#cbd5e1"} strokeWidth="1.5" />
                  <text x="732" y={y + 19} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="700" fill={tok.keep ? "#5b21b6" : "#94a3b8"}>
                    {tok.keep ? `H_${i} (768)` : `${tok.t} × 0`}
                  </text>
                  {/* Mask badge m_i */}
                  <circle cx="826" cy={y + 14} r="13" fill={tok.keep ? "#0a8465" : "#e2e8f0"} />
                  <text x="826" y={y + 19} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="800" fill={tok.keep ? "#ffffff" : "#647690"}>
                    {tok.keep ? "1" : "0"}
                  </text>
                  {/* Converging lines only for kept tokens */}
                  {tok.keep && (
                    <path d={`M 840 ${y + 14} C 878 ${y + 14}, 882 214, 912 214`} fill="none" stroke="#6d28d9" strokeWidth="2.2" opacity="0.72" />
                  )}
                </g>
              );
            })}
            {/* Mean node & output vector h_r */}
            <circle cx="932" cy="214" r="24" fill="#6d28d9" />
            <text x="932" y="220" textAnchor="middle" fontFamily="var(--font-display)" fontSize="18" fontWeight="800" fill="#ffffff">μ</text>
            <rect x="966" y="172" width="52" height="84" rx="10" fill="#ede9fe" stroke="#6d28d9" strokeWidth="2" />
            <text x="992" y="210" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15" fontWeight="800" fill="#4c1d95">h_r</text>
            <text x="992" y="232" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="12.5" fontWeight="700" fill="#6d28d9">768</text>
            <text x="840" y="382" textAnchor="middle" fontSize="13.5" fontWeight="600" fill="#5b21b6">Bỏ &lt;s&gt;, &lt;/s&gt;, &lt;pad&gt;; chỉ trung bình token nội dung</text>

            <line x1="1032" y1="214" x2="1064" y2="214" stroke="#1b4fd8" strokeWidth="3" markerEnd="url(#arN)" />

            {/* 4. Dimensionality-Scaled Projection Funnel (768 -> 256 -> 4) */}
            <g>
              <polygon points="1072,88 1202,136 1202,292 1072,340" fill="url(#projFunnel)" stroke="#1b4fd8" strokeWidth="2.4" strokeLinejoin="round" />
              <text x="1136" y="192" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="800" fill="#0c172a">768 → 256</text>
              <text x="1136" y="220" textAnchor="middle" fontSize="13.5" fontWeight="600" fill="#1540b8">LayerNorm</text>
              <text x="1136" y="242" textAnchor="middle" fontSize="13.5" fontWeight="600" fill="#1540b8">GELU, Drop 0,2</text>

              <text x="1250" y="198" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="12.5" fontWeight="800" fill="#1540b8">r ∈ ℝ^256</text>
              <line x1="1206" y1="214" x2="1290" y2="214" stroke="#1b4fd8" strokeWidth="2.6" markerEnd="url(#arN)" />

              <rect x="1296" y="148" width="76" height="132" rx="12" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.4" />
              <text x="1334" y="186" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="700" fill="#1540b8">256→4</text>
              <text x="1334" y="220" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="22" fontWeight="800" fill="#0c172a">z</text>
              <text x="1334" y="250" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="600" fill="#4c5f79">∈ ℝ^4</text>
            </g>

            <line x1="1376" y1="214" x2="1408" y2="214" stroke="#0a8465" strokeWidth="3" markerEnd="url(#arNE)" />

            {/* 5. Calibrated Softmax Output */}
            <g>
              <rect x="1414" y="70" width="254" height="300" rx="16" fill="#ecfdf6" stroke="#0a8465" strokeWidth="2.8" />
              <text x="1541" y="108" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="20" fontWeight="800" fill="#064e3b">Softmax(z / T)</text>
              <rect x="1450" y="122" width="182" height="30" rx="8" fill="#ffffff" stroke="#6ee7b7" />
              <text x="1541" y="142" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15.5" fontWeight="700" fill="#046c50">T = 1,212031</text>

              {[
                { l: "NO-SPAM", c: "#0a8465", w: 140 },
                { l: "SPAM-1", c: "#6d28d9", w: 30 },
                { l: "SPAM-2", c: "#d97706", w: 48 },
                { l: "SPAM-3", c: "#d91c48", w: 26 },
              ].map((b, idx) => (
                <g key={b.l} transform={`translate(1434, ${172 + idx * 31})`}>
                  <text x="0" y="14" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="700" fill="#33455e">{b.l}</text>
                  <rect x="74" y="4" width="134" height="12" rx="6" fill="#d1fae5" />
                  <rect x="74" y="4" width={b.w * 0.88} height="12" rx="6" fill={b.c} />
                </g>
              ))}
              <text x="1541" y="312" textAnchor="middle" fontSize="14.5" fontWeight="700" fill="#046c50">Giữ nguyên argmax</text>
              <text x="1541" y="335" textAnchor="middle" fontSize="12.5" fontWeight="600" fill="#4c5f79">(Thanh minh họa,</text>
              <text x="1541" y="352" textAnchor="middle" fontSize="12.5" fontWeight="600" fill="#4c5f79">không phải kích hoạt thật)</text>
            </g>
          </svg>
        </div>

        {/* Clean Math Equations Bar */}
        <div className="grid-2" style={{ gap: 24 }}>
          <div className="formula-box" style={{ display: "flex", flexDirection: "column", gap: 4, justifyContent: "center" }}>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 13.5, fontWeight: 700, color: "var(--violet-700)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
              Masked Mean Pooling (chỉ lấy token nội dung)
            </div>
            <MathTex display tex={String.raw`h_r = \frac{\sum_{i=1}^{N} m_i\, H_i}{\max\!\left(1,\, \sum_{i=1}^{N} m_i\right)}, \quad m_i = a_i \land \neg s_i`} />
          </div>
          <div className="formula-box" style={{ display: "flex", flexDirection: "column", gap: 4, justifyContent: "center" }}>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 13.5, fontWeight: 700, color: "var(--emerald-700)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
              Hiệu chỉnh nhiệt độ (khớp 1 lần trên tập Dev)
            </div>
            <MathTex display tex={String.raw`p_c(x) = \frac{\exp(z_c / T)}{\sum_{j=0}^{3}\exp(z_j / T)}, \quad q(x) = 1 - p_{\text{NO}}(x)`} />
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Enlarged Full-Width M5 ContextTrust Architecture (VT-08: exact attention math, fresh pretrained review branch, frozen cache vs trainable projection)
  const dc = EV.reviewguard.architectureParams.descriptionCache;
  const m5CalT = EV.reviewguard.calibration.devInSample.M5.temperature;

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 14 }}>
      <div className="stage-canvas" style={{ flex: 1, padding: "18px 24px", justifyContent: "space-between", background: "#ffffff", gap: 8 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "nowrap" }}>
          <p className="editorial-kicker editorial-kicker--violet">
            KIẾN TRÚC NGỮ CẢNH M5 (CONTEXTTRUST): TÁCH BẠCH THÀNH PHẦN HUẤN LUYỆN VÀ ĐÓNG BĂNG
          </p>
          <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
            <span className="pill pill-blue" style={{ fontSize: 13, padding: "3px 10px" }}>
              <span style={{ width: 14, height: 10, borderRadius: 3, background: "#eff5ff", border: "2px solid #1b4fd8", display: "inline-block" }} />
              Huấn luyện trong M5 (135,67M)
            </span>
            <span className="pill pill-slate" style={{ fontSize: 13, padding: "3px 10px" }}>
              <span style={{ width: 14, height: 10, borderRadius: 3, background: "#f8fafc", border: "2px dashed #64748b", display: "inline-block" }} />
              Đóng băng pretrained &amp; cache
            </span>
            <span className="pill pill-amber" style={{ fontSize: 13, padding: "3px 10px" }}>
              <span style={{ width: 14, height: 10, borderRadius: 3, background: "#ffffff", border: "2px dotted #d97706", display: "inline-block" }} />
              Tất định (0 train)
            </span>
          </div>
        </div>

        <svg
          viewBox="0 0 1700 478"
          width="100%"
          style={{ flex: 1, minHeight: 0 }}
          role="img"
          aria-label="Sơ đồ kiến trúc M5 ContextTrust tách bạch nhánh đánh giá khởi tạo mới từ pretrained, bộ mã hóa mô tả đóng băng cache 1.637 mô tả thành 3.402 cửa sổ, tầng chiếu mô tả huấn luyện, chú ý theo đánh giá và hợp nhất 6 khối 1.057 chiều"
        >
          <defs>
            <marker id="arM5B" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M0 1 L10 5 L0 9 Z" fill="#1b4fd8" />
            </marker>
            <marker id="arM5V" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M0 1 L10 5 L0 9 Z" fill="#6d28d9" />
            </marker>
            <marker id="arM5A" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M0 1 L10 5 L0 9 Z" fill="#d97706" />
            </marker>
          </defs>

          {/* Column Stage Headers */}
          <text x="176" y="20" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13" fontWeight="700" fill="#55657e">1. ĐẦU VÀO &amp; BỘ MÃ HÓA</text>
          <text x="534" y="20" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13" fontWeight="700" fill="#1540b8">2. CHIẾU HUẤN LUYỆN (256 CHIỀU)</text>
          <text x="916" y="20" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13" fontWeight="700" fill="#5b21b6">3. CHÚ Ý THEO ĐÁNH GIÁ</text>
          <text x="1414" y="20" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13" fontWeight="700" fill="#046c50">4. HỢP NHẤT 6 KHỐI &amp; ĐẦU PHÂN LOẠI</text>

          {/* ROW A: Review Branch (TRAINABLE in M5, fresh from pretrained vinai/phobert-base) */}
          <rect x="12" y="34" width="328" height="108" rx="14" fill="#eff5ff" stroke="#1b4fd8" strokeWidth="2.6" />
          <rect x="24" y="44" width="304" height="22" rx="6" fill="#dbeafe" />
          <text x="176" y="59" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#1540b8">NHÁNH ĐÁNH GIÁ (TRAIN TRONG M5)</text>
          <text x="26" y="86" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="800" fill="#0c172a">PhoBERT-base (cùng cấu trúc M4)</text>
          <text x="26" y="107" fontSize="12.5" fontWeight="600" fill="#33455e">Khởi tạo mới từ pretrained, không dùng M4</text>
          <text x="26" y="129" fontFamily="var(--font-mono)" fontSize="14" fontWeight="700" fill="#1540b8">Masked Mean → h_r ∈ ℝ^768</text>

          <line x1="342" y1="88" x2="369" y2="88" stroke="#1b4fd8" strokeWidth="2.8" markerEnd="url(#arM5B)" />

          <rect x="376" y="34" width="316" height="108" rx="14" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.6" />
          <rect x="388" y="44" width="292" height="22" rx="6" fill="#dbeafe" />
          <text x="534" y="59" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#1540b8">CHIẾU ĐÁNH GIÁ (HUẤN LUYỆN)</text>
          <text x="392" y="86" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#0c172a">Linear(768→256) → LN → GELU</text>
          <text x="392" y="107" fontSize="12.5" fontWeight="600" fill="#33455e">Dropout(0,2) (tinh chỉnh riêng trong M5)</text>
          <text x="392" y="129" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#1540b8">r ∈ ℝ^256 (vector cột)</text>

          {/* ROW B: Description Branch (FROZEN Pretrained Cache -> TRAINABLE Projection) */}
          <rect x="12" y="160" width="328" height="166" rx="14" fill="#f8fafc" stroke="#64748b" strokeWidth="2.4" strokeDasharray="7 4" />
          <rect x="24" y="170" width="304" height="22" rx="6" fill="#e2e8f0" />
          <text x="176" y="185" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#33455e">ĐÓNG BĂNG PRETRAINED &amp; CACHE (0 TRAIN)</text>
          <text x="26" y="212" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="800" fill="#0c172a">PhoBERT mô tả đóng băng (detached)</text>
          {["h_d,1", "h_d,2", "h_d,3", "h_d,4"].map((label, i) => (
            <g key={label} transform={`translate(${26 + i * 78}, 223)`}>
              <rect width="68" height="32" rx="7" fill="#ffffff" stroke="#94a3b8" strokeWidth="1.5" strokeDasharray="4 3" />
              <text x="34" y="21" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="12.5" fontWeight="700" fill="#475569">{label}</text>
            </g>
          ))}
          <text x="26" y="275" fontSize="13" fontWeight="700" fill="#0c172a">
            {dc.uniqueDescriptions.toLocaleString("vi-VN")} mô tả riêng → {dc.totalWindows.toLocaleString("vi-VN")} cửa sổ cache
          </text>
          <text x="26" y="296" fontSize="12.5" fontWeight="600" fill="#4c5f79">K ≤ 4 cửa sổ, L = 254 (chỉ số half-up)</text>
          <text x="26" y="316" fontFamily="var(--font-mono)" fontSize="12" fontWeight="700" fill="#475569">h_d,j ∈ ℝ^768 (không truyền gradient)</text>

          <line x1="342" y1="243" x2="369" y2="243" stroke="#6d28d9" strokeWidth="2.8" markerEnd="url(#arM5V)" />

          <rect x="376" y="160" width="316" height="166" rx="14" fill="#faf8ff" stroke="#6d28d9" strokeWidth="2.6" />
          <rect x="388" y="170" width="292" height="22" rx="6" fill="#ede9fe" />
          <text x="534" y="185" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#5b21b6">TẦNG CHIẾU MÔ TẢ (HUẤN LUYỆN)</text>
          <text x="392" y="213" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#0c172a">Linear(768→256) → LN → GELU</text>
          <text x="392" y="234" fontSize="12.5" fontWeight="600" fill="#33455e">Dropout(0,2) (học riêng cho nhánh mô tả)</text>
          {["d_1", "d_2", "d_3", "d_4"].map((label, i) => (
            <g key={label} transform={`translate(${392 + i * 74}, 246)`}>
              <rect width="64" height="32" rx="7" fill="#ffffff" stroke="#7c3aed" strokeWidth="1.6" />
              <text x="32" y="21" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="800" fill="#5b21b6">{label}</text>
            </g>
          ))}
          <text x="392" y="298" fontFamily="var(--font-mono)" fontSize="14" fontWeight="800" fill="#5b21b6">d_j ∈ ℝ^256 → D ∈ ℝ^(K×256)</text>
          <text x="392" y="317" fontSize="12.5" fontWeight="600" fill="#4c5f79">Mỗi hàng j của ma trận D là vector d_jᵀ</text>

          {/* ROW C: Category Embedding (Trainable) + Copy Containment (Deterministic) */}
          <rect x="12" y="344" width="328" height="102" rx="14" fill="#fffbeb" stroke="#d97706" strokeWidth="2.4" />
          <rect x="24" y="354" width="304" height="22" rx="6" fill="#fef3c7" />
          <text x="176" y="369" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#92400e">DANH MỤC (EMBEDDING HUẤN LUYỆN)</text>
          <text x="26" y="397" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="800" fill="#0c172a">Emb(|V_fold|+1, 32) → c ∈ ℝ^32</text>
          <text x="26" y="418" fontSize="12.5" fontWeight="600" fill="#78350f">Từ điển khớp trong từng fold (không rò rỉ)</text>
          <text x="26" y="436" fontSize="12" fontWeight="600" fill="#92400e">Chỉ số 0 = thiếu/chưa thấy (vector 0 cố định)</text>

          <rect x="376" y="344" width="316" height="102" rx="14" fill="#ffffff" stroke="#d97706" strokeWidth="2" strokeDasharray="3 3" />
          <rect x="388" y="354" width="292" height="22" rx="6" fill="#fef3c7" />
          <text x="534" y="369" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#92400e">TÍN HIỆU CHÉP (TẤT ĐỊNH, 0 TRAIN)</text>
          <text x="392" y="397" fontFamily="var(--font-mono)" fontSize="15" fontWeight="800" fill="#b45309">s ∈ [0, 1] ⊂ ℝ^1</text>
          <text x="392" y="418" fontSize="12.5" fontWeight="600" fill="#33455e">copy_containment: tỷ lệ 5-gram ký tự</text>
          <text x="392" y="436" fontSize="12" fontWeight="600" fill="#4c5f79">của đánh giá xuất hiện trong mô tả SP</text>

          {/* Connectors into Attention & Direct Skip to Fusion (Zero Crossing!) */}
          <path d="M 692 64 L 1213 64 L 1213 101" fill="none" stroke="#1b4fd8" strokeWidth="2.8" markerEnd="url(#arM5B)" />
          <text x="952" y="56" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="12.5" fontWeight="700" fill="#1540b8">
            r ∈ ℝ^256 (truyền trực tiếp sang khối hợp nhất)
          </text>
          <path d="M 692 108 C 712 108, 712 178, 729 178" fill="none" stroke="#1b4fd8" strokeWidth="2.8" markerEnd="url(#arM5B)" />
          <line x1="692" y1="243" x2="729" y2="243" stroke="#6d28d9" strokeWidth="2.8" markerEnd="url(#arM5V)" />

          {/* COLUMN 3: Review-Guided Attention Module */}
          <rect x="736" y="108" width="360" height="270" rx="16" fill="#f5f3ff" stroke="#6d28d9" strokeWidth="2.6" />
          <rect x="752" y="119" width="328" height="23" rx="6" fill="#ede9fe" />
          <text x="916" y="135" textAnchor="middle" fontFamily="var(--font-display)" fontSize="11.5" fontWeight="800" fill="#5b21b6">CHÚ Ý THEO ĐÁNH GIÁ (SCALED DOT-PRODUCT)</text>

          <rect x="752" y="151" width="328" height="56" rx="10" fill="#ffffff" stroke="#c4b5fd" strokeWidth="1.5" />
          <text x="916" y="174" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14" fontWeight="800" fill="#0c172a">a_j = softmax_j(rᵀd_j / √256)</text>
          <text x="916" y="197" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13" fontWeight="700" fill="#5b21b6">α = softmax(D r / √256) (đệm = −∞)</text>

          {[
            { l: "a₁", h: 16 },
            { l: "a₂", h: 44 },
            { l: "a₃", h: 24 },
            { l: "a₄", h: 12 },
          ].map((a, i) => (
            <g key={a.l} transform={`translate(${790 + i * 72}, 216)`}>
              <rect x="6" y={46 - a.h} width="34" height={a.h} rx="5" fill="#7c3aed" opacity={a.h > 30 ? 1 : 0.45} />
              <text x="23" y="64" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="13.5" fontWeight="700" fill="#5b21b6">{a.l}</text>
            </g>
          ))}
          <text x="916" y="312" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#5b21b6">d = Σ_j a_j d_j = Dᵀα ∈ ℝ^256</text>
          <text x="916" y="336" textAnchor="middle" fontSize="12.5" fontWeight="600" fill="#33455e">Softmax theo trục cửa sổ j = 1…K (che đệm −∞)</text>
          <text x="916" y="360" textAnchor="middle" fontSize="12" fontWeight="600" fill="#647690">(trọng số minh họa, không phải kích hoạt thật)</text>

          {/* Arrow Attention -> Fusion */}
          <line x1="1096" y1="243" x2="1133" y2="243" stroke="#6d28d9" strokeWidth="3" markerEnd="url(#arM5V)" />

          {/* Bottom Collector Bus for c and s into Fusion (Zero Crossing!) */}
          <path d="M 176 446 L 176 464 L 1628 464 L 1628 385" fill="none" stroke="#d97706" strokeWidth="2.8" markerEnd="url(#arM5A)" />
          <line x1="534" y1="446" x2="534" y2="464" stroke="#d97706" strokeWidth="2.8" />
          <circle cx="534" cy="464" r="4.5" fill="#d97706" />
          <text x="1140" y="456" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="12.5" fontWeight="700" fill="#b45309">
            c ∈ ℝ^32, s ∈ [0, 1] ⊂ ℝ^1
          </text>

          {/* COLUMN 4: 6-Block Fusion Strip & Classifier */}
          <rect x="1140" y="108" width="548" height="270" rx="16" fill="#ecfdf6" stroke="#0a8465" strokeWidth="2.8" />
          <rect x="1160" y="119" width="508" height="23" rx="6" fill="#d1fae5" />
          <text x="1414" y="135" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12" fontWeight="800" fill="#046c50">HỢP NHẤT 6 KHỐI (1.057 CHIỀU) → ĐẦU PHÂN LOẠI (HUẤN LUYỆN)</text>

          <g transform="translate(1162, 154)">
            <rect x="0" y="0" width="102" height="56" rx="8" fill="#1b4fd8" />
            <text x="51" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="800" fill="#fff">r</text>
            <text x="51" y="45" textAnchor="middle" fontSize="12.5" fill="#dbeafe">256</text>

            <rect x="108" y="0" width="102" height="56" rx="8" fill="#6d28d9" />
            <text x="159" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="800" fill="#fff">d</text>
            <text x="159" y="45" textAnchor="middle" fontSize="12.5" fill="#ede9fe">256</text>

            <rect x="216" y="0" width="102" height="56" rx="8" fill="#0a8465" />
            <text x="267" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15.5" fontWeight="800" fill="#fff">|r − d|</text>
            <text x="267" y="45" textAnchor="middle" fontSize="12.5" fill="#d1fae5">256</text>

            <rect x="324" y="0" width="102" height="56" rx="8" fill="#0d9488" />
            <text x="375" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15.5" fontWeight="800" fill="#fff">r ⊙ d</text>
            <text x="375" y="45" textAnchor="middle" fontSize="12.5" fill="#ccfbf1">256</text>

            <rect x="432" y="0" width="38" height="56" rx="7" fill="#d97706" />
            <text x="451" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#fff">c</text>
            <text x="451" y="45" textAnchor="middle" fontSize="12" fill="#fef3c7">32</text>

            <rect x="476" y="0" width="28" height="56" rx="7" fill="#b45309" />
            <text x="490" y="25" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#fff">s</text>
            <text x="490" y="45" textAnchor="middle" fontSize="12" fill="#fef3c7">1</text>
          </g>

          <rect x="1162" y="224" width="504" height="66" rx="10" fill="#ffffff" stroke="#6ee7b7" strokeWidth="1.6" />
          <text x="1414" y="250" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#0c172a">
            Linear(1057→256) → LN → GELU → Drop(0,3)
          </text>
          <text x="1414" y="276" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="800" fill="#046c50">
            → Linear(256→4) → Logit z ∈ ℝ^4
          </text>

          <text x="1414" y="318" textAnchor="middle" fontSize="14.5" fontWeight="700" fill="#046c50">
            Softmax(z / T) với T = {m5CalT.toFixed(3).replace(".", ",")} trên Dev (đối chứng RQ1)
          </text>
          <text x="1414" y="346" textAnchor="middle" fontSize="13" fontWeight="600" fill="#4c5f79">
            135,67M tham số train (+469k so với M4); huấn luyện độc lập với M4
          </text>
        </svg>

        <div style={{ fontSize: 14.5, color: "var(--ink-700)", paddingTop: 6, borderTop: "1px solid var(--slate-line)", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
          <span>
            <strong style={{ color: "var(--violet-700)" }}>Động cơ thử nghiệm RQ1:</strong> M5 thêm +469k tham số huấn luyện và cache đóng băng {dc.uniqueDescriptions.toLocaleString("vi-VN")} mô tả ({dc.totalWindows.toLocaleString("vi-VN")} cửa sổ) giữ vừa GPU 8 GiB; độ phức tạp này có giúp tổng quát hóa sang sản phẩm mới không được kiểm chứng tại Slide 11.
          </span>
          <span className="mono" style={{ fontSize: 13.5, fontWeight: 700, color: "var(--emerald-700)", whiteSpace: "nowrap" }}>
            M4: 135,20M (triển khai) | M5: 135,67M (RQ1)
          </span>
        </div>
      </div>

      {/* Bottom KaTeX Formula Bar: Exact Attention + 6-Block Fusion (Zero Horizontal Overflow) */}
      <div style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 18 }}>
        <div className="formula-box" style={{ padding: "10px 16px", fontSize: 16.5, display: "flex", flexDirection: "column", gap: 3, justifyContent: "center" }}>
          <div style={{ fontFamily: "var(--font-display)", fontSize: 12, fontWeight: 700, color: "var(--violet-700)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Chú ý theo đánh giá (trục cửa sổ j = 1…K, che đệm −∞)
          </div>
          <MathTex
            display
            tex={String.raw`a_j = \operatorname{softmax}_j\!\left(\frac{r \cdot d_j}{\sqrt{256}}\right),\;\; \alpha = \operatorname{softmax}\!\left(\frac{D r}{\sqrt{256}}\right),\;\; d = \sum_{j=1}^{K} a_j d_j = D^\top \alpha \in \mathbb{R}^{256}`}
          />
        </div>
        <div className="formula-box" style={{ padding: "10px 16px", fontSize: 16.5, display: "flex", flexDirection: "column", gap: 3, justifyContent: "center" }}>
          <div style={{ fontFamily: "var(--font-display)", fontSize: 12, fontWeight: 700, color: "var(--emerald-700)", textTransform: "uppercase", letterSpacing: "0.07em" }}>
            Hợp nhất 6 khối (<span style={{ textTransform: "none" }}>D ∈ ℝ^(K×256), r ∈ ℝ^256</span>)
          </div>
          <MathTex
            display
            tex={String.raw`z_{\text{fuse}} = \bigl[\,\underbrace{r}_{256};\; \underbrace{d}_{256};\; \underbrace{|r-d|}_{256};\; \underbrace{r\odot d}_{256};\; \underbrace{c}_{32};\; \underbrace{s}_{1}\,\bigr] \in \mathbb{R}^{1057}`}
          />
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 09: DEDICATED WORKED EXAMPLE FOR REVIEWGUARD
   Step-by-Step Horizontal Transformation Flow (Review -> Tokens -> Logits -> Softmax -> Routing)
   VT-03: Illustrative math simulation only; describes probability & routing shift, never prediction correctness.
   ============================================================================ */
export function Slide09WorkedExampleGuard({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const calT = EV.reviewguard.calibration.devInSample.M4.temperature;
  const [temp, setTemp] = useState<number>(Number(calT.toFixed(3)));

  const scenarios = [
    {
      title: "Kịch bản 1: Nhận xét về sản phẩm",
      short: "Nhận xét sản phẩm",
      raw: "Pin dùng cả ngày ổn, màn hình sáng đẹp nhưng loa ngoài hơi nhỏ.",
      cues: [
        { label: "Pin dùng cả ngày ổn", tone: "emerald" as const },
        { label: "màn hình sáng đẹp", tone: "emerald" as const },
        { label: "loa ngoài hơi nhỏ", tone: "blue" as const },
      ],
      cueNote: "Nêu trực tiếp 3 khía cạnh phần cứng của sản phẩm.",
      tokens: ["Pin", "dùng", "cả", "ngày", "ổn", ",", "màn_hình", "sáng", "đẹp", "nhưng", "loa", "ngoài", "hơi", "nhỏ", "."],
      logits: [2.45, -1.25, -0.55, -0.95] as readonly [number, number, number, number],
      ruleNote: "argmax = NO-SPAM và p_NO ≥ 50% → giữ làm bằng chứng sản phẩm.",
      explain: "",
    },
    {
      title: "Kịch bản 2: Chỉ khen giao hàng và đóng gói",
      short: "Khen giao hàng",
      raw: "Shop giao siêu nhanh trong 1 ngày, bọc chống sốc cẩn thận lắm ạ!",
      cues: [
        { label: "Shop giao siêu nhanh", tone: "amber" as const },
        { label: "bọc chống sốc cẩn thận", tone: "amber" as const },
      ],
      cueNote: "Chỉ nhận xét dịch vụ & đóng gói, không đề cập chất lượng máy.",
      tokens: ["Shop", "giao", "siêu", "nhanh", "trong", "1", "ngày", ",", "bọc", "chống_sốc", "cẩn_thận", "lắm", "ạ", "!"],
      logits: [-0.20, -1.35, 1.95, -0.85] as readonly [number, number, number, number],
      ruleNote: "argmax = SPAM-2 → tách riêng sang mục Dịch vụ & người bán, không xóa.",
      explain: "Trong mô phỏng này, xác suất cao nhất thuộc SPAM-2 → Router tách sang mục Dịch vụ & người bán thay vì xóa.",
    },
    {
      title: "Kịch bản 3: Ca ranh giới (Hiệu ứng nhiệt độ T trên logit giả lập)",
      short: "Ca ranh giới",
      raw: "Hàng ổn nha shop giao nhanh lắm 😍😍😍",
      cues: [
        { label: "Hàng ổn nha", tone: "blue" as const },
        { label: "shop giao nhanh", tone: "amber" as const },
        { label: "😍😍😍", tone: "violet" as const },
      ],
      cueNote: "Pha trộn khen rất ngắn, lời khen shop và chuỗi emoji.",
      tokens: ["Hàng", "ổn", "nha", "shop", "giao", "nhanh", "lắm", "😍😍😍"],
      logits: [1.30, 0.05, 0.15, 0.02] as readonly [number, number, number, number],
      ruleNote: "argmax = NO-SPAM nhưng q = 1 − p_NO > 50% → tách sang Chưa rõ ràng.",
      explain: "",
    },
  ];

  const sc = scenarios[Math.min(step, scenarios.length - 1)];
  const activeTemp = staticMode ? Number(calT.toFixed(3)) : temp;
  const normalizedText = projectLightV2(sc.raw);
  const res = softmaxWithTemp(sc.logits, activeTemp);
  const rawCmp = softmaxWithTemp(sc.logits, 1.0);
  const calCmp = softmaxWithTemp(sc.logits, calT);
  const route = routeReviewV1(res.probs);

  const staticSc0Cal = softmaxWithTemp(scenarios[0].logits, calT);
  const staticSc1Cal = softmaxWithTemp(scenarios[1].logits, calT);

  const fmtSigned = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2).replace(".", ",")}`;
  const sortedLogits = [...sc.logits].sort((a, b) => b - a);
  const rawMargin = sortedLogits[0] - sortedLogits[1];
  const scaledMargin = rawMargin / activeTemp;
  const maxAbsLogit = 2.6;
  const compoundCount = sc.tokens.filter((t) => t.includes("_")).length;

  const explainText =
    step === 0
      ? `Trong mô phỏng này, p_NO đạt ${fmtVi(res.probs[0])} tại T = ${activeTemp.toFixed(3).replace(".", ",")} (trên vạch 50%), nên trạng thái định tuyến là NO_SPAM_TOP → nhóm Tổng hợp sản phẩm.`
      : step === 2
        ? `Trên cùng vector logit minh họa [1,30; 0,05; 0,15; 0,02]: ở T = 1,000, p_NO = ${fmtVi(rawCmp.probs[0])} (NO_SPAM_TOP); khi nâng T = ${calT.toFixed(3).replace(".", ",")}, nhãn argmax giữ nguyên (NO-SPAM) nhưng p_NO giảm xuống ${fmtVi(calCmp.probs[0])} (P(spam) = ${fmtVi(calCmp.q)} > 50%), làm trạng thái định tuyến chuyển sang MIXED_EVIDENCE (Chưa rõ ràng).`
        : sc.explain;

  const labelNamesVi: Record<string, string> = {
    "NO-SPAM": "Bình thường",
    "SPAM-1": "Quảng cáo",
    "SPAM-2": "Giao hàng / shop",
    "SPAM-3": "Không phải review",
  };
  const barColors = ["#0a8465", "#6d28d9", "#d97706", "#d91c48"];

  const cueStyles = {
    emerald: { bg: "var(--emerald-bg)", color: "var(--emerald-700)", border: "var(--emerald-border)" },
    amber: { bg: "var(--amber-bg)", color: "var(--amber-700)", border: "var(--amber-border)" },
    blue: { bg: "var(--blue-bg)", color: "var(--blue-700)", border: "var(--blue-border)" },
    violet: { bg: "var(--violet-bg)", color: "var(--violet-700)", border: "var(--violet-border)" },
  };

  const stateMeta =
    route.decisionState === "NO_SPAM_TOP"
      ? { text: "NO_SPAM_TOP", vi: "Nghiêng về bình thường", bucket: "Nhóm Tổng hợp sản phẩm", color: "var(--emerald-700)", bg: "var(--emerald-bg)", border: "var(--emerald-border)" }
      : route.decisionState === "MIXED_EVIDENCE"
        ? { text: "MIXED_EVIDENCE", vi: "Chưa rõ ràng (biên 50%)", bucket: "Nhóm Chưa rõ ràng (tách khỏi bằng chứng)", color: "var(--amber-700)", bg: "var(--amber-bg)", border: "var(--amber-border)" }
        : { text: "SPAM_TOP", vi: labelNamesVi[route.label], bucket: route.bucket === "service" ? "Mục Dịch vụ & người bán" : "Nhóm Cần thận trọng", color: "var(--rose-700)", bg: "var(--rose-bg)", border: "var(--rose-border)" };

  const isRaw = Math.abs(activeTemp - 1.0) < 0.005;
  const isCal = Math.abs(activeTemp - calT) < 0.01;
  const stageClass = (n: 1 | 2 | 3 | 4 | 5) => (staticMode ? "" : `flow-stage-${n}`);
  const connClass = (n: 1 | 2 | 3 | 4) => (staticMode ? "" : `flow-conn-${n}`);

  return (
    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 14 }}>
      {/* Top Provenance Banner & Interactive Temperature Control */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
        <span className="sim-badge">MÔ PHỎNG TOÁN HỌC MINH HỌA (LOGIT GIẢ LẬP, KHÔNG PHẢI TẬP KIỂM TRA HAY SUY LUẬN THẬT)</span>
        {!staticMode ? (
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <button type="button" className={`btn-chip${isRaw ? " is-active" : ""}`} style={{ padding: "6px 14px", fontSize: 15 }} onClick={() => setTemp(1.0)}>
              Thô (T = 1,000)
            </button>
            <button type="button" className={`btn-chip${isCal ? " btn-chip-emerald" : ""}`} style={{ padding: "6px 14px", fontSize: 15 }} onClick={() => setTemp(Number(calT.toFixed(3)))}>
              Hiệu chỉnh M4 (T = 1,212)
            </button>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 10, fontSize: 15.5, fontWeight: 700, color: "var(--ink-700)" }}>
              <span>T = <span className="mono" style={{ color: "var(--blue-700)" }}>{activeTemp.toFixed(3).replace(".", ",")}</span></span>
              <input
                type="range"
                className="vt-range"
                min="0.60"
                max="2.20"
                step="0.01"
                value={activeTemp}
                onChange={(e) => setTemp(Number(e.target.value))}
                aria-label="Điều chỉnh nhiệt độ hiệu chỉnh T"
                style={{ width: 150 }}
              />
            </label>
          </div>
        ) : (
          <span className="pill pill-emerald mono" style={{ fontSize: 14.5 }}>So sánh trực tiếp T = 1,000 → T = 1,212</span>
        )}
      </div>

      {/* Main 5-Stage Progressive Horizontal Transformation Strip */}
      <div className="stage-canvas" style={{ flex: 1, padding: "20px 24px", background: "#ffffff", justifyContent: "space-between", gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
          <h2 className="editorial-heading" style={{ fontSize: 26, color: "var(--ink-950)" }}>{sc.title}</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span className="pill pill-slate mono" style={{ fontSize: 13.5 }}>argmax: {route.label}</span>
            <span className="mono" style={{ fontSize: 16, fontWeight: 800, color: route.q > 0.5 ? "var(--amber-700)" : "var(--emerald-700)" }}>
              q = 1 − p_NO = {fmtVi(route.q)}
            </span>
          </div>
        </div>

        <div
          key={step}
          style={{
            display: "grid",
            gridTemplateColumns: "1.02fr 22px 1.0fr 22px 1.14fr 22px 1.24fr 22px 1.18fr",
            gap: 6,
            alignItems: "stretch",
            flex: 1,
            minHeight: 0,
          }}
        >
          {/* Stage 1: Raw Review + Surface Cue Chips + project_light_v2 Readout */}
          <div className={stageClass(1)} style={{ padding: "16px 15px", borderRadius: 15, background: "var(--slate-bg)", border: "1.5px solid var(--slate-border)", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <span className="mono" style={{ fontSize: 12.5, fontWeight: 800, color: "var(--blue-700)" }}>1. CÂU ĐÁNH GIÁ</span>
              <div style={{ padding: "12px 13px", borderRadius: 11, background: "#ffffff", border: "1px solid var(--slate-border)", boxShadow: "0 2px 6px rgba(12,23,42,0.03)" }}>
                <p style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)", lineHeight: 1.4 }}>
                  “{normalizedText}”
                </p>
              </div>
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-500)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 6 }}>
                  Dấu hiệu bề mặt quan sát
                </div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {sc.cues.map((cue) => {
                    const st = cueStyles[cue.tone];
                    return (
                      <span
                        key={cue.label}
                        style={{
                          padding: "3px 9px",
                          borderRadius: 99,
                          fontSize: 13.5,
                          fontWeight: 700,
                          background: st.bg,
                          color: st.color,
                          border: `1px solid ${st.border}`,
                        }}
                      >
                        {cue.label}
                      </span>
                    );
                  })}
                </div>
                <div style={{ fontSize: 13.5, color: "var(--ink-600)", marginTop: 6, lineHeight: 1.38 }}>
                  {sc.cueNote}
                </div>
              </div>
            </div>

            <div style={{ padding: "10px 12px", borderRadius: 10, background: "#ffffff", border: "1px solid var(--slate-border)", display: "flex", flexDirection: "column", gap: 4 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 13 }}>
                <span className="mono" style={{ fontWeight: 700, color: "var(--blue-700)" }}>project_light_v2</span>
                <span className="mono" style={{ fontWeight: 800, color: "var(--ink-900)" }}>{normalizedText.length} ký tự</span>
              </div>
              <div style={{ fontSize: 12.5, color: "var(--ink-600)", lineHeight: 1.35 }}>
                NFC + rút gọn khoảng trắng; giữ nguyên dấu câu, chữ hoa và emoji.
              </div>
            </div>
          </div>

          <div className={connClass(1)} style={{ display: "grid", placeItems: "center", fontSize: 22, fontWeight: 800, color: "var(--blue-500)" }} aria-hidden="true">→</div>

          {/* Stage 2: Segmented Word Units (RDRSegmenter) + BPE Token Budget Note */}
          <div className={stageClass(2)} style={{ padding: "16px 15px", borderRadius: 15, background: "var(--slate-bg)", border: "1.5px solid var(--slate-border)", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <span className="mono" style={{ fontSize: 12.5, fontWeight: 800, color: "var(--blue-700)" }}>2. TÁCH TỪ RDRSegmenter</span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {sc.tokens.map((tok, i) => {
                  const compound = tok.includes("_");
                  const isEmoji = /[^\p{L}\p{N}\p{P}_]/u.test(tok);
                  return (
                    <span
                      key={`${tok}-${i}`}
                      className={compound ? "mono" : ""}
                      style={{
                        padding: "4px 9px",
                        borderRadius: 7,
                        fontSize: 14.5,
                        fontWeight: compound ? 800 : 500,
                        background: compound ? "var(--blue-bg)" : isEmoji ? "var(--violet-bg)" : "#ffffff",
                        color: compound ? "var(--blue-700)" : isEmoji ? "var(--violet-700)" : "var(--ink-800)",
                        border: `1px solid ${compound ? "var(--blue-border)" : isEmoji ? "var(--violet-border)" : "var(--slate-border)"}`,
                      }}
                    >
                      {tok}
                    </span>
                  );
                })}
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", fontSize: 12.5, color: "var(--ink-600)" }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                  <span style={{ width: 10, height: 10, borderRadius: 3, background: "var(--blue-bg)", border: "1.5px solid var(--blue-border)", display: "inline-block" }} />
                  Từ ghép ({compoundCount})
                </span>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                  <span style={{ width: 10, height: 10, borderRadius: 3, background: "#ffffff", border: "1.5px solid var(--slate-border)", display: "inline-block" }} />
                  Đơn vị từ / dấu ({sc.tokens.length - compoundCount})
                </span>
              </div>
            </div>

            <div style={{ padding: "10px 12px", borderRadius: 10, background: "#ffffff", border: "1px solid var(--slate-border)", display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 13 }}>
                <span style={{ fontWeight: 700, color: "var(--ink-700)" }}>Đơn vị từ minh họa</span>
                <span className="mono" style={{ fontWeight: 800, color: "var(--blue-700)" }}>{sc.tokens.length} đơn vị từ</span>
              </div>
              <div style={{ height: 8, borderRadius: 99, background: "#e2e8f0", overflow: "hidden" }}>
                <div style={{ width: `${(sc.tokens.length / 256) * 100}%`, height: "100%", borderRadius: 99, background: "var(--blue-brand)" }} />
              </div>
              <div style={{ fontSize: 12.5, color: "var(--ink-600)", lineHeight: 1.35 }}>
                Tách từ trước bước subword BPE của PhoBERT (giới hạn L = 254 BPE + &lt;s&gt;, &lt;/s&gt; = 256).
              </div>
            </div>
          </div>

          <div className={connClass(2)} style={{ display: "grid", placeItems: "center", fontSize: 22, fontWeight: 800, color: "var(--violet-500)" }} aria-hidden="true">→</div>

          {/* Stage 3: Illustrative Logits z -> z/T with Signed Compression Bars */}
          <div className={stageClass(3)} style={{ padding: "16px 15px", borderRadius: 15, background: "var(--violet-bg)", border: "1.5px solid var(--violet-border)", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                <span className="mono" style={{ fontSize: 12.5, fontWeight: 800, color: "var(--violet-700)" }}>3. LOGIT z → z / T</span>
                <span className="mono" style={{ fontSize: 12, fontWeight: 700, color: "var(--violet-700)" }}>T = {activeTemp.toFixed(3).replace(".", ",")}</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {LABELS.map((l, i) => {
                  const rawZ = sc.logits[i];
                  const scaledZ = rawZ / activeTemp;
                  const rawPct = Math.min(50, (Math.abs(rawZ) / maxAbsLogit) * 50);
                  const scaledPct = Math.min(50, (Math.abs(scaledZ) / maxAbsLogit) * 50);
                  const rawLeft = rawZ >= 0 ? 50 : 50 - rawPct;
                  const scaledLeft = scaledZ >= 0 ? 50 : 50 - scaledPct;
                  return (
                    <div key={l} style={{ padding: "8px 10px", borderRadius: 9, background: "#ffffff", border: "1px solid var(--violet-border)", display: "flex", flexDirection: "column", gap: 5 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                        <span className="mono" style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-700)" }}>{l}</span>
                        <span className="mono" style={{ fontSize: 14, fontWeight: 800, color: barColors[i] }}>
                          {fmtSigned(rawZ)} → {fmtSigned(scaledZ)}
                        </span>
                      </div>
                      {/* Signed mini visual bar: ghost raw z vs solid scaled z/T */}
                      <div style={{ position: "relative", height: 10, borderRadius: 99, background: "#f1f5f9", overflow: "hidden" }}>
                        <div aria-hidden="true" style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 1.5, background: "#94a3b8", zIndex: 3 }} />
                        <div
                          style={{
                            position: "absolute",
                            left: `${rawLeft}%`,
                            width: `${rawPct}%`,
                            top: 1,
                            bottom: 1,
                            borderRadius: 99,
                            background: barColors[i],
                            opacity: 0.22,
                          }}
                        />
                        <div
                          style={{
                            position: "absolute",
                            left: `${scaledLeft}%`,
                            width: `${scaledPct}%`,
                            top: 2,
                            bottom: 2,
                            borderRadius: 99,
                            background: barColors[i],
                            transition: "left 240ms var(--ease-out), width 240ms var(--ease-out)",
                            zIndex: 2,
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div style={{ padding: "9px 11px", borderRadius: 10, background: "#ffffff", border: "1px solid var(--violet-border)", display: "flex", flexDirection: "column", gap: 3 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5 }}>
                <span style={{ fontWeight: 700, color: "var(--violet-700)" }}>Chênh đỉnh z₁ − z₂</span>
                <span className="mono" style={{ fontWeight: 800, color: "var(--ink-900)" }}>
                  {rawMargin.toFixed(2).replace(".", ",")} → {scaledMargin.toFixed(2).replace(".", ",")}
                </span>
              </div>
              <div style={{ fontSize: 12.5, color: "var(--ink-600)", lineHeight: 1.32 }}>
                T &gt; 1 nén đơn điệu về 0; giữ nguyên thứ tự 4 lớp.
              </div>
            </div>
          </div>

          <div className={connClass(3)} style={{ display: "grid", placeItems: "center", fontSize: 22, fontWeight: 800, color: "var(--amber-500)" }} aria-hidden="true">→</div>

          {/* Stage 4: Softmax Probabilities with 50% Boundary + p_NO vs q Split Bar */}
          <div className={stageClass(4)} style={{ padding: "16px 17px", borderRadius: 15, background: "#ffffff", border: "1.8px solid var(--blue-border)", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
            <span className="mono" style={{ fontSize: 12.5, fontWeight: 800, color: "var(--blue-700)" }}>4. SOFTMAX &amp; BIÊN 50%</span>
            <div style={{ position: "relative", display: "flex", flexDirection: "column", gap: 13, paddingTop: 22, flex: 1, justifyContent: "center" }}>
              <div aria-hidden="true" style={{ position: "absolute", left: "50%", top: 18, bottom: 2, borderLeft: "2.5px dashed #d97706", zIndex: 2 }}>
                <span style={{ position: "absolute", top: -21, left: -30, fontSize: 12, fontWeight: 800, color: "#b45309", background: "#fffbeb", border: "1px solid var(--amber-border)", padding: "1px 6px", borderRadius: 5, whiteSpace: "nowrap" }}>
                  Biên 50%
                </span>
              </div>
              {LABELS.map((l, i) => {
                const p = res.probs[i];
                const isTop = l === route.label;
                return (
                  <div key={l}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 4 }}>
                      <span style={{ fontSize: 15, fontWeight: isTop ? 800 : 500, color: isTop ? "var(--ink-950)" : "var(--ink-700)" }}>
                        {labelNamesVi[l]}
                      </span>
                      <span className="num-display" style={{ fontSize: 18.5, color: barColors[i] }}>{fmtVi(p)}</span>
                    </div>
                    <div style={{ height: 15, borderRadius: 99, background: "#eef2f7", overflow: "hidden" }}>
                      <div style={{ width: `${p * 100}%`, height: "100%", borderRadius: 99, background: barColors[i], transition: "width 260ms var(--ease-out)" }} />
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Compact p_NO vs q = 1 - p_NO Split Readout */}
            <div style={{ padding: "10px 12px", borderRadius: 10, background: "var(--slate-bg)", border: "1px solid var(--slate-border)", display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 13 }}>
                <span className="mono" style={{ fontWeight: 800, color: "var(--emerald-700)" }}>p_NO = {fmtVi(res.probs[0])}</span>
                <span className="mono" style={{ fontWeight: 800, color: res.q > 0.5 ? "var(--amber-700)" : "var(--ink-600)" }}>q = {fmtVi(res.q)}</span>
              </div>
              <div style={{ position: "relative", height: 11, borderRadius: 99, overflow: "hidden", display: "flex", background: "#e2e8f0" }}>
                <div style={{ width: `${res.probs[0] * 100}%`, background: "#0a8465", transition: "width 260ms var(--ease-out)" }} />
                <div style={{ width: `${res.q * 100}%`, background: res.q > 0.5 ? "#d97706" : "#94a3b8", transition: "width 260ms var(--ease-out)" }} />
                <div aria-hidden="true" style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 2, background: "#ffffff" }} />
              </div>
              <div style={{ fontSize: 12.5, fontWeight: 600, color: res.q > 0.5 ? "var(--amber-700)" : "var(--emerald-700)", textAlign: "center" }}>
                {res.q > 0.5 ? "q = 1 − p_NO vượt ngưỡng 50%" : "p_NO ≥ 50% (chưa vượt ngưỡng nghi ngờ)"}
              </div>
            </div>
          </div>

          <div className={connClass(4)} style={{ display: "grid", placeItems: "center", fontSize: 22, fontWeight: 800, color: "var(--emerald-600)" }} aria-hidden="true">→</div>

          {/* Stage 5: Routing Decision State + Side-by-Side T Shift Card */}
          <div
            className={`${stageClass(5)}${!staticMode && step === 2 ? " focus-pulse" : ""}`}
            style={{
              padding: "16px 15px",
              borderRadius: 15,
              background: stateMeta.bg,
              border: `2px solid ${stateMeta.border}`,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 10,
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
              <span className="mono" style={{ fontSize: 12.5, fontWeight: 800, color: stateMeta.color }}>5. ĐỊNH TUYẾN routing_v1</span>
              <div>
                <div className="mono" style={{ fontSize: 18, fontWeight: 800, color: stateMeta.color }}>{stateMeta.text}</div>
                <div style={{ fontSize: 16.5, fontWeight: 700, color: "var(--ink-950)", marginTop: 3 }}>{stateMeta.vi}</div>
              </div>
              <div style={{ padding: "9px 11px", borderRadius: 10, background: "#ffffff", border: `1px solid ${stateMeta.border}`, fontSize: 15, fontWeight: 700, color: "var(--ink-900)" }}>
                → {stateMeta.bucket}
              </div>
              <div style={{ fontSize: 13, color: "var(--ink-700)", lineHeight: 1.38 }}>
                {sc.ruleNote}
              </div>
            </div>

            {step === 2 ? (
              <div style={{ padding: "10px 11px", borderRadius: 11, background: "#ffffff", border: "1.5px solid var(--amber-border)", display: "flex", flexDirection: "column", gap: 7 }}>
                <div style={{ fontSize: 12, fontWeight: 800, color: "var(--amber-700)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Dịch chuyển tại biên 50%
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  <div style={{ padding: "7px 8px", borderRadius: 8, background: "var(--emerald-bg)", border: "1px solid var(--emerald-border)" }}>
                    <div className="mono" style={{ fontSize: 11.5, fontWeight: 700, color: "var(--emerald-700)" }}>T = 1,000 (p_NO)</div>
                    <div className="num-display" style={{ fontSize: 20, color: "var(--emerald-700)", marginTop: 3 }}>{fmtVi(rawCmp.probs[0])}</div>
                    <div className="mono" style={{ fontSize: 10.5, fontWeight: 800, color: "var(--emerald-700)", marginTop: 3, whiteSpace: "nowrap" }}>NO_SPAM_TOP</div>
                  </div>
                  <div style={{ padding: "7px 8px", borderRadius: 8, background: "var(--amber-bg)", border: "1px solid var(--amber-border)" }}>
                    <div className="mono" style={{ fontSize: 11.5, fontWeight: 700, color: "var(--amber-700)" }}>T = 1,212 (p_NO)</div>
                    <div className="num-display" style={{ fontSize: 20, color: "var(--amber-700)", marginTop: 3 }}>{fmtVi(calCmp.probs[0])}</div>
                    <div className="mono" style={{ fontSize: 10.5, fontWeight: 800, color: "var(--amber-700)", marginTop: 3, whiteSpace: "nowrap" }}>MIXED_EVIDENCE</div>
                  </div>
                </div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-700)", textAlign: "center" }}>
                  argmax NO-SPAM bất biến qua mọi T &gt; 0
                </div>
              </div>
            ) : (
              <div style={{ padding: "10px 11px", borderRadius: 11, background: "rgba(255,255,255,0.9)", border: `1px solid ${stateMeta.border}`, display: "flex", flexDirection: "column", gap: 4 }}>
                <div style={{ fontSize: 12, fontWeight: 800, color: stateMeta.color, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Ổn định khi hiệu chỉnh T
                </div>
                <div className="mono" style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-900)" }}>
                  {step === 0
                    ? `p_NO: ${fmtVi(rawCmp.probs[0])} → ${fmtVi(calCmp.probs[0])}`
                    : `p_S2: ${fmtVi(rawCmp.probs[2])} → ${fmtVi(calCmp.probs[2])}`}
                </div>
                <div style={{ fontSize: 12.5, color: "var(--ink-600)", lineHeight: 1.32 }}>
                  Giảm quá tự tin nhưng giữ nguyên trạng thái định tuyến.
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Explanation & (in staticMode) Compact Reference for Scenarios 1 & 2 */}
      <div style={{ display: "grid", gridTemplateColumns: staticMode ? "1.35fr 0.65fr" : "1fr", gap: 16 }}>
        <div className="callout-strip callout-strip--amber" style={{ fontSize: 17 }}>
          <strong>Cơ chế minh họa:</strong> {explainText}
        </div>
        {staticMode && (
          <div style={{ padding: "11px 16px", borderRadius: 12, background: "var(--slate-bg)", border: "1px solid var(--slate-border)", fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.45 }}>
            <strong>Hai nhánh minh họa khác (T = 1,212):</strong><br />
            • Nhận xét sản phẩm → p_NO {fmtVi(staticSc0Cal.probs[0])} (<code>product</code>)<br />
            • Khen giao hàng → p_S2 {fmtVi(staticSc1Cal.probs[2])} (<code>service</code>, tách riêng)
          </div>
        )}
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 10: INDEPENDENT TEST RESULTS (n = 3,963)
   Unboxed Editorial Leaderboard + Enlarged Bootstrap Forest Plot + 4x4 Heatmap
   ============================================================================ */
export function Slide10GuardTestResults({ step }: { step: number }) {
  const [normMatrix, setNormMatrix] = useState(false);

  const byId = new Map<string, (typeof EV.reviewguard.testLeaderboard)[number]>(
    EV.reviewguard.testLeaderboard.map((r) => [r.model, r]),
  );
  const keyModels = [
    { id: "M4", label: "PhoBERT chỉ đọc đánh giá (M4)", color: "var(--blue-brand)", bold: true },
    { id: "M4-B", label: "BamiBERT chỉ đọc đánh giá (M4-B)", color: "#5b82f6", bold: false },
    { id: "M5", label: "PhoBERT kết hợp ngữ cảnh (M5)", color: "var(--violet-600)", bold: false },
    { id: "M4-V", label: "ViSoBERT mạng xã hội (M4-V)", color: "#7590be", bold: false },
    { id: "M2w", label: "SVM TF-IDF cân bằng lớp (M2w)", color: "var(--emerald-600)", bold: true },
    { id: "R1", label: "Tái lập công thức bài báo gốc (R1)", color: "var(--amber-600)", bold: false },
    { id: "M3", label: "LightGBM 12 đặc trưng thủ công (M3)", color: "#94a3b8", bold: false },
    { id: "M0", label: "Luôn đoán Bình thường (M0)", color: "#cbd5e1", bold: false },
  ];

  const c1 = EV.reviewguard.primaryComparisons.C1;
  const c2 = EV.reviewguard.primaryComparisons.C2;
  const m4 = EV.reviewguard.m4Test;

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 42, height: "100%", alignItems: "stretch" }}>
        {/* Left: Open Unboxed Leaderboard + Hero Stat Header */}
        <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 26, padding: "6px 0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", paddingBottom: 14, borderBottom: "1px solid var(--slate-line)" }}>
            <div>
              <p className="editorial-kicker">BẢNG XẾP HẠNG TRÊN TẬP KIỂM TRA ĐỘC LẬP</p>
              <div style={{ fontSize: 16.5, color: "var(--ink-600)", marginTop: 4 }}>3.963 đánh giá (Accuracy của M4 đạt 90,99%)</div>
            </div>
            <div style={{ textAlign: "right" }}>
              <span className="num-display" style={{ fontSize: 48, color: "var(--blue-brand)" }}>77,18%</span>
              <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--blue-700)", textTransform: "uppercase", letterSpacing: "0.06em" }}>M4 Macro-F1</div>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {keyModels.map((item) => {
              const m = byId.get(item.id);
              if (!m) return null;
              return (
                <div key={item.id} style={{ display: "grid", gridTemplateColumns: "345px 1fr 94px", gap: 16, alignItems: "center" }}>
                  <span style={{ fontFamily: item.bold ? "var(--font-display)" : "var(--font-sans)", fontSize: 18, fontWeight: item.bold ? 800 : 500, color: item.bold ? "var(--ink-950)" : "var(--ink-700)" }}>
                    {item.label}
                  </span>
                  <div style={{ height: item.id === "M4" ? 26 : 21, borderRadius: 8, background: "#e8eef6", overflow: "hidden" }}>
                    <div
                      className="bar-grow"
                      style={{
                        width: `${(m.macroF1 / 0.84) * 100}%`,
                        height: "100%",
                        borderRadius: 8,
                        background: item.color,
                      }}
                    />
                  </div>
                  <div className="num-display" style={{ textAlign: "right", fontSize: item.bold ? 22 : 19, color: item.bold ? item.color : "var(--ink-700)" }}>
                    {fmtVi(m.macroF1)}
                  </div>
                </div>
              );
            })}
          </div>

          <div style={{ marginTop: "auto", fontSize: 15.5, color: "var(--ink-600)", paddingTop: 12, borderTop: "1px solid var(--slate-line)", lineHeight: 1.45 }}>
            <strong>Trung bình 3 hạt giống &#123;13, 42, 2026&#125;:</strong>{" "}
            <strong className="num-tabular" style={{ color: "var(--blue-700)" }}>M4 77,07% ± 0,36%</strong>{" "}
            vs <span className="num-tabular">M5 75,68% ± 1,25%</span>. Lưu ý 99,3% dòng Test trùng sản phẩm Train (đánh giá <em>held-out reviews</em>, chưa phải SP mới).
          </div>
        </div>

        {/* Right: Generously Scaled Bootstrap Forest Plot + Exact CI Strip + Protocol Integrity */}
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
          <div className="stage-canvas" style={{ padding: "26px 28px", flex: 1, justifyContent: "space-between", gap: 18, background: "#ffffff" }}>
            <div>
              <p className="editorial-kicker editorial-kicker--emerald">KIỂM ĐỊNH BOOTSTRAP CỤM SẢN PHẨM (2.000 LƯỢT, HOLM)</p>
              <h2 className="editorial-heading" style={{ fontSize: 27, marginTop: 8 }}>
                M4 vượt cổ điển có ý nghĩa thống kê (+5,15 pp)
              </h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 14, justifyContent: "center", flex: 1 }}>
              <ForestPlot
                items={[
                  {
                    label: "M4 vs Cổ điển tốt nhất",
                    sublabel: "PhoBERT − SVM cân bằng M2w",
                    estimate: c1.estimate,
                    lower: c1.ciLower,
                    upper: c1.ciUpper,
                    color: "#0a8465",
                    tag: "p = 0,0020 (có ý nghĩa)",
                  },
                  {
                    label: "Ngữ cảnh vs Chỉ đọc",
                    sublabel: "M5 − M4 (kiểm chứng RQ1)",
                    estimate: c2.estimate,
                    lower: c2.ciLower,
                    upper: c2.ciUpper,
                    color: "#d91c48",
                    tag: "p = 0,0500 (CI sát 0)",
                  },
                ]}
                minX={-0.05}
                maxX={0.095}
                ticks={[-0.04, 0, 0.04, 0.08]}
                width={920}
                rowHeight={116}
                leftPad={305}
                rightPad={265}
                showGuide
              />

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div style={{ padding: "10px 14px", borderRadius: 10, background: "var(--slate-bg)", border: "1px solid var(--slate-border)", fontSize: 14.5, color: "var(--ink-700)" }}>
                  <strong style={{ color: "var(--emerald-700)" }}>C1 (M4 − M2w):</strong> +5,15 pp, 95% CI [+2,22; +8,03], <code>p_holm = 0,0020</code>.
                </div>
                <div style={{ padding: "10px 14px", borderRadius: 10, background: "var(--slate-bg)", border: "1px solid var(--slate-border)", fontSize: 14.5, color: "var(--ink-700)" }}>
                  <strong style={{ color: "var(--rose-700)" }}>C2 (M5 − M4):</strong> −1,60 pp, 95% CI [−3,51; −0,003], <code>p_holm = 0,0500</code> (chưa đạt &lt; 0,05).
                </div>
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
              <div style={{ padding: "12px 16px", borderRadius: 12, background: "var(--emerald-bg)", border: "1px solid var(--emerald-border)" }}>
                <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--emerald-700)" }}>SO VỚI BÀI BÁO GỐC</div>
                <div style={{ fontSize: 16.5, color: "var(--ink-800)", marginTop: 4 }}>M4 (<strong>77,18%</strong>) vượt tái lập công thức gốc R1 (67,84%) tới +9,34 pp.</div>
              </div>
              <div style={{ padding: "12px 16px", borderRadius: 12, background: "var(--blue-bg)", border: "1px solid var(--blue-border)" }}>
                <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--blue-700)" }}>KHÔNG CHỌN TỪ TEST</div>
                <div style={{ fontSize: 16.5, color: "var(--ink-800)", marginTop: 4 }}>M4 đã được chốt triển khai từ trước khi mở tập kiểm tra độc lập.</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: 4x4 Confusion Matrix + Per-Class Insight
  const perClass = [
    { code: "NO-SPAM", name: "Bình thường", ...m4.perClass["NO-SPAM"], color: "var(--emerald-600)" },
    { code: "SPAM-3", name: "Không phải review", ...m4.perClass["SPAM-3"], color: "var(--rose-600)" },
    { code: "SPAM-2", name: "Chỉ shop / giao", ...m4.perClass["SPAM-2"], color: "var(--amber-600)" },
    { code: "SPAM-1", name: "Quảng cáo / chép", ...m4.perClass["SPAM-1"], color: "var(--violet-600)" },
  ];

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.18fr 0.82fr", gap: 40, height: "100%", alignItems: "center" }}>
      <div className="stage-canvas" style={{ padding: "26px 30px", gap: 18, background: "#ffffff" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <p className="editorial-kicker">MA TRẬN NHẦM LẪN 4×4 CỦA M4 (357 CA SAI / 3.963 = 9,01%)</p>
          <button type="button" className="btn-chip" style={{ padding: "6px 14px", fontSize: 15 }} onClick={() => setNormMatrix((v) => !v)}>
            {normMatrix ? "Hiện số lượng mẫu" : "Hiện tỷ lệ theo hàng (%)"}
          </button>
        </div>
        <ConfusionHeatmap matrix={m4.confusion} normalized={normMatrix} />
      </div>

      <div className="editorial-col" style={{ gap: 24 }}>
        <div>
          <p className="editorial-kicker editorial-kicker--rose">ĐIỂM NGHẼN THỰC SỰ Ở HAI LỚP HIẾM</p>
          <h2 className="editorial-heading" style={{ fontSize: 31, marginTop: 8 }}>SPAM-1 và SPAM-2 dễ lọt vào Bình thường</h2>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 15 }}>
          {perClass.map((c) => (
            <div key={c.code} style={{ display: "grid", gridTemplateColumns: "238px 1fr 80px", gap: 14, alignItems: "center" }}>
              <div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 18, fontWeight: 700, color: "var(--ink-950)" }}>
                  {c.name} <span className="num-tabular" style={{ fontSize: 13.5, fontWeight: 500, color: "var(--ink-500)" }}>(n={c.support.toLocaleString("vi-VN")})</span>
                </div>
                <div className="num-tabular" style={{ fontSize: 13.5, color: "var(--ink-600)", marginTop: 2 }}>
                  P {fmtVi(c.precision, 1)} | R {fmtVi(c.recall, 1)}
                </div>
              </div>
              <div style={{ height: 18, borderRadius: 99, background: "#e2e8f0", overflow: "hidden" }}>
                <div className="bar-grow" style={{ width: `${c.f1 * 100}%`, height: "100%", borderRadius: 99, background: c.color }} />
              </div>
              <div className="num-display" style={{ textAlign: "right", fontSize: 21.5, color: c.color }}>{fmtVi(c.f1, 1)}</div>
            </div>
          ))}
        </div>

        <div className="callout-strip callout-strip--rose" style={{ fontSize: 17, lineHeight: 1.46 }}>
          <strong>Cặp lỗi lớn nhất (ô viền đỏ):</strong> 117/309 đánh giá SPAM-2 bị xếp thành NO-SPAM (chiếm 32,8% tổng lỗi); kiểm mẫu định tính 10 ca tự tin cao (E06) ghi nhận nhiều câu pha trộn khen shop với nhận xét ngắn về sản phẩm/giá.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 11: DEDICATED RQ1 DEEP-DIVE ON HONEST NEGATIVE FINDING
   4-Row Forest Plot + Visual 0.57% Decision-Flip Dot Bar + Decision Matrix
   ============================================================================ */
export function Slide11ContextFinding({ step }: { step: number }) {
  const rq1 = EV.reviewguard.rq1ContextCv;
  const b = rq1.bootstrapUnbiasedSeeds;

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.18fr 0.82fr", gap: 36, height: "100%", alignItems: "stretch" }}>
        {/* Left: Crystal-clear 4-Row Bootstrap Forest Plot distinguishing 2-seed pooled bootstrap vs 3-seed promotion */}
        <div className="stage-canvas" style={{ padding: "22px 26px", justifyContent: "space-between", background: "#ffffff" }}>
          <p className="editorial-kicker">BOOTSTRAP GỘP XÁC SUẤT 2 SEED KHÔNG THIÊN LỆCH &#123;13, 2026&#125; TRÊN TRAIN (B = 2.000)</p>
          <ForestPlot
            items={[
              {
                label: "Chia theo dòng (cv3_row)",
                sublabel: "M5 − M4 (cùng SP ở cả hai phía)",
                estimate: b.m5MinusM4Row.estimate,
                lower: b.m5MinusM4Row.ciLower,
                upper: b.m5MinusM4Row.ciUpper,
                color: "#1b4fd8",
                tag: "p = 0,002 (nhỉnh nhẹ)",
              },
              {
                label: "Chia nhóm SP (gcv3_product)",
                sublabel: "M5 − M4 (1.637 nhóm độc lập)",
                estimate: b.m5MinusM4Group.estimate,
                lower: b.m5MinusM4Group.ciLower,
                upper: b.m5MinusM4Group.ciUpper,
                color: "#d91c48",
                tag: "p = 0,673 (CI chứa 0)",
              },
              {
                label: "Mô tả thật vs Xáo trộn",
                sublabel: "M5 − M5 xáo (tính lại copy 5-gram)",
                estimate: b.m5MinusShuffled.estimate,
                lower: b.m5MinusShuffled.ciLower,
                upper: b.m5MinusShuffled.ciUpper,
                color: "#6d28d9",
                tag: "p = 0,035",
              },
              {
                label: "Chênh lệch (Row − Group)",
                sublabel: "Difference-of-gains (M5 − M4)",
                estimate: b.rowMinusGroup.estimate,
                lower: b.rowMinusGroup.ciLower,
                upper: b.rowMinusGroup.ciUpper,
                color: "#d97706",
                tag: "p = 0,200 (CI chứa 0)",
              },
            ]}
            minX={-0.022}
            maxX={0.032}
            ticks={[-0.02, -0.01, 0, 0.01, 0.02, 0.03]}
            width={980}
            rowHeight={94}
            leftPad={345}
            rightPad={255}
            showGuide
          />
          <p className="editorial-sub" style={{ fontSize: 15.5, paddingTop: 10, borderTop: "1px solid var(--slate-line)", lineHeight: 1.44 }}>
            <strong>Phân biệt với thống kê promotion 3 seed &#123;13, 42, 2026&#125; (trung bình điểm):</strong>{" "}
            M4 73,81% → 73,53% (−0,28 pp); M5 74,19% → 72,59% (−1,59 pp); M5 − M4 = +0,38 pp (Row) / −0,93 pp (Group).
          </p>
        </div>

        {/* Right: Scientifically Precise N16 Context-Swap Probe & RQ1 Interpretation (VT-02) */}
        <div className="canvas-open" style={{ justifyContent: "space-evenly", padding: "2px 0", gap: 22 }}>
          <div style={{ background: "#ffffff", border: "1.8px solid var(--rose-border)", borderTop: "5px solid var(--rose-600)", borderRadius: 18, padding: "22px 24px", boxShadow: "var(--shadow-card)" }}>
            <p className="editorial-kicker editorial-kicker--rose">PHÉP THỬ TRÁO NGỮ CẢNH N16 (OOF gcv3_product, SEED 42)</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14, marginTop: 8 }}>
              <span className="num-display" style={{ fontSize: 64, color: "var(--rose-600)" }}>0,57%</span>
              <span style={{ fontFamily: "var(--font-display)", fontSize: 19.5, fontWeight: 700, color: "var(--ink-900)" }}>đổi trạng thái quyết định</span>
            </div>

            <div style={{ margin: "12px 0 10px" }}>
              <div style={{ display: "flex", height: 13, borderRadius: 99, overflow: "hidden", background: "#e2e8f0" }}>
                <div style={{ width: "99.43%", background: "#cbd5e1" }} />
                <div style={{ width: "0.57%", minWidth: 6, background: "var(--rose-600)" }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14, fontWeight: 600, color: "var(--ink-600)", marginTop: 6 }}>
                <span>10.447 giữ nguyên (99,43%)</span>
                <span style={{ color: "var(--rose-700)" }}>60 / 10.507 dòng đổi</span>
              </div>
            </div>

            <p style={{ margin: 0, fontSize: 16.5, color: "var(--ink-800)", lineHeight: 1.46 }}>
              Đo trên 10.507 dòng <code>gold NO-SPAM</code> (chưa hiệu chỉnh) khi tráo mô tả &amp; danh mục sang sản phẩm khác loại (đổi <code>decision_state</code>: 0,571%; đổi <code>argmax</code>: 0,476%). Phản ánh độ nhạy thấp ở phép biến đổi này, <strong>không</strong> suy ra mô hình bỏ qua hoàn toàn ngữ cảnh.
            </p>
          </div>

          <ul className="clean-list" style={{ gap: 14 }}>
            <li style={{ fontSize: 17.5 }}>
              <span className="list-dot" style={{ background: "var(--rose-600)" }} />
              <span><strong>Sản phẩm mới (+0,30 pp, p = 0,673):</strong> CI [−1,08; +1,71] chứa 0 → chưa đủ bằng chứng M5 cải thiện tổng quát hóa.</span>
            </li>
            <li style={{ fontSize: 17.5 }}>
              <span className="list-dot" style={{ background: "var(--amber-600)" }} />
              <span><strong>Row − Group (+0,96 pp, p = 0,200):</strong> CI [−0,54; +2,45] chứa 0 → chưa đủ để khẳng định suy giảm có ý nghĩa hay chứng minh học thuộc.</span>
            </li>
            <li style={{ fontSize: 17.5 }}>
              <span className="list-dot" style={{ background: "var(--blue-brand)" }} />
              <span><strong>Tiki trên Test (−7,94 pp):</strong> Mô tả thông số dài kèm biến động hạt giống lớn củng cố quyết định giữ M4 đã chốt trước Test (D-116).</span>
            </li>
          </ul>
        </div>
      </div>
    );
  }

  // Step 1: Chronologically Exact Model Selection Decision (P0 F03: Pre-Test Gate D-116 vs Post-Hoc Test Confirmation)
  const prom = rq1.promotionCvInputs;
  const preTestRules = [
    {
      rule: "M5 − M4 trên cv3_row (TB 3 seed)",
      actual: `+${(prom.cv3_row.macro_f1_gain * 100).toFixed(2).replace(".", ",")} pp`,
      target: "≥ +1,00 pp",
      pass: false,
      verdict: "Không đạt",
    },
    {
      rule: "M5 − M4 trên gcv3_product (1.637 nhóm)",
      actual: `−${Math.abs(prom.gcv3_product.macro_f1_gain * 100).toFixed(2).replace(".", ",")} pp`,
      target: "≥ +1,00 pp",
      pass: false,
      verdict: "Không đạt",
    },
    {
      rule: "Thay đổi SPAM-2 trên gcv3_product",
      actual: `−${Math.abs(prom.gcv3_product.spam2_f1_change * 100).toFixed(2).replace(".", ",")} pp`,
      target: "≥ −3,00 pp",
      pass: false,
      verdict: "Vượt biên",
    },
    {
      rule: "Ngân sách vận hành CPU (2 vCPU / 4 GiB)",
      actual: "M4 + I2: 1 encoder guard",
      target: "p95 ≤ 20s, RSS ≤ 3,6 GiB",
      pass: true,
      verdict: "Chốt M4",
    },
  ];

  const postHocRows = [
    { metric: "Test held-out Macro-F1 (seed 42, n=3.963)", m4: "77,18%", m5: "75,58%", note: "C2: −1,60 pp (p_holm = 0,0500, n.s.)" },
    { metric: "Trung bình ± SD qua 3 seed Test {13, 42, 2026}", m4: "77,07% ± 0,36%", m5: "75,68% ± 1,25%", note: "Biến động SD của M5 lớn hơn" },
    { metric: "Lát cắt sàn Tiki (n=1.777, mô tả thông số dài)", m4: "63,66%", m5: "55,72%", note: "M4 cao hơn +7,94 pp trên Tiki" },
  ];

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 18 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 28, flex: 1, alignItems: "stretch" }}>
        {/* Phase 1 (Left): Pre-Test Decision Basis (Gate G2 / D-116) */}
        <div className="stage-canvas" style={{ padding: "24px 28px", justifyContent: "space-between", gap: 16, background: "#ffffff", borderTop: "5px solid var(--blue-brand)" }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
              <p className="editorial-kicker">GIAI ĐOẠN 1 (TRƯỚC TEST): CĂN CỨ CHỐT M4</p>
              <span className="pill pill-blue mono" style={{ fontSize: 13 }}>Gate G2 / D-116</span>
            </div>
            <h2 className="editorial-heading" style={{ fontSize: 27, marginTop: 6 }}>
              M5 không vượt cả 3 điều kiện thăng hạng trên Train CV
            </h2>
            <p style={{ margin: "6px 0 0", fontSize: 15.5, color: "var(--ink-600)" }}>
              Thống kê trung bình điểm 3 seed &#123;13, 42, 2026&#125; đăng ký trước (ML_SPEC §7.4) trước khi mở Dev và Test:
            </p>
          </div>

          <table className="vt-table vt-table--compact">
            <thead>
              <tr>
                <th>Tiêu chí đăng ký trước (D-116)</th>
                <th className="num">Thực đo</th>
                <th className="num">Ngưỡng</th>
                <th>Kết quả</th>
              </tr>
            </thead>
            <tbody>
              {preTestRules.map((r) => (
                <tr key={r.rule} className={r.pass ? "row-highlight" : ""}>
                  <td style={{ fontSize: 16 }}><strong>{r.rule}</strong></td>
                  <td className="num mono" style={{ fontSize: 16, fontWeight: 800, color: r.pass ? "var(--emerald-700)" : "var(--rose-700)" }}>{r.actual}</td>
                  <td className="num mono" style={{ fontSize: 15, color: "var(--ink-600)" }}>{r.target}</td>
                  <td><span className={`pill ${r.pass ? "pill-emerald" : "pill-rose"}`} style={{ fontSize: 12.5 }}>{r.verdict}</span></td>
                </tr>
              ))}
            </tbody>
          </table>

          <div style={{ padding: "11px 16px", borderRadius: 12, background: "var(--emerald-bg)", border: "1.5px solid var(--emerald-border)", fontSize: 16, color: "var(--emerald-700)", fontWeight: 700 }}>
            Kết luận trước design-freeze: Chọn M4 (chỉ đọc đánh giá) triển khai; giữ M5 làm đối chứng RQ1.
          </div>
        </div>

        {/* Phase 2 (Right): Post-Hoc Test Confirmation (Explicitly NOT selection basis!) */}
        <div className="stage-canvas stage-canvas--tinted" style={{ padding: "24px 26px", justifyContent: "space-between", gap: 16, borderTop: "5px solid var(--slate-500)" }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
              <p className="editorial-kicker editorial-kicker--slate">GIAI ĐOẠN 2 (SAU KHÓA THIẾT KẾ)</p>
              <span className="pill pill-amber" style={{ fontSize: 12.5 }}>Xác nhận hậu nghiệm</span>
            </div>
            <h2 className="editorial-heading" style={{ fontSize: 25, marginTop: 6 }}>
              Kết quả Test held-out khớp với quyết định D-116
            </h2>
            <p style={{ margin: "6px 0 0", fontSize: 15, color: "var(--ink-600)" }}>
              Các số liệu dưới đây <strong>không</strong> phải căn cứ chọn M4 (chỉ thu được sau khi niêm phong G2):
            </p>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12, flex: 1, justifyContent: "center" }}>
            {postHocRows.map((r) => (
              <div key={r.metric} style={{ padding: "14px 16px", borderRadius: 13, background: "#ffffff", border: "1px solid var(--slate-border)", display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 15.5, fontWeight: 700, color: "var(--ink-900)" }}>{r.metric}</div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 10 }}>
                  <span style={{ fontSize: 16.5, fontWeight: 800, color: "var(--emerald-700)" }}>M4: {r.m4}</span>
                  <span style={{ fontSize: 15.5, fontWeight: 600, color: "var(--ink-600)" }}>vs M5: {r.m5}</span>
                </div>
                <div style={{ fontSize: 14, color: "var(--ink-600)" }}>{r.note}</div>
              </div>
            ))}
          </div>

          <div style={{ fontSize: 14.5, color: "var(--ink-700)", borderTop: "1px solid var(--slate-line)", paddingTop: 10, lineHeight: 1.44 }}>
            <strong>Giới hạn âm tính cần nêu:</strong> kết quả áp dụng cho M5 dùng bộ mã hóa mô tả đóng băng; biến thể mở khóa tinh chỉnh hai encoder (M5-ft) chưa chạy do giới hạn GPU 8 GiB.
          </div>
        </div>
      </div>

      <div className="callout-strip callout-strip--emerald" style={{ fontSize: 18 }}>
        <strong>Bài học phương pháp luận:</strong> Khóa tiêu chí thăng hạng trước Test (D-116) và tách bạch Group CV với Row CV giúp tránh triển khai mô hình phức tạp hơn nhưng chưa chứng minh được lợi ích trên sản phẩm mới.
      </div>
    </div>
  );
}
