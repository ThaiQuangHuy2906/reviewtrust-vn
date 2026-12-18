import { useState } from "react";
import { ForestPlot, ReliabilityDiagram } from "../components/Charts";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";

const fmtVi = (v: number, digits = 2) => `${(v * 100).toFixed(digits).replace(".", ",")}%`;
const fmtDec = (v: number, digits = 4) => v.toFixed(digits).replace(".", ",");

/* ============================================================================
   SLIDE 12: RELIABILITY CALIBRATION, NOISE ROBUSTNESS & LIVE 2026 WATERFALL
   ============================================================================ */
export function Slide12ReliabilityAndLive({ step }: { step: number }) {
  const [diagMode, setDiagMode] = useState<"top" | "binary">("top");
  const calTest = EV.reviewguard.calibration.testHeldOut.M4;
  const m4 = EV.reviewguard.m4Test;

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 42, height: "100%", alignItems: "center" }}>
        {/* Left: Shaded Reliability Diagram */}
        <div className="stage-canvas" style={{ padding: "24px 28px", gap: 12, background: "#ffffff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
            <p className="editorial-kicker editorial-kicker--emerald">BIỂU ĐỒ ĐỘ TIN CẬY TRÊN TẬP KIỂM TRA (3.963 MẪU)</p>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className={`btn-chip${diagMode === "top" ? " is-active" : ""}`} style={{ padding: "6px 13px", fontSize: 14.5 }} onClick={() => setDiagMode("top")}>
                Lớp cao nhất
              </button>
              <button type="button" className={`btn-chip${diagMode === "binary" ? " is-active" : ""}`} style={{ padding: "6px 13px", fontSize: 14.5 }} onClick={() => setDiagMode("binary")}>
                Xác suất P(spam)
              </button>
            </div>
          </div>

          <ReliabilityDiagram
            rawBins={diagMode === "top" ? calTest.raw.topClass : calTest.raw.anySpamQ}
            calBins={diagMode === "top" ? calTest.calibrated.topClass : calTest.calibrated.anySpamQ}
            rawEce={diagMode === "top" ? m4.rawProbMetrics.ece15_top : m4.rawProbMetrics.ece15_q}
            calEce={diagMode === "top" ? m4.calProbMetrics.ece15_top : m4.calProbMetrics.ece15_q}
            title={diagMode === "top" ? "Hiệu chỉnh xác suất lớp dự đoán cao nhất (T = 1,212)" : "Hiệu chỉnh tổng xác suất spam q = 1 − p_NO"}
            yLabel={diagMode === "top" ? "Độ chính xác thực đo" : "Tỷ lệ spam thực tế"}
          />
        </div>

        {/* Right: Monumental Proportional −68,7% Callout + Hairline Table */}
        <div className="editorial-col" style={{ gap: 26 }}>
          <div>
            <p className="editorial-kicker editorial-kicker--emerald">HIỆU QUẢ CỦA TEMPERATURE SCALING</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 16, marginTop: 10 }}>
              <span className="num-display" style={{ fontSize: 78, color: "var(--emerald-600)" }}>−68,7%</span>
              <span style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 700, color: "var(--ink-900)" }}>sai số ECE</span>
            </div>
            <p className="editorial-sub" style={{ marginTop: 8, fontSize: 18 }}>
              Đường xác suất sau hiệu chỉnh bám sát đường lý tưởng trên toàn bộ dải độ tự tin.
            </p>
          </div>

          <table className="vt-table vt-table--compact">
            <thead>
              <tr>
                <th>Chỉ số xác suất (Test)</th>
                <th className="num">Trước</th>
                <th className="num">Sau (T = 1,212)</th>
              </tr>
            </thead>
            <tbody>
              <tr className="row-highlight">
                <td>ECE-15 (lớp cao nhất)</td>
                <td className="num">{fmtDec(m4.rawProbMetrics.ece15_top)}</td>
                <td className="num" style={{ color: "var(--emerald-700)", fontWeight: 800 }}>{fmtDec(m4.calProbMetrics.ece15_top)}</td>
              </tr>
              <tr>
                <td>ECE-15 cho P(spam)</td>
                <td className="num">{fmtDec(m4.rawProbMetrics.ece15_q)}</td>
                <td className="num" style={{ color: "var(--emerald-700)", fontWeight: 800 }}>{fmtDec(m4.calProbMetrics.ece15_q)}</td>
              </tr>
              <tr>
                <td>Negative Log-Likelihood</td>
                <td className="num">{fmtDec(m4.rawProbMetrics.multiclass_nll)}</td>
                <td className="num" style={{ color: "var(--emerald-700)", fontWeight: 800 }}>{fmtDec(m4.calProbMetrics.multiclass_nll)}</td>
              </tr>
            </tbody>
          </table>

          <div className="callout-strip callout-strip--emerald" style={{ fontSize: 17.5, lineHeight: 1.48 }}>
            <strong>Tính chất toán học &amp; phạm vi:</strong> Chia logit cho T &gt; 0 là phép biến đổi đơn điệu nên giữ nguyên argmax (Macro-F1 77,18%). Lưu ý: ECE-15/NLL là chất lượng hiệu chỉnh <strong>cấp tập dữ liệu</strong>, không bảo đảm độ chính xác cho từng dự đoán đơn lẻ và có thể suy giảm khi dịch chuyển miền.
          </div>
        </div>
      </div>
    );
  }

  // Step 1: 4 Noise Perturbations + Bespoke Waterfall Decomposition SVG for Tiki Live 2026
  const rob = EV.reviewguard.robustness;
  const labelsNoise: Record<string, string> = {
    no_diacritics: "Xóa toàn bộ dấu tiếng Việt",
    teencode: "Thay 25 cụm teencode phổ biến",
    spacing_punctuation: "Lỗi dấu câu và khoảng trắng",
    repeated_characters: "Kéo dài ký tự cảm xúc (đẹpppp)",
  };
  const rq3c = EV.reviewguard.rq3c;

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "0.98fr 1.02fr", gap: 38, height: "100%", alignItems: "stretch" }}>
      {/* Left: Noise Stress Bars with Inline ViSoBERT Comparison Marker */}
      <div className="stage-canvas" style={{ padding: "28px 32px", justifyContent: "flex-start", gap: 28, background: "#ffffff" }}>
        <div>
          <p className="editorial-kicker editorial-kicker--rose">KIỂM ĐỊNH ĐỘ VỮNG TRƯỚC 4 DẠNG NHIỄU TIẾNG VIỆT (M4)</p>
          <h2 className="editorial-heading" style={{ fontSize: 29, marginTop: 8 }}>Mất dấu tiếng Việt là điểm yếu lớn nhất</h2>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 28, marginTop: 8 }}>
          {rob.map((r) => {
            const delta = r.models.M4.delta * 100;
            const severe = Math.abs(delta) > 10;
            const isNoDia = r.perturbation === "no_diacritics";
            const visoDelta = r.models["M4-V"] ? Math.abs(r.models["M4-V"].delta * 100) : null;
            return (
              <div key={r.perturbation}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                  <span style={{ fontSize: 18.5, fontWeight: 600, color: "var(--ink-900)" }}>{labelsNoise[r.perturbation] ?? r.labelVi}</span>
                  <span className="num-display" style={{ fontSize: 23, color: severe ? "var(--rose-600)" : "var(--ink-700)" }}>
                    {delta >= 0 ? `+${delta.toFixed(2).replace(".", ",")}` : `−${Math.abs(delta).toFixed(2).replace(".", ",")}`} pp
                  </span>
                </div>
                <div style={{ position: "relative", height: 22, borderRadius: 8, background: "#eef2f7" }}>
                  <div
                    className="bar-grow"
                    style={{
                      width: `${Math.min(100, Math.max(3, (Math.abs(delta) / 36) * 100))}%`,
                      height: "100%",
                      borderRadius: 8,
                      background: severe ? "linear-gradient(90deg, #f43f5e, #b3123a)" : "var(--amber-500)",
                    }}
                  />
                  {isNoDia && visoDelta !== null && (
                    <div
                      title="ViSoBERT chịu tốt hơn ở −22,11 pp"
                      style={{
                        position: "absolute",
                        left: `${(visoDelta / 36) * 100}%`,
                        top: -5,
                        bottom: -5,
                        borderLeft: "3px solid #1b4fd8",
                      }}
                    >
                      <span style={{ position: "absolute", top: -22, left: -34, fontSize: 12.5, fontWeight: 700, color: "#1540b8", whiteSpace: "nowrap" }}>
                        ViSoBERT −22,1 pp
                      </span>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <p className="editorial-sub" style={{ marginTop: "auto", fontSize: 17, paddingTop: 12, borderTop: "1px solid var(--slate-line)" }}>
          Teencode và lỗi dấu câu chỉ ảnh hưởng khoảng 1 pp; văn bản không dấu là ưu tiên số 1 cho tăng cường dữ liệu.
        </p>
      </div>

      {/* Right: Honest 4-Dataset Descriptive Comparison for Tiki Live 2026 (VT-04: NO misleading waterfall or causal split) */}
      <div className="stage-canvas stage-canvas--tinted" style={{ padding: "24px 28px", justifyContent: "space-between", gap: 16 }}>
        <div>
          <p className="editorial-kicker editorial-kicker--amber">CHẨN ĐOÁN MÔ TẢ TIKI LIVE 2026 (KHÔNG PHẢI PHÂN RÃ NHÂN QUẢ)</p>
          <h2 className="editorial-heading" style={{ fontSize: 27, marginTop: 6 }}>Bốn mốc dữ liệu khác nhau và các yếu tố đi kèm</h2>
        </div>

        <svg viewBox="0 0 780 340" width="100%" role="img" aria-label="So sánh mô tả 4 mốc Macro-F1: Test 2021, Anchor nhãn corpus, Anchor nhãn nhóm và Tiki Live 2026">
          {[0, 0.2, 0.4, 0.6, 0.8].map((t) => {
            const y = 266 - (t / 0.88) * 224;
            return (
              <g key={t}>
                <line x1="56" x2="764" y1={y} y2={y} stroke="#e2e8f0" strokeWidth="1.2" />
                <text x="48" y={y + 5} textAnchor="end" fontSize="14.5" fill="#4c5f79">{`${(t * 100).toFixed(0)}%`}</text>
              </g>
            );
          })}
          {(() => {
            const sy = (v: number) => 266 - (v / 0.88) * 224;
            const bars = [
              { x: 78, val: rq3c.aTest.macroF1, pct: "77,18%", t1: "a. Test 2021", t2: "3.963 mẫu", c: "#1b4fd8" },
              { x: 256, val: rq3c.bAnchorCorpus.macroF1, pct: "76,45%", t1: "b. Anchor (corpus)", t2: "167 mẫu OOF", c: "#3b71f6" },
              { x: 434, val: rq3c.cAnchorTeam.macroF1, pct: "56,69%", t1: "c. Anchor (nhóm)", t2: "Cùng 167 mẫu", c: "#d97706" },
              { x: 612, val: rq3c.dLiveV1.macroF1, pct: "37,63%", t1: "d. Live Tiki 2026", t2: "178 mẫu, 16 SP", c: "#d91c48" },
            ];
            return (
              <g>
                {bars.map((b) => {
                  const y = sy(b.val);
                  return (
                    <g key={b.t1}>
                      <rect x={b.x} y={y} width="112" height={266 - y} rx="9" fill={b.c} />
                      <text x={b.x + 56} y={y - 10} textAnchor="middle" fontFamily="var(--font-display)" fontSize="19.5" fontWeight="800" fill={b.c}>{b.pct}</text>
                      <text x={b.x + 56} y="292" textAnchor="middle" fontSize="14.5" fontWeight="700" fill="#0c172a">{b.t1}</text>
                      <text x={b.x + 56} y="313" textAnchor="middle" fontSize="13.5" fill="#4c5f79">{b.t2}</text>
                    </g>
                  );
                })}
                {/* Bracketed descriptive deltas between distinct comparisons */}
                <path d="M 312 36 H 490" fill="none" stroke="#b45309" strokeWidth="2.2" />
                <line x1="312" y1="36" x2="312" y2="52" stroke="#b45309" strokeWidth="2.2" />
                <line x1="490" y1="36" x2="490" y2="52" stroke="#b45309" strokeWidth="2.2" />
                <rect x="336" y="10" width="130" height="24" rx="6" fill="#fffbeb" stroke="#fcd34d" />
                <text x="401" y="27" textAnchor="middle" fontSize="14" fontWeight="800" fill="#b45309">c − b: −19,76 pp</text>

                <path d="M 490 74 H 668" fill="none" stroke="#b3123a" strokeWidth="2.2" />
                <line x1="490" y1="74" x2="490" y2="88" stroke="#b3123a" strokeWidth="2.2" />
                <line x1="668" y1="74" x2="668" y2="96" stroke="#b3123a" strokeWidth="2.2" />
                <rect x="514" y="48" width="130" height="24" rx="6" fill="#fff1f3" stroke="#fda4af" />
                <text x="579" y="65" textAnchor="middle" fontSize="14" fontWeight="800" fill="#b3123a">d − c: −19,06 pp</text>
              </g>
            );
          })()}
        </svg>

        <div className="callout-strip callout-strip--amber" style={{ fontSize: 16, lineHeight: 1.45 }}>
          <strong>Yếu tố quan sát &amp; giới hạn:</strong> (1) Trên 125/167 mẫu Anchor đồng thuận nhãn, M4 đạt accuracy <strong>94,4%</strong>; 37/42 bất đồng là câu ngắn kèm đệm nhận xu. (2) Live 2026 có tỷ lệ câu ≤ 5 từ cao (67/178, acc 44,8%, 35/49 lỗi NO-SPAM → SPAM-3), <strong>0 mẫu SPAM-1</strong>, chỉ 1 sàn Tiki và κ nội bộ thấp (<strong>0,236</strong>) nên chỉ dùng mô tả, không kết luận tỷ trọng nhân quả.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 13: REVIEWINSIGHT DOMAIN TRANSFER & MATCHGATE DECISION TREE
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
    { id: "I2", label: "PhoBERT đa nhãn (I2, triển khai)", highlight: true },
    { id: "I1", label: "TF-IDF tuyến tính (I1)", highlight: false },
    { id: "I0", label: "Luật từ điển thủ công (I0)", highlight: false },
    { id: "IB", label: "Đoán cặp phổ biến nhất (IB)", highlight: false },
  ];

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", gap: 18, height: "100%" }}>
        {/* Mechanism First Strip (Role -> Mechanism -> Metrics) */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
          <div style={{ padding: "12px 18px", borderRadius: 13, background: "var(--violet-bg)", border: "1.5px solid var(--violet-border)" }}>
            <div style={{ fontSize: 13, fontWeight: 800, color: "var(--violet-700)", letterSpacing: "0.06em" }}>1. VAI TRÒ REVIEWINSIGHT (I2)</div>
            <div style={{ fontSize: 16.5, fontWeight: 600, color: "var(--ink-900)", marginTop: 4 }}>Chỉ chạy trên đánh giá nhóm Sản phẩm &amp; Dịch vụ để trích cặp khía cạnh × sắc thái.</div>
          </div>
          <div style={{ padding: "12px 18px", borderRadius: 13, background: "#ffffff", border: "1.5px solid var(--slate-border)" }}>
            <div style={{ fontSize: 13, fontWeight: 800, color: "var(--blue-700)", letterSpacing: "0.06em" }}>2. CƠ CHẾ DỰ ĐOÁN 30 CẶP</div>
            <div style={{ fontSize: 16.5, fontWeight: 600, color: "var(--ink-900)", marginTop: 4 }}>PhoBERT-base đa nhãn (10 khía cạnh × 3 cực, ngưỡng sigmoid 0,50) huấn luyện trên UIT-ViSD4SA.</div>
          </div>
          <div style={{ padding: "12px 18px", borderRadius: 13, background: "var(--emerald-bg)", border: "1.5px solid var(--emerald-border)" }}>
            <div style={{ fontSize: 13, fontWeight: 800, color: "var(--emerald-700)", letterSpacing: "0.06em" }}>3. TRÍCH MỆNH ĐỀ BẰNG CHỨNG</div>
            <div style={{ fontSize: 16.5, fontWeight: 600, color: "var(--ink-900)", marginTop: 4 }}>Chấm logit gốc từng mệnh đề con (D-113) để chọn đúng câu trích dẫn (đạt 90,43% trên sàn TMĐT).</div>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 38, flex: 1, alignItems: "stretch" }}>
          {/* Left: Unboxed Paired Bar Comparison directly on canvas */}
          <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 26, padding: "4px 0" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 10, borderBottom: "1px solid var(--slate-line)" }}>
              <p className="editorial-kicker editorial-kicker--violet">SO SÁNH PAIR MICRO-F1 (30 CẶP)</p>
              <div style={{ display: "flex", gap: 18, fontSize: 15.5, fontWeight: 700 }}>
                <span style={{ color: "var(--violet-700)" }}>■ Điện thoại UIT (2.225)</span>
                <span style={{ color: "var(--emerald-700)" }}>■ Sàn TMĐT Eval (214)</span>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 24, flex: 1, justifyContent: "space-evenly" }}>
              {models.map((m) => {
                const u = uitMap.get(m.id)?.pairMicroF1 ?? 0;
                const e = evalMap.get(m.id)?.pairMicroF1 ?? 0;
                return (
                  <div key={m.id}>
                    <div style={{ fontFamily: "var(--font-display)", fontSize: 19.5, fontWeight: m.highlight ? 800 : 600, color: m.highlight ? "var(--ink-950)" : "var(--ink-700)", marginBottom: 7 }}>
                      {m.label}
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                      <div style={{ display: "grid", gridTemplateColumns: "1fr 94px", gap: 14, alignItems: "center" }}>
                        <div style={{ height: m.highlight ? 21 : 16, borderRadius: 7, background: "#e8eef6", overflow: "hidden" }}>
                          <div className="bar-grow" style={{ width: `${(u / 0.92) * 100}%`, height: "100%", borderRadius: 7, background: m.highlight ? "var(--violet-600)" : "#a78bfa" }} />
                        </div>
                        <span className="num-display" style={{ textAlign: "right", fontSize: m.highlight ? 22 : 18.5, color: "var(--violet-700)" }}>{fmtVi(u)}</span>
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "1fr 94px", gap: 14, alignItems: "center" }}>
                        <div style={{ height: m.highlight ? 21 : 16, borderRadius: 7, background: "#e8eef6", overflow: "hidden" }}>
                          <div className="bar-grow" style={{ width: `${(e / 0.92) * 100}%`, height: "100%", borderRadius: 7, background: m.highlight ? "var(--emerald-600)" : "#34d399" }} />
                        </div>
                        <span className="num-display" style={{ textAlign: "right", fontSize: m.highlight ? 22 : 18.5, color: "var(--emerald-700)" }}>{fmtVi(e)}</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right: Soft Diagnostic Panel for Precision vs Recall */}
          <div className="stage-canvas stage-canvas--tinted" style={{ justifyContent: "space-between", gap: 16, padding: "22px 26px" }}>
            <div>
              <p className="editorial-kicker editorial-kicker--amber">CHẨN ĐOÁN CHUYỂN MIỀN CỦA I2</p>
              <h2 className="editorial-heading" style={{ fontSize: 28, marginTop: 6 }}>Precision giữ vững, Recall sụt ngoài điện thoại</h2>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div style={{ padding: "15px 18px", borderRadius: 13, background: "#ffffff", border: "1.5px solid var(--emerald-border)", borderLeft: "5px solid var(--emerald-600)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <span style={{ fontSize: 14, fontWeight: 700, color: "var(--emerald-700)", textTransform: "uppercase" }}>Precision (Độ chính xác)</span>
                  <span className="pill pill-emerald" style={{ fontSize: 13.5 }}>Giữ ổn định</span>
                </div>
                <div className="num-display" style={{ fontSize: 34, color: "var(--emerald-700)", marginTop: 6 }}>
                  {fmtVi(bd.uitPrecision, 1)} → {fmtVi(bd.evalPrimaryPrecision, 1)}
                </div>
                <div style={{ fontSize: 16, color: "var(--ink-700)", marginTop: 4 }}>Khi I2 báo một khía cạnh, đa số nhận định đều đúng.</div>
              </div>

              <div style={{ padding: "15px 18px", borderRadius: 13, background: "#ffffff", border: "1.5px solid var(--rose-border)", borderLeft: "5px solid var(--rose-600)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <span style={{ fontSize: 14, fontWeight: 700, color: "var(--rose-700)", textTransform: "uppercase" }}>Recall (Độ bao phủ)</span>
                  <span className="pill pill-rose" style={{ fontSize: 13.5 }}>−25,0 pp</span>
                </div>
                <div className="num-display" style={{ fontSize: 34, color: "var(--rose-600)", marginTop: 6 }}>
                  {fmtVi(bd.uitRecall, 1)} → {fmtVi(bd.evalPrimaryRecall, 1)}
                </div>
                <div style={{ fontSize: 16, color: "var(--ink-700)", marginTop: 4 }}>Thiếu từ vựng cho tính năng, lưu trữ trên SSD, router, phụ kiện.</div>
              </div>
            </div>

            <div style={{ fontSize: 16, color: "var(--ink-700)", lineHeight: 1.44, borderTop: "1px solid var(--slate-line)", paddingTop: 12 }}>
              <strong>Bảo vệ người dùng:</strong> Dịch vụ (85,6%) và Giá cả (75,0%) giữ vững; giao diện tự bật cảnh báo khi sản phẩm nằm ngoài danh mục đã kiểm định.
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: MatchGate Deterministic Decision Flow SVG + 3 Editorial KPI Rows
  const mg = EV.matchgate;
  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.06fr 0.94fr", gap: 42, height: "100%", alignItems: "center" }}>
      <div className="stage-canvas" style={{ padding: "26px 30px", gap: 18, background: "#ffffff" }}>
        <div>
          <p className="editorial-kicker editorial-kicker--amber">MATCHGATE: KIỂM TRA KHỚP LOẠI SẢN PHẨM (LUẬT TẤT ĐỊNH)</p>
          <h2 className="editorial-heading" style={{ fontSize: 30, marginTop: 8 }}>Tách biệt hoàn toàn với bộ lọc spam</h2>
        </div>

        <svg viewBox="0 0 800 390" width="100%" role="img" aria-label="Quy trình 3 bước tất định của MatchGate">
          <defs>
            <marker id="arMG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
              <path d="M0 1 L10 5 L0 9 Z" fill="#d97706" />
            </marker>
          </defs>
          {[
            {
              y: 12,
              n: "01",
              title: "Nhận diện loại sản phẩm mục tiêu",
              l1: "Từ tên và mô tả sản phẩm (tự loại bỏ cụm quà tặng kèm",
              l2: "để tránh nhận nhầm ốp lưng thay vì điện thoại).",
              fill: "#ffffff",
              stroke: "#cbd5e1",
            },
            {
              y: 142,
              n: "02",
              title: "Kiểm tra mâu thuẫn không tương thích",
              l1: "Bắt tên loại sản phẩm khác (máy in trên trang điện thoại)",
              l2: "hoặc khía cạnh bất khả thi (màn hình 4K trên tai nghe).",
              fill: "#fffbeb",
              stroke: "#fcd34d",
            },
            {
              y: 272,
              n: "03",
              title: "Hiển thị cờ tham khảo (display_only)",
              l1: "Không xóa đánh giá, không sửa nhãn spam; để người đọc",
              l2: "tự đối chiếu vì Recall phát triển chưa đạt ngưỡng cắt tự động.",
              fill: "#f5f3ff",
              stroke: "#c4b5fd",
            },
          ].map((b, i) => (
            <g key={b.n}>
              <rect x="8" y={b.y} width="784" height="102" rx="14" fill={b.fill} stroke={b.stroke} strokeWidth="2" />
              <rect x="26" y={b.y + 26} width="50" height="50" rx="12" fill={i === 2 ? "#6d28d9" : "#d97706"} />
              <text x="51" y={b.y + 58} textAnchor="middle" fontFamily="var(--font-display)" fontSize="20" fontWeight="800" fill="#ffffff">{b.n}</text>
              <text x="96" y={b.y + 40} fontFamily="var(--font-display)" fontSize="20" fontWeight="800" fill="#0c172a">{b.title}</text>
              <text x="96" y={b.y + 68} fontSize="15.5" fill="#33455e">{b.l1}</text>
              <text x="96" y={b.y + 89} fontSize="15.5" fill="#4c5f79">{b.l2}</text>
              {i < 2 && <line x1="51" y1={b.y + 104} x2="51" y2={b.y + 136} stroke="#d97706" strokeWidth="2.8" markerEnd="url(#arMG)" />}
            </g>
          ))}
        </svg>
      </div>

      {/* Right: 3 Monumental Proportional KPIs */}
      <div className="editorial-col" style={{ gap: 18 }}>
        <p className="editorial-kicker">KẾT QUẢ KIỂM ĐỊNH THỰC TẾ VÀ BÀI THỬ TRÁO SẢN PHẨM</p>

        <div style={{ display: "flex", flexDirection: "column" }}>
          <div className="editorial-kpi-row">
            <div className="editorial-kpi-num" style={{ color: "var(--emerald-600)" }}>{fmtVi(mg.natural.false_rejection)}</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 21.5, fontWeight: 700, color: "var(--ink-950)" }}>Tỷ lệ báo nhầm tự nhiên rất thấp</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>Chỉ 3/247 đánh giá đúng sản phẩm bị gắn cờ nhầm.</div>
            </div>
          </div>
          <div className="editorial-kpi-row">
            <div className="editorial-kpi-num" style={{ color: "var(--amber-600)" }}>{fmtVi(mg.swap.recall)}</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 21.5, fontWeight: 700, color: "var(--ink-950)" }}>Phát hiện tráo sản phẩm (stress test)</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>Đạt {fmtVi(mg.swap.different_type_recall, 1)} ở cặp khác loại (Precision {fmtVi(mg.swap.precision, 1)}).</div>
            </div>
          </div>
          <div className="editorial-kpi-row">
            <div className="editorial-kpi-num" style={{ color: "var(--blue-brand)" }}>−7,04 pp</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 21.5, fontWeight: 700, color: "var(--ink-950)" }}>Giảm bằng chứng sai sản phẩm</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>Từ 29,7% xuống 22,7% khi bật lọc chủ động trong bài thử chèn 89 ca tráo.</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 14: DEDICATED WORKED EXAMPLE (6 REVIEWS -> VERIFIED PRODUCT REPORT)
   Clear Visual Data Flow from Input Reviews to Final Evidence (Distinct from Actual Inference)
   ============================================================================ */
export function Slide14WorkedExampleE2E({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const reviews = [
    { id: "r1", text: "Pin trâu thật sự, dùng cả tuần mới sạc lại.", bucket: "Sản phẩm", bucketColor: "var(--emerald-700)", bucketBg: "var(--emerald-bg)", aspect: "Pin: Tích cực", match: "Khớp" },
    { id: "r2", text: "Đeo êm tai, pin khỏe dùng cả buổi tập không lo hết.", bucket: "Sản phẩm", bucketColor: "var(--emerald-700)", bucketBg: "var(--emerald-bg)", aspect: "Pin: Tích cực", match: "Khớp" },
    { id: "r3", text: "Chống ồn tốt nhưng gọi điện micro hơi nhỏ.", bucket: "Sản phẩm", bucketColor: "var(--emerald-700)", bucketBg: "var(--emerald-bg)", aspect: "Tính năng: Tiêu cực", match: "Khớp" },
    { id: "r4", text: "Shop giao hàng nhanh, bọc chống sốc rất cẩn thận!", bucket: "Dịch vụ (SPAM-2)", bucketColor: "var(--amber-700)", bucketBg: "var(--amber-bg)", aspect: "Dịch vụ: Tích cực", match: "Không chạy" },
    { id: "r5", text: "Okok 5 sao nhận xu 😍😍😍 asdfghjkl", bucket: "Cần thận trọng", bucketColor: "var(--rose-700)", bucketBg: "var(--rose-bg)", aspect: "Bỏ qua", match: "Bỏ qua" },
    { id: "r6", text: "Màn hình 4K rất sắc nét, màu chuẩn từng chi tiết.", bucket: "Sản phẩm (Cờ SP)", bucketColor: "var(--violet-700)", bucketBg: "var(--violet-bg)", aspect: "Màn hình: Tích cực", match: "Nghi sai SP!" },
  ];

  // Unified Data-Flow Composition (used in staticMode AND Step 2 for true review-to-evidence visual flow!)
  if (staticMode || step >= 2) {
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span className="sim-badge">VÍ DỤ MINH HỌA GIÁO DỤC: TAI NGHE BLUETOOTH XYZ (6 ĐÁNH GIÁ TỰ VIẾT, KHÔNG PHẢI SUY LUẬN THẬT)</span>
          <span className="pill pill-emerald" style={{ fontSize: 14.5 }}>Luồng dữ liệu: 6 câu đầu vào → Phân nhóm → Bằng chứng cuối</span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "0.96fr 36px 1.04fr", gap: 8, flex: 1, alignItems: "stretch" }}>
          {/* Left: All 6 Input Reviews + Live Routing & Aspect Tags */}
          <div className="stage-canvas" style={{ padding: "18px 20px", justifyContent: "space-between", gap: 9, background: "#ffffff" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <p className="editorial-kicker">1. ĐẦU VÀO &amp; ĐỊNH TUYẾN TỪNG ĐÁNH GIÁ</p>
              <span className="mono" style={{ fontSize: 13.5, color: "var(--ink-500)" }}>6 câu hợp lệ</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 9, flex: 1, justifyContent: "space-between" }}>
              {reviews.map((r) => (
                <div
                  key={r.id}
                  style={{
                    padding: "10px 14px",
                    borderRadius: 12,
                    background: "var(--slate-bg)",
                    border: "1px solid var(--slate-border)",
                    borderLeft: `4.5px solid ${r.bucketColor}`,
                    display: "flex",
                    flexDirection: "column",
                    gap: 5,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                    <span style={{ fontSize: 16, fontWeight: 600, color: "var(--ink-950)" }}>
                      <strong className="mono" style={{ color: "var(--blue-700)", marginRight: 6 }}>{r.id}:</strong>
                      “{r.text}”
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <span className="pill" style={{ background: r.bucketBg, color: r.bucketColor, fontSize: 13, padding: "2px 9px" }}>{r.bucket}</span>
                    <span style={{ fontSize: 13.5, fontWeight: 600, color: r.aspect === "Bỏ qua" ? "var(--ink-400)" : "var(--ink-700)" }}>
                      Khía cạnh: {r.aspect}
                    </span>
                    {r.match === "Nghi sai SP!" && (
                      <span className="pill pill-rose" style={{ fontSize: 12.5, padding: "2px 8px" }}>Cờ MatchGate</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Center directional arrow column */}
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-around", alignItems: "center", color: "var(--emerald-600)", fontSize: 28, fontWeight: 800 }} aria-hidden="true">
            <span>→</span>
            <span>→</span>
            <span>→</span>
          </div>

          {/* Right: Resulting Verified Product Report Sheet */}
          <div className="evidence-sheet" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14, padding: "20px 24px" }}>
            <div>
              <p className="editorial-kicker editorial-kicker--emerald">2. BÁO CÁO SẢN PHẨM ĐẦU RA (NGƯỠNG ĐỒNG THUẬN m_min = 2)</p>

              <div style={{ marginTop: 10, padding: "14px 18px", borderRadius: 13, background: "var(--emerald-bg)", border: "1.5px solid var(--emerald-border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontFamily: "var(--font-display)", fontSize: 20.5, fontWeight: 800, color: "var(--emerald-700)" }}>✓ Điểm mạnh: Pin (2/2 đánh giá tích cực)</span>
                  <span className="pill pill-amber" style={{ fontSize: 13 }}>Ít dữ liệu (&lt; 5)</span>
                </div>
                <div style={{ marginTop: 8, display: "flex", flexDirection: "column", gap: 5, fontSize: 16.5, color: "var(--ink-900)" }}>
                  <div><strong className="mono">r1:</strong> “<span className="token-hl token-hl-emerald" style={{ borderBottom: "2px solid #046c50" }}>Pin trâu thật sự</span>, dùng cả tuần mới sạc lại.”</div>
                  <div><strong className="mono">r2:</strong> “Đeo êm tai, <span className="token-hl token-hl-emerald" style={{ borderBottom: "2px solid #046c50" }}>pin khỏe</span> dùng cả buổi tập không lo hết.”</div>
                </div>
              </div>

              <div style={{ marginTop: 10, padding: "11px 16px", borderRadius: 11, background: "var(--slate-bg)", border: "1px solid var(--slate-border)" }}>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 17, fontWeight: 700, color: "var(--ink-900)" }}>
                  Vì sao “Micro hơi nhỏ” (r3) chưa lên mục Điểm yếu?
                </div>
                <div style={{ fontSize: 15.5, color: "var(--ink-700)", marginTop: 3 }}>
                  Mới chỉ có <strong>1/1</strong> đánh giá nêu (dưới ngưỡng đồng thuận 2) → chỉ hiển thị ở bảng thống kê chi tiết.
                </div>
              </div>
            </div>

            {/* 3 Destination Outcomes cleanly aligned */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
              <div style={{ padding: "12px 13px", borderRadius: 12, background: "var(--amber-bg)", border: "1px solid var(--amber-border)" }}>
                <div style={{ fontSize: 14, fontWeight: 800, color: "var(--amber-700)" }}>Mục Dịch vụ (tách riêng)</div>
                <div style={{ fontSize: 14.5, color: "var(--ink-800)", marginTop: 4 }}><strong>r4</strong> giữ riêng cho nhận xét shop/giao hàng.</div>
              </div>
              <div style={{ padding: "12px 13px", borderRadius: 12, background: "var(--violet-bg)", border: "1px solid var(--violet-border)" }}>
                <div style={{ fontSize: 14, fontWeight: 800, color: "var(--violet-700)" }}>Cờ MatchGate tham khảo</div>
                <div style={{ fontSize: 14.5, color: "var(--ink-800)", marginTop: 4 }}><strong>r6</strong> nhắc “Màn hình 4K” (không đổi nhãn spam).</div>
              </div>
              <div style={{ padding: "12px 13px", borderRadius: 12, background: "var(--rose-bg)", border: "1px solid var(--rose-border)" }}>
                <div style={{ fontSize: 14, fontWeight: 800, color: "var(--rose-700)" }}>Nhóm Cần thận trọng</div>
                <div style={{ fontSize: 14.5, color: "var(--ink-800)", marginTop: 4 }}><strong>r5</strong> tách khỏi bằng chứng, vẫn đếm công khai.</div>
              </div>
            </div>

            <table className="vt-table vt-table--compact">
              <thead>
                <tr>
                  <th>Khía cạnh (4 câu Sản phẩm)</th>
                  <th className="num">Tích cực</th>
                  <th className="num">Tiêu cực</th>
                  <th>Trạng thái tổng hợp</th>
                </tr>
              </thead>
              <tbody>
                <tr className="row-highlight">
                  <td><strong>Pin</strong></td>
                  <td className="num" style={{ color: "var(--emerald-700)", fontWeight: 800 }}>2</td>
                  <td className="num">0</td>
                  <td><span className="pill pill-emerald" style={{ fontSize: 13, padding: "2px 9px" }}>Lập Điểm mạnh (≥ 2)</span></td>
                </tr>
                <tr>
                  <td><strong>Tính năng</strong></td>
                  <td className="num">0</td>
                  <td className="num">1</td>
                  <td style={{ fontSize: 14.5, color: "var(--ink-600)" }}>Chưa đủ ngưỡng (&lt; 2)</td>
                </tr>
                <tr>
                  <td><strong>Màn hình</strong></td>
                  <td className="num">1</td>
                  <td className="num">0</td>
                  <td style={{ fontSize: 14.5, color: "var(--violet-700)", fontWeight: 700 }}>Cờ MatchGate (&lt; 2)</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="sim-badge">VÍ DỤ MINH HỌA GIÁO DỤC: TAI NGHE BLUETOOTH XYZ (6 ĐÁNH GIÁ TỰ VIẾT, KHÔNG PHẢI SUY LUẬN THẬT)</span>
        <span className="pill pill-emerald" style={{ fontSize: 15 }}>
          {step === 0 ? "Bước 1/3: 6 đánh giá thô đầu vào" : "Bước 2/3: Phân nhóm, trích khía cạnh & cờ khớp"}
        </span>
      </div>

      <div className="stage-canvas reveal-block" style={{ flex: 1, justifyContent: "flex-start", gap: 22, padding: "28px 34px", background: "#ffffff" }}>
        <div>
          <p className="editorial-kicker">
            {step === 0 ? "BƯỚC 1: SÁU ĐÁNH GIÁ THÔ ĐẦU VÀO CHO SẢN PHẨM «TAI NGHE BLUETOOTH XYZ»" : "BƯỚC 2: PHÂN NHÓM ĐỊNH TUYẾN, TRÍCH KHÍA CẠNH VÀ KIỂM TRA KHỚP SẢN PHẨM"}
          </p>
          <h2 className="editorial-heading" style={{ fontSize: 28, marginTop: 6 }}>
            {step === 0
              ? "Cùng một trang sản phẩm trộn nhận xét thật, lời khen shop, rác và nhầm sản phẩm"
              : "Mỗi đánh giá đi vào đúng nhánh xử lý mà không bị xóa ngầm"}
          </h2>
        </div>
        <table className="vt-table">
          <thead>
            <tr>
              <th style={{ width: 68 }}>Mã</th>
              <th>Nội dung đánh giá đầu vào</th>
              {step >= 1 && <th style={{ width: 225 }}>Nhóm định tuyến</th>}
              {step >= 1 && <th style={{ width: 220 }}>Khía cạnh trích được</th>}
              {step >= 1 && <th style={{ width: 160 }}>MatchGate</th>}
            </tr>
          </thead>
          <tbody>
            {reviews.map((r) => (
              <tr key={r.id}>
                <td className="mono" style={{ padding: "18px 14px", fontWeight: 700, color: "var(--blue-700)" }}>{r.id}</td>
                <td style={{ padding: "18px 14px", fontSize: 20, fontWeight: 500, color: "var(--ink-950)" }}>“{r.text}”</td>
                {step >= 1 && (
                  <td style={{ padding: "18px 14px" }}>
                    <span className="pill" style={{ background: r.bucketBg, color: r.bucketColor, fontSize: 15 }}>{r.bucket}</span>
                  </td>
                )}
                {step >= 1 && (
                  <td style={{ padding: "18px 14px", fontSize: 18, fontWeight: 600, color: r.aspect === "Bỏ qua" ? "var(--ink-400)" : "var(--ink-900)" }}>{r.aspect}</td>
                )}
                {step >= 1 && (
                  <td style={{ padding: "18px 14px", fontSize: 17, fontWeight: 700, color: r.match === "Nghi sai SP!" ? "var(--rose-600)" : r.match === "Khớp" ? "var(--emerald-700)" : "var(--ink-400)" }}>
                    {r.match}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 15: END-TO-END IMPACT & CUSTOM SANKEY ERROR ROOT-CAUSE FLOW
   ============================================================================ */
export function Slide15EndToEndAndErrors({ step }: { step: number }) {
  const rows = EV.endToEnd.spamReference.slice(0, 4);
  const p1p0 = EV.endToEnd.pairedSpam["P1-P0"];
  const p1pr = EV.endToEnd.pairedSpam["P1-P_rand"];
  const e06 = EV.errorAnalysisE06.e2eUnsupportedClaims;

  const policyNames: Record<string, string> = {
    P0: "Không lọc (giữ toàn bộ)",
    P_rand: "Lọc ngẫu nhiên (cùng tỷ lệ bỏ)",
    P1: "Lọc bằng ReviewGuard (M4)",
    "P*": "Lọc theo nhãn chuẩn (Oracle)",
  };

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 40, height: "100%", alignItems: "stretch" }}>
        {/* Left: Open Canvas Impact Metric + Clean Hairline Table */}
        <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 30, padding: "8px 0" }}>
          <div>
            <p className="editorial-kicker editorial-kicker--emerald">SO SÁNH 4 CHIẾN LƯỢC TRÊN 30 SẢN PHẨM (DỰ ĐOÁN KHÔNG RÒ RỈ)</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 18, marginTop: 10 }}>
              <span className="num-display" style={{ fontSize: 56, color: "var(--emerald-600)" }}>13,74% → 4,59%</span>
              <span style={{ fontFamily: "var(--font-display)", fontSize: 20, fontWeight: 700, color: "var(--ink-800)" }}>bằng chứng nhiễm spam (cắt 2/3)</span>
            </div>
          </div>

          <table className="vt-table">
            <thead>
              <tr>
                <th>Chiến lược lọc</th>
                <th className="num">Nhiễm spam</th>
                <th className="num">Precision</th>
                <th className="num">Recall</th>
                <th className="num">Claim F1</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const isP1 = r.policy === "P1";
                return (
                  <tr key={r.policy} className={isP1 ? "row-highlight" : ""}>
                    <td style={{ padding: "18px 14px" }}><strong>{policyNames[r.policy] ?? r.labelVi}</strong></td>
                    <td className="num" style={{ padding: "18px 14px", fontFamily: "var(--font-display)", fontWeight: 800, color: r.contamination < 0.05 ? "var(--emerald-700)" : "var(--rose-600)" }}>
                      {fmtVi(r.contamination)}
                    </td>
                    <td className="num" style={{ padding: "18px 14px" }}>{fmtVi(r.precision)}</td>
                    <td className="num" style={{ padding: "18px 14px", fontWeight: r.policy === "P_rand" ? 800 : 600, color: r.policy === "P_rand" ? "var(--rose-600)" : undefined }}>
                      {fmtVi(r.recall)}
                    </td>
                    <td className="num" style={{ padding: "18px 14px", fontWeight: 800 }}>{fmtVi(r.f1)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>

          <div className="callout-strip callout-strip--emerald" style={{ marginTop: "auto", fontSize: 18 }}>
            <strong>Vượt xa lọc ngẫu nhiên:</strong> lọc ngẫu nhiên cùng tỷ lệ làm tụt Recall mất <strong style={{ color: "var(--rose-700)" }}>−10,12 pp</strong>, còn ReviewGuard giữ trọn Recall ở <strong>75,29%</strong>.
          </div>
        </div>

        {/* Right: Enlarged Bootstrap Forest Plot (VT-01: C4 intervals only, NO significance test claims) */}
        <div className="stage-canvas" style={{ padding: "24px 26px", justifyContent: "space-between", gap: 16, background: "#ffffff" }}>
          <div>
            <p className="editorial-kicker">KHOẢNG TIN CẬY BOOTSTRAP CẶP C4 (30 SẢN PHẨM, 2.000 LƯỢT)</p>
            <div style={{ fontSize: 15, color: "var(--ink-600)", marginTop: 4 }}>
              Giao thức C4 chỉ báo ước lượng điểm &amp; 95% CI, không chạy kiểm định giả thuyết (ML_SPEC §12.1).
            </div>
          </div>
          <ForestPlot
            items={[
              {
                label: "Giảm nhiễm vs Không lọc",
                sublabel: "P1 − P0 (30 SP)",
                estimate: p1p0.contamination.estimate,
                lower: p1p0.contamination.lower,
                upper: p1p0.contamination.upper,
                color: "#0a8465",
                tag: "95% CI không chứa 0",
              },
              {
                label: "Giảm nhiễm vs Ngẫu nhiên",
                sublabel: "P1 − P_rand (30 SP)",
                estimate: p1pr.contamination.estimate,
                lower: p1pr.contamination.lower,
                upper: p1pr.contamination.upper,
                color: "#0a8465",
                tag: "95% CI không chứa 0",
              },
              {
                label: "Giữ Recall vs Ngẫu nhiên",
                sublabel: "P1 − P_rand (30 SP)",
                estimate: p1pr.recall.estimate,
                lower: p1pr.recall.lower,
                upper: p1pr.recall.upper,
                color: "#1b4fd8",
                tag: "95% CI không chứa 0",
              },
              {
                label: "Precision ghép cặp (P1−P0)",
                sublabel: "29 SP có ≥ 1 nhận định",
                estimate: p1p0.precision.estimate,
                lower: p1p0.precision.lower,
                upper: p1p0.precision.upper,
                color: "#6d28d9",
                tag: "CI [0,00; +5,82] chạm 0",
              },
            ]}
            minX={-0.16}
            maxX={0.18}
            ticks={[-0.15, -0.1, -0.05, 0, 0.05, 0.1, 0.15]}
            width={960}
            rowHeight={90}
            leftPad={325}
            rightPad={270}
            showGuide
          />
          <div className="callout-strip callout-strip--violet" style={{ fontSize: 15.5, lineHeight: 1.44 }}>
            <strong>Phân biệt mẫu số Precision:</strong> Hiệu Precision gộp 30 SP là <strong>+4,21 pp</strong> (80,00% → 84,21%, P1 bỏ trống 1/30 SP), còn ghép cặp trên 29 SP có nhận định là <strong>+2,16 pp</strong> [0,00; +5,82]. Khoảng CI chứa 0 (như P* − P1 = +0,75 pp [−1,73; +3,77]) không phải bằng chứng tương đương.
          </div>
        </div>
      </div>
    );
  }

  // Step 1: SIGNATURE CUSTOM SANKEY FLOW DIAGRAM for Error Root-Cause Attribution (E06)
  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.16fr 0.84fr", gap: 40, height: "100%", alignItems: "stretch" }}>
      {/* Left: Bespoke Sankey Flow SVG */}
      <div className="stage-canvas" style={{ padding: "26px 30px", justifyContent: "flex-start", gap: 18, background: "#ffffff" }}>
        <div>
          <p className="editorial-kicker editorial-kicker--violet">SƠ ĐỒ DÒNG NGUYÊN NHÂN LỖI TRÊN BÁO CÁO ĐẦU CUỐI (30 SẢN PHẨM)</p>
          <h2 className="editorial-heading" style={{ fontSize: 27, marginTop: 6 }}>
            28/33 lỗi (85%) quy về nhận diện khía cạnh I2, không chỉ riêng domain shift
          </h2>
        </div>

        <svg viewBox="0 0 980 385" width="100%" style={{ flex: 1 }} role="img" aria-label="Sơ đồ Sankey phân rã 12 nhận định chưa đủ cơ sở và 21 nhận định bị sót theo nguyên nhân gốc">
          {/* Left source bars: False Claims (12) and Missed Claims (21) */}
          <rect x="24" y="28" width="22" height="108" rx="6" fill="#d91c48" />
          <text x="58" y="64" fontFamily="var(--font-display)" fontSize="20" fontWeight="800" fill="#9f1239">12 nhận định sai</text>
          <text x="58" y="88" fontSize="15.5" fontWeight="600" fill="#647690">False Claims (76 hiển thị)</text>
          <text x="58" y="112" fontSize="14.5" fontWeight="600" fill="#b3123a">{e06.atMMinBoundary}/12 tại ranh giới m_min = 2</text>

          <rect x="24" y="168" width="22" height="190" rx="6" fill="#d97706" />
          <text x="58" y="246" fontFamily="var(--font-display)" fontSize="20" fontWeight="800" fill="#92400e">21 nhận định bị sót</text>
          <text x="58" y="272" fontSize="15.5" fontWeight="600" fill="#647690">Missed Claims (85 chuẩn)</text>

          {/* Smooth Sankey Bezier Ribbons (Proportional widths: 9px per case!) */}
          {/* 9/12 False Claims -> I2 domain shift (height 81px) */}
          <path d="M 310 28 C 460 28, 490 28, 636 28 L 636 109 C 490 109, 460 109, 310 109 Z" fill="#8b5cf6" fillOpacity="0.28" />
          {/* 19/21 Missed Claims -> I2 aspect miss (height 171px) */}
          <path d="M 310 168 C 460 168, 490 112, 636 112 L 636 283 C 490 283, 460 339, 310 339 Z" fill="#7c3aed" fillOpacity="0.34" />
          {/* 3/12 False Claims -> Guard miss / combined (height 27px) */}
          <path d="M 310 109 C 460 109, 490 302, 636 302 L 636 329 C 490 329, 460 136, 310 136 Z" fill="#f43f5e" fillOpacity="0.38" />
          {/* 2/21 Missed Claims -> Both M4+I2 (height 18px) */}
          <path d="M 310 339 C 460 339, 490 332, 636 332 L 636 350 C 490 350, 460 357, 310 357 Z" fill="#f59e0b" fillOpacity="0.48" />

          {/* Flow link bars on mid-left */}
          <rect x="298" y="28" width="12" height="81" rx="4" fill="#7c3aed" />
          <rect x="298" y="109" width="12" height="27" rx="4" fill="#d91c48" />
          <rect x="298" y="168" width="12" height="171" rx="4" fill="#6d28d9" />
          <rect x="298" y="339" width="12" height="18" rx="4" fill="#d97706" />

          {/* Inline flow count pills */}
          <text x="472" y="72" textAnchor="middle" fontFamily="var(--font-display)" fontSize="16" fontWeight="800" fill="#5b21b6">9 / 12 (75%)</text>
          <text x="472" y="218" textAnchor="middle" fontFamily="var(--font-display)" fontSize="17" fontWeight="800" fill="#4c1d95">19 / 21 (90,5%)</text>
          <text x="472" y="314" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="800" fill="#b3123a">3 ca lọt spam + 2 ca phối hợp</text>

          {/* Right Target Nodes */}
          <rect x="636" y="28" width="22" height="255" rx="6" fill="#6d28d9" />
          <text x="672" y="128" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#4c1d95">28 / 33 ca (85%)</text>
          <text x="672" y="156" fontSize="17" fontWeight="700" fill="#0c172a">Lỗi nhận diện khía cạnh I2</text>
          <text x="672" y="182" fontSize="14.5" fill="#4c5f79">9 sai + 19 sót (lệch miền,</text>
          <text x="672" y="202" fontSize="14.5" fill="#4c5f79">lỗi nội miền &amp; biên m_min = 2)</text>

          <rect x="636" y="302" width="22" height="48" rx="6" fill="#d91c48" />
          <text x="672" y="324" fontFamily="var(--font-display)" fontSize="18" fontWeight="800" fill="#9f1239">5 / 33 ca (15%)</text>
          <text x="672" y="348" fontSize="15" fontWeight="600" fill="#4c5f79">Có liên quan lọt spam M4</text>
        </svg>

        <div style={{ marginTop: "auto", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 18px", borderRadius: 12, background: "var(--emerald-bg)", border: "1.5px solid var(--emerald-border)" }}>
          <span style={{ fontSize: 17, fontWeight: 600, color: "var(--ink-900)" }}>
            Số nhận định đúng bị mất do riêng bộ lọc spam M4 lọc quá tay:
          </span>
          <span className="num-display" style={{ fontSize: 28, color: "var(--emerald-700)" }}>0 / 21 ca</span>
        </div>
      </div>

      {/* Right: Actionable Bottleneck Priorities */}
      <div className="editorial-col" style={{ gap: 24 }}>
        <div>
          <p className="editorial-kicker editorial-kicker--emerald">Ý NGHĨA HÀNH ĐỘNG CHO CẢI TIẾN TIẾP THEO</p>
          <h2 className="editorial-heading" style={{ fontSize: 31, marginTop: 8 }}>Biết chính xác cần nâng cấp mắt xích nào</h2>
        </div>

        <ul className="clean-list" style={{ gap: 20 }}>
          <li>
            <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
            <span><strong>Bộ lọc spam M4 an toàn:</strong> không làm mất nhận định đúng nào một mình (0/21), chỉ còn 9/196 câu bằng chứng nhiễm spam (4,59%).</span>
          </li>
          <li>
            <span className="list-dot" style={{ background: "var(--violet-600)" }} />
            <span><strong>Ưu tiên số 1 là thành phần khía cạnh I2:</strong> gồm cả thiếu từ vựng ngoài miền, nhầm lẫn nội miền (như lớp STORAGE hiếm 0/34 ngay trên UIT) và 7/12 ca sát biên m_min = 2.</span>
          </li>
          <li>
            <span className="list-dot" style={{ background: "var(--amber-600)" }} />
            <span><strong>Ưu tiên số 2 là ranh giới SPAM-2 và câu ngắn:</strong> tăng cường bình luận thực tế ≤ 5 từ và văn bản không dấu tiếng Việt.</span>
          </li>
        </ul>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 16: PRODUCTION SYSTEM, LATENCY BUDGET BARS & SIGNATURE EDITORIAL FINALE
   ============================================================================ */
export function Slide16SystemAndConclusion({
  step,
  onOpenDemo,
  onOpenDefense,
}: {
  step: number;
  onOpenDemo: () => void;
  onOpenDefense: () => void;
}) {
  const perf = EV.servingPerformance;
  const budgets = [
    { label: "Phân tích 1 đánh giá (p95)", actual: perf.endpoints.analyze.p95s, limit: 1.5, unit: "s" },
    { label: "Giải thích độ nhạy từng từ (p95)", actual: perf.endpoints.explain.p95s, limit: 10.0, unit: "s" },
    { label: "Báo cáo 50 đánh giá (p95)", actual: perf.endpoints.product50.p95s, limit: 20.0, unit: "s", hi: true },
    { label: "Lô CSV 200 dòng (tối đa)", actual: perf.endpoints.batch200.maxS, limit: 60.0, unit: "s" },
    { label: "Khởi động nguội container", actual: perf.coldStartS, limit: 120.0, unit: "s" },
    { label: "Bộ nhớ đỉnh (Peak RSS)", actual: perf.peakRssGiB, limit: 3.6, unit: " GiB" },
  ];

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.06fr 0.94fr", gap: 40, height: "100%", alignItems: "stretch" }}>
        {/* Left: Crisp Production Architecture + Demo Trigger */}
        <div className="stage-canvas" style={{ padding: "26px 30px", justifyContent: "flex-start", gap: 24, background: "#ffffff" }}>
          <div>
            <p className="editorial-kicker">KIẾN TRÚC TRIỂN KHAI THỰC TẾ (1 CONTAINER, KHÔNG TRẠNG THÁI)</p>
            <h2 className="editorial-heading" style={{ fontSize: 29, marginTop: 8 }}>
              Gọn nhẹ, không cơ sở dữ liệu, kiểm toàn vẹn SHA-256
            </h2>
          </div>

          <svg viewBox="0 0 880 300" width="100%" role="img" aria-label="Sơ đồ triển khai thực tế của VietTrust trên Azure Container Apps">
            <defs>
              <marker id="arDep" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0 1 L10 5 L0 9 Z" fill="#1b4fd8" />
              </marker>
            </defs>

            {/* Browser */}
            <rect x="8" y="48" width="218" height="196" rx="16" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.4" />
            <rect x="8" y="48" width="218" height="38" rx="16" fill="#eff5ff" />
            <rect x="8" y="72" width="218" height="14" fill="#eff5ff" />
            <text x="117" y="72" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#1540b8">TRÌNH DUYỆT</text>
            <text x="117" y="118" textAnchor="middle" fontFamily="var(--font-display)" fontSize="20" fontWeight="800" fill="#0c172a">Web App tĩnh</text>
            <text x="117" y="150" textAnchor="middle" fontSize="15" fontWeight="500" fill="#4c5f79">Tự chủ font, 0 CDN</text>
            <text x="117" y="178" textAnchor="middle" fontSize="15" fontWeight="500" fill="#4c5f79">CSP chặt, textContent</text>
            <text x="117" y="206" textAnchor="middle" fontSize="15" fontWeight="700" fill="#046c50">Không localStorage</text>

            <line x1="228" y1="146" x2="258" y2="146" stroke="#1b4fd8" strokeWidth="3.2" className="flow-dash" markerEnd="url(#arDep)" />

            {/* Azure Container Boundary */}
            <rect x="262" y="12" width="606" height="272" rx="20" fill="#f7faff" stroke="#1b4fd8" strokeWidth="2.4" strokeDasharray="8 5" />
            <text x="286" y="42" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#1540b8">AZURE CONTAINER APPS (2 vCPU, 4 GiB RAM, NON-ROOT)</text>

            <rect x="286" y="64" width="254" height="196" rx="14" fill="#ffffff" stroke="#93c5fd" strokeWidth="2" />
            <text x="413" y="100" textAnchor="middle" fontFamily="var(--font-display)" fontSize="19.5" fontWeight="800" fill="#0c172a">FastAPI + Uvicorn</text>
            <text x="413" y="134" textAnchor="middle" fontSize="15.5" fill="#33455e">Giới hạn tải &amp; hàng đợi</text>
            <text x="413" y="164" textAnchor="middle" fontSize="15.5" fill="#33455e">Kiểm tra schema chặt</text>
            <text x="413" y="194" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#046c50">Không ghi log bình luận</text>
            <text x="413" y="226" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="700" fill="#1b4fd8">OpenAPI tại /docs</text>

            <line x1="542" y1="162" x2="578" y2="162" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arDep)" />

            <rect x="584" y="64" width="260" height="196" rx="14" fill="#ecfdf6" stroke="#6ee7b7" strokeWidth="2.2" />
            <text x="714" y="100" textAnchor="middle" fontFamily="var(--font-display)" fontSize="19.5" fontWeight="800" fill="#064e3b">Gói mô hình đóng băng</text>
            <text x="714" y="134" textAnchor="middle" fontSize="16" fontWeight="700" fill="#0c172a">M4 + I2 (safetensors)</text>
            <text x="714" y="164" textAnchor="middle" fontSize="15.5" fill="#33455e">Tách từ RDRSegmenter</text>
            <text x="714" y="194" textAnchor="middle" fontSize="15.5" fill="#33455e">Kiểm SHA-256 trước /readyz</text>
            <text x="714" y="226" textAnchor="middle" fontSize="15" fontWeight="700" fill="#046c50">Hoạt động 100% offline</text>
          </svg>

          <div style={{ marginTop: "auto", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
            <span style={{ fontSize: 17.5, color: "var(--ink-600)" }}>
              Tích hợp Trình theo dõi thực thi từng bước &amp; kiểm tra độ nhạy từng từ.
            </span>
            <button type="button" className="btn-chip btn-chip-emerald" style={{ padding: "12px 22px", fontSize: 17, whiteSpace: "nowrap", flexShrink: 0 }} onClick={onOpenDemo}>
              ▶ Mở kịch bản Demo trực tiếp (L)
            </button>
          </div>
        </div>

        {/* Right: Visual Latency Budget Bullet-Bars (instant visual scan!) */}
        <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 24, padding: "6px 0" }}>
          <div>
            <p className="editorial-kicker editorial-kicker--emerald">KIỂM TẢI THỰC TẾ 5 PHÚT (2 NGƯỜI DÙNG ĐỒNG THỜI)</p>
            <h2 className="editorial-heading" style={{ fontSize: 30, marginTop: 8 }}>Đạt 100% ngân sách trên 2 vCPU, 4 GiB</h2>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 17 }}>
            {budgets.map((b) => {
              const pct = Math.min(100, (b.actual / b.limit) * 100);
              return (
                <div key={b.label} style={{ padding: b.hi ? "10px 14px" : "2px 0", borderRadius: 12, background: b.hi ? "var(--emerald-bg)" : "transparent", border: b.hi ? "1px solid var(--emerald-border)" : "none" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 6 }}>
                    <span style={{ fontSize: 17.5, fontWeight: b.hi ? 700 : 600, color: "var(--ink-900)" }}>{b.label}</span>
                    <span>
                      <strong className="num-display" style={{ fontSize: 21, color: "var(--emerald-700)" }}>{b.actual.toFixed(b.unit === " GiB" ? 2 : b.actual >= 10 ? 1 : 2).replace(".", ",")}{b.unit}</strong>
                      <span className="num-tabular" style={{ fontSize: 15, color: "var(--ink-500)", marginLeft: 8 }}>/ ≤ {b.limit.toFixed(b.limit >= 10 ? 0 : 1).replace(".", ",")}{b.unit}</span>
                    </span>
                  </div>
                  <div style={{ height: 11, borderRadius: 99, background: "#e2e8f0", overflow: "hidden" }}>
                    <div className="bar-grow" style={{ width: `${pct}%`, height: "100%", borderRadius: 99, background: b.hi ? "var(--emerald-600)" : "var(--blue-600)" }} />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="callout-strip callout-strip--emerald" style={{ marginTop: "auto", fontSize: 18 }}>
            <strong>Độ ổn định:</strong> {perf.http200}/{perf.totalRequests} phản hồi HTTP 200, {perf.http429} phản hồi 429 đúng quy tắc chống quá tải, <strong>0 lỗi 5xx hoặc timeout</strong>.
          </div>
        </div>
      </div>
    );
  }

  // Step 1: SIGNATURE EDITORIAL CONCLUSION (Lab 3 V5 Slide 08 Polish + Full-Circle Evidence Sheet!)
  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 44, height: "calc(100% - 8px)", alignItems: "stretch" }}>
      {/* Left: 3 Monumental Findings + Honest Rose-Bar Limitations */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "flex-start", gap: 16, padding: "0" }}>
        <div>
          <p className="editorial-kicker">BA ĐÓNG GÓP ĐỊNH LƯỢNG ĐÃ KIỂM CHỨNG</p>

          <div className="editorial-kpi-row stagger-1" style={{ padding: "16px 0" }}>
            <div className="editorial-kpi-num" style={{ color: "var(--blue-brand)" }}>+5,15 pp</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22.5, fontWeight: 800, color: "var(--ink-950)" }}>Vượt trội mô hình cổ điển mạnh nhất</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>
                M4 đạt 77,18% Macro-F1 trên 3.963 đánh giá độc lập (p = 0,0020, ổn định ± 0,36%).
              </div>
            </div>
          </div>

          <div className="editorial-kpi-row stagger-2" style={{ padding: "16px 0" }}>
            <div className="editorial-kpi-num" style={{ color: "var(--emerald-600)" }}>−68,7%</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22.5, fontWeight: 800, color: "var(--ink-950)" }}>Giảm sai số hiệu chỉnh xác suất (ECE-15)</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>
                Từ 0,0356 xuống 0,0112 cấp tập kiểm tra nhờ Temperature Scaling (giữ nguyên argmax).
              </div>
            </div>
          </div>

          <div className="editorial-kpi-row stagger-3" style={{ padding: "16px 0" }}>
            <div className="editorial-kpi-num" style={{ color: "var(--violet-600)" }}>−9,15 pp</div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22.5, fontWeight: 800, color: "var(--ink-950)" }}>Cắt 2/3 bằng chứng nhiễm spam trên báo cáo</div>
              <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 4 }}>
                Từ 13,74% xuống 4,59% trên 30 SP (95% CI [−15,02; −4,84] không chứa 0, giữ Recall 75,29%).
              </div>
            </div>
          </div>
        </div>

        <div className="callout-strip callout-strip--rose" style={{ marginTop: "auto", fontSize: 17.5, padding: "14px 20px" }}>
          <strong>Giới hạn trung thực:</strong> Nhánh ngữ cảnh đóng băng (M5) chưa vượt M4 trên sản phẩm mới; mô hình còn nhạy với văn bản mất dấu tiếng Việt, câu ≤ 5 từ và sụt Recall khía cạnh ngoài nhóm điện thoại. Kết quả là công cụ hỗ trợ đọc, không chứng minh gian lận.
        </div>
      </div>

      {/* Right: Full-Circle Callback (Opening Review Transformed into Verified Folded-Corner Sheet) */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "flex-start", gap: 12, padding: "0" }}>
        {/* Original messy quote echoed from Slide 01 */}
        <div style={{ padding: "12px 18px", borderRadius: 14, background: "#ffffff", border: "1px solid var(--slate-border)", boxShadow: "var(--shadow-card)" }}>
          <div className="editorial-kicker editorial-kicker--slate" style={{ fontSize: 11.5, marginBottom: 4 }}>TỪ CÂU ĐÁNH GIÁ MỞ ĐẦU (SLIDE 01)</div>
          <div style={{ fontSize: 18.5, fontWeight: 600, color: "var(--ink-900)", lineHeight: 1.36 }}>
            “<strong style={{ color: "var(--emerald-700)" }}>Pin dùng cả ngày ổn</strong>, màn hình sắc nét nhưng{" "}
            <strong style={{ color: "var(--rose-700)" }}>loa hơi nhỏ</strong>.”
          </div>
        </div>

        {/* Verified Folded-Corner Product Report Sheet */}
        <div className="evidence-sheet stagger-2" style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "flex-start", gap: 10, padding: "16px 22px" }}>
          <div>
            <div className="editorial-kicker editorial-kicker--emerald" style={{ fontSize: 12 }}>BÁO CÁO ĐẦU RA CÓ BẰNG CHỨNG VIETTRUST</div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 21.5, fontWeight: 800, color: "var(--ink-950)", marginTop: 4 }}>
              Mọi nhận định đều kiểm chứng được tới câu gốc
            </div>
          </div>
          <div style={{ height: 1, background: "var(--slate-line)" }} />
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ padding: "9px 14px", borderRadius: 10, background: "var(--emerald-bg)", border: "1px solid var(--emerald-border)", fontSize: 16, color: "var(--ink-900)", lineHeight: 1.4 }}>
              <strong style={{ color: "var(--emerald-700)" }}>✓ Điểm mạnh (Pin, Màn hình):</strong> gắn trích dẫn nguyên văn từ các đánh giá đạt ngưỡng đồng thuận ≥ 2.
            </div>
            <div style={{ padding: "9px 14px", borderRadius: 10, background: "var(--amber-bg)", border: "1px solid var(--amber-border)", fontSize: 16, color: "var(--ink-900)", lineHeight: 1.4 }}>
              <strong style={{ color: "var(--amber-700)" }}>✓ Dịch vụ &amp; giao hàng:</strong> tách riêng để không làm lệch chất lượng sản phẩm.
            </div>
            <div style={{ padding: "9px 14px", borderRadius: 10, background: "var(--violet-bg)", border: "1px solid var(--violet-border)", fontSize: 16, color: "var(--ink-900)", lineHeight: 1.4 }}>
              <strong style={{ color: "var(--violet-700)" }}>⚑ Khớp sản phẩm &amp; nhóm tách riêng:</strong> hiển thị minh bạch, không xóa ngầm và không sửa nhãn spam.
            </div>
          </div>

          <div style={{ fontSize: 14.5, color: "var(--ink-600)", marginTop: "auto", paddingTop: 4 }}>
            Hướng tiếp theo: tăng cường dữ liệu tiếng Việt không dấu, câu ≤ 5 từ và mở rộng nhãn khía cạnh đa danh mục.
          </div>
        </div>

        {/* Clean Closing Attribution & Q&A Navigator */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
          <div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 23, fontWeight: 800, color: "var(--blue-brand)" }}>Cảm ơn thầy đã lắng nghe!</div>
            <div style={{ fontSize: 15, color: "var(--ink-600)", marginTop: 2 }}>Thái Quang Huy &amp; Nguyễn Văn Minh (FIT-HCMUS)</div>
          </div>
          <button type="button" className="btn-chip btn-chip-violet" style={{ padding: "9px 18px", fontSize: 16, whiteSpace: "nowrap" }} onClick={onOpenDefense}>
            Cổng Q&amp;A (V)
          </button>
        </div>
      </div>
    </div>
  );
}
