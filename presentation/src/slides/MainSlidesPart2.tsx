import { useEffect, useRef, type PointerEvent as ReactPointerEvent } from "react";
import { ConfusionHeatmap, DeltaDotPlot, ForestPlot, LearningCurveChart } from "../components/Charts";
import {
  MathTex,
  SvgMath,
  prewarmKatexFonts,
  scheduleKatexPrewarm,
  type KatexPrewarmEntry,
} from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import {
  S06B_QUERY_PRESETS,
  S06B_WINDOW_KEYS,
  computeMaskedMeanPooling,
  computeScaledDotAttention,
} from "../lib/math";
import { project3D, type Camera3D, type Vec3 } from "../lib/proj3d";
import type { ExploreState } from "../lib/routeNav";

const fmtVi = (v: number, digits = 2) => `${(v * 100).toFixed(digits).replace(".", ",")}%`;
const fmtSignedDec = (v: number, digits = 2) => {
  if (!Number.isFinite(v)) return "−∞";
  const abs = Math.abs(v).toFixed(digits).replace(".", ",");
  if (Math.abs(v) < 0.5 * 10 ** -digits) return `0,${"0".repeat(digits)}`;
  return `${v > 0 ? "+" : "−"}${abs}`;
};
const fmtTexSigned = (v: number, digits = 2) => {
  if (!Number.isFinite(v)) return "-\\infty";
  const abs = Math.abs(v).toFixed(digits).replace(".", "{,}");
  if (Math.abs(v) < 0.5 * 10 ** -digits) return `0{,}${"0".repeat(digits)}`;
  return `${v > 0 ? "+" : "-"}${abs}`;
};

// Bounded list of S06b/S06c KaTeX formulas selectively prewarmed in tiny idle slices
// ONLY when S06a is mounted live, keeping app startup cost at zero.
const S06_IDLE_PREWARM_EXPRS: readonly KatexPrewarmEntry[] = [
  { tex: String.raw`\mathbf{r} \in \mathbb{R}^{256}` },
  { tex: String.raw`\mathbf{W} \in \mathbb{R}^{K \times 256}` },
  { tex: String.raw`s_k = \dfrac{\mathbf{w}_k^\top \mathbf{r}}{\sqrt{d_a}}\;\text{(đệm: }{-}\infty\text{)},\;\; \boldsymbol{\alpha} = \operatorname{softmax}(\mathbf{s}),\;\; \mathbf{d} = \sum_{k=1}^{K}\alpha_k \mathbf{w}_k` },
  { tex: String.raw`d_a = 3` },
  { tex: String.raw`\sqrt{3}` },
  { tex: String.raw`\mathbf{d} = \mathbf{W}^\top \boldsymbol{\alpha}` },
  { tex: String.raw`\mathbf{w}_k` },
  { tex: "s_k" },
  { tex: String.raw`\alpha_k` },
  { tex: String.raw`\mathbf{w}_1` },
  { tex: String.raw`\mathbf{w}_2` },
  { tex: String.raw`\mathbf{w}_3` },
  { tex: String.raw`\mathbf{w}_4` },
  { tex: String.raw`-\infty` },
  { tex: String.raw`\operatorname{conv}(\mathbf{w}_1, \mathbf{w}_2, \mathbf{w}_3) \subset \mathbb{R}^{3}` },
  { tex: String.raw`\mathbf{r}\;\text{(Query)}` },
  { tex: String.raw`\mathbf{w}_1\;\text{(Pin)}` },
  { tex: String.raw`\mathbf{w}_2\;\text{(Chống ồn)}` },
  { tex: String.raw`\mathbf{w}_3\;\text{(Bảo hành)}` },
  { tex: String.raw`\mathbf{d} = \sum \alpha_k \mathbf{w}_k` },
  { tex: String.raw`\mathbf{z}_{\text{fuse}} \in \mathbb{R}^{1057}` },
  { tex: String.raw`256 + 256 + 256 + 256 + 32 + 1 = 1057` },
  { tex: String.raw`1057 \to 256 \to 4` },
  { tex: String.raw`\operatorname{softmax}(\mathbf{z}_{\text{logit}}) \to 4` },
];

/* ============================================================================
   SLIDE 06: FLAGSHIP NEURAL ARCHITECTURES M4 -> M5
   - Step 0 (S06a): Full-stage 2D Matrix Transformation [5 x 3] -> [1 x 3]
     (Phase C winner over 3D batch tensor: zero redundant side box, 24-28px
     projection-grade numbers, honest 2D single-sample representation).
   - Step 1 (S06b): TRUE 3D Interactive Attention Space in R^3 (Phase C winner
     over 2D: 3 orthogonal semantic axes Pin / Chống ồn / Bảo hành, real 3D
     simplex convex hull plane, interactive drag-orbit + 4 query presets).
   - Step 2 (S06c): M5 6-Block 1.057d Fusion (F17: explicit not-to-scale).
   ============================================================================ */
export function Slide06NeuralArchitecture({
  step,
  subStep = 2,
  onSubStepChange,
  exploreState,
  onExploreChange,
  showExploreControls = false,
  staticMode = false,
}: {
  step: number;
  subStep?: number;
  onSubStepChange?: (subStep: number) => void;
  exploreState?: ExploreState;
  onExploreChange?: (patch: Partial<ExploreState>) => void;
  showExploreControls?: boolean;
  staticMode?: boolean;
}) {
  const dragRef = useRef<{ startX: number; startY: number; azim: number; elev: number } | null>(null);
  const attnQueryIdx: 0 | 1 | 2 | 3 = staticMode ? 0 : (exploreState?.s06bQueryIdx ?? 0);
  const camAngles = staticMode ? { azim: 42, elev: 24 } : (exploreState?.s06bCam ?? { azim: 42, elev: 24 });

  useEffect(() => {
    if (staticMode || step !== 0) return;
    prewarmKatexFonts();
    return scheduleKatexPrewarm(S06_IDLE_PREWARM_EXPRS);
  }, [staticMode, step]);

  if (step === 0) {
    const toyTokens = [
      { tok: "<s>", a: 1 as const, s: 1 as const, vec: [0.9, -0.4, 0.6], role: "đặc biệt" },
      { tok: "Pin", a: 1 as const, s: 0 as const, vec: [0.9, 0.3, -0.3], role: "nội dung" },
      { tok: "dùng", a: 1 as const, s: 0 as const, vec: [0.3, 0.6, 0.0], role: "nội dung" },
      { tok: "ổn", a: 1 as const, s: 0 as const, vec: [0.6, 0.3, 0.6], role: "nội dung" },
      { tok: "<pad>", a: 0 as const, s: 0 as const, vec: [0.0, 0.0, 0.0], role: "đệm" },
    ];
    const pool = computeMaskedMeanPooling(
      toyTokens.map((t) => t.vec),
      toyTokens.map((t) => t.a),
      toyTokens.map((t) => t.s),
    );
    const activeStage: 1 | 2 | 3 = staticMode
      ? 3
      : ((Math.min(2, Math.max(0, subStep)) + 1) as 1 | 2 | 3);

    const cellBg = (val: number, kept: boolean) => {
      if (!kept && activeStage >= 2) return "#f1f0ec";
      if (val >= 0.55) return "#c4e2da";
      if (val > 0.05) return "#e2f1ec";
      if (val < -0.05) return "#f4ddd1";
      return "#f4f3ef";
    };

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 10 }}>
        {/* Crisp Architectural Context + Prominent Display-Fraction Pooling Formula */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 14, borderBottom: "1px solid var(--line)", paddingBottom: 7 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 18, color: "var(--muted)", whiteSpace: "nowrap" }}>
              <span style={{ fontWeight: 760, color: "var(--blue)" }}>
                PhoBERT (<MathTex tex={String.raw`\mathbf{H} \in \mathbb{R}^{N \times 768}`} />)
              </span>
              <span>→</span>
              <strong style={{ color: "var(--teal)" }}>Masked Mean Pooling</strong>
              <span>→</span>
              <span style={{ color: "var(--ink)" }}>
                <MathTex tex={String.raw`\mathbf{h}_r \in \mathbb{R}^{768} \to 256 \to 4`} />
              </span>
            </div>
            <span className="vt-kind-tag" style={{ alignSelf: "flex-start" }}>
              <span>
                Ví dụ thu nhỏ (minh họa): ma trận 2D <MathTex tex={String.raw`5 \times 3`} /> cho 1 mẫu (thực tế M4: <MathTex tex={String.raw`N \times 768`} />)
              </span>
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
            <div style={{ fontSize: 23, color: "var(--ink)", background: "var(--white)", border: "1px solid var(--line)", borderLeft: "4px solid var(--teal)", padding: "5px 14px" }}>
              <MathTex tex={String.raw`\mathbf{h}_r = \dfrac{\sum_{i=1}^{N} m_i\, \mathbf{H}_i}{\max\!\left(1,\; \sum_{i=1}^{N} m_i\right)}`} />
            </div>
            <span style={{ fontSize: 17, color: "var(--ink)", background: "var(--white)", border: "1px solid var(--line)", padding: "6px 11px", whiteSpace: "nowrap" }}>
              <MathTex tex={String.raw`m_i = a_i(1 - s_i) \in \{0, 1\}`} />{" "}
              <span style={{ fontSize: 16.5, color: "var(--muted)" }}>(<MathTex tex="a_i" />: chú ý, <MathTex tex="s_i" />: đặc biệt)</span>
            </span>
          </div>
        </div>

        {/* Full-Stage 2D Matrix-to-Vector Transformation Canvas (Zero Redundant Side Box) */}
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--teal)", padding: "11px 28px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 6 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
            <span style={{ fontSize: 18, fontWeight: 740, color: "var(--teal)" }}>
              Biến đổi trực tiếp: <MathTex tex={String.raw`\mathbb{R}^{5 \times 3} \longrightarrow \mathbb{R}^{1 \times 3}`} />
              <span style={{ color: "var(--muted)", fontWeight: 560, marginLeft: 14 }}>
                (thực tế M4: <MathTex tex={String.raw`\mathbb{R}^{N \times 768} \to \mathbb{R}^{768}`} />)
              </span>
            </span>
            {!staticMode && showExploreControls ? (
              <div className="vt-toggle-group" data-explore-controls="s06a">
                <button type="button" className={`vt-toggle-btn${activeStage === 1 ? " is-active" : ""}`} style={{ padding: "5px 13px", fontSize: 16 }} onClick={() => onSubStepChange?.(0)}>
                  1. Ma trận <MathTex tex={String.raw`\mathbf{H}`} />
                </button>
                <button type="button" className={`vt-toggle-btn${activeStage === 2 ? " is-active" : ""}`} style={{ padding: "5px 13px", fontSize: 16 }} onClick={() => onSubStepChange?.(1)}>
                  2. Áp mặt nạ <MathTex tex={String.raw`m_i`} />
                </button>
                <button type="button" className={`vt-toggle-btn${activeStage === 3 ? " is-active" : ""}`} style={{ padding: "5px 13px", fontSize: 16 }} onClick={() => onSubStepChange?.(2)}>
                  3. Cộng &amp; <MathTex tex={String.raw`\div 3`} />
                </button>
              </div>
            ) : !staticMode ? (
              <div style={{ display: "flex", alignItems: "center", gap: 12 }} data-substep-indicator="s06a">
                {[
                  { idx: 1, tex: String.raw`\text{1. Ma trận }\mathbf{H}` },
                  { idx: 2, tex: String.raw`\text{2. Mặt nạ }m_i` },
                  { idx: 3, tex: String.raw`\text{3. Cộng \& }\div 3` },
                ].map((st) => (
                  <span
                    key={st.idx}
                    style={{
                      fontSize: 16.8,
                      fontWeight: activeStage === st.idx ? 780 : 580,
                      color: activeStage === st.idx ? "var(--teal)" : activeStage > st.idx ? "var(--ink)" : "var(--muted)",
                      borderBottom: activeStage === st.idx ? "3px solid var(--teal)" : "2px solid transparent",
                      padding: "2px 6px 3px",
                      opacity: activeStage >= st.idx ? 1 : 0.56,
                    }}
                  >
                    <MathTex tex={st.tex} />
                  </span>
                ))}
              </div>
            ) : (
              <span style={{ fontSize: 17.5, fontWeight: 760, color: "var(--teal)" }}>
                <MathTex tex={String.raw`\sum_{i=1}^{5} m_i = ${pool.keptCount}`} /> token nội dung
              </span>
            )}
          </div>

          {/* Column Headers */}
          <div style={{ display: "grid", gridTemplateColumns: "148px 154px repeat(3, 1fr) 244px", gap: 16, alignItems: "center", paddingBottom: 7, borderBottom: "2px solid var(--ink)" }}>
            <span style={{ fontSize: 17, fontWeight: 780, color: "var(--muted)" }}>TOKEN (<MathTex tex="N = 5" />)</span>
            <span style={{ fontSize: 17, fontWeight: 780, color: activeStage >= 2 ? "var(--teal)" : "var(--muted)", textAlign: "center" }}>
              {activeStage === 1 ? (
                <>CHỈ BÁO (<MathTex tex="a_i, s_i" />)</>
              ) : (
                <>MẶT NẠ <MathTex tex="m_i" /></>
              )}
            </span>
            <span style={{ fontSize: 18.5, fontWeight: 780, color: "var(--blue)", textAlign: "center" }}>CHIỀU 1 <MathTex tex="(d_1)" /></span>
            <span style={{ fontSize: 18.5, fontWeight: 780, color: "var(--blue)", textAlign: "center" }}>CHIỀU 2 <MathTex tex="(d_2)" /></span>
            <span style={{ fontSize: 18.5, fontWeight: 780, color: "var(--blue)", textAlign: "center" }}>CHIỀU 3 <MathTex tex="(d_3)" /></span>
            <span style={{ fontSize: 17, fontWeight: 780, color: "var(--muted)", textAlign: "right" }}>TRẠNG THÁI</span>
          </div>

          {/* 5 Token Embedding Rows */}
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {toyTokens.map((row, idx) => {
              const kept = pool.keepMask[idx] === 1;
              const dimOut = !kept && activeStage >= 2;
              return (
                <div
                  key={row.tok}
                  className="vt-tensor-slice"
                  style={{
                    display: "grid",
                    gridTemplateColumns: "148px 154px repeat(3, 1fr) 244px",
                    gap: 16,
                    alignItems: "center",
                    opacity: dimOut ? 0.52 : 1,
                    transform: dimOut ? "translateX(-10px)" : "translateX(0)",
                  }}
                >
                  <span className="mono" style={{ fontSize: 23, fontWeight: kept ? 800 : 600, color: dimOut ? "var(--muted)" : "var(--ink)" }}>
                    {row.tok}
                  </span>

                  <div
                    style={{
                      textAlign: "center",
                      padding: "5px 6px",
                      fontSize: activeStage === 1 ? 16.5 : 19,
                      fontWeight: activeStage === 1 ? 660 : 760,
                      background: activeStage === 1 ? "var(--pale-warm)" : kept ? "var(--teal-tint)" : "var(--orange-tint)",
                      border: `1.8px solid ${activeStage === 1 ? "var(--line)" : kept ? "var(--teal)" : "var(--orange)"}`,
                      color: activeStage === 1 ? "var(--ink)" : kept ? "var(--teal)" : "var(--orange)",
                    }}
                  >
                    {activeStage === 1 ? (
                      <MathTex tex={`a_${idx + 1}=${row.a},\\; s_${idx + 1}=${row.s}`} />
                    ) : (
                      <MathTex tex={`m_${idx + 1} = ${pool.keepMask[idx]}`} />
                    )}
                  </div>

                  {row.vec.map((val, dIdx) => (
                    <div
                      key={dIdx}
                      className="mono"
                      style={{
                        background: cellBg(val, kept),
                        border: kept && activeStage >= 2 ? "2px solid var(--teal)" : "1.5px dashed #bcc5c4",
                        padding: "6px 0",
                        textAlign: "center",
                        fontSize: 23,
                        fontWeight: kept ? 800 : 500,
                        color: dimOut ? "#6d7f88" : "var(--ink)",
                        textDecoration: dimOut ? "line-through" : "none",
                        textDecorationColor: "#b4512a",
                      }}
                    >
                      {fmtSignedDec(val)}
                    </div>
                  ))}

                  <div style={{ textAlign: "right", fontSize: 18.5, fontWeight: kept ? 760 : 620, color: activeStage === 1 ? "var(--ink)" : kept ? "var(--teal)" : "var(--orange)" }}>
                    {activeStage === 1 ? (
                      <>
                        <MathTex tex={String.raw`\mathbf{H}_{${idx + 1}}`} /> ({row.role})
                      </>
                    ) : kept ? (
                      "✓ Giữ (nội dung)"
                    ) : (
                      `✕ Loại (${row.s === 1 ? "đặc biệt" : "đệm"})`
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Progressive Disclosure Band (Zero Layout Jump; Final Sum & Output Revealed ONLY at Step 3 or Static Mode) */}
          <div
            data-mmp-stage3="true"
            data-mmp-stage={activeStage}
            style={{
              borderTop: "2px solid var(--line)",
              paddingTop: 6,
              minHeight: 116,
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              gap: 5,
            }}
          >
            {activeStage >= 3 ? (
              <div data-mmp-output-revealed="true" style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                {/* Semantic Column-Wise Contribution Flow (strictly aligned under d_1, d_2, d_3; GPU transform/opacity) */}
                <div
                  className="vt-col-flow"
                  data-mmp-col-flow="true"
                  aria-hidden="true"
                  style={{ display: "grid", gridTemplateColumns: "148px 154px repeat(3, 1fr) 244px", gap: 16, alignItems: "center", marginTop: -2, marginBottom: -1 }}
                >
                  <span />
                  <span style={{ textAlign: "center", fontSize: 16.5, fontWeight: 740, color: "var(--teal)" }}>3 hàng giữ</span>
                  {[0, 1, 2].map((dIdx) => (
                    <div key={dIdx} style={{ textAlign: "center", fontSize: 17, fontWeight: 800, color: "var(--blue)", lineHeight: 1 }}>
                      ↓ <span style={{ fontSize: 16.5, fontWeight: 700 }}>cột d{["₁", "₂", "₃"][dIdx]}</span>
                    </div>
                  ))}
                  <span />
                </div>

                <div className="vt-mmp-result" style={{ display: "grid", gridTemplateColumns: "148px 154px repeat(3, 1fr) 244px", gap: 16, alignItems: "center" }}>
                  <span style={{ fontSize: 19, fontWeight: 780, color: "var(--blue)" }}>Cộng từng chiều</span>
                  <span style={{ textAlign: "center", fontSize: 17, color: "var(--muted)" }}>
                    3 hàng <MathTex tex="m_i = 1" />
                  </span>
                  {pool.sums.map((s, dIdx) => (
                    <div key={dIdx} style={{ background: "var(--blue-tint)", border: "1.6px solid var(--blue-line)", padding: "4px 0", textAlign: "center", fontSize: 20.5, fontWeight: 760, color: "var(--blue)" }}>
                      <MathTex tex={String.raw`\sum = ${fmtTexSigned(s)}`} />
                    </div>
                  ))}
                  <span style={{ textAlign: "right", fontSize: 17, color: "var(--muted)", lineHeight: 1.28 }}>
                    Loại &lt;pad&gt;: không pha loãng
                  </span>
                </div>

                <div className="vt-mmp-result" style={{ display: "grid", gridTemplateColumns: "148px 154px repeat(3, 1fr) 244px", gap: 16, alignItems: "center" }}>
                  <span style={{ fontSize: 21.5, fontWeight: 800, color: "var(--teal)" }}>
                    Đầu ra <MathTex tex={String.raw`\mathbf{h}_r`} />
                  </span>
                  <div style={{ background: "var(--teal)", color: "#ffffff", padding: "6px 0", textAlign: "center", fontSize: 21.5, fontWeight: 800 }}>
                    <MathTex tex={String.raw`\div ${pool.denom}`} />
                  </div>
                  {pool.pooled.map((v, dIdx) => (
                    <div key={dIdx} className="mono" style={{ background: "var(--teal)", color: "#ffffff", padding: "7px 0", textAlign: "center", fontSize: 25.5, fontWeight: 800 }}>
                      {fmtSignedDec(v)}
                    </div>
                  ))}
                  <div style={{ textAlign: "right", fontSize: 17, fontWeight: 740, color: "var(--teal)", lineHeight: 1.28 }}>
                    Gom đều tín hiệu toàn câu
                  </div>
                </div>
              </div>
            ) : activeStage === 1 ? (
              <div
                data-mmp-stage-guide="1"
                style={{
                  background: "var(--blue-tint)",
                  borderLeft: "4px solid var(--blue)",
                  padding: "16px 20px",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 20,
                }}
              >
                <div style={{ fontSize: 17.5, color: "var(--ink)", lineHeight: 1.45 }}>
                  <strong style={{ color: "var(--blue)" }}>Bước 1/3 - Ma trận ngữ cảnh <MathTex tex={String.raw`\mathbf{H} \in \mathbb{R}^{5 \times 3}`} />:</strong>{" "}
                  PhoBERT xuất 1 vector cho mỗi vị trí token, gồm cả token đặc biệt <code>&lt;s&gt;</code> (<MathTex tex="s_1 = 1" />) và token đệm <code>&lt;pad&gt;</code> (<MathTex tex="a_5 = 0" />).
                </div>
                <span style={{ fontSize: 15.5, fontWeight: 720, color: "var(--blue)", whiteSpace: "nowrap" }}>
                  Tiếp theo: Áp mặt nạ <MathTex tex="m_i" /> →
                </span>
              </div>
            ) : (
              <div
                data-mmp-stage-guide="2"
                style={{
                  background: "var(--teal-tint)",
                  borderLeft: "4px solid var(--teal)",
                  padding: "16px 20px",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 20,
                }}
              >
                <div style={{ fontSize: 17.5, color: "var(--ink)", lineHeight: 1.45 }}>
                  <strong style={{ color: "var(--teal)" }}>Bước 2/3 - Lọc theo mặt nạ <MathTex tex="m_i = a_i(1 - s_i)" />:</strong>{" "}
                  Loại <code>&lt;s&gt;</code> và <code>&lt;pad&gt;</code> (<MathTex tex="m_i = 0" />), giữ đúng <strong>3 hàng nội dung</strong> (<code>Pin</code>, <code>dùng</code>, <code>ổn</code>) với mẫu số hợp lệ <MathTex tex={String.raw`\sum m_i = ${pool.denom}`} />.
                </div>
                <span style={{ fontSize: 15.5, fontWeight: 720, color: "var(--teal)", whiteSpace: "nowrap" }}>
                  Tiếp theo: Cộng từng chiều &amp; <MathTex tex={String.raw`\div ${pool.denom}`} /> →
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  if (step === 1) {
    // Synthetic 3D Illustrative Attention Space in R^3 (SSOT imported from ../lib/math so Audience, Presenter cues, and tests share one exact source).
    const queryPresets = S06B_QUERY_PRESETS;
    const activeQ = queryPresets[attnQueryIdx];
    const activeFocus: 1 | 2 | 3 = staticMode
      ? 3
      : ((Math.min(2, Math.max(0, subStep)) + 1) as 1 | 2 | 3);
    const isTopView = !staticMode && camAngles.elev >= 40;
    const isSideView = !staticMode && camAngles.azim <= 20;
    const activeCam: Camera3D = {
      azimuthDeg: camAngles.azim,
      elevationDeg: camAngles.elev,
      distance: 9.2,
      scale: isTopView ? 148 : isSideView ? 164 : 172,
      cx: isSideView ? 324 : 356,
      cy: isTopView ? 252 : 300,
    };

    const windows = S06B_WINDOW_KEYS;

    const attn = computeScaledDotAttention(
      activeQ.r,
      windows.map((w) => w.vec),
      windows.map((w) => w.valid),
      Math.sqrt(3),
    );
    const dVec: Vec3 = [attn.weightedSum[0], attn.weightedSum[1], attn.weightedSum[2]];
    const alphaTex = attn.weights.map((a) => a.toFixed(2).replace(".", "{,}")).join(";\\; ");
    const queryVecTex = String.raw`[${fmtTexSigned(activeQ.r[0], 1)};\; ${fmtTexSigned(activeQ.r[1], 1)};\; ${fmtTexSigned(activeQ.r[2], 1)}]`;

    // Project 3D world geometry cleanly to 2D SVG screen coordinates
    const O = project3D([0, 0, 0], activeCam);
    const axX = project3D([1.58, 0, 0], activeCam);
    const axY = project3D([0, 1.58, 0], activeCam);
    const axZ = project3D([0, 0, 1.48], activeCam);
    const pW = windows.slice(0, 3).map((w) => project3D(w.vec, activeCam));
    const pWFloor = windows.slice(0, 3).map((w) => project3D([w.vec[0], w.vec[1], 0], activeCam));
    const pR = project3D(activeQ.r, activeCam);
    const pD = project3D(dVec, activeCam);
    const pDFloor = project3D([dVec[0], dVec[1], 0], activeCam);

    const triPts = pW.map((p) => `${p.u.toFixed(1)},${p.v.toFixed(1)}`).join(" ");
    const floorTriPts = pWFloor.map((p) => `${p.u.toFixed(1)},${p.v.toFixed(1)}`).join(" ");

    // Keep labels strictly inside 740x462 viewBox even when orbiting 3D camera
    const clampX = (x: number, padL = 104, padR = 636) => Math.max(padL, Math.min(padR, x));
    const clampY = (y: number, padT = 26, padB = 448) => Math.max(padT, Math.min(padB, y));

    const handlePointerDown = (e: ReactPointerEvent<SVGSVGElement>) => {
      if (staticMode || !onExploreChange) return;
      e.currentTarget.setPointerCapture(e.pointerId);
      dragRef.current = { startX: e.clientX, startY: e.clientY, azim: camAngles.azim, elev: camAngles.elev };
    };
    const handlePointerMove = (e: ReactPointerEvent<SVGSVGElement>) => {
      if (!dragRef.current || !onExploreChange) return;
      const dx = e.clientX - dragRef.current.startX;
      const dy = e.clientY - dragRef.current.startY;
      onExploreChange({
        s06bCam: {
          azim: Math.max(8, Math.min(82, Math.round(dragRef.current.azim + dx * 0.35))),
          elev: Math.max(8, Math.min(62, Math.round(dragRef.current.elev + dy * 0.28))),
        },
      });
    };
    const handlePointerUp = () => {
      dragRef.current = null;
    };

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 7 }}>
        {/* Row 1: Prominent Masked Attention Formula (Hero Mathematical Anchor) + Clean Sub-step / Explore Controls */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, borderBottom: "1px solid var(--line)", paddingBottom: 6 }}>
          <div style={{ fontSize: 20.5, color: "var(--ink)", background: "var(--white)", border: "1px solid var(--line)", borderLeft: "4px solid var(--purple)", padding: "5px 14px", whiteSpace: "nowrap" }}>
            <MathTex tex={String.raw`s_k = \dfrac{\mathbf{w}_k^\top \mathbf{r}}{\sqrt{d_a}}\;\text{(đệm: }{-}\infty\text{)},\;\; \boldsymbol{\alpha} = \operatorname{softmax}(\mathbf{s}),\;\; \mathbf{d} = \sum_{k=1}^{K}\alpha_k \mathbf{w}_k`} />
          </div>

          {!staticMode && showExploreControls ? (
            <div style={{ display: "flex", gap: 6, alignItems: "center", flexShrink: 0 }} data-explore-controls="s06b">
              <div className="vt-toggle-group" aria-label="Tiêu điểm tuần tự">
                <button type="button" className={`vt-toggle-btn${activeFocus === 1 ? " is-active" : ""}`} style={{ padding: "4px 8px", fontSize: 13 }} onClick={() => onSubStepChange?.(0)}>
                  1. <MathTex tex="s_k" />
                </button>
                <button type="button" className={`vt-toggle-btn${activeFocus === 2 ? " is-active" : ""}`} style={{ padding: "4px 8px", fontSize: 13 }} onClick={() => onSubStepChange?.(1)}>
                  2. <MathTex tex="\alpha_k" />
                </button>
                <button type="button" className={`vt-toggle-btn${activeFocus === 3 ? " is-active" : ""}`} style={{ padding: "4px 8px", fontSize: 13 }} onClick={() => onSubStepChange?.(2)}>
                  3. <MathTex tex="\mathbf{d}" />
                </button>
              </div>
              <div className="vt-toggle-group" aria-label="Chọn truy vấn 3D">
                {queryPresets.map((qp, i) => (
                  <button
                    key={qp.label}
                    type="button"
                    className={`vt-toggle-btn${attnQueryIdx === i ? " is-active" : ""}`}
                    style={{ padding: "4px 8px", fontSize: 13 }}
                    onClick={() => onExploreChange?.({ s06bQueryIdx: i as 0 | 1 | 2 | 3 })}
                  >
                    {qp.label}
                  </button>
                ))}
              </div>
              <div className="vt-toggle-group" aria-label="Góc nhìn 3D">
                <button type="button" className={`vt-toggle-btn${camAngles.azim === 42 && camAngles.elev === 24 ? " is-active" : ""}`} style={{ padding: "4px 7px", fontSize: 12 }} onClick={() => onExploreChange?.({ s06bCam: { azim: 42, elev: 24 } })}>
                  3D chuẩn
                </button>
                <button type="button" className={`vt-toggle-btn${camAngles.elev >= 40 ? " is-active" : ""}`} style={{ padding: "4px 7px", fontSize: 12 }} onClick={() => onExploreChange?.({ s06bCam: { azim: 44, elev: 52 } })}>
                  Nhìn đỉnh
                </button>
                <button type="button" className={`vt-toggle-btn${camAngles.azim <= 20 ? " is-active" : ""}`} style={{ padding: "4px 7px", fontSize: 12 }} onClick={() => onExploreChange?.({ s06bCam: { azim: 16, elev: 16 } })}>
                  Góc bên
                </button>
              </div>
            </div>
          ) : !staticMode ? (
            <div style={{ display: "flex", alignItems: "center", gap: 14, flexShrink: 0 }} data-substep-indicator="s06b">
              {[
                { idx: 1, tex: String.raw`\text{1. Điểm }s_k` },
                { idx: 2, tex: String.raw`\text{2. Trọng số }\alpha_k` },
                { idx: 3, tex: String.raw`\text{3. Tổng hợp }\mathbf{d}` },
              ].map((st) => (
                <span
                  key={st.idx}
                  style={{
                    fontSize: 17,
                    fontWeight: activeFocus === st.idx ? 780 : 580,
                    color: activeFocus === st.idx ? "var(--purple)" : activeFocus > st.idx ? "var(--ink)" : "var(--muted)",
                    borderBottom: activeFocus === st.idx ? "3px solid var(--purple)" : "2px solid transparent",
                    padding: "2px 6px 3px",
                    opacity: activeFocus >= st.idx ? 1 : 0.56,
                  }}
                >
                  <MathTex tex={st.tex} />
                </span>
              ))}
            </div>
          ) : (
            <span style={{ fontSize: 17, fontWeight: 740, color: "var(--blue)", whiteSpace: "nowrap" }}>
              Truy vấn: <strong>{activeQ.label}</strong> (<MathTex tex={String.raw`\mathbf{r} = ${queryVecTex}`} />)
            </span>
          )}
        </div>

        {/* Row 2: Unified Single-Line Scientific Context & Synthetic Axis Qualification (Projection-Grade >=16.5px CSS) */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, fontSize: 16.5, whiteSpace: "nowrap" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ padding: "3px 9px", background: "var(--blue-tint)", borderLeft: "3.5px solid var(--blue)", color: "var(--blue)", fontWeight: 740 }}>
              <MathTex tex={String.raw`\mathbf{r} \in \mathbb{R}^{256}`} /> (khởi tạo mới)
            </span>
            <span style={{ color: "var(--muted)", fontWeight: 700 }}>×</span>
            <span style={{ padding: "3px 9px", background: "#f2f0ea", borderLeft: "3.5px dashed var(--purple)", color: "var(--purple)", fontWeight: 740 }}>
              <MathTex tex={String.raw`\mathbf{W} \in \mathbb{R}^{K \times 256}`} /> (chiếu huấn luyện từ cache 768d đóng băng)
            </span>
          </div>
          <span className="vt-kind-tag vt-kind-tag--purple" style={{ padding: "3px 10px", fontSize: 16.5 }}>
            <span>
              Mô phỏng 3 trục giả lập (<MathTex tex={String.raw`d_a = 3`} />, chia <MathTex tex={String.raw`\sqrt{3}`} />; M5 thật: <MathTex tex="256" /> chiều ẩn)
            </span>
          </span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "0.88fr 1.12fr", gap: 20, flex: 1, alignItems: "stretch" }}>
          {/* Left: Projection-Grade Score & Weight Table (Dead Vertical Gaps Eliminated) + Convex Hull Theorem */}
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "4px solid var(--purple)", padding: "12px 18px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
              <span className="eyebrow eyebrow--purple" style={{ fontSize: 16.5, whiteSpace: "nowrap" }}>
                Tổng hợp có trọng số
              </span>
              <span style={{ fontSize: 16.8, fontWeight: 760, color: "var(--blue)", whiteSpace: "nowrap" }} data-s06b-query-vec="true">
                {activeQ.label}: <MathTex tex={String.raw`\mathbf{r} = ${queryVecTex}`} />
              </span>
            </div>

            <table className="vt-table" style={{ fontSize: 18 }}>
              <thead>
                <tr>
                  <th style={{ textTransform: "none", padding: "6px 4px", fontSize: 17 }}>Cửa sổ (<MathTex tex={String.raw`\mathbf{w}_k`} />)</th>
                  <th className="num" style={{ textTransform: "none", padding: "6px 4px", fontSize: 17, color: activeFocus === 1 ? "var(--blue)" : undefined }}><MathTex tex="s_k" /></th>
                  <th style={{ width: 112, textTransform: "none", padding: "6px 6px", fontSize: 17, color: activeFocus === 2 ? "var(--purple)" : undefined }}>Trọng số</th>
                  <th className="num" style={{ textTransform: "none", padding: "6px 4px", fontSize: 17, color: activeFocus === 2 ? "var(--purple)" : undefined }}><MathTex tex="\alpha_k" /></th>
                </tr>
              </thead>
              <tbody>
                {windows.map((w, k) => {
                  const isPad = w.valid === 0;
                  const alpha = attn.weights[k];
                  return (
                    <tr
                      key={w.code}
                      style={{
                        opacity: isPad ? 0.64 : 1,
                        background:
                          activeFocus === 1 && !isPad && attn.scaledScores[k] === Math.max(...attn.scaledScores.slice(0, 3))
                            ? "var(--blue-tint)"
                            : alpha > 0.39 && activeFocus >= 2
                              ? "var(--purple-tint)"
                              : undefined,
                      }}
                    >
                      <td style={{ padding: "8px 4px", whiteSpace: "nowrap" }}>
                        <div>
                          <strong style={{ color: w.color, fontSize: 19 }}>
                            <MathTex tex={String.raw`\mathbf{w}_${k + 1}`} />
                          </strong>{" "}
                          <span style={{ color: "var(--ink)", fontWeight: 700, fontSize: 18.5 }}>{w.topic}</span>
                        </div>
                        <div style={{ fontSize: 16.5, color: "var(--muted)", marginTop: 2 }}>
                          {isPad ? (
                            <>đệm → <MathTex tex="-\infty" /></>
                          ) : (
                            <MathTex tex={String.raw`[${w.vec.map((x) => x.toFixed(1).replace(".", "{,}")).join(";\\; ")}]`} />
                          )}
                        </div>
                      </td>
                      <td
                        className="num"
                        style={{
                          padding: "8px 4px",
                          fontWeight: 780,
                          fontSize: 20.5,
                          color: isPad ? "var(--orange)" : activeFocus === 1 ? "var(--blue)" : "var(--ink)",
                        }}
                      >
                        <MathTex tex={fmtTexSigned(attn.scaledScores[k])} />
                      </td>
                      <td style={{ padding: "8px 6px" }}>
                        {activeFocus >= 2 ? (
                          <div data-s06b-alpha-revealed="true" style={{ height: 20, background: "#ece8f2" }}>
                            <div
                              style={{
                                width: `${alpha * 100}%`,
                                height: "100%",
                                background: alpha > 0.39 ? "#554276" : "#8a76ad",
                                transition: "width 380ms cubic-bezier(0.22, 1, 0.36, 1)",
                              }}
                            />
                          </div>
                        ) : (
                          <div
                            aria-hidden="true"
                            style={{
                              height: 20,
                              background: "#f3f1ec",
                              border: "1px dashed #c8d1d4",
                            }}
                          />
                        )}
                      </td>
                      <td
                        className="num"
                        style={{
                          padding: "8px 4px",
                          fontSize: 21.5,
                          fontWeight: activeFocus >= 2 ? 800 : 600,
                          color: activeFocus < 2 ? "var(--muted)" : isPad ? "var(--muted)" : "var(--purple)",
                        }}
                      >
                        {activeFocus >= 2 ? (
                          <MathTex tex={alpha.toFixed(2).replace(".", "{,}")} />
                        ) : (
                          <span aria-label="Chờ bước Softmax">–</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>

            {/* Step-Progressive Scientific Callout (No Premature Answer Reveal; F31 Convex Hull + Synthetic Axes Caveat) */}
            <div
              data-s06b-callout-stage={activeFocus}
              style={{
                background: activeFocus === 1 ? "var(--blue-tint)" : "var(--purple-tint)",
                borderLeft: `4px solid ${activeFocus === 1 ? "var(--blue)" : "var(--purple)"}`,
                padding: "10px 14px",
                fontSize: 17,
                color: "var(--ink)",
                lineHeight: 1.38,
              }}
            >
              {activeFocus === 1 ? (
                <>
                  <div style={{ fontWeight: 780, fontSize: 17.5, color: "var(--blue)", marginBottom: 2 }}>
                    Bước 1/3: Điểm tương đồng <MathTex tex={String.raw`s_k = \mathbf{w}_k^\top \mathbf{r} / \sqrt{3}`} />
                  </div>
                  Tính trực tiếp từ <MathTex tex={String.raw`\mathbf{r} = ${queryVecTex}`} /> (không làm tròn trung gian); đệm <MathTex tex="\mathbf{w}_4" /> che bằng <MathTex tex="-\infty" />.
                </>
              ) : activeFocus === 2 ? (
                <>
                  <div style={{ fontWeight: 780, fontSize: 17.5, color: "var(--purple)", marginBottom: 2 }}>
                    Bước 2/3: Trọng số Softmax <MathTex tex={String.raw`\boldsymbol{\alpha} = [${alphaTex}]`} />
                  </div>
                  Chuẩn hóa <MathTex tex={String.raw`\alpha_k \ge 0,\; \sum_k \alpha_k = 1`} /> trên 3 cửa sổ hợp lệ; đệm khóa <MathTex tex="\alpha_4 = 0{,}00" /> (không phải nhân quả).
                </>
              ) : (
                <>
                  <div style={{ fontWeight: 780, fontSize: 17.5, color: "var(--purple)", marginBottom: 2 }}>
                    Bao lồi 3D:{" "}
                    <MathTex tex={String.raw`\mathbf{d} = [${fmtTexSigned(dVec[0])};\; ${fmtTexSigned(dVec[1])};\; ${fmtTexSigned(dVec[2])}] \in \mathbb{R}^{3}`} />
                  </div>
                  Vì <MathTex tex={String.raw`\alpha_k \ge 0,\; \sum_k \alpha_k = 1`} />, <MathTex tex={String.raw`\mathbf{d} \in \mathbb{R}^{3}`} /> luôn thuộc bao lồi các cửa sổ hợp lệ{" "}
                  <span style={{ whiteSpace: "nowrap" }}>(<MathTex tex={String.raw`\boldsymbol{\alpha} = [${alphaTex}]`} />)</span>; không chọn cứng 1 cửa sổ và không phải giải thích nhân quả.
                </>
              )}
            </div>
          </div>

          {/* Right: True 3D Interactive Perspective Viewport - FULL OPACITY 1 AT ALL STEPS with Projection-Grade Labels */}
          <div
            data-s06b-3d-panel="true"
            data-s06b-focus={activeFocus}
            style={{
              background: "var(--purple-tint)",
              border: `2px solid ${activeFocus === 1 ? "var(--blue)" : "var(--purple)"}`,
              padding: 7,
              display: "flex",
              flexDirection: "column",
              opacity: 1,
            }}
          >
            <svg
              viewBox="0 0 740 462"
              width="100%"
              height="100%"
              className={staticMode ? undefined : "vt-stage-3d"}
              style={{ background: "#ffffff", border: "1px solid var(--purple-line)", flex: 1 }}
              onPointerDown={handlePointerDown}
              onPointerMove={handlePointerMove}
              onPointerUp={handlePointerUp}
              onPointerCancel={handlePointerUp}
              role="img"
              aria-label="Không gian 3 trục giả lập minh họa Softmax Attention: hiển thị rõ điểm tương đồng ở bước 1, phân phối trọng số Softmax trên mặt phẳng bao lồi ở bước 2 và vector tổng hợp d ở bước 3"
            >
              <defs>
                <linearGradient id="vtHull3DGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#68538e" stopOpacity={activeFocus === 2 ? "0.24" : "0.28"} />
                  <stop offset="100%" stopColor="#087869" stopOpacity="0.10" />
                </linearGradient>
              </defs>

              {/* Top-left crisp legend explicitly stating synthetic illustrative 3D axes on two short lines */}
              <SvgMath x={16} y={10} width={270} height={28} tex={String.raw`\operatorname{conv}(\mathbf{w}_1, \mathbf{w}_2, \mathbf{w}_3) \subset \mathbb{R}^{3}`} fontSize={18.5} color="#68538e" align="left" />
              <text x="16" y="53" fontSize="16.8" fontWeight="720" fill="#54646c">
                3 trục tọa độ giả lập
              </text>
              <text x="16" y="75" fontSize="16.5" fontWeight="600" fill="#54646c">
                (M5 thật: 256 chiều ẩn)
              </text>
              {!staticMode && showExploreControls && (
                <text x="724" y="28" textAnchor="end" fontSize="15.5" fontWeight="640" fill="#54646c">
                  Kéo xoay 3D ({activeCam.azimuthDeg}°/{activeCam.elevationDeg}°)
                </text>
              )}

              {/* z = 0 Ground Grid for Unmistakable 3D Depth */}
              {[0.5, 1.0, 1.5].map((t) => {
                const a1 = project3D([t, 0, 0], activeCam);
                const a2 = project3D([t, 1.5, 0], activeCam);
                const b1 = project3D([0, t, 0], activeCam);
                const b2 = project3D([1.5, t, 0], activeCam);
                return (
                  <g key={t}>
                    <line x1={a1.u} y1={a1.v} x2={a2.u} y2={a2.v} stroke="#e3e8e7" strokeWidth="1.2" />
                    <line x1={b1.u} y1={b1.v} x2={b2.u} y2={b2.v} stroke="#e3e8e7" strokeWidth="1.2" />
                  </g>
                );
              })}

              {/* Projected Shadow of 3D Simplex on Floor Plane z = 0 */}
              <polygon points={floorTriPts} fill="rgba(23,43,56,0.05)" stroke="#cfd8d8" strokeWidth="1.1" strokeDasharray="3 3" />

              {/* 3 Orthogonal Synthetic Illustrative Axes - ALWAYS Crisp & High-Contrast */}
              <line x1={O.u} y1={O.v} x2={axX.u} y2={axX.v} stroke="#087869" strokeWidth="2.5" opacity="0.92" />
              <line x1={O.u} y1={O.v} x2={axY.u} y2={axY.v} stroke="#164f9f" strokeWidth="2.5" opacity="0.92" />
              <line x1={O.u} y1={O.v} x2={axZ.u} y2={axZ.v} stroke="#b4512a" strokeWidth="2.5" opacity="0.92" />

              <text x={clampX(axX.u - 10, 118, 620)} y={clampY(axX.v + 24, 24, 450)} textAnchor="middle" fontSize="16.8" fontWeight="780" fill="#087869">
                e₁ (giả lập: Pin)
              </text>
              <text x={clampX(axY.u + 4, 128, 610)} y={clampY(axY.v + 24, 24, 450)} textAnchor="middle" fontSize="16.8" fontWeight="780" fill="#164f9f">
                e₂ (giả lập: Chống ồn)
              </text>
              <text x={clampX(axZ.u, 128, 610)} y={clampY(axZ.v - 13, 24, 448)} textAnchor="middle" fontSize="16.8" fontWeight="780" fill="#b4512a">
                e₃ (giả lập: Bảo hành)
              </text>

              {/* Altitude Drop-Lines of w_1..w_3 to z = 0 */}
              {pW.map((p, i) => (
                <line key={`drop-${i}`} x1={p.u} y1={p.v} x2={pWFloor[i].u} y2={pWFloor[i].v} stroke={windows[i].color} strokeWidth="1.5" strokeDasharray="3 3" opacity="0.62" />
              ))}

              {/* 3D Convex Hull Simplex Plane: subtle outline on Step 1, illuminated fill on Steps 2 & 3 */}
              <polygon
                points={triPts}
                fill={activeFocus >= 2 ? "url(#vtHull3DGrad)" : "rgba(104,83,142,0.03)"}
                stroke="#68538e"
                strokeWidth={activeFocus >= 2 ? "2.4" : "1.5"}
                strokeOpacity={activeFocus >= 2 ? 0.92 : 0.42}
                strokeDasharray="7 4"
              />

              {/* STEP 1 GUIDED FOCUS: Query-to-Window Similarity Alignment Rays & Non-Overlapping s_k Score Badges */}
              {activeFocus === 1 && pW.map((p, i) => {
                const subDigits = ["₁", "₂", "₃"] as const;
                const mx = (pR.u + p.u) / 2;
                const my = (pR.v + p.v) / 2;
                const dist = Math.hypot(pR.u - p.u, pR.v - p.v);
                const rawBx =
                  dist < 85
                    ? i === 0
                      ? p.u + 88
                      : i === 1
                        ? p.u - 70
                        : p.u - 94
                    : i === 0
                      ? mx + 30
                      : i === 1
                        ? mx + 12
                        : mx - 58;
                const rawBy =
                  dist < 85
                    ? i === 0
                      ? p.v + 24
                      : i === 1
                        ? p.v - 34
                        : p.v + 8
                    : i === 0
                      ? my + 24
                      : i === 1
                        ? my - 18
                        : my - 4;
                const badgeX = clampX(rawBx, 64, 676);
                const badgeY = clampY(rawBy, 68, 424);
                return (
                  <g key={`sim-${i}`} data-s06b-step1-ray={i}>
                    <line x1={pR.u} y1={pR.v} x2={p.u} y2={p.v} stroke={windows[i].color} strokeWidth="2.4" strokeDasharray="5 4" opacity="0.88" />
                    {dist < 85 && (
                      <line x1={mx} y1={my} x2={badgeX} y2={badgeY} stroke={windows[i].color} strokeWidth="1.2" opacity="0.7" />
                    )}
                    <rect x={badgeX - 59} y={badgeY - 14.5} width="118" height="29" rx="3" fill="rgba(255,255,255,0.97)" stroke={windows[i].color} strokeWidth="1.5" />
                    <text x={badgeX} y={badgeY + 6} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16.8" fontWeight="780" fill={windows[i].color}>
                      s{subDigits[i]} = {fmtSignedDec(attn.scaledScores[i])}
                    </text>
                  </g>
                );
              })}

              {/* STEP 2 GUIDED FOCUS: Proportional Softmax Weight Halos & Non-Overlapping α_k Vertex Badges */}
              {activeFocus === 2 && pW.map((p, i) => {
                const subDigits = ["₁", "₂", "₃"] as const;
                const alpha = attn.weights[i];
                const haloR = 13 + alpha * 28;
                const rawPx = i === 0 ? p.u + 88 : i === 1 ? p.u - 60 : p.u - 90;
                const rawPy = i === 0 ? p.v + 24 : i === 1 ? p.v - 34 : p.v + 6;
                const pillX = clampX(rawPx, 64, 676);
                const pillY = clampY(rawPy, 68, 424);
                return (
                  <g key={`halo-${i}`} data-s06b-step2-halo={i}>
                    <circle cx={p.u} cy={p.v} r={haloR} fill={windows[i].color} fillOpacity="0.16" stroke={windows[i].color} strokeWidth="2.2" strokeDasharray="4 3" />
                    <line x1={p.u} y1={p.v} x2={pillX} y2={pillY} stroke="#68538e" strokeWidth="1.1" strokeDasharray="3 2" opacity="0.65" />
                    <rect x={pillX - 58} y={pillY - 14.5} width="116" height="29" rx="3" fill="rgba(255,255,255,0.97)" stroke="#68538e" strokeWidth="1.5" />
                    <text x={pillX} y={pillY + 6} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16.8" fontWeight="800" fill="#554276">
                      α{subDigits[i]} = {alpha.toFixed(2).replace(".", ",")}
                    </text>
                  </g>
                );
              })}

              {/* STEP 3 GUIDED FOCUS: Barycentric Weight Tension Lines + Altitude Drop-Line + Synthesized Vector d */}
              {activeFocus >= 3 && (
                <g data-attn-output-visible="true">
                  <line x1={pD.u} y1={pD.v} x2={pDFloor.u} y2={pDFloor.v} stroke="#68538e" strokeWidth="2" strokeDasharray="4 3" opacity="0.82" />
                  <circle cx={pDFloor.u} cy={pDFloor.v} r="4.5" fill="#68538e" opacity="0.55" />
                  {pW.map((p, i) => (
                    <line
                      key={`tense-${i}`}
                      x1={pD.u}
                      y1={pD.v}
                      x2={p.u}
                      y2={p.v}
                      stroke="#68538e"
                      strokeWidth={1.4 + attn.weights[i] * 4.8}
                      opacity={0.32 + attn.weights[i] * 0.62}
                    />
                  ))}
                </g>
              )}

              {/* Query Vector r in R^3 - Always Crisp & Emphasized on Step 1 */}
              <line
                x1={O.u}
                y1={O.v}
                x2={pR.u}
                y2={pR.v}
                stroke="#164f9f"
                strokeWidth={activeFocus === 1 ? "4" : "3"}
                strokeDasharray="7 4"
              />
              <circle cx={pR.u} cy={pR.v} r={activeFocus === 1 ? "9" : "7.5"} fill="#164f9f" stroke="#ffffff" strokeWidth="2.2" />
              {(() => {
                const nearTopZ = pR.v < 165;
                const boxX = nearTopZ ? clampX(pR.u - 164, 14, 610) : clampX(pR.u - 112, 14, 610);
                const boxY = nearTopZ ? clampY(pR.v + 8, 56, 400) : clampY(pR.v - 62, 56, 400);
                const anchorX = nearTopZ ? boxX + 116 : boxX + 66;
                const anchorY = nearTopZ ? boxY + 14 : boxY + 29;
                return (
                  <g>
                    <line x1={pR.u} y1={pR.v} x2={anchorX} y2={anchorY} stroke="#164f9f" strokeWidth="1.3" opacity="0.78" />
                    <g style={{ transform: `translate(${boxX}px, ${boxY}px)` }}>
                      <rect x="0" y="0" width="118" height="29" rx="3" fill="rgba(255,255,255,0.96)" stroke="#164f9f" strokeWidth={activeFocus === 1 ? "1.6" : "1"} />
                      <SvgMath x={2} y={0} width={114} height={29} tex={String.raw`\mathbf{r}\;\text{(Query)}`} fontSize={17.5} color="#164f9f" align="center" />
                    </g>
                  </g>
                );
              })()}

              {/* 3D Window Vertices w_1, w_2, w_3 - Always Crisp */}
              <circle cx={pW[0].u} cy={pW[0].v} r="8.5" fill="#087869" stroke="#ffffff" strokeWidth="2.2" />
              <rect x={clampX(pW[0].u - 122, 10, 566)} y={clampY(pW[0].v - 36, 18, 406)} width="114" height="28" rx="3" fill="rgba(255,255,255,0.94)" />
              <SvgMath x={clampX(pW[0].u - 122, 10, 566)} y={clampY(pW[0].v - 36, 18, 406)} width={112} height={28} tex={String.raw`\mathbf{w}_1\;\text{(Pin)}`} fontSize={18} color="#087869" align="center" />

              <circle cx={pW[1].u} cy={pW[1].v} r="8.5" fill="#164f9f" stroke="#ffffff" strokeWidth="2.2" />
              <rect x={Math.min(568, pW[1].u + 14)} y={clampY(pW[1].v - 18, 18, 404)} width="160" height="29" rx="3" fill="rgba(255,255,255,0.94)" />
              <SvgMath x={Math.min(570, pW[1].u + 16)} y={clampY(pW[1].v - 18, 18, 404)} width={156} height={29} tex={String.raw`\mathbf{w}_2\;\text{(Chống ồn)}`} fontSize={18} color="#164f9f" align="left" />

              <circle cx={pW[2].u} cy={pW[2].v} r="8.5" fill="#b4512a" stroke="#ffffff" strokeWidth="2.2" />
              <SvgMath x={clampX(pW[2].u + 14, 10, 564)} y={clampY(pW[2].v - 16, 20, 420)} width={164} height={29} tex={String.raw`\mathbf{w}_3\;\text{(Bảo hành)}`} fontSize={18} color="#b4512a" align="left" />

              {/* Synthesized Output Vector d - Appears ONLY at Step 3 (and Static Mode) */}
              {activeFocus >= 3 && (
                <g data-attn-d-vector="true">
                  <line x1={O.u} y1={O.v} x2={pD.u} y2={pD.v} stroke="#554276" strokeWidth="5" />
                  <circle cx={pD.u} cy={pD.v} r="10.5" fill="#68538e" stroke="#ffffff" strokeWidth="2.6" />
                  <g style={{ transform: `translate(${clampX(pD.u + 10, 14, 578)}px, ${clampY(pD.v - 44, 18, 410)}px)` }}>
                    <rect
                      x="0"
                      y="0"
                      width="148"
                      height="31"
                      rx="3"
                      fill="rgba(255,255,255,0.96)"
                      stroke="#68538e"
                      strokeWidth="1.5"
                    />
                    <SvgMath
                      x={2}
                      y={0}
                      width={144}
                      height={31}
                      tex={String.raw`\mathbf{d} = \sum \alpha_k \mathbf{w}_k`}
                      fontSize={19.5}
                      color="#554276"
                      align="center"
                    />
                  </g>
                </g>
              )}
            </svg>
          </div>
        </div>
      </div>
    );
  }

  // Step 2: Enlarged M5 6-Block 1.057d Context Fusion (F17: explicit not-to-scale schematic note)
  const blocks = [
    { x: 0, w: 120, key: "r", tex: String.raw`\mathbf{r}`, dim: "256", label: "Đánh giá", sub: "từ review", c: "#164f9f", top: "#7097c8", side: "#0f3a75" },
    { x: 128, w: 120, key: "d", tex: String.raw`\mathbf{d}`, dim: "256", label: "Mô tả chú ý", sub: "từ Attention", c: "#68538e", top: "#a393bf", side: "#4e3d6b" },
    { x: 256, w: 120, key: "diff", tex: String.raw`|\mathbf{r} - \mathbf{d}|`, dim: "256", label: "Độ lệch", sub: "khác biệt", c: "#087869", top: "#66b5a9", side: "#06584d" },
    { x: 384, w: 120, key: "had", tex: String.raw`\mathbf{r} \odot \mathbf{d}`, dim: "256", label: "Tương tác", sub: "tương đồng", c: "#0b8a79", top: "#73bfb4", side: "#076357" },
    { x: 512, w: 78, key: "c", tex: String.raw`\mathbf{c}`, dim: "32", label: "Danh mục", sub: "embed", c: "#b4512a", top: "#da9274", side: "#873b1d" },
    { x: 600, w: 54, key: "sc", tex: String.raw`s_c`, dim: "1", label: "Chép", sub: "5-gram", c: "#8f351e", top: "#c97a63", side: "#682413" },
  ];

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="vt-kind-tag vt-kind-tag--purple">Sơ đồ kiến trúc thực tế (M5)</span>
        <span style={{ fontSize: 17.5, color: "var(--muted)" }}>
          <strong style={{ color: "var(--blue)" }}>Viền liền</strong> Huấn luyện (M5) &nbsp;/&nbsp; <strong style={{ color: "var(--orange)" }}>Viền nét đứt</strong> Tất định (5-gram)
        </span>
      </div>

      <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
        <svg viewBox="0 0 1440 460" width="100%" role="img" aria-label="Tầng hợp nhất 6 khối 1.057 chiều của M5 gồm r, d, trị tuyệt đối hiệu và tích phần tử tạo từ r và d, danh mục 32 chiều và tỷ lệ chép 5-gram 1 chiều qua đầu phân loại 1.057 sang 256 sang 4">
          <defs>
            <marker id="v04FusAr" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
              <path d="M0 0 L9 4.5 L0 9 Z" fill="#68538e" />
            </marker>
            <marker id="v04FusTeal" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
              <path d="M0 0 L9 4.5 L0 9 Z" fill="#087869" />
            </marker>
          </defs>

          {/* Left: 4 Source Signals */}
          <g transform="translate(0 16)">
            <rect width="284" height="88" fill="#dfe9f6" stroke="#164f9f" strokeWidth="2.2" />
            <SvgMath x={14} y={10} width={256} height={32} tex={String.raw`\mathbf{r} \in \mathbb{R}^{256}`} fontSize={22} color="#164f9f" align="left" />
            <text x="14" y="69" fontSize="17" fontWeight="640" fill="#172b38">Vector đánh giá (khởi tạo mới)</text>

            <rect y="110" width="284" height="88" fill="#eae5f1" stroke="#68538e" strokeWidth="2.2" />
            <SvgMath x={14} y={120} width={256} height={32} tex={String.raw`\mathbf{d} \in \mathbb{R}^{256}`} fontSize={22} color="#68538e" align="left" />
            <text x="14" y="179" fontSize="17" fontWeight="640" fill="#172b38">Mô tả sau Softmax Attention</text>

            <rect y="220" width="284" height="88" fill="#f4e6dd" stroke="#b4512a" strokeWidth="2.2" />
            <SvgMath x={14} y={230} width={256} height={32} tex={String.raw`\mathbf{c} \in \mathbb{R}^{32}`} fontSize={22} color="#b4512a" align="left" />
            <text x="14" y="289" fontSize="17" fontWeight="640" fill="#172b38">Embedding danh mục</text>

            <rect y="330" width="284" height="88" fill="#ffffff" stroke="#b4512a" strokeWidth="2.2" strokeDasharray="6 4" />
            <SvgMath x={14} y={340} width={256} height={32} tex={String.raw`s_c \in [0, 1]`} fontSize={22} color="#8f351e" align="left" />
            <text x="14" y="399" fontSize="17" fontWeight="640" fill="#172b38">Trùng 5-gram ký tự (tất định)</text>
          </g>

          {/* Interaction Operator Node deriving |r - d| and r ⊙ d + explicit direct bypass paths for r and d */}
          <path d="M284 60 H302 V100 H312 M284 170 H302 V130 H312" fill="none" stroke="#087869" strokeWidth="2.6" />
          <path d="M293 60 V38 H436 V228" fill="none" stroke="#164f9f" strokeWidth="2.4" />
          <path d="M293 170 V192 H436 V228" fill="none" stroke="#68538e" strokeWidth="2.4" />
          <rect x="312" y="72" width="110" height="84" fill="#e5eeed" stroke="#087869" strokeWidth="2.2" />
          <SvgMath x={312} y={78} width={110} height={34} tex={String.raw`|\mathbf{r} - \mathbf{d}|`} fontSize={21} color="#087869" />
          <SvgMath x={312} y={115} width={110} height={34} tex={String.raw`\mathbf{r} \odot \mathbf{d}`} fontSize={21} color="#087869" />

          {/* Converging concat bus: solid lines for trainable branches; dashed ONLY for deterministic 5-gram s_c */}
          <path d="M422 114 H436 V228 M284 280 H436 V228" fill="none" stroke="#68538e" strokeWidth="2.8" />
          <path d="M284 390 H436 V228" fill="none" stroke="#b4512a" strokeWidth="2.6" strokeDasharray="6 4" />
          <line x1="436" y1="228" x2="454" y2="228" stroke="#68538e" strokeWidth="3.2" markerEnd="url(#v04FusAr)" />

          {/* Center: 6-Block Fusion Vector */}
          <g transform="translate(464 16)">
            <rect width="702" height="418" fill="#ffffff" stroke="#68538e" strokeWidth="2.5" />
            <text x="386" y="48" textAnchor="end" fontSize="23" fontWeight="800" fill="#68538e">
              VECTOR HỢP NHẤT 6 KHỐI:
            </text>
            <SvgMath x={396} y={20} width={216} height={38} tex={String.raw`\mathbf{z}_{\text{fuse}} \in \mathbb{R}^{1057}`} fontSize={24.5} color="#68538e" align="left" />
            <text x="351" y="80" textAnchor="middle" fontSize="17.5" fontWeight="560" fill="#54646c">
              Sơ đồ khái quát (độ rộng 256 / 32 / 1 không theo tỷ lệ chiều thực)
            </text>

            <g transform="translate(22 116)">
              {blocks.map((b) => (
                <g key={b.key} transform={`translate(${b.x} 0)`}>
                  <path d={`M0 16 L13 0 H${b.w + 13} L${b.w} 16 Z`} fill={b.top} />
                  <path d={`M${b.w} 16 L${b.w + 13} 0 V126 L${b.w} 142 Z`} fill={b.side} />
                  <rect y="16" width={b.w} height="126" fill={b.c} />
                  <SvgMath x={2} y={42} width={b.w - 4} height={38} tex={b.tex} fontSize={b.w < 70 ? 22.5 : 23.5} color="#ffffff" />
                  <text x={b.w / 2} y="116" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="18.5" fontWeight="740" fill="#f7f6f2">{b.dim}</text>
                  <text x={b.w / 2} y="172" textAnchor="middle" fontSize="16.8" fontWeight="780" fill="#172b38">{b.label}</text>
                  <text x={b.w / 2} y="196" textAnchor="middle" fontSize="16.5" fontWeight="560" fill="#3d525e">{b.sub}</text>
                </g>
              ))}
            </g>

            <SvgMath x={42} y={352} width={508} height={40} tex={String.raw`256 + 256 + 256 + 256 + 32 + 1 = 1057`} fontSize={24} color="#172b38" align="right" />
            <text x="560" y="380" fontSize="21.5" fontWeight="780" fill="#172b38">chiều</text>
          </g>

          <line x1="1166" y1="228" x2="1194" y2="228" stroke="#087869" strokeWidth="3.2" markerEnd="url(#v04FusTeal)" />

          {/* Right: M5 Classifier Head */}
          <g transform="translate(1204 88)">
            <rect width="236" height="276" fill="#e5eeed" stroke="#087869" strokeWidth="2.5" />
            <text x="118" y="48" textAnchor="middle" fontSize="18.5" fontWeight="780" fill="#087869">ĐẦU PHÂN LOẠI M5</text>
            <SvgMath x={6} y={76} width={224} height={42} tex={String.raw`1057 \to 256 \to 4`} fontSize={24.5} color="#172b38" />
            <SvgMath x={6} y={130} width={224} height={36} tex={String.raw`\operatorname{LN},\; \operatorname{GELU},\; \operatorname{Drop}_{0{,}3}`} fontSize={19} color="#3d4f58" />
            <line x1="20" y1="186" x2="216" y2="186" stroke="#a9c5bf" />
            <SvgMath x={6} y={208} width={224} height={40} tex={String.raw`\operatorname{softmax}(\mathbf{z}_{\text{logit}}) \to 4`} fontSize={20.5} color="#087869" />
          </g>
        </svg>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 36, borderTop: "1px solid var(--line)", paddingTop: 14 }}>
        <div style={{ borderLeft: "5px solid var(--blue)", paddingLeft: 18, display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
          <span style={{ fontSize: 22.5, fontWeight: 780, color: "var(--blue)" }}>M4 (Chỉ đọc đánh giá)</span>
          <span className="num-tabular" style={{ fontSize: 21, fontWeight: 760, color: "var(--ink)" }}>135,20M tham số</span>
        </div>
        <div style={{ borderLeft: "5px solid var(--purple)", paddingLeft: 18, display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
          <span style={{ fontSize: 22.5, fontWeight: 780, color: "var(--purple)" }}>M5 (Hợp nhất ngữ cảnh)</span>
          <span className="num-tabular" style={{ fontSize: 21, fontWeight: 760, color: "var(--ink)" }}>135,67M (+469k huấn luyện)</span>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 07: TRAINING STORY (F18), BACKBONE SCREENING & LOSS STUDY (F26/F29)
   - Step 0: Dominant LearningCurveChart, removes premature L_0 mention & cuts
             redundant right-column number repetition.
   - Step 1: Enlarged 3-fold screening bar chart + clean classical reference strip.
   - Step 2: Dominant DeltaDotPlot + NLL comparison, concise non-redundant verdict,
             zero audience-facing Appendix pointer.
   ============================================================================ */
export function Slide07TrainingAndScreening({ step }: { step: number }) {
  const bs = EV.reviewguard.backboneScreen;
  const findBackbone = (bk: string) => bs.candidates.find((c) => c.backbone === bk && c.selected);
  const findClassical = (model: string, manifest: string) =>
    EV.reviewguard.classicalCv.find((r) => r.model === model && r.manifest === manifest);

  const m4Val = findBackbone("phobert")?.macroF1 ?? 0;
  const m4bVal = findBackbone("bamibert")?.macroF1 ?? 0;
  const m2w3Val = findClassical("M2w", "cv3_row")?.macroF1 ?? 0;
  const m4vVal = findBackbone("visobert")?.macroF1 ?? 0;
  const m2w5Val = findClassical("M2w", "cv5_row")?.macroF1 ?? 0;
  const m1Val = findClassical("M1", "cv5_row")?.macroF1 ?? 0;
  const m3Val = findClassical("M3", "cv5_row")?.macroF1 ?? 0;
  const m0Val = findClassical("M0", "cv5_row")?.macroF1 ?? 0;
  const ls = EV.reviewguard.lossStudy;

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.52fr 0.48fr", gap: 40, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
            <span className="vt-kind-tag vt-kind-tag--data">Đường cong thực đo M4 (TB đủ 9/9 lượt, Epoch 1–4)</span>
            <span style={{ fontSize: 15, color: "var(--muted)" }}>
              AdamW (<MathTex tex={String.raw`\text{lr} = 2 \times 10^{-5}`} />, bs 16) / Cross-Entropy chuẩn / 10% nội bộ
            </span>
          </div>
          <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
            <LearningCurveChart
              points={EV.reviewguard.learningCurves.M4_cv3_row}
              title="Train Loss giảm đều, nhưng Validation NLL chạm đáy ở Epoch 2 rồi tăng"
              bestEpoch={EV.reviewguard.architectureParams.M4FinalEpochs}
              width={940}
              height={470}
              showAnnotations
            />
          </div>
          <div style={{ fontSize: 15.5, color: "var(--muted)" }}>
            Dừng sớm nội bộ 10% (không chạm Dev); lọc Epoch 1–4 cân bằng 9/9 lượt tránh thiên lệch sống sót ở Epoch 5.
          </div>
        </div>

        <div className="vt-rule-v" style={{ paddingLeft: 36, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 20 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--teal)", padding: "22px 24px" }}>
            <div className="eyebrow">Đáy Validation NLL</div>
            <div className="num-display" style={{ fontSize: 66, color: "var(--teal)", marginTop: 8 }}>Epoch 2</div>
            <div style={{ fontSize: 18, color: "var(--ink-800)", marginTop: 8, lineHeight: 1.4 }}>
              Đáy đường trung bình 9 lượt &amp; trung vị epoch tối ưu <MathTex tex="= 2" /> (7/9 lượt M4 tối ưu ở Ep 2, 2/9 ở Ep 3).
            </div>
          </div>

          <div style={{ borderLeft: "5px solid var(--orange)", paddingLeft: 18 }}>
            <div className="eyebrow eyebrow--orange">Từ Epoch 3 trở đi</div>
            <div style={{ fontSize: 22.5, fontWeight: 780, color: "var(--orange)", marginTop: 6 }}>
              Xuất hiện dấu hiệu overfitting
            </div>
            <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 6, lineHeight: 1.44 }}>
              Hai đường tách hướng: loss huấn luyện tiếp tục giảm sâu nhưng NLL kiểm định nội bộ bật tăng.
            </div>
          </div>

          <div className="vt-panel--pale" style={{ borderLeft: "5px solid var(--teal)", fontSize: 19.5, fontWeight: 740, color: "var(--teal)", padding: "16px 20px" }}>
            Khóa cố định 2 epoch cho lần huấn luyện cuối (M4 và M5).
          </div>
        </div>
      </div>
    );
  }

  if (step === 1) {
    const cv3Rows = [
      { code: "M4", name: "PhoBERT-base (chọn)", meta: `M4 / seed 42 / 3-seed TB ${fmtVi(bs.mean3SeedsL0)}`, val: m4Val, color: "var(--blue)", bold: true },
      { code: "M4-B", name: "BamiBERT", meta: "M4-B / seed 42", val: m4bVal, color: "var(--purple)", bold: false },
      { code: "M2w", name: "SVM tuyến tính cân bằng", meta: "M2w / TF-IDF", val: m2w3Val, color: "var(--teal)", bold: false },
      { code: "M4-V", name: "ViSoBERT", meta: "M4-V / seed 42", val: m4vVal, color: "#768d9b", bold: false },
    ];

    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.28fr 0.72fr", gap: 48, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", paddingBottom: 10, borderBottom: "1px solid var(--line)" }}>
            <span className="eyebrow eyebrow--blue" style={{ fontSize: 16 }}>Sàng lọc trực tiếp trên 3-fold CV (39 lượt huấn luyện)</span>
            <span className="mono" style={{ fontSize: 15.5, color: "var(--muted)" }}>Macro-F1 (thang từ 0%)</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 28, flex: 1, justifyContent: "center" }}>
            {cv3Rows.map((r) => (
              <div key={r.code} style={{ display: "grid", gridTemplateColumns: "316px 1fr 104px", gap: 16, alignItems: "center" }}>
                <div>
                  <div style={{ fontSize: 23, fontWeight: r.bold ? 780 : 640, color: r.bold ? "var(--blue)" : "var(--ink)" }}>{r.name}</div>
                  <div className="mono" style={{ fontSize: 15, color: "var(--muted)", marginTop: 3 }}>{r.meta}</div>
                </div>
                <div style={{ height: r.bold ? 38 : 28, background: "#e2e6e3" }}>
                  <div className="vt-bar-grow" style={{ width: `${r.val * 100}%`, height: "100%", background: r.color }} />
                </div>
                <div className="num-display" style={{ textAlign: "right", fontSize: r.bold ? 32 : 26, color: r.bold ? "var(--blue)" : "var(--ink)" }}>
                  {fmtVi(r.val)}
                </div>
              </div>
            ))}
            <div style={{ display: "grid", gridTemplateColumns: "316px 1fr 104px", gap: 16, marginTop: -8 }}>
              <div />
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14.5, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 6 }}>
                <span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span>
              </div>
              <div />
            </div>
          </div>

          <div style={{ borderTop: "1px solid var(--line)", paddingTop: 12, display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 16.5, color: "var(--muted)" }}>
            <strong style={{ color: "var(--ink)" }}>Nhánh cổ điển (5-fold CV):</strong>
            <span>SVM cân bằng <strong>{fmtVi(m2w5Val)}</strong> / LogReg <strong>{fmtVi(m1Val)}</strong> / LightGBM <strong>{fmtVi(m3Val)}</strong> / Lớp đa số <strong>{fmtVi(m0Val)}</strong></span>
          </div>
        </div>

        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--blue)", padding: "24px 26px" }}>
            <div className="eyebrow eyebrow--blue">Dẫn đầu Train 3-fold CV</div>
            <div className="num-display" style={{ fontSize: 88, color: "var(--blue)", marginTop: 8 }}>74,84%</div>
            <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 8 }}>
              PhoBERT-base (chọn làm xương sống chính)
            </div>
          </div>

          <ul className="vt-list" style={{ gap: 22 }}>
            <li style={{ fontSize: 20.5 }}>
              <span className="vt-dot vt-dot--blue" />
              <span>Hơn BamiBERT <strong>+{((m4Val - m4bVal) * 100).toFixed(2).replace(".", ",")} pp</strong> và SVM cân bằng <strong>+{((m4Val - m2w3Val) * 100).toFixed(2).replace(".", ",")} pp</strong> (vượt biên chọn 0,50 pp).</span>
            </li>
            <li style={{ fontSize: 20.5 }}>
              <span className="vt-dot" />
              <span>Tách từ ghép tiếng Việt chuẩn, giấy phép mở <strong>MIT</strong>.</span>
            </li>
          </ul>

          <div className="vt-panel--warm" style={{ borderLeft: "4px solid var(--muted)", fontSize: 17, color: "var(--muted)", lineHeight: 1.44 }}>
            Điểm CV có thiên lệch chọn tốc độ học; đánh giá độc lập nằm ở tập Test kế tiếp.
          </div>
        </div>
      </div>
    );
  }

  const deltaItems = [
    { label: "L0: Cross-Entropy chuẩn", sublabel: `Macro-F1 ${fmtVi(ls.L0.macroF1)} / NLL ${ls.L0.nll.toFixed(3).replace(".", ",")}`, deltaPp: 0.0, absolutePct: ls.L0.macroF1 * 100, color: "#164f9f", statusTag: "Giữ nguyên" },
    { label: "L1: Trọng số cân bằng", sublabel: `Macro-F1 ${fmtVi(ls.L1.macroF1)} / NLL ${ls.L1.nll.toFixed(3).replace(".", ",")}`, deltaPp: (ls.L1.macroF1 - ls.L0.macroF1) * 100, absolutePct: ls.L1.macroF1 * 100, color: "#b4512a", statusTag: "Thấp hơn L0" },
    { label: "L2: Hiệu chỉnh logit (τ = 1)", sublabel: `Macro-F1 ${fmtVi(ls.L2.macroF1)} / NLL ${ls.L2.nll.toFixed(3).replace(".", ",")}`, deltaPp: (ls.L2.macroF1 - ls.L0.macroF1) * 100, absolutePct: ls.L2.macroF1 * 100, color: "#68538e", statusTag: "Thấp hơn L0" },
  ];

  const nllRows = [
    { code: "L0", name: "Cross-Entropy chuẩn", nll: ls.L0.nll, delta: 0, color: "var(--blue)" },
    { code: "L1", name: "Trọng số lớp cân bằng", nll: ls.L1.nll, delta: ls.L1.nll - ls.L0.nll, color: "var(--orange)" },
    { code: "L2", name: "Hiệu chỉnh logit (τ = 1)", nll: ls.L2.nll, delta: ls.L2.nll - ls.L0.nll, color: "var(--purple)" },
  ];

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.32fr 0.68fr", gap: 44, flex: 1, alignItems: "stretch" }}>
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 16 }}>
          <span className="eyebrow eyebrow--blue" style={{ fontSize: 15.5, textTransform: "none" }}>
            <MathTex tex={String.raw`\Delta\operatorname{Macro-F1}`} /> SO VỚI <MathTex tex="L_0" /> (PHOBERT, 3-FOLD CV)
          </span>
          <span style={{ fontSize: 17, fontWeight: 760, color: "var(--teal)", whiteSpace: "nowrap" }}>
            Ngưỡng đổi: <MathTex tex={String.raw`> +1{,}10\text{ pp}`} />
          </span>
        </div>

        <DeltaDotPlot items={deltaItems} thresholdPp={1.1} minPp={-1.5} maxPp={1.5} width={840} rowHeight={86} />

        {/* F29: Exact NLL definition & paired log-loss comparison */}
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", padding: "14px 20px", display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
            <span className="eyebrow eyebrow--orange" style={{ fontSize: 14, whiteSpace: "nowrap" }}>Log-loss trung bình (thấp hơn tốt hơn)</span>
            <span style={{ fontSize: 20.5, color: "var(--ink)" }}>
              <MathTex tex={String.raw`\operatorname{NLL} = -\dfrac{1}{N}\sum_{i=1}^{N}\log p_\theta(y_i \mid \mathbf{x}_i)`} />
            </span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 18 }}>
            {nllRows.map((r) => (
              <div key={r.code} style={{ borderLeft: `4px solid ${r.color}`, paddingLeft: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <span style={{ fontSize: 16.5, fontWeight: 760, color: r.color }}>
                    <MathTex tex={`L_${r.code.slice(1)}`} />
                  </span>
                  <span className="mono" style={{ fontSize: 19, fontWeight: 800, color: "var(--ink)" }}>{r.nll.toFixed(3).replace(".", ",")}</span>
                </div>
                <div style={{ height: 12, background: "#e2e6e3", marginTop: 6 }}>
                  <div style={{ width: `${(r.nll / 0.45) * 100}%`, height: "100%", background: r.color }} />
                </div>
                <div style={{ fontSize: 14, color: "var(--muted)", marginTop: 5 }}>
                  {r.delta === 0 ? "Thấp nhất (tốt nhất)" : `Cao hơn L0 +${r.delta.toFixed(3).replace(".", ",")}`}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Streamlined Non-Redundant Right Verdict (zero repeated chart numbers, zero Appendix clutter) */}
      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 20 }}>
        <div style={{ borderTop: "5px solid var(--orange)", paddingTop: 18 }}>
          <div className="eyebrow eyebrow--orange">Kết luận thí nghiệm hàm mất mát</div>
          <h2 style={{ fontSize: 32, fontWeight: 780, color: "var(--ink)", marginTop: 10, lineHeight: 1.2 }}>
            L1 và L2 có Macro-F1 thấp hơn và NLL cao hơn L0
          </h2>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "4px solid var(--orange)", padding: "16px 20px", fontSize: 19, lineHeight: 1.46 }}>
            <strong>Không đạt biên chuyển đổi:</strong> cần vượt <MathTex tex="L_0" /> quá{" "}
            <MathTex tex={String.raw`\max(0{,}50\text{ pp},\, \mathrm{SD}_{L_0}) = 1{,}10\text{ pp}`} />, nhưng cả{" "}
            <MathTex tex="L_1" /> và <MathTex tex={String.raw`L_2\;(\tau = 1)`} /> đều tụt dưới mốc chuẩn.
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "4px solid var(--purple)", padding: "16px 20px", fontSize: 19, lineHeight: 1.46 }}>
            <strong>Chất lượng log-loss kém hơn:</strong> trên 3-fold CV (seed 42), cả <MathTex tex="L_1" /> và <MathTex tex="L_2" /> đều làm tăng <MathTex tex="\operatorname{NLL}" /> trung bình so với <MathTex tex="L_0" />.
          </div>
        </div>

        <div className="vt-panel--pale" style={{ borderLeft: "5px solid var(--teal)", fontSize: 19.5, fontWeight: 760, color: "var(--teal)", padding: "16px 20px" }}>
          Khóa Cross-Entropy chuẩn <MathTex tex="L_0" /> trước khi mở tập Test cho toàn bộ M4 và M5.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 08: INDEPENDENT HELD-OUT TEST RESULTS & 4x4 CONFUSION MATRIX
   ============================================================================ */
export function Slide08GuardTestResults({
  step,
  exploreState,
  onExploreChange,
  showExploreControls = false,
  staticMode = false,
}: {
  step: number;
  exploreState?: ExploreState;
  onExploreChange?: (patch: Partial<ExploreState>) => void;
  showExploreControls?: boolean;
  staticMode?: boolean;
}) {
  const normMatrix = staticMode ? false : (exploreState?.s08bNorm ?? false);
  const m4 = EV.reviewguard.m4Test;
  const c1 = EV.reviewguard.primaryComparisons.C1;
  const c2 = EV.reviewguard.primaryComparisons.C2;
  const byId = new Map<string, (typeof EV.reviewguard.testLeaderboard)[number]>(
    EV.reviewguard.testLeaderboard.map((m) => [m.model, m]),
  );

  if (step === 0) {
    const barModels = [
      { id: "M4", label: "M4 Chỉ đọc đánh giá (chọn)", color: "#087869", bold: true },
      { id: "M4-B", label: "M4-B BamiBERT", color: "#5e8bbd", bold: false },
      { id: "M5", label: "M5 + Ngữ cảnh SP", color: "#68538e", bold: true },
      { id: "M4-V", label: "M4-V ViSoBERT", color: "#8ba4be", bold: false },
      { id: "M2w", label: "M2w SVM cân bằng", color: "#b4512a", bold: true },
      { id: "R1", label: "R1 Tái lập bài báo (bỏ từ dừng)", color: "#c99776", bold: false },
      { id: "M0", label: "M0 Lớp đa số", color: "#c7d1d1", bold: false },
    ];
    const minX = -0.045;
    const maxX = 0.09;
    const sx = (v: number) => 282 + ((v - minX) / (maxX - minX)) * 478;
    const zX = sx(0);

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 14 }}>
        <div style={{ display: "grid", gridTemplateColumns: "418px 1fr", gap: 40, flex: 1, alignItems: "stretch" }}>
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", gap: 24 }}>
            <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--teal)", padding: "24px 26px" }}>
              <div className="eyebrow">M4 trên Test (n = 3.963)</div>
              <div className="num-display" style={{ fontSize: 92, color: "var(--teal)", marginTop: 8, whiteSpace: "nowrap" }}>77,18%</div>
              <div style={{ fontSize: 21, fontWeight: 720, color: "var(--ink)", marginTop: 8 }}>
                Macro-F1 <span style={{ fontWeight: 500, color: "var(--muted)" }}>(Acc 90,99%)</span>
              </div>
              <div style={{ fontSize: 17, color: "var(--muted)", marginTop: 6 }}>
                3-seed: <strong style={{ color: "var(--ink)" }}><MathTex tex={String.raw`77{,}07\% \pm 0{,}36\%`} /></strong>
              </div>
            </div>

            <div style={{ background: "var(--teal-tint)", borderLeft: "5px solid var(--teal)", padding: "18px 22px", display: "flex", flexDirection: "column", gap: 10 }}>
              <div>
                <div className="num-display" style={{ fontSize: 48, color: "var(--teal)" }}>+5,15 pp</div>
                <div style={{ fontSize: 18, color: "var(--ink)", marginTop: 4 }}>
                  vượt SVM cân bằng M2w (<strong><MathTex tex={String.raw`p_{\text{Holm}} = 0{,}0020`} /></strong>)
                </div>
              </div>
              <div style={{ fontSize: 17.5, color: "var(--muted)", borderTop: "1px solid var(--teal-line)", paddingTop: 10 }}>
                vượt bản tái lập bài báo gốc R1: <strong style={{ color: "var(--ink)", whiteSpace: "nowrap" }}>+9,34 pp</strong>
              </div>
            </div>
          </div>

          <div className="vt-rule-v" style={{ paddingLeft: 40, display: "flex", alignItems: "center" }}>
            <svg viewBox="0 0 870 420" width="100%" role="img" aria-label="Biểu đồ cột Macro-F1 trên tập Test từ 0 đến 100 phần trăm và khoảng tin cậy 95 phần trăm của hai kiểm định chính">
              <text x="0" y="20" fontSize="20.5" fontWeight="760" fill="#172b38">Macro-F1 trên Test (%, thang từ 0)</text>

              {barModels.map((item, idx) => {
                const m = byId.get(item.id);
                if (!m) return null;
                const y = 38 + idx * 32;
                const w = m.macroF1 * 468;
                return (
                  <g key={item.id}>
                    <text x="0" y={y + 17} fontSize="16.5" fontWeight={item.bold ? "740" : "520"} fill={item.bold ? "#172b38" : "#54646c"}>
                      {item.label}
                    </text>
                    <rect x="276" y={y + 2} width="468" height="21" fill="#e2e6e3" />
                    <rect x="276" y={y + 2} width={w} height="21" fill={item.color} />
                    <text x={276 + w + 10} y={y + 18} fontSize="18" fontWeight={item.bold ? "780" : "620"} fill={item.bold ? item.color : "#172b38"}>
                      {fmtVi(m.macroF1)}
                    </text>
                  </g>
                );
              })}

              <line x1="276" y1="266" x2="744" y2="266" stroke="#9fb0b3" />
              {[0, 25, 50, 75, 100].map((tk) => (
                <text key={tk} x={276 + (tk / 100) * 468} y="285" textAnchor="middle" fontSize="14.5" fill="#54646c">{tk}</text>
              ))}

              <line x1="0" y1="300" x2="870" y2="300" stroke="#cdd7d7" />
              <text x="0" y="324" fontSize="17.5" fontWeight="760" fill="#172b38">Bootstrap cụm sản phẩm (95% CI, Holm,</text>
              <SvgMath x={356} y={305} width={118} height={28} tex={String.raw`B = 2{.}000)`} fontSize={17} color="#172b38" align="left" />

              <line x1={zX} y1="336" x2={zX} y2="398" stroke="#b4512a" strokeWidth="1.8" strokeDasharray="4 4" />
              <line x1="282" y1="398" x2="760" y2="398" stroke="#b8c6c3" />
              {[-0.04, 0, 0.04, 0.08].map((t) => (
                <text key={t} x={sx(t)} y="416" textAnchor="middle" fontSize="14.5" fontWeight={t === 0 ? "700" : "500"} fill={t === 0 ? "#b4512a" : "#54646c"}>
                  {t > 0 ? `+${(t * 100).toFixed(0)}` : t < 0 ? `−${Math.abs(t * 100).toFixed(0)}` : "0"} pp
                </text>
              ))}

              <SvgMath x={0} y={336} width={264} height={28} tex={String.raw`\text{M4}-\text{M2w}\;(p_{\text{Holm}}=0{,}0020)`} fontSize={15.5} color="#087869" align="left" />
              <line x1={sx(c1.ciLower)} x2={sx(c1.ciUpper)} y1="351" y2="351" stroke="#087869" strokeWidth="4.2" />
              <line x1={sx(c1.ciLower)} x2={sx(c1.ciLower)} y1="343" y2="359" stroke="#087869" strokeWidth="2.6" />
              <line x1={sx(c1.ciUpper)} x2={sx(c1.ciUpper)} y1="343" y2="359" stroke="#087869" strokeWidth="2.6" />
              <circle cx={sx(c1.estimate)} cy="351" r="6.8" fill="#087869" />
              <text x="774" y="356" fontSize="17" fontWeight="780" fill="#087869">+5,15 pp</text>

              <SvgMath x={0} y={368} width={274} height={28} tex={String.raw`\text{M5}-\text{M4}\;(p_{\text{Holm}}=0{,}0500,\text{ n.s.})`} fontSize={15.5} color="#b4512a" align="left" />
              <line x1={sx(c2.ciLower)} x2={sx(c2.ciUpper)} y1="382" y2="382" stroke="#b4512a" strokeWidth="4.2" />
              <line x1={sx(c2.ciLower)} x2={sx(c2.ciLower)} y1="374" y2="390" stroke="#b4512a" strokeWidth="2.6" />
              <line x1={sx(c2.ciUpper)} x2={sx(c2.ciUpper)} y1="374" y2="390" stroke="#b4512a" strokeWidth="2.6" />
              <circle cx={sx(c2.estimate)} cy="382" r="6.8" fill="#b4512a" />
              <text x="774" y="387" fontSize="17" fontWeight="780" fill="#b4512a">−1,60 pp</text>
            </svg>
          </div>
        </div>

        <div className="vt-scope" style={{ fontSize: 18.5 }}>
          <b>Phạm vi:</b>
          <span>99,3% đánh giá Test thuộc sản phẩm đã thấy trong Train → đánh giá trên sản phẩm chưa thấy nằm ở Slide 09.</span>
        </div>
      </div>
    );
  }

  const perClass = [
    { code: "NO-SPAM", name: "Sản phẩm", ...m4.perClass["NO-SPAM"], color: "var(--teal)" },
    { code: "SPAM-3", name: "Lạc đề", ...m4.perClass["SPAM-3"], color: "var(--orange)" },
    { code: "SPAM-2", name: "Dịch vụ", ...m4.perClass["SPAM-2"], color: "#c26c3d" },
    { code: "SPAM-1", name: "Quảng cáo", ...m4.perClass["SPAM-1"], color: "var(--purple)" },
  ];

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.18fr 0.82fr", gap: 48, flex: 1, alignItems: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span className="eyebrow eyebrow--blue" style={{ fontSize: 16 }}>Ma trận nhầm lẫn M4 Test (357 lỗi / 3.963 = 9,01%)</span>
          {!staticMode && showExploreControls && (
            <div className="vt-toggle-group" data-explore-controls="s08b">
              <button type="button" className={`vt-toggle-btn${!normMatrix ? " is-active" : ""}`} onClick={() => onExploreChange?.({ s08bNorm: false })}>Số mẫu</button>
              <button type="button" className={`vt-toggle-btn${normMatrix ? " is-active" : ""}`} onClick={() => onExploreChange?.({ s08bNorm: true })}>Tỷ lệ (%)</button>
            </div>
          )}
        </div>
        <ConfusionHeatmap matrix={m4.confusion} normalized={normMatrix} />
      </div>

      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 26 }}>
        <div className="eyebrow eyebrow--orange" style={{ fontSize: 16 }}>F1 từng lớp trên Test (M4)</div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {perClass.map((c) => (
            <div key={c.code} style={{ display: "grid", gridTemplateColumns: "230px 1fr 94px", gap: 12, alignItems: "center" }}>
              <div>
                <div style={{ fontSize: 18.5, fontWeight: 740, color: "var(--ink)" }}>
                  <span className="mono" style={{ color: c.color, fontSize: 14.5, marginRight: 6 }}>{c.code}</span>
                  {c.name} <span style={{ fontSize: 14, fontWeight: 500, color: "var(--muted)" }}>(n={c.support.toLocaleString("vi-VN")})</span>
                </div>
                <div className="num-tabular" style={{ fontSize: 15, color: "var(--muted)", marginTop: 2 }}>
                  P {fmtVi(c.precision, 1)} / R {fmtVi(c.recall, 1)}
                </div>
              </div>
              <div style={{ height: 18, background: "#e2e6e3" }}>
                <div className="vt-bar-grow" style={{ width: `${c.f1 * 100}%`, height: "100%", background: c.color }} />
              </div>
              <div className="num-display" style={{ textAlign: "right", fontSize: 24, color: c.color, whiteSpace: "nowrap" }}>
                {fmtVi(c.f1, 1)}
              </div>
            </div>
          ))}
        </div>

        <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", fontSize: 18.5, lineHeight: 1.46, padding: "18px 22px" }}>
          <strong style={{ color: "var(--orange)" }}>Điểm nghẽn chính:</strong> 117 / 309 mẫu SPAM-2 lọt vào NO-SPAM (32,8% tổng lỗi); Recall SPAM-1 mới đạt <strong>51,9%</strong>.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 09: RQ1 CONTEXT FINDING (F19/F27) & PRE-TEST DECISION CHRONOLOGY (PROTO 3)
   - Step 0: Cleaner eyebrow, enlarged ForestPlot, zero audience Appendix ref.
   - Step 1: Visual Threshold-Gate Gauge Board (Phase C Prototype 3 Winner!)
             proving pre-Test M4 lock before Test confirmation.
   ============================================================================ */
export function Slide09ContextFinding({ step }: { step: number }) {
  const rq1 = EV.reviewguard.rq1ContextCv;
  const b = rq1.bootstrapUnbiasedSeeds;

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.34fr 0.66fr", gap: 44, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10 }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 16.8 }}>
            Bootstrap cụm SP trên 2 seed độc lập <MathTex tex={String.raw`\{13, 2026\}`} /> (tách seed 42 chọn LR)
          </div>

          <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
            <ForestPlot
              items={[
                { label: "Chia dòng (Row CV)", sublabel: "M5 − M4 (SP quen)", estimate: b.m5MinusM4Row.estimate, lower: b.m5MinusM4Row.ciLower, upper: b.m5MinusM4Row.ciUpper, color: "#164f9f", tag: "p = 0,002" },
                { label: "Nhóm SP (Group CV)", sublabel: "M5 − M4 (1.637 nhóm Train)", estimate: b.m5MinusM4Group.estimate, lower: b.m5MinusM4Group.ciLower, upper: b.m5MinusM4Group.ciUpper, color: "#b4512a", tag: "p = 0,673 (CI chứa 0)" },
                { label: "Thật vs Xáo mô tả", sublabel: "M5 − M5 xáo mô tả (Row CV)", estimate: b.m5MinusShuffled.estimate, lower: b.m5MinusShuffled.ciLower, upper: b.m5MinusShuffled.ciUpper, color: "#68538e", tag: "p = 0,035" },
                { label: "Hiệu Row − Group", sublabel: "Mức chênh (M5 − M4)", estimate: b.rowMinusGroup.estimate, lower: b.rowMinusGroup.ciLower, upper: b.rowMinusGroup.ciUpper, color: "#8f351e", tag: "p = 0,200 (CI chứa 0)" },
              ]}
              minX={-0.022}
              maxX={0.032}
              ticks={[-0.02, -0.01, 0, 0.01, 0.02, 0.03]}
              width={930}
              rowHeight={98}
              leftPad={294}
              rightPad={246}
              showGuide
            />
          </div>

          <div className="vt-rule-t" style={{ fontSize: 17.5, color: "var(--muted)" }}>
            Lưu ý phương pháp: Bootstrap gộp 2 seed (+0,30 pp) và trung bình 3 seed kế tiếp khác <strong>cả tập seed lẫn phương pháp tổng hợp</strong>.
          </div>
        </div>

        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "center", gap: 30 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--orange)", padding: "22px 24px" }}>
            <div className="eyebrow eyebrow--orange" style={{ fontSize: 16.5 }}>Train Group CV (1.637 nhóm SP)</div>
            <div className="num-display" style={{ fontSize: 88, color: "var(--orange)", marginTop: 8 }}>
              +0,30 pp
            </div>
            <div style={{ fontSize: 23.5, fontWeight: 760, color: "var(--ink)", marginTop: 8 }}>
              <MathTex tex={String.raw`95\%\text{ CI } [-1{,}08;\; +1{,}71]\text{ pp}`} />
            </div>
            <div style={{ fontSize: 19.5, fontWeight: 650, color: "var(--muted)", marginTop: 5 }}>
              <MathTex tex="p = 0{,}673" /> (nhóm chưa thấy trong fold huấn luyện)
            </div>
          </div>

          <ul className="vt-list" style={{ gap: 20 }}>
            <li style={{ fontSize: 21 }}>
              <span className="vt-dot vt-dot--orange" />
              <span><strong>Chưa đủ bằng chứng</strong> ngữ cảnh giúp trên nhóm SP chưa thấy (không suy diễn tương đương).</span>
            </li>
            <li style={{ fontSize: 21 }}>
              <span className="vt-dot vt-dot--purple" />
              <span><strong>Row − Group</strong> (+0,96 pp, CI chứa 0) nên chưa kết luận học thuộc sản phẩm.</span>
            </li>
          </ul>
        </div>
      </div>
    );
  }

  // Step 1: Prototype 3 Winner - Visual Threshold-Gate Chronology Board
  const prom = rq1.promotionCvInputs;
  const gates = [
    {
      name: "Row CV: M5 − M4 (TB 3 seed)",
      val: prom.cv3_row.macro_f1_gain * 100,
      thr: 1.0,
      valTxt: `+${(prom.cv3_row.macro_f1_gain * 100).toFixed(2).replace(".", ",")} pp`,
      thrTxt: "Cần ≥ +1,00 pp",
      verdict: "TRƯỢT",
    },
    {
      name: "Group CV: M5 − M4 (1.637 nhóm)",
      val: prom.gcv3_product.macro_f1_gain * 100,
      thr: 1.0,
      valTxt: `−${Math.abs(prom.gcv3_product.macro_f1_gain * 100).toFixed(2).replace(".", ",")} pp`,
      thrTxt: "Cần ≥ +1,00 pp",
      verdict: "TRƯỢT",
    },
    {
      name: "SPAM-2 trên Group CV",
      val: prom.gcv3_product.spam2_f1_change * 100,
      thr: -3.0,
      valTxt: `−${Math.abs(prom.gcv3_product.spam2_f1_change * 100).toFixed(2).replace(".", ",")} pp`,
      thrTxt: "Cần ≥ −3,00 pp",
      verdict: "VƯỢT BIÊN",
    },
  ];
  const pctAt = (v: number) => ((v - -4.0) / (2.0 - -4.0)) * 100;
  const zeroP = pctAt(0);

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 16 }}>
      {/* Explicit Chronological Banner */}
      <div style={{ display: "grid", gridTemplateColumns: "1.24fr 152px 0.76fr", alignItems: "stretch", gap: 0 }}>
        <div style={{ background: "var(--blue-tint)", borderLeft: "5px solid var(--blue)", padding: "11px 18px", fontSize: 18, fontWeight: 760, color: "var(--blue)" }}>
          Giai đoạn 1: Trước khi mở Test (cổng thăng hạng 3 seed)
        </div>
        <div style={{ display: "grid", placeItems: "center", background: "var(--teal)", color: "#ffffff", padding: "10px 8px", fontSize: 16.5, fontWeight: 800, letterSpacing: "0.6px" }}>
          KHÓA M4 →
        </div>
        <div style={{ background: "var(--pale-warm)", borderRight: "5px solid var(--muted)", padding: "11px 18px", fontSize: 18, fontWeight: 740, color: "var(--muted)" }}>
          Giai đoạn 2: Xác nhận hậu nghiệm (Test)
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.24fr 0.76fr", gap: 44, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
          <h2 style={{ fontSize: 26, fontWeight: 760, color: "var(--ink)" }}>
            M5 trượt cả 3 tiêu chí đăng ký trước (TB 3 seed <MathTex tex={String.raw`\{13, 42, 2026\}`} />)
          </h2>

          <div style={{ display: "flex", flexDirection: "column", gap: 13, flex: 1, justifyContent: "center" }}>
            {gates.map((g) => {
              const thrP = pctAt(g.thr);
              const valP = pctAt(g.val);
              return (
                <div key={g.name} style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--orange)", padding: "13px 18px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                    <span style={{ fontSize: 20.5, fontWeight: 750, color: "var(--ink)" }}>{g.name}</span>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
                      <span className="num-display" style={{ fontSize: 28, color: "var(--orange)" }}>{g.valTxt}</span>
                      <span style={{ fontSize: 16.5, fontWeight: 780, color: "var(--orange)", background: "var(--orange-tint)", padding: "3px 10px" }}>{g.verdict}</span>
                    </div>
                  </div>
                  <div style={{ position: "relative", height: 22, background: "#eceae4" }}>
                    <div style={{ position: "absolute", left: `${thrP}%`, right: 0, top: 0, bottom: 0, background: "rgba(8,120,105,0.16)", borderLeft: "2.5px dashed var(--teal)" }} />
                    <div style={{ position: "absolute", left: `${zeroP}%`, top: -3, bottom: -3, borderLeft: "1.6px solid #8a99a0" }} />
                    <div style={{ position: "absolute", left: `${Math.min(zeroP, valP)}%`, width: `${Math.abs(valP - zeroP)}%`, top: 5, bottom: 5, background: "var(--orange)" }} />
                    <div style={{ position: "absolute", left: `calc(${valP}% - 6px)`, top: 5, width: 12, height: 12, borderRadius: "50%", background: "#8f351e" }} />
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16.8, color: "var(--muted)", marginTop: 6 }}>
                    <span>−4 pp</span>
                    <span style={{ color: "var(--teal)", fontWeight: 740 }}>Vùng đạt: {g.thrTxt}</span>
                    <span>+2 pp</span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="vt-panel--pale" style={{ borderLeft: "5px solid var(--teal)", padding: "14px 20px", fontSize: 20, fontWeight: 760, color: "var(--teal)" }}>
            Quyết định trước khi khóa thiết kế: Chốt M4 triển khai; giữ M5 làm đối chứng.
          </div>
        </div>

        <div className="vt-rule-v" style={{ paddingLeft: 40, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <h2 style={{ fontSize: 26, fontWeight: 760, color: "var(--ink)" }}>
            Kết quả Test đồng thuận
          </h2>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--teal)", padding: "24px 26px", display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                <span style={{ fontSize: 21, fontWeight: 760, color: "var(--teal)" }}>M4 (Test seed 42)</span>
                <span className="num-display" style={{ fontSize: 48, color: "var(--teal)" }}>77,18%</span>
              </div>
              <div style={{ height: 18, background: "#e4e8e6" }}>
                <div className="vt-bar-grow" style={{ width: "77.18%", height: "100%", background: "var(--teal)" }} />
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                <span style={{ fontSize: 21, fontWeight: 760, color: "var(--purple)" }}>M5 (Test seed 42)</span>
                <span className="num-display" style={{ fontSize: 42, color: "var(--purple)" }}>75,58%</span>
              </div>
              <div style={{ height: 18, background: "#e4e8e6" }}>
                <div className="vt-bar-grow" style={{ width: "75.58%", height: "100%", background: "var(--purple)" }} />
              </div>
            </div>

            <div className="vt-rule-t" style={{ fontSize: 19, color: "var(--muted)", paddingTop: 14, lineHeight: 1.44 }}>
              M5 − M4 = <strong style={{ color: "var(--orange)" }}>−1,60 pp</strong> (<MathTex tex={String.raw`p_{\text{Holm}} = 0{,}0500`} />, n.s.; chỉ xác nhận hậu nghiệm, không dùng chọn lại mô hình).
            </div>
          </div>

          <div className="vt-panel--warm" style={{ borderLeft: "4px solid var(--muted)", fontSize: 18.5, color: "var(--muted)", lineHeight: 1.44, padding: "16px 20px" }}>
            <strong style={{ color: "var(--ink)" }}>Phạm vi thử nghiệm:</strong> M5 đóng băng bộ mã hóa mô tả (GPU 8 GiB); biến thể mở khóa đồng thời hai encoder chưa được thử.
          </div>
        </div>
      </div>
    </div>
  );
}
