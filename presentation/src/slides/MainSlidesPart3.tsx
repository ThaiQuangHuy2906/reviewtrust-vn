import { ForestPlot, ReliabilityDiagram } from "../components/Charts";
import { MathTex, SvgMath } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import { LABELS, S10A_BOUNDARY_LOGITS, projectLightV2, routeReviewV1, softmaxWithTemp } from "../lib/math";
import {
  computeProportionalBarPct,
  formatSignedPpVi,
  partitionRobustnessEntries,
} from "../lib/robustness";
import type { ExploreState } from "../lib/routeNav";

const fmtVi = (v: number, digits = 2) => `${(v * 100).toFixed(digits).replace(".", ",")}%`;
const fmtDec = (v: number, digits = 4) => v.toFixed(digits).replace(".", ",");

/* ============================================================================
   SLIDE 10: PROBABILITY CALIBRATION (TEMPERATURE SCALING)
   Preserves the verified interactive simulation (53,16% -> 47,81%) & Test
   reliability diagram (-68,7% ECE-15) with crisp spacing & zero clutter.
   ============================================================================ */
export function Slide10CalibrationMechanism({
  step,
  subStep = 1,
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
  const calT = EV.reviewguard.calibration.devInSample.M4.temperature; // 1.212031
  const diagMode: "top" | "binary" = staticMode ? "top" : (exploreState?.s10bDiagMode ?? "top");

  if (step === 0) {
    const logits = S10A_BOUNDARY_LOGITS;
    const normText = projectLightV2("Hàng ổn nha shop giao nhanh lắm");
    const customTemp = staticMode ? null : (exploreState?.s10aTemp ?? null);
    const activeTemp = staticMode ? calT : (customTemp ?? (subStep === 0 ? 1.0 : calT));
    const activeTempTex =
      Math.abs(activeTemp - calT) < 1e-6
        ? calT.toFixed(6).replace(".", "{,}")
        : Math.abs(activeTemp - 1.0) < 1e-6
          ? "1{,}000"
          : activeTemp.toFixed(2).replace(".", "{,}");

    const rawCmp = softmaxWithTemp(logits, 1.0);
    const curRes = softmaxWithTemp(logits, activeTemp);
    const curRoute = routeReviewV1(curRes.probs);

    const isAfterCal = activeTemp > 1.06;
    const labelVi: Record<string, string> = {
      "NO-SPAM": "NO-SPAM (Sản phẩm)",
      "SPAM-2": "SPAM-2 (Dịch vụ)",
      "SPAM-1": "SPAM-1 (Quảng cáo)",
      "SPAM-3": "SPAM-3 (Lạc đề)",
    };
    const displayOrder = [0, 2, 1, 3] as const;
    const barColors = ["#087869", "#68538e", "#b4512a", "#8f351e"];

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 14, borderBottom: "1px solid var(--line)", paddingBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, whiteSpace: "nowrap" }}>
            <span className="vt-kind-tag">Mô phỏng toán học (logit giả lập)</span>
            <span style={{ fontSize: 18, color: "var(--blue)", fontWeight: 720 }}>“{normText}”</span>
            <span style={{ fontSize: 17, color: "var(--ink)", background: "var(--white)", border: "1px solid var(--line)", padding: "4px 12px" }}>
              <MathTex tex={String.raw`\mathbf{z} = [+1{,}30;\; +0{,}05;\; +0{,}15;\; +0{,}02]`} />
            </span>
          </div>

          {!staticMode && showExploreControls ? (
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }} data-explore-controls="s10a">
              <div className="vt-toggle-group">
                <button
                  type="button"
                  aria-label="T = 1,000"
                  className={`vt-toggle-btn${Math.abs(activeTemp - 1.0) < 0.005 ? " is-active" : ""}`}
                  onClick={() => {
                    onExploreChange?.({ s10aTemp: null });
                    onSubStepChange?.(0);
                  }}
                >
                  <MathTex tex="T = 1{,}000" />
                </button>
                <button
                  type="button"
                  aria-label="T = 1,212031"
                  className={`vt-toggle-btn${Math.abs(activeTemp - calT) < 0.005 ? " is-active" : ""}`}
                  onClick={() => {
                    onExploreChange?.({ s10aTemp: null });
                    onSubStepChange?.(1);
                  }}
                >
                  <MathTex tex="T = 1{,}212031" />
                </button>
              </div>
              <label style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 15.5, fontWeight: 720, color: "var(--blue)" }}>
                <MathTex tex={`T = ${activeTempTex}`} />
                <input
                  type="range"
                  className="vt-range"
                  min="0.70"
                  max="2.00"
                  step="0.01"
                  value={activeTemp}
                  onChange={(e) => onExploreChange?.({ s10aTemp: Number(e.target.value) })}
                  aria-label="Điều chỉnh nhiệt độ hiệu chỉnh T"
                  style={{ width: 92 }}
                />
              </label>
            </div>
          ) : !staticMode ? (
            <div style={{ display: "flex", alignItems: "center", gap: 12, flexShrink: 0 }} data-substep-indicator="s10a">
              <span
                style={{
                  fontSize: 15,
                  fontWeight: Math.abs(activeTemp - 1.0) < 0.005 ? 780 : 560,
                  color: Math.abs(activeTemp - 1.0) < 0.005 ? "var(--teal)" : "var(--muted)",
                  borderBottom: Math.abs(activeTemp - 1.0) < 0.005 ? "3px solid var(--teal)" : "2px solid transparent",
                  paddingBottom: 3,
                }}
              >
                1. Trước (<MathTex tex="T = 1{,}000" />)
              </span>
              <span style={{ color: "var(--muted)" }}>→</span>
              <span
                style={{
                  fontSize: 15,
                  fontWeight: isAfterCal || customTemp !== null ? 780 : 560,
                  color: isAfterCal || customTemp !== null ? "var(--orange)" : "var(--muted)",
                  borderBottom: isAfterCal || customTemp !== null ? "3px solid var(--orange)" : "2px solid transparent",
                  paddingBottom: 3,
                }}
              >
                {customTemp !== null ? (
                  <>Tự chọn (<MathTex tex={`T = ${activeTempTex}`} />)</>
                ) : (
                  <>2. Sau (<MathTex tex="T = 1{,}212031" />)</>
                )}
              </span>
            </div>
          ) : (
            <span style={{ fontSize: 16.5, fontWeight: 740, color: "var(--teal)", whiteSpace: "nowrap" }}>
              <MathTex tex={String.raw`T = 1{,}000 \to T = 1{,}212031`} />
            </span>
          )}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1.26fr 0.74fr", gap: 48, flex: 1, alignItems: "center" }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 14 }}>
              <span className="eyebrow eyebrow--blue" style={{ fontSize: 16, textTransform: "none" }}>
                <MathTex tex={String.raw`\operatorname{softmax}(\mathbf{z} / T)`} /> VÀ NGƯỠNG ĐỊNH TUYẾN 50%
              </span>
              <div style={{ fontSize: 22.5, color: "var(--ink)", background: "var(--white)", border: "1px solid var(--line)", borderLeft: "4px solid var(--blue)", padding: "7px 16px" }}>
                <MathTex tex={String.raw`p_c(T) = \dfrac{\exp(z_c / T)}{\sum_{j=0}^{3} \exp(z_j / T)}`} />
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                <span style={{ fontSize: 23, fontWeight: 760, color: "var(--ink)" }}>
                  <MathTex tex={String.raw`p_{\text{NO}}(T)`} /> <span style={{ fontSize: 17.5, fontWeight: 550, color: "var(--muted)" }}>(NO-SPAM)</span>
                </span>
                <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
                  {(isAfterCal || staticMode) && (
                    <span className="num-tabular" style={{ fontSize: 24, color: "var(--muted)", textDecoration: "line-through" }}>
                      {fmtVi(rawCmp.probs[0])}
                    </span>
                  )}
                  <span
                    className="num-display"
                    style={{
                      fontSize: 52,
                      color: curRes.probs[0] >= 0.5 ? "var(--teal)" : "var(--orange)",
                      transition: "color 320ms ease",
                    }}
                  >
                    {fmtVi(curRes.probs[0])}
                  </span>
                </div>
              </div>

              <div style={{ position: "relative", paddingTop: 28 }}>
                <div
                  aria-hidden="true"
                  style={{
                    position: "absolute",
                    left: "50%",
                    top: 0,
                    bottom: -4,
                    borderLeft: "2.5px dashed var(--orange)",
                    zIndex: 4,
                  }}
                >
                  <span
                    style={{
                      position: "absolute",
                      top: 0,
                      left: -62,
                      width: 124,
                      textAlign: "center",
                      fontSize: 15.5,
                      fontWeight: 780,
                      color: "var(--orange)",
                      background: "var(--paper)",
                      padding: "0 4px",
                    }}
                  >
                    Ngưỡng 50%
                  </span>
                </div>

                <div style={{ position: "relative", height: 46, background: "#e2e6e3" }}>
                  {(isAfterCal || staticMode) && (
                    <div
                      style={{
                        position: "absolute",
                        left: 0,
                        top: 0,
                        bottom: 0,
                        width: `${rawCmp.probs[0] * 100}%`,
                        background: "rgba(8, 120, 105, 0.18)",
                        borderRight: "2.5px solid var(--teal)",
                      }}
                    />
                  )}
                  <div
                    style={{
                      position: "relative",
                      zIndex: 2,
                      width: `${curRes.probs[0] * 100}%`,
                      height: "100%",
                      background: curRes.probs[0] >= 0.5 ? "var(--teal)" : "var(--orange)",
                      transition: "width 520ms cubic-bezier(0.22, 1, 0.36, 1), background-color 320ms ease",
                    }}
                  />
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16.5, color: "var(--muted)", marginTop: 10 }}>
                <span>0%</span>
                <span style={{ fontWeight: 740, color: curRes.probs[0] >= 0.5 ? "var(--teal)" : "var(--orange)" }}>
                  {curRes.probs[0] >= 0.5 ? (
                    <>≥ 50% (<MathTex tex={String.raw`q = 1 - p_{\text{NO}} = ${(curRes.q * 100).toFixed(2).replace(".", "{,}")}\%`} />)</>
                  ) : (
                    <>
                      Vượt xuống dưới 50%: {fmtVi(rawCmp.probs[0])} → {fmtVi(curRes.probs[0])} (
                      <MathTex tex={String.raw`q = ${(curRes.q * 100).toFixed(2).replace(".", "{,}")}\%`} />)
                    </>
                  )}
                </span>
                <span>100%</span>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 13, borderTop: "1px solid var(--line)", paddingTop: 14 }}>
              {displayOrder.slice(1).map((idx) => {
                const lbl = LABELS[idx];
                const p = curRes.probs[idx];
                return (
                  <div key={lbl} style={{ display: "grid", gridTemplateColumns: "242px 1fr 88px", gap: 14, alignItems: "center" }}>
                    <span style={{ fontSize: 18.5, fontWeight: 620, color: "var(--ink)" }}>{labelVi[lbl]}</span>
                    <div style={{ height: 19, background: "#e2e6e3" }}>
                      <div
                        style={{
                          width: `${p * 100}%`,
                          height: "100%",
                          background: barColors[idx],
                          transition: "width 520ms cubic-bezier(0.22, 1, 0.36, 1)",
                        }}
                      />
                    </div>
                    <span className="num-tabular" style={{ textAlign: "right", fontSize: 19.5, fontWeight: 740, color: barColors[idx] }}>
                      {fmtVi(p)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", gap: 26 }}>
            <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--blue)", padding: "20px 22px" }}>
              <div className="eyebrow eyebrow--blue" style={{ fontSize: 15 }}>
                1. Nhãn cao nhất (<span style={{ textTransform: "none" }}><MathTex tex="\arg\max" /></span>)
              </div>
              <div className="mono" style={{ fontSize: 32, fontWeight: 780, color: "var(--ink)", marginTop: 8 }}>
                NO-SPAM → NO-SPAM
              </div>
              <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 6 }}>
                Bất biến 100% với mọi <MathTex tex="T > 0" />.
              </div>
            </div>

            <div
              style={{
                background: "var(--white)",
                border: "1px solid var(--line)",
                borderLeft: `5px solid ${curRoute.decisionState === "NO_SPAM_TOP" ? "var(--teal)" : "var(--orange)"}`,
                padding: "20px 22px",
              }}
            >
              <div className="eyebrow eyebrow--orange" style={{ fontSize: 15 }}>2. Định tuyến thay đổi</div>
              <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 10, flexWrap: "wrap" }}>
                <span style={{ fontSize: 22, fontWeight: 760, color: "var(--teal)" }}>Sản phẩm</span>
                <span style={{ fontSize: 22, color: "var(--muted)" }}>→</span>
                <span
                  style={{
                    fontSize: 22.5,
                    fontWeight: 780,
                    color: curRoute.decisionState === "NO_SPAM_TOP" ? "var(--teal)" : "var(--orange)",
                    background: curRoute.decisionState === "NO_SPAM_TOP" ? "var(--teal-tint)" : "var(--orange-tint)",
                    padding: "4px 12px",
                  }}
                >
                  {curRoute.decisionState === "NO_SPAM_TOP" ? "Sản phẩm" : "Chưa rõ ràng"}
                </span>
              </div>
              <div style={{ fontSize: 18.5, color: "var(--ink)", marginTop: 10, lineHeight: 1.44 }}>
                {curRoute.decisionState === "NO_SPAM_TOP" ? (
                  <>
                    <MathTex tex={String.raw`p_{\text{NO}} = ${(curRes.probs[0] * 100).toFixed(2).replace(".", "{,}")}\% \ge 50\%`} /> → giữ làm bằng chứng.
                  </>
                ) : (
                  <>
                    <MathTex tex={String.raw`p_{\text{NO}} = ${(curRes.probs[0] * 100).toFixed(2).replace(".", "{,}")}\% < 50\%`} /> → chặn ca mập mờ vào bằng chứng.
                  </>
                )}
              </div>
            </div>
          </div>
        </div>

        <div style={{ fontSize: 15.5, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 10 }}>
          Ví dụ tính trực tiếp từ công thức <MathTex tex={String.raw`\operatorname{softmax}(\mathbf{z} / T)`} /> trên logit giả lập, không phải kết quả suy luận thực tế.
        </div>
      </div>
    );
  }

  const calTest = EV.reviewguard.calibration.testHeldOut.M4;
  const m4 = EV.reviewguard.m4Test;

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 52, flex: 1, alignItems: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
          <span className="vt-kind-tag vt-kind-tag--data">Kết quả thực nghiệm Test (n = 3.963; T khớp 1 lần trên Dev)</span>
          {!staticMode && showExploreControls && (
            <div className="vt-toggle-group" data-explore-controls="s10b">
              <button type="button" className={`vt-toggle-btn${diagMode === "top" ? " is-active" : ""}`} onClick={() => onExploreChange?.({ s10bDiagMode: "top" })}>
                Lớp cao nhất
              </button>
              <button type="button" className={`vt-toggle-btn${diagMode === "binary" ? " is-active" : ""}`} onClick={() => onExploreChange?.({ s10bDiagMode: "binary" })}>
                P(spam)
              </button>
            </div>
          )}
        </div>

        <ReliabilityDiagram
          rawBins={diagMode === "top" ? calTest.raw.topClass : calTest.raw.anySpamQ}
          calBins={diagMode === "top" ? calTest.calibrated.topClass : calTest.calibrated.anySpamQ}
          rawEce={diagMode === "top" ? m4.rawProbMetrics.ece15_top : m4.rawProbMetrics.ece15_q}
          calEce={diagMode === "top" ? m4.calProbMetrics.ece15_top : m4.calProbMetrics.ece15_q}
          title={diagMode === "top" ? "Độ tin cậy lớp cao nhất (M4, sau hiệu chỉnh)" : "Độ tin cậy tổng xác suất spam (nhị phân)"}
          yLabel={diagMode === "top" ? "Độ chính xác thực đo" : "Tỷ lệ spam thực tế"}
        />
      </div>

      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", gap: 24 }}>
        <div>
          <div className="eyebrow">Sai số hiệu chỉnh ECE-15 trên Test</div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 16, marginTop: 8, marginBottom: 6 }}>
            <span className="num-display" style={{ fontSize: 94, lineHeight: 1.08, color: "var(--teal)" }}>−68,7%</span>
            <span style={{ fontSize: 24, fontWeight: 740, color: "var(--ink)" }}>ECE-15</span>
          </div>
          <div style={{ fontSize: 19, color: "var(--muted)", marginTop: 6 }}>
            Macro-F1 bất biến <strong style={{ color: "var(--ink)" }}>77,18%</strong>.
          </div>
        </div>

        <table className="vt-table vt-table--compact" style={{ fontSize: 18 }}>
          <thead>
            <tr>
              <th>Chỉ số (Test)</th>
              <th className="num">Trước</th>
              <th className="num">Sau (<span style={{ textTransform: "none" }}><MathTex tex="T = 1{,}212" /></span>)</th>
            </tr>
          </thead>
          <tbody>
            <tr className="row-highlight">
              <td><MathTex tex="\operatorname{ECE}_{15}" /> (lớp cao nhất)</td>
              <td className="num">{fmtDec(m4.rawProbMetrics.ece15_top)}</td>
              <td className="num" style={{ color: "var(--teal)", fontWeight: 760 }}>{fmtDec(m4.calProbMetrics.ece15_top)}</td>
            </tr>
            <tr>
              <td><MathTex tex="\operatorname{ECE}_{15}" /> cho <MathTex tex="q = 1 - p_{\text{NO}}" /></td>
              <td className="num">{fmtDec(m4.rawProbMetrics.ece15_q)}</td>
              <td className="num" style={{ color: "var(--teal)", fontWeight: 760 }}>{fmtDec(m4.calProbMetrics.ece15_q)}</td>
            </tr>
            <tr>
              <td><MathTex tex="\operatorname{NLL}" /> đa lớp</td>
              <td className="num">{fmtDec(m4.rawProbMetrics.multiclass_nll)}</td>
              <td className="num" style={{ color: "var(--teal)", fontWeight: 760 }}>{fmtDec(m4.calProbMetrics.multiclass_nll)}</td>
            </tr>
          </tbody>
        </table>

        <div className="vt-rule-t" style={{ fontSize: 17.5, color: "var(--muted)" }}>
          <strong style={{ color: "var(--ink)" }}>Giới hạn:</strong> hiệu chỉnh ở <strong>cấp tập dữ liệu</strong>, không bảo đảm cho từng dự đoán đơn lẻ hay khi chuyển miền.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 11: VIETNAMESE NOISE ROBUSTNESS (F20 LOCKED) & LIVE TIKI 2026 DIAGNOSIS
   - Step 0: Eliminates vertical gap between Block 1 and Block 2; enlarges chart;
             explicitly contrasts Evidence vs Hypothesis on right.
   - Step 1: Enlarged 4-bar descriptive diagnostic chart.
   ============================================================================ */
export function Slide11RobustnessAndLive({ step }: { step: number }) {
  const { macroF1Rows, noSpamRecallRows } = partitionRobustnessEntries(EV.reviewguard.robustness);
  const recallRow = noSpamRecallRows[0];
  const labelsNoise: Record<string, string> = {
    no_diacritics: "Xóa toàn bộ dấu tiếng Việt",
    teencode: "Thay 25 cụm teencode",
    spacing_punctuation: "Lỗi dấu câu & khoảng trắng",
    repeated_characters: "Kéo dài ký tự (đẹpppp)",
  };
  const rq3c = EV.reviewguard.rq3c;

  if (step === 0) {
    const maxAbsPp = 36;
    const x0 = 14;
    const trackW = 492;
    const axisTicks = [0, -12, -24, -36];
    const xAtPp = (deltaPp: number) => x0 + (computeProportionalBarPct(deltaPp, maxAbsPp) / 100) * trackW;

    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.34fr 0.66fr", gap: 44, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--orange)", padding: "18px 22px 14px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 6 }}>
              <span className="eyebrow eyebrow--orange" style={{ fontSize: 15.5, textTransform: "none" }}>
                KHỐI 1: <MathTex tex={String.raw`\Delta\operatorname{Macro-F1}`} /> TRÊN 3.963 MẪU TEST
              </span>
              <span style={{ fontSize: 16, fontWeight: 650, color: "var(--muted)" }}>Mốc sạch M4: 77,18%</span>
            </div>

            <svg viewBox="0 0 680 304" width="100%" style={{ flex: 1 }} role="img" aria-label="Biểu đồ tỷ lệ thật độ sụt giảm Macro-F1 của M4 trên 3.963 mẫu Test: xóa dấu −32,31 pp (ViSoBERT −22,11 pp), lỗi dấu câu −1,24 pp, teencode −0,98 pp">
              {axisTicks.map((tick) => {
                const tx = xAtPp(tick);
                const isZero = tick === 0;
                return (
                  <g key={tick}>
                    <line x1={tx} x2={tx} y1={14} y2={266} stroke={isZero ? "#172b38" : "#e1e7e7"} strokeWidth={isZero ? 2 : 1.1} strokeDasharray={isZero ? undefined : "3 4"} />
                    <text x={tx} y={290} textAnchor={tick === 0 ? "start" : tick === -36 ? "end" : "middle"} fontSize="15" fontWeight={isZero ? 750 : 500} fill={isZero ? "#172b38" : "#54646c"}>
                      {tick === 0 ? "0" : `−${Math.abs(tick)} pp`}
                    </text>
                  </g>
                );
              })}
              <line x1={x0} x2={x0 + trackW} y1={266} y2={266} stroke="#9fb0b3" />

              {macroF1Rows.map((r, idx) => {
                const m4Score = r.models.M4;
                const deltaPp = m4Score.delta * 100;
                const barW = (computeProportionalBarPct(deltaPp, maxAbsPp) / 100) * trackW;
                const severe = Math.abs(deltaPp) > 10;
                const visoScore = r.perturbation === "no_diacritics" ? r.models["M4-V"] : null;
                const visoX = visoScore ? xAtPp(visoScore.delta * 100) : null;
                const baseY = 22 + idx * 82;
                const barY = baseY + 26;
                const dotX = x0 + barW;
                const deltaText = formatSignedPpVi(m4Score.delta);

                return (
                  <g key={r.perturbation}>
                    <text x={x0 + 2} y={baseY + 14} fontSize="18" fontWeight="740" fill="#172b38">
                      {labelsNoise[r.perturbation] ?? r.labelVi}
                    </text>
                    <rect x={x0} y={barY} width={trackW} height="28" fill="#e6e8e4" />
                    <rect x={x0} y={barY} width={barW} height="28" fill={severe ? "#b4512a" : "#c9855a"} />
                    <circle cx={dotX} cy={barY + 14} r="6.5" fill={severe ? "#8f351e" : "#b4512a"} />

                    {visoX !== null && visoScore && (
                      <g>
                        <line x1={visoX} x2={visoX} y1={barY - 4} y2={barY + 38} stroke="#164f9f" strokeWidth="3.2" />
                        <circle cx={visoX} cy={barY + 14} r="5" fill="#164f9f" />
                        <text x={visoX + 8} y={barY + 46} textAnchor="start" fontSize="15.5" fontWeight="780" fill="#164f9f">
                          ViSoBERT {formatSignedPpVi(visoScore.delta)}
                        </text>
                      </g>
                    )}

                    <text x="674" y={barY + 13} textAnchor="end" fontSize="22.5" fontWeight="780" fill={severe ? "#b4512a" : "#172b38"}>
                      {deltaText}
                    </text>
                    <text x="674" y={barY + 35} textAnchor="end" fontFamily="var(--font-mono)" fontSize="14" fill="#54646c">
                      {fmtVi(m4Score.benchmark)} → {fmtVi(m4Score.perturbed)}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {recallRow && (
            <div style={{ background: "var(--orange-tint)", border: "1px solid var(--orange-line)", borderLeft: "5px solid var(--orange)", padding: "14px 20px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
              <div>
                <div className="eyebrow eyebrow--orange" style={{ fontSize: 14.5, textTransform: "none" }}>
                  KHỐI 2 (TÁCH THANG): <MathTex tex={String.raw`\Delta\text{NO-SPAM Recall}`} /> (2.911 MẪU)
                </div>
                <div style={{ fontSize: 18.5, fontWeight: 720, color: "var(--ink)", marginTop: 4 }}>
                  {labelsNoise[recallRow.perturbation]} ({fmtVi(recallRow.models.M4.benchmark)} → {fmtVi(recallRow.models.M4.perturbed)})
                </div>
              </div>
              <span className="num-display" style={{ fontSize: 38, color: "var(--orange)", whiteSpace: "nowrap" }}>
                {formatSignedPpVi(recallRow.models.M4.delta)}
              </span>
            </div>
          )}
        </div>

        {/* Right: Focused 2-Block Curation Separating Verified Evidence vs Untested Hypothesis (Zero Chart-Repetition Card) */}
        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--blue)", padding: "22px 24px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
            <div className="eyebrow eyebrow--blue" style={{ fontSize: 15 }}>Bằng chứng thực đo (3.963 mẫu Test &amp; Đối chiếu)</div>

            <div>
              <div style={{ fontSize: 22, fontWeight: 780, color: "var(--ink)", lineHeight: 1.28 }}>
                Mất dấu làm sụp lớp hiếm &amp; <span style={{ whiteSpace: "nowrap" }}>dịch vụ</span>
              </div>
              <div style={{ fontSize: 18, color: "var(--ink-800)", marginTop: 8, lineHeight: 1.46 }}>
                F1 SPAM-1 về <strong>0%</strong> (<span style={{ whiteSpace: "nowrap" }}>40/54 → NO-SPAM</span>), F1 SPAM-2 còn <strong>13,3%</strong> (<span style={{ whiteSpace: "nowrap" }}>263/309 → NO-SPAM</span>) và <span style={{ whiteSpace: "nowrap" }}>219 NO-SPAM → SPAM-3.</span>
              </div>
            </div>

            <div className="vt-rule-t" style={{ paddingTop: 14, fontSize: 18, color: "var(--muted)", lineHeight: 1.44 }}>
              <strong style={{ color: "var(--blue)" }}>ViSoBERT</strong> bền hơn khi mất dấu (<strong style={{ color: "var(--ink)", whiteSpace: "nowrap" }}>−22,11 pp</strong>), nhưng thấp hơn M4 trên văn bản chuẩn (<strong style={{ color: "var(--ink)" }}>73,37% vs 77,18%</strong>).
            </div>
          </div>

          <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", padding: "20px 24px", display: "flex", flexDirection: "column", gap: 8 }}>
            <div className="eyebrow eyebrow--orange" style={{ fontSize: 15 }}>Giả thuyết giải thích (chưa qua ablation)</div>
            <div style={{ fontSize: 18.5, color: "var(--ink)", lineHeight: 1.46 }}>
              Có khả năng do M4 phụ thuộc bộ tách từ tiếng Việt có dấu (RDRSegmenter) và phân mảnh BPE khi mất dấu; cần thực nghiệm tách riêng trước khi kết luận nhân quả.
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.16fr 0.84fr", gap: 48, flex: 1, alignItems: "stretch" }}>
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
        <span className="vt-kind-tag" style={{ alignSelf: "flex-start" }}>Chẩn đoán mô tả trên 2 tập bổ sung (167 mẫu neo OOF &amp; 178 Live Tiki 2026)</span>
        <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
          <svg viewBox="0 0 760 390" width="100%" role="img" aria-label="So sánh mô tả 4 mốc Macro-F1: Test 2021 77,18%, Tập neo nhãn gốc 76,45%, Tập neo nhãn nhóm 56,69% và Live Tiki 2026 37,63%">
            <text x="16" y="198" textAnchor="middle" fontSize="15.5" fontWeight="720" fill="#172b38" transform="rotate(-90 16 198)">
              Macro-F1 (%)
            </text>
            {[0, 0.2, 0.4, 0.6, 0.8].map((t) => {
              const y = 308 - (t / 0.88) * 212;
              return (
                <g key={t}>
                  <line x1="72" x2="744" y1={y} y2={y} stroke="#e2e7e7" strokeWidth="1.2" />
                  <text x="64" y={y + 5} textAnchor="end" fontSize="15" fill="#54646c">{`${(t * 100).toFixed(0)}%`}</text>
                </g>
              );
            })}
            {(() => {
              const sy = (v: number) => 308 - (v / 0.88) * 212;
              const bars = [
                { x: 90, val: rq3c.aTest.macroF1, pct: "77,18%", t1: "a. Test 2021", t2: "3.963 mẫu", c: "#164f9f" },
                { x: 256, val: rq3c.bAnchorCorpus.macroF1, pct: "76,45%", t1: "b. Neo (gốc)", t2: "167 OOF", c: "#4d7bb6" },
                { x: 422, val: rq3c.cAnchorTeam.macroF1, pct: "56,69%", t1: "c. Neo (nhóm)", t2: "167 OOF", c: "#c9855a" },
                { x: 588, val: rq3c.dLiveV1.macroF1, pct: "37,63%", t1: "d. Live 2026", t2: "178 Tiki, 16 SP", c: "#b4512a" },
              ];
              return (
                <g>
                  {bars.map((b) => {
                    const y = sy(b.val);
                    return (
                      <g key={b.t1}>
                        <rect x={b.x} y={y} width="108" height={308 - y} fill={b.c} />
                        <text x={b.x + 54} y={y - 11} textAnchor="middle" fontSize="21.5" fontWeight="780" fill={b.c}>{b.pct}</text>
                        <text x={b.x + 54} y="336" textAnchor="middle" fontSize="16.5" fontWeight="740" fill="#172b38">{b.t1}</text>
                        <text x={b.x + 54} y="359" textAnchor="middle" fontSize="14.5" fill="#54646c">{b.t2}</text>
                      </g>
                    );
                  })}
                  <path d="M310 34 H456" fill="none" stroke="#b4512a" strokeWidth="2.4" />
                  <line x1="310" y1="34" x2="310" y2="86" stroke="#b4512a" strokeWidth="2.4" />
                  <line x1="456" y1="34" x2="456" y2="134" stroke="#b4512a" strokeWidth="2.4" />
                  <text x="383" y="22" textAnchor="middle" fontSize="15.5" fontWeight="780" fill="#b4512a">c − b (Khác nhãn): −19,76 pp</text>

                  <path d="M498 106 H642" fill="none" stroke="#8f351e" strokeWidth="2.4" />
                  <line x1="498" y1="106" x2="498" y2="138" stroke="#8f351e" strokeWidth="2.4" />
                  <line x1="642" y1="106" x2="642" y2="182" stroke="#8f351e" strokeWidth="2.4" />
                  <text x="580" y="94" textAnchor="middle" fontSize="15.5" fontWeight="780" fill="#8f351e">d − c (Live − Neo): −19,06 pp</text>
                </g>
              );
            })()}
          </svg>
        </div>
        <div style={{ fontSize: 15.5, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 10 }}>
          Không phân rã nhân quả: Live 2026 vắng SPAM-1 (trần ≤ 75%) và chỉ gồm Tiki (mốc Test Tiki: 63,66%).
        </div>
      </div>

      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "center", gap: 32 }}>
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--orange)", padding: "22px 24px" }}>
          <div className="eyebrow eyebrow--orange">Câu ≤ 5 từ trên Live 2026</div>
          <div className="num-display" style={{ fontSize: 76, color: "var(--orange)", marginTop: 8 }}>44,8%</div>
          <div style={{ fontSize: 19, color: "var(--muted)", marginTop: 6, lineHeight: 1.4 }}>
            Accuracy trên 67 câu ngắn (so với <strong style={{ color: "var(--teal)", whiteSpace: "nowrap" }}>92,6%</strong> ở câu <span style={{ whiteSpace: "nowrap" }}>6–20 từ</span>).
          </div>
        </div>

        <ul className="vt-list" style={{ gap: 18 }}>
          <li style={{ fontSize: 19 }}>
            <span className="vt-dot vt-dot--blue" />
            <span><strong>167 mẫu neo (Anchor):</strong> 167 mẫu Train nhóm tự gán nhãn lại để đo độ lệch quy chuẩn với bộ gốc; 125 mẫu đồng thuận giữ Accuracy <strong>94,4%</strong>.</span>
          </li>
          <li style={{ fontSize: 19 }}>
            <span className="vt-dot vt-dot--muted" />
            <span><strong>Cỡ mẫu chẩn đoán nhỏ:</strong> 178 mẫu Live 2026, 0 SPAM-1, đồng thuận gán nhãn trên Live thấp (<MathTex tex="\kappa = 0{,}236" />).</span>
          </li>
        </ul>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 12: APPLICATION PIPELINE - CONCRETE REVIEW-TRANSFORMATION JOURNEY
   Phase C Prototype 4 Winner: replaces administrative flowchart boxes with
   live data transformation (review text -> 4-class distribution -> 4 transparent
   buckets -> multi-label aspects & MatchGate flag -> threshold-2 structured report).
   Zero raw internal code tokens (no NO_SPAM_TOP, MIXED_EVIDENCE, display_only).
   ============================================================================ */
export function Slide12ApplicationPipeline({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  if (staticMode) {
    return (
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 16 }}>
        <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
          <svg viewBox="0 0 1440 456" width="100%" role="img" aria-label="Đường ống ứng dụng 6 khâu của VietTrust: Đầu vào đánh giá, ReviewGuard M4 hiệu chỉnh, Router công khai 4 nhánh, ReviewInsight I2 trích khía cạnh, MatchGate chỉ gắn cờ tham khảo và Tổng hợp báo cáo ngưỡng 2 đánh giá">
            <defs>
              <marker id="v04PipeArr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#164f9f" /></marker>
              <marker id="v04PipeTeal" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#087869" /></marker>
              <marker id="v04PipeOrg" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#b4512a" /></marker>
              <marker id="v04PipePurp" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#68538e" /></marker>
            </defs>

            <rect x="0" y="92" width="176" height="196" fill="#ffffff" stroke="#164f9f" strokeWidth="2.2" />
            <rect x="0" y="92" width="176" height="7" fill="#164f9f" />
            <text x="16" y="130" fontSize="15.5" fontWeight="740" fill="#164f9f">01 / ĐẦU VÀO</text>
            <text x="16" y="172" fontSize="23" fontWeight="760" fill="#172b38">Sản phẩm &amp;</text>
            <text x="16" y="202" fontSize="23" fontWeight="760" fill="#172b38">Đánh giá</text>
            <text x="16" y="250" fontSize="17" fill="#54646c">Chuẩn hóa nhẹ</text>
            <line x1="176" y1="190" x2="212" y2="190" stroke="#164f9f" strokeWidth="2.8" markerEnd="url(#v04PipeArr)" />

            <rect x="220" y="76" width="224" height="228" fill="#dfe9f6" stroke="#164f9f" strokeWidth="2.4" />
            <rect x="220" y="76" width="224" height="7" fill="#164f9f" />
            <text x="238" y="114" fontSize="15.5" fontWeight="740" fill="#164f9f">02 / REVIEWGUARD</text>
            <text x="238" y="156" fontSize="24" fontWeight="780" fill="#172b38">Phân loại 4 lớp</text>
            <text x="238" y="188" fontSize="18.5" fontWeight="680" fill="#164f9f">PhoBERT (M4)</text>
            <line x1="238" y1="210" x2="426" y2="210" stroke="#aec6e4" />
            <text x="238" y="242" fontSize="17.5" fill="#172b38">Hiệu chỉnh</text>
            <SvgMath x={332} y={222} width={104} height={28} tex="T = 1{,}212" fontSize={17.5} color="#172b38" align="left" />
            <SvgMath x={238} y={253} width={160} height={28} tex={String.raw`q = 1 - p_{\text{NO}}`} fontSize={17.5} color="#54646c" align="left" />
            <line x1="444" y1="190" x2="480" y2="190" stroke="#164f9f" strokeWidth="2.8" markerEnd="url(#v04PipeArr)" />

            <rect x="488" y="64" width="212" height="252" fill="#ffffff" stroke="#172b38" strokeWidth="2.4" />
            <rect x="488" y="64" width="212" height="7" fill="#172b38" />
            <text x="504" y="102" fontSize="15.5" fontWeight="740" fill="#172b38">03 / ROUTER</text>
            <text x="504" y="138" fontSize="23.5" fontWeight="780" fill="#172b38">Định tuyến</text>
            <text x="504" y="166" fontSize="16.5" fontWeight="740" fill="#087869">Không xóa ngầm</text>
            <line x1="504" y1="184" x2="684" y2="184" stroke="#cdd7d7" />
            <text x="504" y="212" fontSize="15.5" fontWeight="600" fill="#172b38">• NO ≥ 50% → SP</text>
            <text x="504" y="238" fontSize="15.5" fontWeight="600" fill="#b4512a">• SPAM-2 → Dịch vụ</text>
            <text x="504" y="264" fontSize="15.5" fontWeight="550" fill="#54646c">• SPAM-1/3 → Thận trọng</text>
            <text x="504" y="290" fontSize="15.5" fontWeight="550" fill="#54646c">• Mập mờ → Chưa rõ</text>

            <path d="M700 144 C740 144 740 88 784 88" fill="none" stroke="#087869" strokeWidth="2.8" markerEnd="url(#v04PipeTeal)" />
            <text x="742" y="68" textAnchor="middle" fontSize="16" fontWeight="740" fill="#087869">Sản phẩm</text>
            <line x1="700" y1="214" x2="784" y2="214" stroke="#b4512a" strokeWidth="2.8" markerEnd="url(#v04PipeOrg)" />
            <text x="742" y="200" textAnchor="middle" fontSize="15.5" fontWeight="740" fill="#b4512a">Dịch vụ</text>
            <path d="M594 316 V382 H738" fill="none" stroke="#b4512a" strokeWidth="2.4" strokeDasharray="6 5" markerEnd="url(#v04PipeOrg)" />

            <rect x="794" y="14" width="214" height="252" fill="#eae5f1" stroke="#68538e" strokeWidth="2.4" />
            <rect x="794" y="14" width="214" height="7" fill="#68538e" />
            <text x="810" y="50" fontSize="15.5" fontWeight="740" fill="#68538e">04 / REVIEWINSIGHT</text>
            <text x="810" y="86" fontSize="23" fontWeight="760" fill="#172b38">Khía cạnh (I2)</text>
            <text x="810" y="114" fontSize="16.5" fill="#54646c">Đa nhãn 30 Sigmoid</text>
            <rect x="810" y="132" width="182" height="54" fill="#ffffff" stroke="#a9c5bf" />
            <text x="822" y="156" fontSize="16.5" fontWeight="720" fill="#087869">Sản phẩm</text>
            <text x="822" y="177" fontSize="15" fill="#54646c">Đủ 10 khía cạnh</text>
            <rect x="810" y="198" width="182" height="54" fill="#ffffff" stroke="#dfb5a1" />
            <text x="822" y="222" fontSize="16.5" fontWeight="720" fill="#b4512a">Dịch vụ (SPAM-2)</text>
            <text x="822" y="243" fontSize="15" fill="#54646c">Chỉ mục Dịch vụ</text>

            <line x1="1008" y1="88" x2="1038" y2="88" stroke="#68538e" strokeWidth="2.8" markerEnd="url(#v04PipePurp)" />
            <rect x="1046" y="14" width="180" height="164" fill="#ffffff" stroke="#b4512a" strokeWidth="2.4" />
            <rect x="1046" y="14" width="180" height="7" fill="#b4512a" />
            <text x="1060" y="50" fontSize="15.5" fontWeight="740" fill="#b4512a">05 / MATCHGATE</text>
            <text x="1060" y="86" fontSize="22.5" fontWeight="760" fill="#172b38">Khớp loại SP</text>
            <text x="1060" y="118" fontSize="17.5" fontWeight="760" fill="#b4512a">Chỉ gắn cờ</text>
            <text x="1060" y="150" fontSize="15.5" fill="#54646c">Không đổi nhãn spam</text>

            <rect x="748" y="318" width="478" height="118" fill="#f4e6dd" stroke="#b4512a" strokeWidth="2" />
            <text x="768" y="352" fontSize="15" fontWeight="740" fill="#b4512a">DỪNG SỚM (KHÔNG QUA I2)</text>
            <text x="768" y="386" fontSize="20.5" fontWeight="740" fill="#172b38">Cần thận trọng &amp; Chưa rõ ràng</text>
            <text x="768" y="416" fontSize="16" fill="#54646c">Đếm công khai trên báo cáo, không gộp vào bằng chứng.</text>

            <line x1="1226" y1="92" x2="1256" y2="114" stroke="#087869" strokeWidth="2.8" markerEnd="url(#v04PipeTeal)" />
            <line x1="1008" y1="224" x2="1256" y2="224" stroke="#b4512a" strokeWidth="2.6" markerEnd="url(#v04PipeOrg)" />
            <line x1="1226" y1="376" x2="1256" y2="352" stroke="#b4512a" strokeWidth="2.2" strokeDasharray="5 5" markerEnd="url(#v04PipeOrg)" />

            <rect x="1264" y="18" width="176" height="414" fill="#e5eeed" stroke="#087869" strokeWidth="3" />
            <rect x="1264" y="18" width="176" height="8" fill="#087869" />
            <text x="1278" y="60" fontSize="15.5" fontWeight="740" fill="#087869">06 / TỔNG HỢP</text>
            <text x="1278" y="96" fontSize="23.5" fontWeight="780" fill="#172b38">Báo cáo SP</text>
            <SvgMath x={1278} y={108} width={132} height={28} tex="m_{\min} = 2" fontSize={19} color="#087869" align="left" />
            <line x1="1278" y1="150" x2="1426" y2="150" stroke="#a9c5bf" />
            <text x="1278" y="190" fontSize="18" fontWeight="720" fill="#172b38">Điểm mạnh / yếu</text>
            <text x="1278" y="216" fontSize="16" fill="#54646c">Kèm ≤ 3 trích dẫn</text>
            <line x1="1278" y1="242" x2="1426" y2="242" stroke="#c3d5d1" />
            <text x="1278" y="280" fontSize="18" fontWeight="720" fill="#172b38">Mục Dịch vụ</text>
            <text x="1278" y="306" fontSize="16" fill="#54646c">Tách riêng biệt</text>
            <line x1="1278" y1="334" x2="1426" y2="334" stroke="#c3d5d1" />
            <text x="1278" y="372" fontSize="18" fontWeight="760" fill="#087869">Mẫu câu cố định</text>
            <text x="1278" y="400" fontSize="16" fill="#54646c">0 LLM tóm tắt</text>
          </svg>
        </div>

        <div style={{ borderTop: "1px solid var(--line)", paddingTop: 14, borderLeft: "5px solid var(--teal)", paddingLeft: 20, fontSize: 21, color: "var(--ink)" }}>
          <strong style={{ color: "var(--teal)", marginRight: 10 }}>Nguyên tắc xuyên suốt:</strong>
          <span>Công khai 4 nhánh không xóa ngầm; MatchGate chỉ gắn cờ tham khảo; chỉ lập nhận định khi ≥ 2 đánh giá đồng thuận (0 LLM).</span>
        </div>
      </div>
    );
  }

  const railNodes = [
    { num: "01", title: "Đầu vào", group: 0, color: "#164f9f" },
    { num: "02", title: "ReviewGuard (M4)", group: 0, color: "#164f9f" },
    { num: "03", title: "Định tuyến 4 nhánh", group: 0, color: "#172b38" },
    { num: "04", title: "ReviewInsight (I2)", group: 1, color: "#68538e" },
    { num: "05", title: "MatchGate (cờ)", group: 1, color: "#b4512a" },
    { num: "06", title: "Tổng hợp", mathSuffix: "m_{\\min}=2", group: 2, color: "#087869" },
  ];
  const curStep = Math.min(2, Math.max(0, step));

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 16 }}>
      {/* Persistent 6-Stage Continuity Rail */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12, alignItems: "center" }}>
        {railNodes.map((n) => {
          const active = n.group === curStep;
          return (
            <div
              key={n.num}
              style={{
                background: active ? "var(--white)" : "var(--paper)",
                border: active ? `2.4px solid ${n.color}` : "1px solid var(--line)",
                borderTop: `5px solid ${active ? n.color : "#c9d2d4"}`,
                padding: "9px 13px",
                opacity: active ? 1 : 0.46,
                transition: "all 320ms ease",
              }}
            >
              <div className="mono" style={{ fontSize: 14.5, fontWeight: 780, color: active ? n.color : "var(--muted)" }}>
                KHÂU {n.num}
              </div>
              <div style={{ fontSize: 17, fontWeight: active ? 780 : 600, color: active ? "var(--ink)" : "var(--muted)", marginTop: 3 }}>
                {n.title}
                {"mathSuffix" in n && n.mathSuffix ? (
                  <> (<MathTex tex={n.mathSuffix} />)</>
                ) : null}
              </div>
            </div>
          );
        })}
      </div>

      {/* Main Zoomed Data-Transformation Stage */}
      <div style={{ flex: 1, background: "var(--white)", border: "1px solid var(--line)", borderTop: `5px solid ${curStep === 0 ? "var(--blue)" : curStep === 1 ? "var(--purple)" : "var(--teal)"}`, padding: "22px 28px", display: "flex", flexDirection: "column", justifyContent: "center" }}>
        {curStep === 0 && (
          <div style={{ display: "grid", gridTemplateColumns: "306px 38px 362px 1fr", alignItems: "center", gap: 0 }}>
            {/* 01 Concrete Incoming Review */}
            <div style={{ background: "var(--paper)", border: "1.8px solid var(--blue-line)", borderTop: "5px solid var(--blue)", padding: "22px 22px", display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span className="eyebrow eyebrow--blue" style={{ fontSize: 14.5 }}>01 / Đầu vào</span>
                <span style={{ fontSize: 14.2, fontWeight: 700, color: "var(--orange)", background: "var(--orange-tint)", padding: "2px 8px" }}>Ví dụ minh họa</span>
              </div>
              <div style={{ fontSize: 23, fontWeight: 740, color: "var(--ink)", lineHeight: 1.36 }}>
                “Pin dùng cả ngày ổn, giao hàng nhanh.”
              </div>
              <div style={{ borderTop: "1px solid var(--line)", paddingTop: 12, fontSize: 16.5, color: "var(--muted)", lineHeight: 1.46 }}>
                Chuẩn hóa Unicode nhẹ<br />Giữ nguyên từ phủ định
              </div>
            </div>

            <div style={{ textAlign: "center", fontSize: 30, fontWeight: 800, color: "var(--blue)" }}>→</div>

            {/* 02 ReviewGuard Calibrated Distribution */}
            <div style={{ background: "var(--blue-tint)", border: "2px solid var(--blue)", padding: "22px 22px", display: "flex", flexDirection: "column", gap: 14 }}>
              <div>
                <div className="eyebrow eyebrow--blue" style={{ fontSize: 14 }}>02 / ReviewGuard (M4)</div>
                <div style={{ fontSize: 24, fontWeight: 800, color: "var(--ink)", marginTop: 4 }}>
                  PhoBERT (<MathTex tex="T = 1{,}212" />)
                </div>
              </div>
              <div style={{ background: "#ffffff", border: "1px solid var(--blue-line)", padding: "14px 16px", display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ fontSize: 15.5, fontWeight: 740, color: "var(--ink)" }}>
                  1 phân phối 4 lớp (<MathTex tex={String.raw`\sum_{c=0}^{3} p_c = 1`} />)
                </div>
                {[
                  { l: "NO-SPAM", w: 78, c: "var(--teal)" },
                  { l: "SPAM-2", w: 14, c: "var(--orange)" },
                  { l: "SPAM-3", w: 5, c: "#8f351e" },
                  { l: "SPAM-1", w: 3, c: "var(--purple)" },
                ].map((b) => (
                  <div key={b.l} style={{ display: "grid", gridTemplateColumns: "88px 1fr", gap: 8, alignItems: "center" }}>
                    <span className="mono" style={{ fontSize: 14.5, fontWeight: 740, color: b.c }}>{b.l}</span>
                    <div style={{ height: 12, background: "#ecefe9" }}>
                      <div className="vt-bar-grow" style={{ width: `${b.w}%`, height: "100%", background: b.c }} />
                    </div>
                  </div>
                ))}
                <div style={{ fontSize: 15.5, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 6 }}>
                  <MathTex tex={String.raw`q = 1 - p_{\text{NO}}`} /> (chỉ 1 mô hình)
                </div>
              </div>
            </div>

            {/* 03 Four Transparent Output Buckets with mathematically exact center-aligned Bezier fan-out */}
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", paddingLeft: 66 }}>
                <span className="eyebrow" style={{ color: "var(--ink)", fontSize: 14.5 }}>03 / Định tuyến công khai 4 nhánh</span>
                <span style={{ fontSize: 16, fontWeight: 780, color: "var(--teal)" }}>0 xóa ngầm</span>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "66px 1fr", alignItems: "stretch" }}>
                <svg viewBox="0 0 66 320" preserveAspectRatio="none" width="66" height="100%" aria-hidden="true">
                  <path d="M0 160 C32 160 32 34 66 34" fill="none" stroke="#087869" strokeWidth="3.5" className="vt-flow-active" />
                  <path d="M0 160 C32 160 32 118 66 118" fill="none" stroke="#b4512a" strokeWidth="3.2" className="vt-flow-active" />
                  <path d="M0 160 C32 160 32 202 66 202" fill="none" stroke="#8f351e" strokeWidth="2.8" />
                  <path d="M0 160 C32 160 32 286 66 286" fill="none" stroke="#54646c" strokeWidth="2.8" />
                </svg>

                <div style={{ display: "grid", gridTemplateRows: "repeat(4, 1fr)", gap: 14 }}>
                  <div style={{ background: "var(--teal-tint)", border: "1.6px solid var(--teal)", borderLeft: "6px solid var(--teal)", padding: "14px 16px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                    <span style={{ fontSize: 20, fontWeight: 780, color: "var(--teal)", whiteSpace: "nowrap" }}>Nhánh Sản phẩm</span>
                    <span style={{ fontSize: 17, color: "var(--ink)", textAlign: "right" }}><MathTex tex={String.raw`p_{\text{NO}} \ge 50\%`} /> → vào khía cạnh &amp; khớp SP</span>
                  </div>

                  <div style={{ background: "var(--orange-tint)", border: "1.6px solid var(--orange)", borderLeft: "6px solid var(--orange)", padding: "14px 16px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                    <span style={{ fontSize: 20, fontWeight: 780, color: "var(--orange)", whiteSpace: "nowrap" }}>Nhánh Dịch vụ</span>
                    <span style={{ fontSize: 17, color: "var(--ink)", textAlign: "right" }}>SPAM-2 (giao/shop) → tách riêng mục <span style={{ whiteSpace: "nowrap" }}>Dịch vụ</span></span>
                  </div>

                  <div style={{ background: "#f7ece6", border: "1.6px solid #8f351e", borderLeft: "6px solid #8f351e", padding: "14px 16px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                    <span style={{ fontSize: 20, fontWeight: 780, color: "#8f351e", whiteSpace: "nowrap" }}>Cần thận trọng</span>
                    <span style={{ fontSize: 17, color: "var(--ink)", textAlign: "right" }}>SPAM-1 / SPAM-3 → dừng sớm, đếm công khai</span>
                  </div>

                  <div style={{ background: "#eef1f2", border: "1.6px solid var(--muted)", borderLeft: "6px solid var(--muted)", padding: "14px 16px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                    <span style={{ fontSize: 20, fontWeight: 780, color: "var(--muted)", whiteSpace: "nowrap" }}>Chưa rõ ràng</span>
                    <span style={{ fontSize: 17, color: "var(--ink)", textAlign: "right" }}><MathTex tex={String.raw`p_{\text{NO}} < 50\%`} /> dù đứng đầu → dừng sớm, chặn ca biên</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {curStep === 1 && (
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18, height: "100%" }}>
            <div style={{ display: "grid", gridTemplateColumns: "272px 38px 1.10fr 96px 1fr", alignItems: "stretch", flex: 1 }}>
              {/* Incoming active branches */}
              <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
                <div style={{ background: "var(--teal-tint)", border: "2px solid var(--teal)", borderLeft: "6px solid var(--teal)", padding: "18px 20px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 6 }}>
                  <div style={{ fontSize: 21, fontWeight: 780, color: "var(--teal)" }}>Nhánh Sản phẩm</div>
                  <div style={{ fontSize: 16.5, color: "var(--ink)" }}>NO-SPAM hiệu chỉnh ≥ 50%</div>
                  <div style={{ fontSize: 15, color: "var(--muted)", fontStyle: "italic" }}>“Pin dùng cả ngày ổn…”</div>
                </div>
                <div style={{ background: "var(--orange-tint)", border: "2px solid var(--orange)", borderLeft: "6px solid var(--orange)", padding: "18px 20px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 6 }}>
                  <div style={{ fontSize: 21, fontWeight: 780, color: "var(--orange)" }}>Nhánh Dịch vụ</div>
                  <div style={{ fontSize: 16.5, color: "var(--ink)" }}>SPAM-2 (giao hàng / shop)</div>
                  <div style={{ fontSize: 15, color: "var(--muted)", fontStyle: "italic" }}>“Shop giao siêu nhanh…”</div>
                </div>
              </div>

              <div style={{ display: "grid", placeItems: "center", fontSize: 30, fontWeight: 800, color: "var(--purple)" }}>→</div>

              {/* 04 ReviewInsight I2 */}
              <div style={{ background: "var(--purple-tint)", border: "2.4px solid var(--purple)", padding: "18px 22px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 }}>
                <div>
                  <div className="eyebrow eyebrow--purple" style={{ fontSize: 14.5 }}>04 / ReviewInsight (I2 PhoBERT đa nhãn)</div>
                  <div style={{ fontSize: 25, fontWeight: 800, color: "var(--ink)", marginTop: 4 }}>
                    30 đầu ra Sigmoid (<MathTex tex="\tau = 0{,}50" />)
                  </div>
                </div>

                <div style={{ background: "#ffffff", border: "1.8px solid var(--teal)", borderLeft: "5px solid var(--teal)", padding: "12px 16px" }}>
                  <div style={{ fontSize: 17.5, fontWeight: 780, color: "var(--teal)" }}>Sản phẩm → đủ 10 khía cạnh × 3 sắc thái</div>
                  <div style={{ fontSize: 15.5, color: "var(--ink)", marginTop: 4 }}>Ví dụ: “Pin bền…” → Pin#Tích cực + trích mệnh đề gốc</div>
                  <div style={{ fontSize: 14.5, fontWeight: 740, color: "var(--teal)", marginTop: 4 }}>→ Đi tiếp sang MatchGate (chỉ nhánh này)</div>
                </div>

                <div style={{ background: "#ffffff", border: "1.8px solid var(--orange)", borderLeft: "5px solid var(--orange)", padding: "12px 16px" }}>
                  <div style={{ fontSize: 17.5, fontWeight: 780, color: "var(--orange)" }}>Dịch vụ (SPAM-2) → chỉ mục Dịch vụ</div>
                  <div style={{ fontSize: 15.5, color: "var(--muted)", marginTop: 4 }}>Bỏ qua MatchGate → đi thẳng sang 06 Tổng hợp</div>
                </div>
              </div>

              {/* Explicit Dual-Path Connector SVG: Top teal arrow (ONLY Sản phẩm -> MatchGate) + Bottom dashed orange bypass (Dịch vụ skips MatchGate) */}
              <div style={{ display: "flex", alignItems: "stretch", justifyContent: "center" }}>
                <svg viewBox="0 0 96 360" width="96" height="100%" aria-hidden="true">
                  <defs>
                    <marker id="s12bTealArr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
                      <path d="M0 0 L8 4 L0 8 Z" fill="#087869" />
                    </marker>
                    <marker id="s12bOrgArr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
                      <path d="M0 0 L8 4 L0 8 Z" fill="#b4512a" />
                    </marker>
                  </defs>
                  <text x="48" y="138" textAnchor="middle" fontSize="14.5" fontWeight="780" fill="#087869">Chỉ SP</text>
                  <line x1="6" y1="158" x2="86" y2="158" stroke="#087869" strokeWidth="3.2" markerEnd="url(#s12bTealArr)" />
                  <path d="M6 274 H48 V324 H86" fill="none" stroke="#b4512a" strokeWidth="2.6" strokeDasharray="6 4" markerEnd="url(#s12bOrgArr)" />
                  <text x="48" y="256" textAnchor="middle" fontSize="14.2" fontWeight="740" fill="#b4512a">Bỏ qua</text>
                  <text x="48" y="348" textAnchor="middle" fontSize="14.2" fontWeight="740" fill="#b4512a">→ 06</text>
                </svg>
              </div>

              {/* 05 MatchGate */}
              <div style={{ background: "var(--white)", border: "2.4px solid var(--orange)", borderTop: "8px solid var(--orange)", padding: "20px 22px", display: "flex", flexDirection: "column", gap: 18 }}>
                <div>
                  <div className="eyebrow eyebrow--orange" style={{ fontSize: 14.5 }}>05 / MatchGate (Luật tất định)</div>
                  <div style={{ fontSize: 25, fontWeight: 800, color: "var(--ink)", marginTop: 4 }}>Chỉ kiểm tra nhánh Sản phẩm</div>
                </div>
                <ul className="vt-list vt-list--compact" style={{ gap: 14 }}>
                  <li style={{ fontSize: 17.5 }}><span className="vt-dot vt-dot--orange" /><span>Đối chiếu tên/mô tả SP với loại sản phẩm nhắc trong câu.</span></li>
                  <li style={{ fontSize: 17.5 }}><span className="vt-dot vt-dot--orange" /><span>Không xóa đánh giá và không đổi nhãn spam của ReviewGuard.</span></li>
                </ul>
                <div style={{ background: "var(--orange-tint)", padding: "11px 14px", fontSize: 16, fontWeight: 760, color: "var(--orange)", marginTop: "auto" }}>
                  Khóa chỉ gắn cờ tham khảo (Dev báo nhầm 5,56% &gt; 5%)
                </div>
              </div>
            </div>

            {/* Early-stop transparent band */}
            <div style={{ background: "#f8eee8", border: "1.8px dashed var(--orange)", padding: "12px 22px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
              <span style={{ fontSize: 16, fontWeight: 800, color: "var(--orange)", whiteSpace: "nowrap" }}>DỪNG SỚM (KHÔNG QUA I2)</span>
              <span style={{ fontSize: 18, fontWeight: 680, color: "var(--ink)" }}>
                Nhánh Cần thận trọng (SPAM-1/3) &amp; Chưa rõ ràng: chỉ đếm công khai trên báo cáo, không nạp vào bằng chứng.
              </span>
            </div>
          </div>
        )}

        {curStep === 2 && (
          <div style={{ display: "grid", gridTemplateColumns: "440px 52px 1fr", alignItems: "stretch", height: "100%" }}>
            {/* Left: Accumulation Threshold Gate */}
            <div style={{ background: "var(--paper)", border: "2px solid var(--teal)", padding: "20px 24px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
              <div>
                <div className="eyebrow" style={{ fontSize: 15 }}>Ngưỡng đồng thuận tối thiểu</div>
                <div style={{ marginTop: 6 }}>
                  <MathTex tex="m_{\min} = 2" style={{ fontSize: 44, color: "var(--teal)" }} />
                </div>
                <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 4 }}>Tối thiểu 2 đánh giá riêng biệt cùng cặp</div>
              </div>

              <div style={{ background: "var(--teal-tint)", border: "1.8px solid var(--teal)", padding: "13px 16px", display: "flex", alignItems: "center", gap: 14 }}>
                <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                  <span style={{ width: 18, height: 18, borderRadius: "50%", background: "var(--teal)", display: "inline-block" }} />
                  <span style={{ width: 18, height: 18, borderRadius: "50%", background: "var(--teal)", display: "inline-block" }} />
                </div>
                <div>
                  <div style={{ fontSize: 18.5, fontWeight: 780, color: "var(--teal)" }}>≥ 2 đánh giá → Lập nhận định</div>
                  <div style={{ fontSize: 15.5, color: "var(--ink)", marginTop: 2 }}>Gắn mẫu câu cố định + ≤ 3 trích dẫn gốc</div>
                </div>
              </div>

              <div style={{ background: "var(--orange-tint)", border: "1.8px solid var(--orange)", padding: "13px 16px", display: "flex", alignItems: "center", gap: 14 }}>
                <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                  <span style={{ width: 18, height: 18, borderRadius: "50%", background: "var(--orange)", display: "inline-block" }} />
                  <span style={{ width: 18, height: 18, borderRadius: "50%", border: "2px dashed var(--orange)", display: "inline-block" }} />
                </div>
                <div>
                  <div style={{ fontSize: 18.5, fontWeight: 780, color: "var(--orange)" }}>Chỉ 1 đánh giá → Chưa lập</div>
                  <div style={{ fontSize: 15.5, color: "var(--ink)", marginTop: 2 }}>Tránh biến ý kiến đơn lẻ thành kết luận</div>
                </div>
              </div>
            </div>

            <div style={{ display: "grid", placeItems: "center", fontSize: 34, fontWeight: 800, color: "var(--teal)" }}>→</div>

            {/* Right: Concrete Evidence-Backed Product Report Preview (Zero Empty White Boxes!) */}
            <div style={{ background: "var(--teal-tint)", border: "2.8px solid var(--teal)", borderTop: "9px solid var(--teal)", padding: "20px 24px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
              <div className="eyebrow" style={{ fontSize: 16 }}>06 / Báo cáo sản phẩm có truy vết (0 LLM tóm tắt)</div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, flex: 1 }}>
                <div style={{ background: "#ffffff", border: "1.8px solid var(--teal)", padding: "18px 20px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 14 }}>
                  <div>
                    <div style={{ fontSize: 21, fontWeight: 780, color: "var(--teal)" }}>Điểm mạnh / Điểm yếu</div>
                    <div style={{ fontSize: 16, color: "var(--muted)", marginTop: 3 }}>Mẫu câu cố định + ≤ 3 trích dẫn gốc</div>
                  </div>
                  <div style={{ background: "var(--teal-tint)", borderLeft: "4px solid var(--teal)", padding: "10px 12px" }}>
                    <div style={{ fontSize: 16.5, fontWeight: 780, color: "var(--teal)" }}>✓ Pin tốt (2 đánh giá đồng thuận)</div>
                    <div style={{ fontSize: 15, color: "var(--ink)", fontStyle: "italic", marginTop: 3 }}>“Pin dùng cả ngày ổn…”</div>
                  </div>
                  <div style={{ fontSize: 14.5, color: "var(--muted)", borderTop: "1px dashed var(--line)", paddingTop: 8 }}>
                    Ý kiến đơn lẻ (1/2) giữ ở bảng chi tiết, chưa lập nhận định.
                  </div>
                </div>

                <div style={{ background: "#ffffff", border: "1.8px solid var(--orange)", padding: "18px 20px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 14 }}>
                  <div>
                    <div style={{ fontSize: 21, fontWeight: 780, color: "var(--orange)" }}>Mục Dịch vụ tách riêng</div>
                    <div style={{ fontSize: 16, color: "var(--muted)", marginTop: 3 }}>Không trộn vào chất lượng sản phẩm</div>
                  </div>
                  <div style={{ background: "var(--orange-tint)", borderLeft: "4px solid var(--orange)", padding: "10px 12px" }}>
                    <div style={{ fontSize: 16.5, fontWeight: 780, color: "var(--orange)" }}>Giao hàng / đóng gói (SPAM-2)</div>
                    <div style={{ fontSize: 15, color: "var(--ink)", fontStyle: "italic", marginTop: 3 }}>“Shop giao siêu nhanh, bọc kỹ.”</div>
                  </div>
                  <div style={{ fontSize: 14.5, color: "var(--muted)", borderTop: "1px dashed var(--line)", paddingTop: 8 }}>
                    Giữ nguyên phản hồi vận chuyển minh bạch cho người mua.
                  </div>
                </div>
              </div>

              <div style={{ background: "#ffffff", border: "1.8px solid var(--blue-line)", borderLeft: "5px solid var(--blue)", padding: "14px 18px" }}>
                <div style={{ fontSize: 19.5, fontWeight: 780, color: "var(--blue)" }}>Công khai hoàn toàn (Transparency)</div>
                <div style={{ fontSize: 17, color: "var(--ink)", marginTop: 4 }}>
                  Hiện đủ số đếm 4 nhánh định tuyến, cờ MatchGate tham khảo &amp; cảnh báo dữ liệu mỏng (&lt; 5); 0 điểm sao tổng hợp.
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 13: REVIEWINSIGHT MULTI-LABEL (3 PEDAGOGICAL STEPS) & MATCHGATE
   - Step 0 (S13a): Enlarged 10x3 Sigmoid matrix (crisp at 720p!) + F28/F30 locks.
   - Step 1 (S13b): 4-model benchmark + Precision/Recall shift cards with visual bars,
     zero audience Appendix pointer.
   - Step 2 (S13c): Concrete MatchGate conflict example + Dev FRR lock vs Test proof.
   ============================================================================ */
export function Slide13InsightAndMatchGate({ step }: { step: number }) {
  const uitMap = new Map<string, (typeof EV.reviewinsight.uitTest)[number]>(
    EV.reviewinsight.uitTest.map((r) => [r.model, r]),
  );
  const evalMap = new Map<string, (typeof EV.reviewinsight.evalPrimaryGoldNoSpam)[number]>(
    EV.reviewinsight.evalPrimaryGoldNoSpam.map((r) => [r.model, r]),
  );
  const bd = EV.reviewinsight.i2DomainShiftBreakdown;

  const models = [
    { id: "I2", label: "I2 PhoBERT đa nhãn (chọn)", bold: true },
    { id: "I1", label: "I1 TF-IDF tuyến tính", bold: false },
    { id: "I0", label: "I0 Luật từ điển", bold: false },
    { id: "IB", label: "IB Cặp phổ biến nhất", bold: false },
  ];

  if (step === 0) {
    const aspects10 = [
      { key: "BATTERY", label: "Pin", activePol: 0 },
      { key: "FEATURES", label: "Tính năng", activePol: 2 },
      { key: "SCREEN", label: "Màn hình", activePol: -1 },
      { key: "CAMERA", label: "Camera", activePol: -1 },
      { key: "PERFORMANCE", label: "Hiệu năng", activePol: -1 },
      { key: "STORAGE", label: "Bộ nhớ", activePol: -1 },
      { key: "DESIGN", label: "Thiết kế", activePol: -1 },
      { key: "PRICE", label: "Giá", activePol: -1 },
      { key: "GENERAL", label: "Tổng quan", activePol: -1 },
      { key: "SER&ACC", label: "Dịch vụ", activePol: -1 },
    ];

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: "var(--white)", border: "1px solid var(--line)", padding: "10px 20px", gap: 16 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <span className="vt-kind-tag">Ví dụ minh họa (không phải suy luận thật)</span>
            <span style={{ fontSize: 27, fontWeight: 780, color: "var(--ink)" }}>
              “<span className="vt-quote-mark">Pin bền</span> nhưng <span className="vt-quote-mark--orange">loa nhỏ</span>”
            </span>
          </div>
          <span style={{ fontSize: 19, color: "var(--muted)", fontWeight: 640 }}>
            1 câu mang đồng thời 2 sắc thái trái chiều
          </span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "0.80fr 1.20fr", gap: 28, flex: 1, alignItems: "stretch" }}>
          {/* LEFT: M4 Single-Label Softmax + argmax */}
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--blue)", padding: "18px 22px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
            <div>
              <div className="eyebrow eyebrow--blue" style={{ fontSize: 17 }}>M4: Phân loại đơn nhãn (4 lớp)</div>
              <h2 style={{ fontSize: 26, fontWeight: 770, color: "var(--ink)", marginTop: 5 }}>Softmax phân bố + argmax chọn nhãn</h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 13 }}>
              {[
                { lbl: "NO-SPAM", w: 88, active: true, c: "var(--teal)" },
                { lbl: "SPAM-2", w: 6, active: false, c: "#c9855a" },
                { lbl: "SPAM-3", w: 4, active: false, c: "#b4512a" },
                { lbl: "SPAM-1", w: 2, active: false, c: "#68538e" },
              ].map((b) => (
                <div key={b.lbl} style={{ display: "grid", gridTemplateColumns: "118px 1fr 42px", gap: 12, alignItems: "center" }}>
                  <span className="mono" style={{ fontSize: 17.5, fontWeight: b.active ? 780 : 620, color: b.active ? "var(--teal)" : "var(--muted)" }}>{b.lbl}</span>
                  <div style={{ height: b.active ? 26 : 18, background: "#ecefe9" }}>
                    <div className="vt-bar-grow" style={{ width: `${b.w}%`, height: "100%", background: b.active ? b.c : "#c5cfcc" }} />
                  </div>
                  <span style={{ fontSize: 18, fontWeight: 780, textAlign: "right", color: b.active ? "var(--teal)" : "var(--muted)" }}>
                    {b.active ? "✓" : "✗"}
                  </span>
                </div>
              ))}
            </div>

            <div className="formula-box" style={{ padding: "12px 16px", fontSize: 23, display: "flex", flexDirection: "column", gap: 8 }}>
              <div>
                <MathTex tex={String.raw`p_c = \operatorname{softmax}(\mathbf{z})_c,\quad \sum_{c=0}^{3} p_c = 1`} />
              </div>
              <div>
                <MathTex tex={String.raw`\hat{y} = \arg\max_c\, p_c`} />
              </div>
            </div>

            <div style={{ fontSize: 18, color: "var(--muted)", lineHeight: 1.42 }}>
              <strong>Softmax</strong> chuẩn hóa logit thành phân bố tổng bằng 1; quy tắc <MathTex tex="\arg\max" /> chọn 1 nhãn dự đoán.
            </div>
          </div>

          {/* RIGHT: I2 Multi-Label 30 Sigmoid + Enlarged Projection-Grade 10x3 Matrix */}
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--purple)", padding: "14px 22px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
            <div>
              <div className="eyebrow eyebrow--purple" style={{ fontSize: 17, textTransform: "none", letterSpacing: "0.1px" }}>
                I2: 30 đầu ra Sigmoid (BCE, kích hoạt từng cặp <MathTex tex={String.raw`p_j \ge \tau = 0{,}50`} />)
              </div>
              <h2 style={{ fontSize: 26, fontWeight: 770, color: "var(--ink)", marginTop: 4 }}>
                Sigmoid từng đầu ra + ngưỡng <MathTex tex="\tau = 0{,}50" />
              </h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {[
                { lbl: "Pin#Tích cực", w: 86, pass: true, c: "var(--teal)" },
                { lbl: "Tính năng#Tiêu cực", w: 78, pass: true, c: "var(--orange)" },
                { lbl: "28 cặp còn lại", w: 15, pass: false, c: "#c5bfd0" },
              ].map((b) => (
                <div key={b.lbl} style={{ display: "grid", gridTemplateColumns: "198px 1fr 104px", gap: 12, alignItems: "center" }}>
                  <span style={{ fontSize: 18, fontWeight: b.pass ? 780 : 580, color: b.pass ? b.c : "var(--muted)" }}>{b.lbl}</span>
                  <div style={{ position: "relative", height: b.pass ? 19 : 14, background: "#ece8f2" }}>
                    <div className="vt-bar-grow" style={{ width: `${b.w}%`, height: "100%", background: b.c }} />
                    <div style={{ position: "absolute", left: "50%", top: -4, bottom: -4, borderLeft: "2.5px dashed var(--orange)" }} />
                  </div>
                  <span style={{ fontSize: 17, fontWeight: 780, color: b.pass ? b.c : "var(--muted)", whiteSpace: "nowrap" }}>
                    {b.pass ? <><MathTex tex="\ge 0{,}50" /> ✓</> : <><MathTex tex="< 0{,}50" /> ✗</>}
                  </span>
                </div>
              ))}
            </div>

            {/* Enlarged 10 x 3 Matrix Grid (Projection-Grade Readability at 720p: >= 13.2px physical) */}
            <div style={{ background: "var(--paper)", border: "1px solid var(--line)", padding: "8px 12px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 7 }}>
                <span style={{ fontSize: 16.5, fontWeight: 780, color: "var(--purple)", textTransform: "uppercase" }}>
                  Lưới 30 đầu ra Sigmoid (10 × 3)
                </span>
                <div style={{ display: "flex", gap: 14, fontSize: 16.5, fontWeight: 720 }}>
                  <span style={{ color: "var(--teal)" }}>■ Tích cực (+)</span>
                  <span style={{ color: "var(--muted)" }}>■ Trung tính (0)</span>
                  <span style={{ color: "var(--orange)" }}>■ Tiêu cực (−)</span>
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 7 }}>
                {aspects10.map((a) => (
                  <div
                    key={a.key}
                    style={{
                      background: "var(--white)",
                      border: a.activePol >= 0 ? `1.8px solid ${a.activePol === 0 ? "var(--teal)" : "var(--orange)"}` : "1px solid var(--line)",
                      padding: "5px 7px",
                    }}
                  >
                    <div style={{ fontSize: 16.5, fontWeight: a.activePol >= 0 ? 780 : 650, color: a.activePol >= 0 ? "var(--ink)" : "var(--muted)", marginBottom: 4, whiteSpace: "nowrap" }}>
                      {a.label}
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 4 }}>
                      {["+", "0", "−"].map((sym, polIdx) => {
                        const isOn = a.activePol === polIdx;
                        const bg = isOn ? (polIdx === 0 ? "var(--teal)" : "var(--orange)") : "#ecebe6";
                        return (
                          <div
                            key={sym}
                            style={{
                              height: 23,
                              display: "grid",
                              placeItems: "center",
                              background: bg,
                              color: isOn ? "#ffffff" : "#5e6d75",
                              fontSize: 16.5,
                              fontWeight: 780,
                            }}
                          >
                            {sym}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="formula-box" style={{ padding: "9px 16px", fontSize: 22.5, borderLeftColor: "var(--purple)", display: "flex", flexDirection: "column", gap: 5 }}>
              <div>
                <MathTex tex={String.raw`p_j = \sigma(z_j) = \dfrac{1}{1 + e^{-z_j}}`} />
              </div>
              <div>
                <MathTex tex={String.raw`\hat{y}_j = \mathbb{I}[p_j \ge \tau],\quad \tau = 0{,}50\;\;(j = 1,\dots,30)`} />
              </div>
            </div>

            <div style={{ fontSize: 17.5, color: "var(--muted)", lineHeight: 1.36 }}>
              Dùng chung biểu diễn PhoBERT (<strong>không</strong> giả định độc lập thống kê), tối ưu bằng <span className="mono">BCEWithLogitsLoss</span>.
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (step === 1) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 48, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", paddingBottom: 10, borderBottom: "1px solid var(--line)" }}>
            <span className="eyebrow eyebrow--purple" style={{ fontSize: 16 }}>Pair Micro-F1 trên 30 cặp (thang từ 0%)</span>
            <div style={{ display: "flex", gap: 20, fontSize: 16, fontWeight: 700 }}>
              <span style={{ color: "var(--purple)", whiteSpace: "nowrap" }}>■ UIT (2.225)</span>
              <span style={{ color: "var(--teal)", whiteSpace: "nowrap" }}>■ Eval đa SP (214)</span>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 24, flex: 1, justifyContent: "center" }}>
            {models.map((m) => {
              const u = uitMap.get(m.id)?.pairMicroF1 ?? 0;
              const e = evalMap.get(m.id)?.pairMicroF1 ?? 0;
              return (
                <div key={m.id}>
                  <div style={{ fontSize: 21, fontWeight: m.bold ? 780 : 600, color: m.bold ? "var(--ink)" : "var(--muted)", marginBottom: 7 }}>
                    {m.label}
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 98px", gap: 12, alignItems: "center" }}>
                      <div style={{ height: m.bold ? 26 : 18, background: "#e2e6e3" }}>
                        <div className="vt-bar-grow" style={{ width: `${u * 100}%`, height: "100%", background: m.bold ? "var(--purple)" : "#a898c0" }} />
                      </div>
                      <span className="num-display" style={{ textAlign: "right", fontSize: m.bold ? 27 : 21, color: "var(--purple)" }}>{fmtVi(u)}</span>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 98px", gap: 12, alignItems: "center" }}>
                      <div style={{ height: m.bold ? 26 : 18, background: "#e2e6e3" }}>
                        <div className="vt-bar-grow" style={{ width: `${e * 100}%`, height: "100%", background: m.bold ? "var(--teal)" : "#78b3a8" }} />
                      </div>
                      <span className="num-display" style={{ textAlign: "right", fontSize: m.bold ? 27 : 21, color: "var(--teal)" }}>{fmtVi(e)}</span>
                    </div>
                  </div>
                </div>
              );
            })}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 98px", gap: 12, marginTop: -8 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14.5, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 6 }}>
                <span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span>
              </div>
              <div />
            </div>
          </div>
        </div>

        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div className="eyebrow eyebrow--orange" style={{ fontSize: 16 }}>Chuyển miền I2: Điện thoại → Đa sản phẩm</div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--teal)", padding: "20px 22px", display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <span className="eyebrow" style={{ fontSize: 15.5 }}>Precision</span>
              <span style={{ fontSize: 21, fontWeight: 780, color: "var(--orange)" }}>−8,35 pp</span>
            </div>
            <div className="num-display" style={{ fontSize: 44, color: "var(--teal)" }}>
              {fmtVi(bd.uitPrecision, 2)} → {fmtVi(bd.evalPrimaryPrecision, 2)}
            </div>
            <div style={{ height: 12, background: "#e2e6e3", position: "relative" }}>
              <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${bd.uitPrecision * 100}%`, background: "rgba(8,120,105,0.22)" }} />
              <div style={{ position: "relative", height: "100%", width: `${bd.evalPrimaryPrecision * 100}%`, background: "var(--teal)" }} />
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--orange)", padding: "20px 22px", display: "flex", flexDirection: "column", gap: 12, flex: 1, justifyContent: "space-between" }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                <span className="eyebrow eyebrow--orange" style={{ fontSize: 15.5 }}>Recall (sụt mạnh nhất)</span>
                <span style={{ fontSize: 21, fontWeight: 780, color: "var(--orange)" }}>−24,97 pp</span>
              </div>
              <div className="num-display" style={{ fontSize: 44, color: "var(--orange)", marginTop: 6 }}>
                {fmtVi(bd.uitRecall, 2)} → {fmtVi(bd.evalPrimaryRecall, 2)}
              </div>
              <div style={{ height: 12, background: "#e2e6e3", position: "relative", marginTop: 10 }}>
                <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${bd.uitRecall * 100}%`, background: "rgba(180,81,42,0.22)" }} />
                <div style={{ position: "relative", height: "100%", width: `${bd.evalPrimaryRecall * 100}%`, background: "var(--orange)" }} />
              </div>
            </div>
            <div style={{ fontSize: 18, color: "var(--ink)", lineHeight: 1.46 }}>
              <strong>Bằng chứng thực đo:</strong> tụt sâu ở Tính năng (−36,71 pp) và Hiệu năng (−31,71 pp); riêng Bộ nhớ đã 0% từ miền gốc UIT (n = 34).
            </div>
            <div style={{ fontSize: 17, color: "var(--muted)", lineHeight: 1.44, borderTop: "1px solid var(--line)", paddingTop: 10 }}>
              <strong style={{ color: "var(--orange)" }}>Giả thuyết cần kiểm chứng (chưa có ablation tách riêng):</strong> khác biệt từ vựng và cách diễn đạt khía cạnh ngoài miền <span style={{ whiteSpace: "nowrap" }}>điện thoại.</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 2: MatchGate with Concrete Conflict Visual + Dev Lock vs Independent Test
  const mg = EV.matchgate;
  const devP = mg.devPolicy;
  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 18 }}>
      {/* Concrete MatchGate Conflict Mechanism Banner */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr auto 1.15fr auto 1.05fr", gap: 14, alignItems: "center", background: "var(--white)", border: "1px solid var(--line)", borderTop: "4px solid var(--purple)", padding: "14px 20px" }}>
        <div>
          <div style={{ fontSize: 14.5, fontWeight: 780, color: "var(--blue)", textTransform: "uppercase" }}>01 / Sản phẩm gốc</div>
          <div style={{ fontSize: 18.5, fontWeight: 760, color: "var(--ink)", marginTop: 2 }}>Tai nghe Bluetooth</div>
          <div style={{ fontSize: 14.5, color: "var(--muted)" }}>(Loại cụm quà tặng kèm)</div>
        </div>
        <span style={{ color: "var(--orange)", fontSize: 22, fontWeight: 800 }}>≠</span>
        <div>
          <div style={{ fontSize: 14.5, fontWeight: 780, color: "var(--orange)", textTransform: "uppercase" }}>02 / Đánh giá nhắc sai loại (ví dụ)</div>
          <div style={{ fontSize: 18.5, fontWeight: 720, color: "var(--ink)", marginTop: 2 }}>“<span className="vt-quote-mark--purple">Màn hình 4K</span> rất sắc nét.”</div>
          <div style={{ fontSize: 14.5, color: "var(--muted)" }}>Mâu thuẫn loại / khía cạnh tất định</div>
        </div>
        <span style={{ color: "var(--purple)", fontSize: 22, fontWeight: 800 }}>→</span>
        <div style={{ background: "var(--purple-tint)", borderLeft: "4px solid var(--purple)", padding: "10px 14px" }}>
          <div style={{ fontSize: 14.5, fontWeight: 780, color: "var(--purple)", textTransform: "uppercase" }}>03 / Hành động an toàn</div>
          <div style={{ fontSize: 17.5, fontWeight: 780, color: "var(--ink)", marginTop: 2 }}>Chỉ gắn cờ tham khảo</div>
          <div style={{ fontSize: 14.5, color: "var(--muted)" }}>Không xóa câu, không đổi nhãn spam</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.02fr 0.98fr", gap: 48, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div className="eyebrow eyebrow--purple" style={{ fontSize: 16 }}>Quyết định khóa chế độ trên tập Dev (5 SP)</div>

          <div style={{ background: "var(--purple-tint)", border: "1.6px solid var(--purple-line)", borderLeft: "5px solid var(--purple)", padding: "22px 26px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <span style={{ fontSize: 21, fontWeight: 760, color: "var(--ink)" }}>Báo nhầm (FRR) trên Dev</span>
              <span className="num-display" style={{ fontSize: 60, color: "var(--orange)" }}>{fmtVi(devP.falseRejection)}</span>
            </div>

            {/* Visual 5% Ceiling Gauge proving WHY Dev gate locked display_only */}
            <div>
              <div style={{ position: "relative", height: 22, background: "#ffffff", border: "1px solid var(--purple-line)" }}>
                <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${(5 / 8) * 100}%`, background: "rgba(8,120,105,0.12)" }} />
                <div style={{ position: "absolute", left: `${(5 / 8) * 100}%`, top: -4, bottom: -4, borderLeft: "2.5px dashed var(--teal)" }} />
                <div style={{ position: "relative", height: "100%", width: `${((devP.falseRejection * 100) / 8) * 100}%`, background: "var(--orange)" }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14.8, marginTop: 6, color: "var(--muted)" }}>
                <span>0%</span>
                <span style={{ color: "var(--teal)", fontWeight: 740, marginLeft: 96 }}>Trần an toàn 5,0%</span>
                <span style={{ color: "var(--orange)", fontWeight: 740 }}>8,0%</span>
              </div>
            </div>

            <div style={{ fontSize: 18.5, color: "var(--ink)", lineHeight: 1.46 }}>
              <strong>{devP.goldMatchRejected} / {devP.goldMatch}</strong> đánh giá khớp SP bị báo nhầm → <strong>vượt trần <MathTex tex={String.raw`\operatorname{FRR} \le 5\%`} /></strong> (dù Swap Recall Dev đạt {fmtVi(devP.swapRecall)}).
            </div>
          </div>

          <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", padding: "18px 22px", fontSize: 19, lineHeight: 1.46 }}>
            <strong>Kết quả cổng Dev:</strong> khóa cố định chế độ <strong>chỉ gắn cờ tham khảo</strong>, không tự động xóa đánh giá và không đổi nhãn spam của ReviewGuard.
          </div>
        </div>

        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10 }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 16 }}>
            Kiểm chứng độc lập trên Test (tách quyết định Dev)
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "224px 1fr", gap: 18, alignItems: "center", padding: "18px 0", borderBottom: "1px solid var(--line)" }}>
            <div className="num-display" style={{ fontSize: 54, color: "var(--teal)", whiteSpace: "nowrap" }}>{fmtVi(mg.natural.false_rejection)}</div>
            <div>
              <div style={{ fontSize: 21.5, fontWeight: 760, color: "var(--ink)" }}>Báo nhầm tự nhiên</div>
              <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 4 }}>3 / 247 đánh giá đúng sản phẩm.</div>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "224px 1fr", gap: 18, alignItems: "center", padding: "18px 0", borderBottom: "1px solid var(--line)" }}>
            <div className="num-display" style={{ fontSize: 54, color: "var(--orange)", whiteSpace: "nowrap" }}>{fmtVi(mg.swap.recall)}</div>
            <div>
              <div style={{ fontSize: 21.5, fontWeight: 760, color: "var(--ink)" }}>Phát hiện tráo SP (23 / 89 ca tráo)</div>
              <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 4 }}>Trong 302 cặp ghép (khác loại {fmtVi(mg.swap.different_type_recall, 1)}, Prec {fmtVi(mg.swap.precision, 1)}).</div>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "224px 1fr", gap: 18, alignItems: "center", padding: "18px 0" }}>
            <div className="num-display" style={{ fontSize: 48, color: "var(--blue)", whiteSpace: "nowrap" }}>−7,04 pp</div>
            <div>
              <div style={{ fontSize: 21.5, fontWeight: 760, color: "var(--ink)" }}>Giảm bằng chứng sai SP (giả định lọc chủ động)</div>
              <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 4 }}>Stress test chèn 89 ca tráo (29,71% → 22,67%; runtime giữ chỉ gắn cờ).</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 14: TRUE 3-STEP SEQUENTIAL ACCUMULATION (0 -> 1 -> 2)
   Preserves progressive disclosure without revealing answers early; refines
   Step 0 spatial framing with subtle incoming queue placeholders.
   ============================================================================ */
export function Slide14WorkedExampleE2E({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const s = staticMode ? 2 : step;
  const pinCount = s === 0 ? 1 : 2;
  const showR23 = s >= 1;
  const showR456 = s >= 2;

  return (
    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="vt-kind-tag">Ví dụ minh họa tổng hợp (không phải suy luận thực tế)</span>
        <span style={{ fontSize: 17.5, fontWeight: 680, color: "var(--ink)" }}>Sản phẩm minh họa: <strong>Tai nghe Bluetooth XYZ</strong></span>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.08fr 0.92fr", gap: 50, flex: 1, alignItems: "stretch" }}>
        {/* Left: Reviews arriving sequentially with ZERO vertical layout shift (top-anchored across steps 0->1->2) */}
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "flex-start", gap: 11 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <div style={{ display: "grid", gridTemplateColumns: "46px 1fr", gap: 14, padding: "12px 18px", background: s === 0 ? "var(--teal-tint)" : "var(--white)", borderLeft: "5px solid var(--teal)", borderTop: "1px solid var(--line)", borderRight: "1px solid var(--line)", borderBottom: "1px solid var(--line)" }}>
              <span className="num-tabular" style={{ fontSize: 21, fontWeight: 780, color: "var(--teal)" }}>01</span>
              <div>
                <div style={{ fontSize: 21, fontWeight: 640, color: "var(--ink)" }}>
                  “<span className="vt-quote-mark">Pin trâu thật sự</span>, dùng cả tuần mới sạc.”
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16, color: "var(--muted)", marginTop: 5 }}>
                  <span>Sản phẩm → Pin: Tích cực</span>
                  <strong className="mono" style={{ color: "var(--teal)" }}>Pin: 0 → 1</strong>
                </div>
              </div>
            </div>

            {showR23 ? (
              <>
                <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "46px 1fr", gap: 14, padding: "12px 18px", background: s === 1 ? "var(--teal-tint)" : "var(--white)", borderLeft: "5px solid var(--teal)", borderTop: "1px solid var(--line)", borderRight: "1px solid var(--line)", borderBottom: "1px solid var(--line)" }}>
                  <span className="num-tabular" style={{ fontSize: 21, fontWeight: 780, color: "var(--teal)" }}>02</span>
                  <div>
                    <div style={{ fontSize: 21, fontWeight: 640, color: "var(--ink)" }}>
                      “Đeo êm tai, <span className="vt-quote-mark">pin khỏe</span> dùng cả buổi tập.”
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16, color: "var(--muted)", marginTop: 5 }}>
                      <span>Sản phẩm → Pin: Tích cực</span>
                      <strong className="mono" style={{ color: "var(--teal)" }}>Pin: 1 → 2 ✓</strong>
                    </div>
                  </div>
                </div>

                <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "46px 1fr", gap: 14, padding: "12px 18px", background: s === 1 ? "var(--orange-tint)" : "var(--white)", borderLeft: "5px solid var(--orange)", borderTop: "1px solid var(--line)", borderRight: "1px solid var(--line)", borderBottom: "1px solid var(--line)" }}>
                  <span className="num-tabular" style={{ fontSize: 21, fontWeight: 780, color: "var(--orange)" }}>03</span>
                  <div>
                    <div style={{ fontSize: 21, fontWeight: 640, color: "var(--ink)" }}>
                      “Đeo vừa tai nhưng <span className="vt-quote-mark--orange">micro hơi nhỏ</span>.”
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 16, color: "var(--muted)", marginTop: 5 }}>
                      <span>Sản phẩm → Tính năng: Tiêu cực</span>
                      <strong className="mono" style={{ color: "var(--orange)" }}>Tính năng: 0 → 1</strong>
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div style={{ border: "1.5px dashed var(--line)", padding: "16px 20px", color: "var(--muted)", fontSize: 18, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>Hàng đợi đánh giá tiếp theo (Câu 02–06)</span>
                <span className="mono" style={{ fontSize: 15 }}>Chờ bước kế tiếp →</span>
              </div>
            )}
          </div>

          {showR456 && (
            <div className="reveal-block" style={{ borderTop: "1.5px solid var(--line)", paddingTop: 12, marginTop: 6, display: "flex", flexDirection: "column", gap: 9 }}>
              {[
                { id: "04", txt: "“Shop giao nhanh, bọc chống sốc kỹ!”", meta: "SPAM-2 → Tách riêng sang mục Dịch vụ", c: "var(--orange)" },
                { id: "05", txt: "“Okok 5 sao nhận xu asdf...”", meta: "SPAM-3 → Dừng sớm, vẫn đếm công khai", c: "var(--muted)" },
                { id: "06", txt: "“Màn hình 4K rất sắc nét.”", meta: "Nhánh Sản phẩm + cờ MatchGate tham khảo (chỉ gắn cờ; 1/2 chưa lập)", c: "var(--purple)" },
              ].map((r) => (
                <div key={r.id} style={{ display: "grid", gridTemplateColumns: "42px 1fr", gap: 12, opacity: r.id === "05" ? 0.72 : 1 }}>
                  <span className="num-tabular" style={{ fontSize: 17.5, fontWeight: 740, color: r.c }}>{r.id}</span>
                  <div>
                    <span style={{ fontSize: 18.5, fontWeight: 580, color: "var(--ink)" }}>{r.txt}</span>
                    <div style={{ fontSize: 15, color: "var(--muted)" }}>{r.meta}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right: Live Accumulation Output Panel */}
        <div className="vt-rule-v" style={{ paddingLeft: 44, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div className="eyebrow" style={{ fontSize: 16 }}>
            Tích lũy theo ngưỡng <span style={{ textTransform: "none" }}><MathTex tex="m_{\min} = 2" /></span>
          </div>

          <div style={{ background: pinCount >= 2 ? "var(--teal-tint)" : "var(--white)", border: `2px solid ${pinCount >= 2 ? "var(--teal)" : "var(--line)"}`, padding: "22px 24px", transition: "all 350ms ease" }}>
            <div style={{ fontSize: 15.5, textTransform: "uppercase", fontWeight: 780, letterSpacing: "0.8px", color: pinCount >= 2 ? "var(--teal)" : "var(--muted)" }}>
              {pinCount >= 2 ? "Đạt ngưỡng (1 → 2) → Lập nhận định theo mẫu cố định" : "Chưa đủ ngưỡng (0 → 1) → Chưa lập nhận định"}
            </div>
            <div style={{ fontSize: 42, fontWeight: 780, letterSpacing: "-1px", color: pinCount >= 2 ? "var(--teal)" : "var(--ink)", margin: "10px 0 14px" }}>
              {pinCount >= 2 ? "Điểm mạnh: Pin" : "Pin (Tích cực)"}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 21, color: "var(--muted)" }}>
              <span style={{ width: 24, height: 24, borderRadius: "50%", background: "var(--teal)", display: "inline-block" }} />
              <span
                style={{
                  width: 24,
                  height: 24,
                  borderRadius: "50%",
                  background: pinCount >= 2 ? "var(--teal)" : "transparent",
                  border: pinCount >= 2 ? "2px solid var(--teal)" : "2.5px dashed #9eaeab",
                  display: "inline-block",
                  transition: "background-color 360ms ease, border-color 360ms ease",
                }}
              />
              <strong style={{ color: "var(--ink)" }}>{pinCount} / 2</strong>
              <span style={{ fontSize: 17.5 }}>
                {pinCount >= 2 ? "câu 01, 02 (cảnh báo dữ liệu mỏng < 5)" : "chỉ mới có câu 01 → chờ thêm ≥ 1 câu"}
              </span>
            </div>
          </div>

          {showR23 ? (
            <div className="reveal-block" style={{ borderTop: "1px solid var(--line)", paddingTop: 18 }}>
              <div style={{ fontSize: 15.5, textTransform: "uppercase", fontWeight: 760, letterSpacing: "0.8px", color: "var(--orange)" }}>
                Chưa đủ ngưỡng (0 → 1) → Không lập Điểm yếu
              </div>
              <div style={{ fontSize: 32, fontWeight: 760, color: "var(--ink)", margin: "8px 0 12px" }}>
                Tính năng (Tiêu cực)
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 20, color: "var(--muted)" }}>
                <span style={{ width: 22, height: 22, borderRadius: "50%", background: "var(--orange)", display: "inline-block" }} />
                <span style={{ width: 22, height: 22, borderRadius: "50%", border: "2.5px dashed #9eaeab", display: "inline-block" }} />
                <strong style={{ color: "var(--ink)" }}>1 / 2</strong>
                <span style={{ fontSize: 17.5 }}>chỉ câu 03 → giữ ở bảng chi tiết</span>
              </div>
            </div>
          ) : (
            <div style={{ borderTop: "1px dashed var(--line)", paddingTop: 22, fontSize: 19, color: "var(--muted)" }}>
              Bước tiếp theo: khi Câu 02 và Câu 03 đi vào hệ thống…
            </div>
          )}

          {showR456 ? (
            <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12, borderTop: "1px solid var(--line)", paddingTop: 14, fontSize: 16.5, color: "var(--muted)" }}>
              <div><strong style={{ color: "var(--orange)" }}>Dịch vụ:</strong> câu 04</div>
              <div><strong style={{ color: "var(--ink)" }}>Thận trọng:</strong> đếm 05</div>
              <div><strong style={{ color: "var(--purple)" }}>MatchGate:</strong> cờ 06</div>
            </div>
          ) : (
            <div style={{ height: 28 }} />
          )}
        </div>
      </div>

      <div className="vt-scope" style={{ fontSize: 17, paddingTop: 10 }}>
        <b>Lưu ý:</b>
        <span>Số hỗ trợ và ngưỡng <MathTex tex="m_{\min} = 2" /> chỉ đếm tần suất trong tập đầu vào, <strong>không</strong> phải tỷ lệ đồng thuận toàn dữ liệu hay bằng chứng chất lượng thực tế.</span>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 15: END-TO-END VALUE (30 PRODUCTS) & 33-ERROR ROOT-CAUSE SANKEY
   - Fixes S15b threshold-boundary spacing collision!
   - Enlarges Sankey, removes redundant right-column repetition & audience
     Appendix references, preserves F05/F06/F12 locks cleanly.
   ============================================================================ */
export function Slide15EndToEndAndErrors({ step }: { step: number }) {
  const rows = EV.endToEnd.spamReference.slice(0, 4);
  const p1p0 = EV.endToEnd.pairedSpam["P1-P0"];
  const p1pr = EV.endToEnd.pairedSpam["P1-P_rand"];
  const e06 = EV.errorAnalysisE06.e2eUnsupportedClaims;
  const matchP0 = EV.endToEnd.matchReference.find((r) => r.policy === "P0");
  const matchP1 = EV.endToEnd.matchReference.find((r) => r.policy === "P1");

  const policyNames: Record<string, string> = {
    P0: "Không lọc",
    P_rand: "Lọc ngẫu nhiên",
    P1: "ReviewGuard (M4)",
    "P*": "Oracle (chuẩn)",
  };

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "0.86fr 1.14fr", gap: 36, flex: 1, alignItems: "stretch" }}>
        {/* Left: Clear 3-Tier Editorial Stack (Hero -> Primary Spam Table -> Subordinated Secondary Match Reference) */}
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "6px solid var(--teal)", padding: "18px 22px" }}>
            <div className="eyebrow" style={{ fontSize: 16.5 }}>30 SP kiểm thử (Train, M4 OOF tách nhóm SP)</div>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14, marginTop: 8 }}>
              <span className="num-display" style={{ fontSize: 64, color: "var(--teal)" }}>13,74% → 4,59%</span>
            </div>
            <div style={{ fontSize: 22.5, fontWeight: 770, color: "var(--ink)", marginTop: 6 }}>
              Giảm 9,15 pp bằng chứng nhiễm spam
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", padding: "12px 16px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <table className="vt-table" style={{ fontSize: 20 }}>
              <thead>
                <tr>
                  <th style={{ fontSize: 16.5, padding: "8px 8px", whiteSpace: "nowrap" }}>Chuẩn spam (85 nhận định)</th>
                  <th className="num" style={{ fontSize: 16.5, padding: "8px 8px" }}>Nhiễm</th>
                  <th className="num" style={{ fontSize: 16.5, padding: "8px 8px" }}>Recall</th>
                  <th className="num" style={{ fontSize: 16.5, padding: "8px 8px" }}>F1</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.policy} className={r.policy === "P1" ? "row-highlight" : undefined}>
                    <td style={{ padding: "13px 8px" }}><strong>{policyNames[r.policy] ?? r.policy}</strong></td>
                    <td className="num" style={{ padding: "13px 8px", fontWeight: 780, color: r.policy === "P1" || r.policy === "P*" ? "var(--teal)" : "var(--orange)" }}>
                      {fmtVi(r.contamination)}
                    </td>
                    <td className="num" style={{ padding: "13px 8px", fontWeight: r.policy === "P_rand" ? 760 : 540, color: r.policy === "P_rand" ? "var(--orange)" : undefined }}>
                      {fmtVi(r.recall)}
                    </td>
                    <td className="num" style={{ padding: "13px 8px", fontWeight: r.policy === "P1" ? 780 : 580 }}>{fmtVi(r.f1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {matchP0 && matchP1 && (
            <div style={{ background: "var(--blue-tint)", borderLeft: "4px solid var(--blue)", padding: "12px 16px", fontSize: 17.5, color: "var(--ink-800)", lineHeight: 1.42 }}>
              <strong style={{ color: "var(--blue)" }}>Chuẩn khớp SP (91 nhận định, 30 SP):</strong>{" "}
              Prec <strong>{fmtVi(matchP0.precision)} → {fmtVi(matchP1.precision)}</strong>, Recall{" "}
              <strong>{fmtVi(matchP0.recall)} → {fmtVi(matchP1.recall)}</strong> (−1,10 pp), F1 <strong>{fmtVi(matchP1.f1)}</strong>.
            </div>
          )}
        </div>

        {/* Right: Enlarged ForestPlot with Eliminated Left Void + Projection-Grade Labels */}
        <div className="vt-rule-v" style={{ paddingLeft: 32, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 17 }}>95% CI bootstrap mô tả (30 SP, không chạy p-value)</div>

          <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
            <ForestPlot
              items={[
                { label: "Nhiễm spam vs Gốc", sublabel: "30 SP, gộp toàn tập", estimate: p1p0.contamination.estimate, lower: p1p0.contamination.lower, upper: p1p0.contamination.upper, color: "#087869", tag: "CI không chứa 0" },
                { label: "Nhiễm spam vs Ngẫu nhiên", sublabel: "30 SP, cùng tỷ lệ lọc", estimate: p1pr.contamination.estimate, lower: p1pr.contamination.lower, upper: p1pr.contamination.upper, color: "#087869", tag: "CI không chứa 0" },
                { label: "Recall vs Ngẫu nhiên", sublabel: "30 SP, chuẩn spam", estimate: p1pr.recall.estimate, lower: p1pr.recall.lower, upper: p1pr.recall.upper, color: "#164f9f", tag: "CI không chứa 0" },
                { label: "Precision ghép cặp", sublabel: "Gộp 29 SP chung (≠ +4,21)", estimate: p1p0.precision.estimate, lower: p1p0.precision.lower, upper: p1p0.precision.upper, color: "#68538e", tag: "CI [0,00; +5,82]" },
              ]}
              minX={-0.16}
              maxX={0.18}
              ticks={[-0.15, -0.1, -0.05, 0, 0.05, 0.1, 0.15]}
              width={816}
              rowHeight={98}
              leftPad={316}
              rightPad={206}
              showGuide
            />
          </div>

          <div className="vt-rule-t" style={{ fontSize: 17.5, color: "var(--muted)", paddingTop: 10 }}>
            Oracle − ReviewGuard = +0,75 pp F1 (95% CI chứa 0; không kết luận tương đương <span style={{ whiteSpace: "nowrap" }}>thống kê).</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.34fr 0.66fr", gap: 42, flex: 1, alignItems: "stretch" }}>
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
        <div className="eyebrow eyebrow--purple" style={{ fontSize: 16 }}>Phân rã 33 lỗi thành 3 nhóm loại trừ nhau (30 SP, chuẩn nhãn spam)</div>

        <svg viewBox="0 0 1010 404" width="100%" style={{ flex: 1 }} role="img" aria-label="Sơ đồ Sankey phân rã 12 nhận định sai và 21 nhận định bị sót thành 3 nhóm loại trừ nhau: 28 chỉ do ReviewInsight I2, 3 phối hợp I2 và M4, 2 chỉ do M4">
          <rect x="0" y="18" width="20" height="106" fill="#b4512a" />
          <text x="32" y="50" fontSize="22" fontWeight="780" fill="#b4512a">12 nhận định sai</text>
          <text x="32" y="78" fontSize="17" fill="#54646c">Trong 76 hiển thị</text>
          <text x="32" y="106" fontSize="16.5" fontWeight="720" fill="#8f351e">{e06.atMMinBoundary}/12 tại biên</text>
          <SvgMath x={142} y={85} width={96} height={28} tex="m_{\min} = 2" fontSize={16.5} color="#8f351e" align="left" />

          <rect x="0" y="172" width="20" height="190" fill="#c9855a" />
          <text x="32" y="252" fontSize="22" fontWeight="780" fill="#8f351e">21 nhận định sót</text>
          <text x="32" y="280" fontSize="17" fill="#54646c">Trong 85 nhận định chuẩn</text>

          <rect x="268" y="18" width="12" height="79" fill="#68538e" />
          <rect x="268" y="97" width="12" height="9" fill="#c9855a" />
          <rect x="268" y="106" width="12" height="18" fill="#b4512a" />

          <rect x="268" y="172" width="12" height="172" fill="#68538e" />
          <rect x="268" y="344" width="12" height="18" fill="#c9855a" />

          <path d="M280 18 C422 18 452 14 584 14 V93 C452 93 422 97 280 97 Z" fill="#68538e" fillOpacity="0.24" />
          <path d="M280 172 C422 172 452 93 584 93 V265 C452 265 422 344 280 344 Z" fill="#68538e" fillOpacity="0.32" />
          <path d="M280 97 C418 97 450 290 584 290 V299 C450 299 418 106 280 106 Z" fill="#c9855a" fillOpacity="0.48" />
          <path d="M280 344 C424 344 454 299 584 299 V317 C454 317 424 362 280 362 Z" fill="#c9855a" fillOpacity="0.46" />
          <path d="M280 106 C408 106 442 350 584 350 V368 C442 368 408 124 280 124 Z" fill="#b4512a" fillOpacity="0.46" />

          <text x="434" y="61" textAnchor="middle" fontSize="18" fontWeight="780" fill="#554276">9 / 12 (75,0%)</text>
          <rect x="292" y="218" width="160" height="30" rx="3" fill="rgba(255,255,255,0.92)" stroke="#c7bbd8" strokeWidth="1" />
          <text x="372" y="239" textAnchor="middle" fontSize="18" fontWeight="780" fill="#554276">
            19 / 21 (90,5%)
          </text>
          <rect x="382" y="286" width="156" height="26" rx="3" fill="rgba(255,255,255,0.95)" stroke="#dfb5a1" strokeWidth="1" />
          <text x="460" y="305" textAnchor="middle" fontSize="15.5" fontWeight="760" fill="#8f351e">1 sai + 2 sót</text>
          <rect x="380" y="352" width="194" height="26" rx="3" fill="rgba(255,255,255,0.95)" stroke="#dfb5a1" strokeWidth="1" />
          <text x="477" y="371" textAnchor="middle" fontSize="15.5" fontWeight="760" fill="#b4512a">2 sai (biên) + 0 sót</text>

          <rect x="584" y="14" width="20" height="251" fill="#68538e" />
          <text x="620" y="114" fontSize="24" fontWeight="800" fill="#554276">28 / 33 ca (84,8%)</text>
          <text x="620" y="146" fontSize="19" fontWeight="740" fill="#172b38">Chỉ do ReviewInsight (I2)</text>
          <text x="620" y="176" fontSize="16.5" fill="#54646c">9 sai (7 biên + 2 sai khía cạnh) + 19 sót</text>

          <rect x="584" y="290" width="20" height="27" fill="#c9855a" />
          <text x="620" y="303" fontSize="19.5" fontWeight="780" fill="#8f351e">3 / 33 ca (9,1%): Phối hợp I2 + M4</text>
          <text x="620" y="328" fontSize="16" fill="#54646c">1 sai + 2 sót đồng thời</text>

          <rect x="584" y="350" width="20" height="18" fill="#b4512a" />
          <text x="620" y="362" fontSize="19.5" fontWeight="780" fill="#b4512a">2 / 33 ca (6,1%): Chỉ do M4</text>
          {/* Fixed spacing gap between '2 sai tại biên' and SvgMath threshold */}
          <text x="620" y="388" fontSize="16" fill="#54646c">2 sai tại biên</text>
          <SvgMath x={720} y={368} width={72} height={26} tex="m_{\min} = 2;" fontSize={16} color="#54646c" align="left" />
          <text x="790" y="388" fontSize="16" fill="#54646c">0 sót riêng</text>
        </svg>

        <div className="vt-panel--pale" style={{ padding: "13px 18px", fontSize: 17, color: "var(--ink)" }}>
          <strong style={{ color: "var(--teal)" }}>Phạm vi độ bao phủ:</strong> 0/21 ca sót do riêng M4, nhưng vẫn có <strong>2/21 ca sót phối hợp I2 + M4</strong> (và −1,10 pp Recall trên chuẩn khớp SP).
        </div>
      </div>

      {/* Concise High-Impact Bottleneck Verdict (No Redundant Number Dumping, No Appendix Pointer) */}
      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 20 }}>
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--purple)", padding: "22px 24px" }}>
          <div className="eyebrow eyebrow--purple">Nút thắt số 1 toàn hệ thống</div>
          <div className="num-display" style={{ fontSize: 78, color: "var(--purple)", marginTop: 8 }}>84,8%</div>
          <div style={{ fontSize: 21, fontWeight: 760, color: "var(--ink)", marginTop: 6, lineHeight: 1.3 }}>
            lỗi báo cáo chỉ xuất phát từ tầng khía cạnh I2
          </div>
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--purple)", padding: "18px 20px", fontSize: 19, lineHeight: 1.46 }}>
          <strong>Hàm ý cải tiến:</strong> mở rộng dữ liệu khía cạnh đa danh mục cho I2 mang lại đòn bẩy lớn hơn nhiều so với tiếp tục tinh chỉnh nhẹ bộ lọc M4.
        </div>

        <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", padding: "16px 20px", fontSize: 18, color: "var(--ink)", lineHeight: 1.46 }}>
          <strong>Biên ngưỡng <MathTex tex="m_{\min} = 2" />:</strong> 9 / 12 nhận định sai xảy ra đúng tại ranh giới 2 đánh giá đồng thuận.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 16: RESEARCH CONCLUSION (F22/F27) & CONNECTED LIMITATIONS ROADMAP (PROTO 5)
   ============================================================================ */
export function Slide16ConclusionAndLimits({ step }: { step: number }) {
  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 28, paddingTop: 6, paddingBottom: 6 }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 36 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "6px solid var(--blue)", padding: "24px 26px" }}>
            <div className="eyebrow eyebrow--blue" style={{ fontSize: 15.5 }}>Lọc spam (Test, n = 3.963)</div>
            <div className="num-display" style={{ fontSize: 88, lineHeight: 1.08, color: "var(--blue)", marginTop: 10, marginBottom: 6 }}>+5,15 pp</div>
            <div style={{ fontSize: 22.5, fontWeight: 780, color: "var(--ink)", marginTop: 6 }}>M4 vượt SVM cân bằng</div>
            <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 6 }}>
              77,18% vs 72,03% (<MathTex tex={String.raw`p_{\text{Holm}} = 0{,}0020`} />).
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "6px solid var(--teal)", padding: "24px 26px" }}>
            <div className="eyebrow" style={{ fontSize: 15.5 }}>Hiệu chỉnh xác suất</div>
            <div className="num-display" style={{ fontSize: 88, lineHeight: 1.08, color: "var(--teal)", marginTop: 10, marginBottom: 6 }}>−68,7%</div>
            <div style={{ fontSize: 22.5, fontWeight: 780, color: "var(--ink)", marginTop: 6 }}>Sai số <MathTex tex="\operatorname{ECE}_{15}" /> trên Test</div>
            <div style={{ fontSize: 18, color: "var(--muted)", marginTop: 6 }}>
              0,0356 → 0,0112 (<MathTex tex="T = 1{,}212" />; <MathTex tex="\arg\max" /> bất biến).
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "6px solid var(--purple)", padding: "24px 26px" }}>
            <div className="eyebrow eyebrow--purple" style={{ fontSize: 15.5 }}>Đầu cuối (30 SP, chuẩn spam)</div>
            <div className="num-display" style={{ fontSize: 88, lineHeight: 1.08, color: "var(--purple)", marginTop: 10, marginBottom: 6 }}>−9,15 pp</div>
            <div style={{ fontSize: 22.5, fontWeight: 780, color: "var(--ink)", marginTop: 6 }}>Giảm bằng chứng nhiễm spam</div>
            <div style={{ fontSize: 17.5, color: "var(--muted)", marginTop: 6, lineHeight: 1.42 }}>
              13,74% → 4,59%; giữ nguyên Recall <strong>75,29%</strong> so với không lọc và hơn lọc ngẫu nhiên <strong>+10,12 pp</strong>.
            </div>
          </div>
        </div>

        <div
          style={{
            background: "var(--white)",
            border: "1.5px solid var(--orange-line)",
            borderLeft: "8px solid var(--orange)",
            padding: "26px 34px",
            display: "grid",
            gridTemplateColumns: "0.96fr 1.04fr",
            gap: 36,
            alignItems: "center",
          }}
        >
          <div>
            <div className="eyebrow eyebrow--orange" style={{ fontSize: 16, marginBottom: 10 }}>
              Trả lời Câu hỏi nghiên cứu trung tâm (RQ1)
            </div>
            <h2 style={{ fontSize: 35, fontWeight: 780, color: "var(--ink)", lineHeight: 1.2 }}>
              Chưa đủ bằng chứng ngữ cảnh cải thiện trên nhóm SP chưa thấy
            </h2>
          </div>
          <div className="vt-rule-v" style={{ paddingLeft: 32, display: "flex", flexDirection: "column", gap: 14, fontSize: 19, color: "var(--ink)", lineHeight: 1.46 }}>
            <div style={{ background: "var(--orange-tint)", padding: "10px 14px", borderLeft: "4px solid var(--orange)" }}>
              <strong style={{ color: "var(--orange)" }}>Bằng chứng RQ1 (Train Group CV: 1.637 nhóm SP, bootstrap 2 seed):</strong>{" "}
              <strong style={{ color: "var(--ink)" }}>+0,30 pp</strong> (<MathTex tex="p = 0{,}673" />;{" "}
              <MathTex tex={String.raw`95\%\text{ CI } [-1{,}08;\; +1{,}71]`} />).
            </div>
            <div style={{ background: "var(--blue-tint)", padding: "10px 14px", borderLeft: "4px solid var(--blue)" }}>
              <strong style={{ color: "var(--blue)" }}>Cổng thăng hạng 3 seed (trước khi mở Test):</strong>{" "}
              M5 trượt 3 ngưỡng đăng ký trước (Row +0,38; Group −0,93; SPAM-2 −3,31 pp) nên <span style={{ whiteSpace: "nowrap" }}>chốt <strong>M4</strong>.</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Prototype 5 Winner - Connected Limitations -> Upgrade Roadmap (Zero U+00B7 / U+2014)
  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.06fr 78px 0.94fr", flex: 1, alignItems: "stretch", paddingTop: 6, paddingBottom: 6 }}>
      {/* Left: 3 Quantified Limitations */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
        <div className="eyebrow eyebrow--orange" style={{ fontSize: 17.5, borderBottom: "3.5px solid var(--orange)", paddingBottom: 10 }}>
          Ba giới hạn đã đo đạc
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "6px solid var(--purple)", padding: "20px 24px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
            <span style={{ fontSize: 22, fontWeight: 780, color: "var(--ink)" }}>01 / Chuyển miền khía cạnh (I2)</span>
            <span className="num-display" style={{ fontSize: 30, color: "var(--purple)", whiteSpace: "nowrap" }}>28 / 33 lỗi</span>
          </div>
          <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 8, lineHeight: 1.42 }}>
            Recall giảm 81,62% → 56,65% ngoài miền điện thoại; nút thắt lớn nhất của báo cáo đầu cuối.
          </div>
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "6px solid var(--orange)", padding: "20px 24px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
            <span style={{ fontSize: 22, fontWeight: 780, color: "var(--ink)" }}>02 / Nhạy mất dấu &amp; câu ngắn</span>
            <span className="num-display" style={{ fontSize: 30, color: "var(--orange)", whiteSpace: "nowrap" }}>−32,31 pp</span>
          </div>
          <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 8, lineHeight: 1.42 }}>
            Xóa toàn bộ dấu tiếng Việt làm M4 tụt mạnh; câu ≤ 5 từ trên Live 2026 chỉ đạt Accuracy 44,8%.
          </div>
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "6px solid var(--blue)", padding: "20px 24px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
            <span style={{ fontSize: 22, fontWeight: 780, color: "var(--ink)" }}>03 / Phạm vi thử nghiệm ngữ cảnh</span>
            <span className="num-display" style={{ fontSize: 26, color: "var(--blue)", whiteSpace: "nowrap" }}>GPU 8 GiB</span>
          </div>
          <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 8, lineHeight: 1.42 }}>
            M5 đóng băng bộ mã hóa mô tả; biến thể mở khóa đồng thời hai encoder chưa được kiểm chứng.
          </div>
        </div>
      </div>

      {/* Middle: Explicit Causal Link Connectors */}
      <svg viewBox="0 0 78 520" width="78" height="100%" aria-hidden="true">
        <defs>
          <marker id="v16Purp" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#68538e" /></marker>
          <marker id="v16Blue" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#164f9f" /></marker>
        </defs>
        <path d="M2 108 C38 108 38 148 70 148" fill="none" stroke="#68538e" strokeWidth="3.4" markerEnd="url(#v16Purp)" />
        <path d="M2 278 C38 278 38 358 70 358" fill="none" stroke="#164f9f" strokeWidth="3.2" markerEnd="url(#v16Blue)" />
        <path d="M2 438 C38 438 38 424 70 424" fill="none" stroke="#164f9f" strokeWidth="3" strokeDasharray="6 4" markerEnd="url(#v16Blue)" />
      </svg>

      {/* Right: 2 Evidence-Backed Upgrade Tracks */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 20 }}>
        <div className="eyebrow" style={{ fontSize: 17.5, borderBottom: "3.5px solid var(--teal)", paddingBottom: 10 }}>
          Hai ưu tiên cải tiến có căn cứ
        </div>

        <div style={{ background: "var(--purple-tint)", border: "2px solid var(--purple)", padding: "28px 30px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 12 }}>
          <div className="eyebrow eyebrow--purple" style={{ fontSize: 15 }}>Ưu tiên 1 / Giải quyết 84,8% lỗi báo cáo</div>
          <div style={{ fontSize: 28, fontWeight: 800, color: "var(--ink)", lineHeight: 1.2 }}>
            Dữ liệu khía cạnh đa danh mục cho I2
          </div>
          <div style={{ fontSize: 19.5, color: "var(--ink)", lineHeight: 1.48 }}>
            Bổ sung nhãn ngoài miền điện thoại để phục hồi Recall và lớp hiếm Bộ nhớ, rồi kiểm chứng lại toàn chuỗi đầu cuối.
          </div>
        </div>

        <div style={{ background: "var(--blue-tint)", border: "2px solid var(--blue)", padding: "28px 30px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: 12 }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 15 }}>Ưu tiên 2 / Gia cố bộ lọc &amp; mở rộng RQ1</div>
          <div style={{ fontSize: 28, fontWeight: 800, color: "var(--ink)", lineHeight: 1.2 }}>
            Tăng cường không dấu &amp; thử M5 mở khóa
          </div>
          <div style={{ fontSize: 19.5, color: "var(--ink)", lineHeight: 1.48 }}>
            Gia cố M4 trước văn bản không dấu và câu ngắn, đồng thời kiểm chứng tinh chỉnh đồng thời hai bộ mã hóa trên Group CV.
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 17: MINIMAL LIVE DEMO TRANSITION (REFINED EDITORIAL VISUAL MOTIF)
   Echoes Slide 01's warm architectural paper craft (zero buttons, zero checklists).
   ============================================================================ */
export function Slide17DemoTransition() {
  return (
    <div style={{ position: "relative", display: "grid", gridTemplateColumns: "1.08fr 0.92fr", gap: 44, alignItems: "center", flex: 1 }}>
      <div style={{ marginTop: -24 }}>
        <div className="eyebrow" style={{ fontSize: 19, marginBottom: 22 }}>Hệ thống VietTrust</div>
        <h1
          style={{
            fontSize: 94,
            lineHeight: 1.06,
            letterSpacing: "-3.6px",
            fontWeight: 780,
            color: "var(--ink)",
            whiteSpace: "nowrap",
          }}
        >
          Demo trực tiếp
        </h1>
        <p style={{ fontSize: 32, lineHeight: 1.38, color: "var(--muted)", marginTop: 26, fontWeight: 480, maxWidth: 660 }}>
          Từ đánh giá đầu vào đến báo cáo có <span style={{ whiteSpace: "nowrap" }}>bằng chứng.</span>
        </p>
      </div>

      {/* Refined Editorial Vector Motif Echoing S01's Warm Dot-Grid Craft */}
      <div style={{ height: 530, display: "flex", alignItems: "center", justifyContent: "flex-end" }}>
        <svg viewBox="0 0 580 520" width="100%" height="100%" aria-hidden="true">
          <defs>
            <pattern id="v17DotGrid" width="26" height="26" patternUnits="userSpaceOnUse">
              <circle cx="1.5" cy="1.5" r="1.2" fill="#b4cac6" />
            </pattern>
          </defs>
          <rect x="20" y="20" width="540" height="480" fill="#e8efea" />
          <rect x="20" y="20" width="540" height="480" fill="url(#v17DotGrid)" opacity="0.72" />
          <circle cx="330" cy="260" r="174" fill="none" stroke="#a9c5bf" strokeWidth="1.5" />
          <circle cx="330" cy="260" r="134" fill="none" stroke="#b3cfc7" strokeWidth="1.5" strokeDasharray="3 9" />

          {/* Left: Abstracted Review Input Stream */}
          <g transform="translate(56 88)">
            <rect width="206" height="84" fill="#d3ded9" transform="translate(5 6)" />
            <rect width="206" height="84" fill="#ffffff" stroke="#c5d5d0" strokeWidth="1.3" />
            <rect width="6" height="84" fill="#087869" />
            <rect x="22" y="22" width="118" height="12" fill="#deeee5" />
            <rect x="22" y="44" width="154" height="8" fill="#172b38" opacity="0.72" />
            <rect x="22" y="60" width="102" height="8" fill="#8d9ea6" opacity="0.6" />
          </g>

          <g transform="translate(46 214)">
            <rect width="196" height="76" fill="#d3ded9" transform="translate(5 6)" />
            <rect width="196" height="76" fill="#ffffff" stroke="#dfb5a1" strokeWidth="1.3" />
            <rect width="6" height="76" fill="#b4512a" />
            <rect x="22" y="22" width="134" height="8" fill="#b4512a" opacity="0.65" />
            <rect x="22" y="42" width="94" height="8" fill="#d8a58c" />
          </g>

          <g transform="translate(64 334)">
            <rect width="202" height="84" fill="#d3ded9" transform="translate(5 6)" />
            <rect width="202" height="84" fill="#ffffff" stroke="#c5d5d0" strokeWidth="1.3" />
            <rect width="6" height="84" fill="#164f9f" />
            <rect x="22" y="22" width="128" height="12" fill="#dfe9f6" />
            <rect x="22" y="44" width="146" height="8" fill="#172b38" opacity="0.72" />
            <rect x="22" y="60" width="88" height="8" fill="#8d9ea6" opacity="0.6" />
          </g>

          {/* Clean Calibration / Aggregation Curves */}
          <path className="vt-path-draw" pathLength={1} d="M262 130 C308 130 296 220 342 220 M266 376 C312 376 300 298 342 298" fill="none" stroke="#087869" strokeWidth="3.2" />
          <path d="M242 252 H292" stroke="#b4512a" strokeWidth="2.4" strokeDasharray="5 6" />
          <circle cx="296" cy="252" r="5.5" fill="#b4512a" />

          {/* Right: Structured Live Evidence Card */}
          <g transform="translate(342 132)">
            <rect width="184" height="254" fill="#9dbbb0" transform="translate(6 8)" />
            <rect width="184" height="254" fill="#ffffff" stroke="#91b5a9" strokeWidth="1.8" />
            <rect width="184" height="10" fill="#087869" />
            <rect x="22" y="34" width="84" height="10" fill="#087869" opacity="0.35" />
            <rect x="22" y="60" width="136" height="18" fill="#087869" />
            <rect x="22" y="96" width="140" height="8" fill="#cdd7d7" />
            <rect x="22" y="116" width="112" height="8" fill="#cdd7d7" />
            <line x1="22" y1="148" x2="162" y2="148" stroke="#cdd7d7" strokeWidth="1.2" />
            <circle cx="34" cy="176" r="7" fill="#087869" />
            <circle cx="56" cy="176" r="7" fill="#087869" />
            <rect x="74" y="171" width="76" height="10" fill="#172b38" opacity="0.65" />
            <rect x="22" y="204" width="140" height="26" fill="#e5eeed" stroke="#a9c5bf" />
          </g>
        </svg>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 18: STANDALONE THANK YOU & Q&A (DISPLAYED AFTER MINH'S LIVE DEMO)
   ============================================================================ */
export function Slide18ThankYouQA() {
  return (
    <div style={{ position: "relative", display: "flex", flexDirection: "column", justifyContent: "center", flex: 1 }}>
      <div style={{ position: "relative", zIndex: 1, marginTop: -44 }}>
        <div className="eyebrow" style={{ fontSize: 19, marginBottom: 24 }}>Thảo luận &amp; phản biện</div>
        <h1
          style={{
            fontSize: 126,
            lineHeight: 1.08,
            letterSpacing: "-6px",
            fontWeight: 780,
            color: "var(--ink)",
          }}
        >
          Xin cảm ơn!
        </h1>
        <p style={{ fontSize: 44, color: "var(--teal)", fontWeight: 680, marginTop: 18, letterSpacing: "-0.8px" }}>
          Q&amp;A
        </p>
      </div>

      <svg
        viewBox="0 0 510 510"
        style={{ position: "absolute", right: 0, top: "50%", transform: "translateY(-54%)", width: 490, height: 490, zIndex: 0 }}
        aria-hidden="true"
      >
        <rect x="18" y="18" width="474" height="474" fill="#e4ebe4" />
        <path d="M75 75 H260 V260 H75 Z" fill="#164f9f" />
        <path d="M260 260 H445 V445 H260 Z" fill="#087869" />
        <path d="M260 75 A185 185 0 0 1 445 260 H260 Z" fill="#b9d0c5" />
        <path d="M75 260 A185 185 0 0 0 260 445 V260 Z" fill="#c9d8e1" />
        <path d="M115 167 L155 207 L220 132" fill="none" stroke="#f7f6f2" strokeWidth="12" strokeLinecap="square" />
        <path d="M310 313 H398 M310 344 H398 M310 375 H369" stroke="#e9f4ed" strokeWidth="8" />
      </svg>

      <div style={{ position: "absolute", left: 0, bottom: 16, fontSize: 23, lineHeight: 1.5, color: "var(--ink)" }}>
        <strong style={{ fontWeight: 740 }}>Thái Quang Huy &amp; Nguyễn Văn Minh</strong>
        <div style={{ fontSize: 20, color: "var(--muted)" }}>GVHD: TS. Bùi Tiến Lên</div>
      </div>
    </div>
  );
}
