import { useMemo, useState } from "react";
import { ForestPlot, ReliabilityDiagram } from "../components/Charts";
import { MathTex } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import { RELEASE3_DEPLOYED as R3 } from "../data/release3";
import {
  fmtInt,
  fmtPct,
  fmtSignedPp as fmtPp,
  LABELS,
  routeReviewV1,
  softmaxWithTemp,
  type MatchStatus,
} from "../lib/math";
import { partitionRobustnessEntries } from "../lib/robustness";

/* =========================================================================
   APPENDIX I: Row CV vs Product-Group CV (D-23)
   ========================================================================= */
export function AppendixI() {
  const rq1 = EV.reviewguard.rq1ContextCv;
  const ds = EV.datasets.vispamreviews;
  const b = rq1.bootstrapUnbiasedSeeds;

  const forestItems = [
    {
      label: "M5 − M4 (cv3_row)",
      sublabel: "Seed {13, 2026}, cùng SP",
      estimate: b.m5MinusM4Row.estimate,
      lower: b.m5MinusM4Row.ciLower,
      upper: b.m5MinusM4Row.ciUpper,
      color: "#164f9f",
      tag: `p = ${b.m5MinusM4Row.pValue.toFixed(3).replace(".", ",")}`,
    },
    {
      label: "M5 − M4 (gcv3_product)",
      sublabel: "Seed {13, 2026}, SP mới",
      estimate: b.m5MinusM4Group.estimate,
      lower: b.m5MinusM4Group.ciLower,
      upper: b.m5MinusM4Group.ciUpper,
      color: "#b4512a",
      tag: `p = ${b.m5MinusM4Group.pValue.toFixed(3).replace(".", ",")} (n.s.)`,
    },
    {
      label: "M5 − M5_shuffled (row)",
      sublabel: "Xáo mô tả + tính lại copy",
      estimate: b.m5MinusShuffled.estimate,
      lower: b.m5MinusShuffled.ciLower,
      upper: b.m5MinusShuffled.ciUpper,
      color: "#68538e",
      tag: `p = ${b.m5MinusShuffled.pValue.toFixed(3).replace(".", ",")}`,
    },
    {
      label: "ΔRow − ΔGroup (M5−M4)",
      sublabel: "Chênh lệch mức tăng (Row − Group)",
      estimate: b.rowMinusGroup.estimate,
      lower: b.rowMinusGroup.ciLower,
      upper: b.rowMinusGroup.ciUpper,
      color: "#087869",
      tag: `p = ${b.rowMinusGroup.pValue.toFixed(3).replace(".", ",")} (CI chứa 0)`,
    },
  ];

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-7 card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow eyebrow--purple" style={{ fontSize: 12.5, marginBottom: 6, textTransform: "none" }}>
            BOOTSTRAP GỘP XÁC SUẤT 2 SEED <MathTex tex={String.raw`\{13, 2026\}`} /> (<MathTex tex={String.raw`B = 2\,000`} />) VS TRUNG BÌNH ĐIỂM 3 SEED
          </div>
          <ForestPlot items={forestItems} minX={-0.02} maxX={0.03} ticks={[-0.02, -0.01, 0, 0.01, 0.02, 0.03]} leftPad={352} />
        </div>
        <table className="vt-table vt-table--compact" style={{ fontSize: 13.8 }}>
          <thead>
            <tr>
              <th>Mô hình (3 seed <MathTex tex={String.raw`\{13, 42, 2026\}`} />)</th>
              <th className="num">cv3_row (Mean ± SD)</th>
              <th className="num">gcv3_product (Mean ± SD)</th>
              <th className="num">Chênh lệch <MathTex tex="\Delta" /></th>
            </tr>
          </thead>
          <tbody>
            <tr className="row-highlight">
              <td><strong>M4 (review-only)</strong></td>
              <td className="num">{fmtPct(rq1.m4Cv3RowMean)} ± {(rq1.m4Cv3RowSd * 100).toFixed(2).replace(".", ",")}</td>
              <td className="num">{fmtPct(rq1.m4Gcv3ProductMean)} ± {(rq1.m4Gcv3ProductSd * 100).toFixed(2).replace(".", ",")}</td>
              <td className="num">{fmtPp(rq1.m4Gcv3ProductMean - rq1.m4Cv3RowMean)}</td>
            </tr>
            <tr>
              <td><strong>M5 (ContextTrust)</strong></td>
              <td className="num">{fmtPct(rq1.m5Cv3RowMean)} ± {(rq1.m5Cv3RowSd * 100).toFixed(2).replace(".", ",")}</td>
              <td className="num">{fmtPct(rq1.m5Gcv3ProductMean)} ± {(rq1.m5Gcv3ProductSd * 100).toFixed(2).replace(".", ",")}</td>
              <td className="num" style={{ color: "var(--orange)", fontWeight: 800 }}>
                {fmtPp(rq1.m5Gcv3ProductMean - rq1.m5Cv3RowMean)}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="col-5" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div className="card card-accent-blue" style={{ padding: "14px 18px" }}>
          <div className="card-title" style={{ fontSize: 15.5 }}>Cơ chế gom nhóm sản phẩm D-23</div>
          <p className="card-text" style={{ fontSize: 14 }}>
            Gom chỉ theo <code>product_id</code> chưa đủ vì 25 cụm sản phẩm khác mã lại dùng chung cùng một văn bản mô tả (tối đa {ds.maxProductsSharingDescription} sản phẩm/mô tả). Nhóm tạo thành phần liên thông hợp nhất <strong>{fmtInt(ds.trainProducts)} sản phẩm → {fmtInt(ds.trainProductGroups)} nhóm độc lập</strong> trước khi chia <code>gcv3_product</code> và <code>gcv5_product</code>.
          </p>
        </div>
        <div className="card card-accent-rose" style={{ flex: 1, padding: "14px 18px" }}>
          <div className="card-title" style={{ color: "var(--orange)", fontSize: 15.5 }}>Đánh giá đối chứng mô tả xáo &amp; Quy tắc D-116</div>
          <ul className="clean-list" style={{ gap: 7 }}>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" style={{ background: "var(--orange)" }} /><span><strong>Bắt buộc tính lại <code>copy_containment</code> khi xáo mô tả (ML_SPEC §7.6):</strong> nếu giữ nguyên scalar copy thật khi xáo mô tả sẽ gây rò rỉ gián tiếp từ mô tả thật.</span></li>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" style={{ background: "var(--orange)" }} /><span><strong>Kết quả quy tắc promote M5 (trung bình điểm 3 seed):</strong> <code>cv3_row</code> chỉ +{(rq1.promotionCvInputs.cv3_row.macro_f1_gain * 100).toFixed(2).replace(".", ",")} pp (&lt; 1,00 pp); <code>gcv3_product</code> tụt {fmtPp(rq1.promotionCvInputs.gcv3_product.macro_f1_gain)} và SPAM-2 tụt {fmtPp(rq1.promotionCvInputs.gcv3_product.spam2_f1_change)} (vượt biên −3,00 pp) → <strong>chốt M4 trước Test (D-116)</strong>.</span></li>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" style={{ background: "var(--blue)" }} /><span><strong>Phân biệt hai thống kê (F19):</strong> bảng dưới là trung bình điểm Macro-F1 trên 3 seed <MathTex tex={String.raw`\{13, 42, 2026\}`} /> dùng cho cổng D-116 (M5 giảm −1,59 pp từ 74,19% → 72,59%, gốc −1,5920 pp); forest plot trên là product-cluster bootstrap trên xác suất OOF gộp 2 seed <MathTex tex={String.raw`\{13, 2026\}`} /> (tách seed 42 đã dùng chọn LR). Hai số khác nhau <strong>cả tập seed lẫn phương pháp tổng hợp</strong> nên không quy toàn bộ chênh lệch riêng cho seed 42.</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX J: Cluster Bootstrap & Statistical Methodology
   ========================================================================= */
export function AppendixJ() {
  const c1 = EV.reviewguard.primaryComparisons.C1;
  const c2 = EV.reviewguard.primaryComparisons.C2;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 12.8, marginBottom: 8 }}>
            Cluster bootstrap theo nhóm sản phẩm (src/reviewtrust/evaluation/bootstrap.py)
          </div>
          <div className="formula-box" style={{ marginBottom: 10, padding: "10px 14px", fontSize: 16.5 }}>
            <MathTex display tex={"\\begin{aligned}\\Delta^{(b)} &= M_A\\!\\left(\\mathcal{G}^{(b)}\\right) - M_B\\!\\left(\\mathcal{G}^{(b)}\\right) \\\\[5pt] p_{\\text{2-sided}} &= \\min\\!\\left(1,\\; \\frac{2}{B_{\\text{valid}}}\\,\\#\\!\\left\\{\\Delta^{(b)}\\hat{\\Delta} \\le 0\\right\\}\\right)\\end{aligned}"} />
          </div>
          <ul className="clean-list" style={{ gap: 8 }}>
            <li style={{ fontSize: 14 }}><span className="list-dot" /><span><strong>Đơn vị lấy mẫu lại là cụm sản phẩm</strong> (<strong className="mono">{fmtInt(c1.clusters)}</strong> cụm trên Test, <MathTex tex={String.raw`B = 2\,000`} />, seed 2026) thay vì dòng độc lập, tránh đánh giá quá lạc quan do tương quan nội bộ trong cùng một sản phẩm.</span></li>
            <li style={{ fontSize: 14 }}><span className="list-dot" /><span><strong>Hiệu chỉnh đa kiểm định Holm–Bonferroni:</strong> áp dụng cho đúng họ hai giả thuyết chính đăng ký trước <strong>C1</strong> (M4 vs M2w) và <strong>C2</strong> (M5 vs M4) tại mức <MathTex tex={String.raw`\alpha = 0{,}05`} />.</span></li>
            <li style={{ fontSize: 14 }}><span className="list-dot" /><span><strong>Vì sao không dùng paired t-test trên 3 fold CV?</strong> Các tập huấn luyện giữa các fold chồng lấn 66,7% làm vi phạm giả định độc lập và chỉ có 2 bậc tự do.</span></li>
          </ul>
        </div>
        <div className="card-subtle" style={{ padding: "11px 14px", fontSize: 13.6 }}>
          <strong>Nhánh phụ C4 (End-to-End 30 sản phẩm):</strong> Chỉ báo ước lượng điểm &amp; khoảng tin cậy 95% bootstrap theo sản phẩm (không gắn sao p-value giả tạo).
        </div>
      </div>

      <div className="col-6 card card-accent-emerald" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow" style={{ fontSize: 12.8, marginBottom: 8 }}>
            Bảng kiểm định chính thức trên Test held-out (e04_guard_stats.json)
          </div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 13.8 }}>
            <thead>
              <tr>
                <th>Kiểm định</th>
                <th className="num" style={{ textTransform: "none" }}><MathTex tex="\Delta\operatorname{Macro-F1}" /></th>
                <th className="num">95% CI</th>
                <th className="num" style={{ textTransform: "none" }}><MathTex tex="p_{\text{raw}}" /></th>
                <th className="num" style={{ textTransform: "none" }}><MathTex tex="p_{\text{Holm}}" /></th>
                <th>Kết luận</th>
              </tr>
            </thead>
            <tbody>
              <tr className="row-highlight">
                <td><strong>C1: M4 − M2w</strong></td>
                <td className="num" style={{ color: "var(--teal)", fontWeight: 800 }}>{fmtPp(c1.estimate)}</td>
                <td className="num">[{fmtPp(c1.ciLower, 2).replace(" pp", "")}; {fmtPp(c1.ciUpper, 2).replace(" pp", "")}]</td>
                <td className="num">{c1.pValue.toFixed(4).replace(".", ",")}</td>
                <td className="num"><strong>{c1.pHolm.toFixed(4).replace(".", ",")}</strong></td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.5 }}>Có ý nghĩa</span></td>
              </tr>
              <tr>
                <td><strong>C2: M5 − M4</strong></td>
                <td className="num" style={{ color: "var(--orange)", fontWeight: 800 }}>{fmtPp(c2.estimate)}</td>
                <td className="num">[{fmtPp(c2.ciLower, 2).replace(" pp", "")}; {fmtPp(c2.ciUpper, 3).replace(" pp", "")}]</td>
                <td className="num">{c2.pValue.toFixed(4).replace(".", ",")}</td>
                <td className="num"><strong>{c2.pHolm.toFixed(4).replace(".", ",")}</strong></td>
                <td><span className="pill pill-rose" style={{ fontSize: 11.5 }}>Không ý nghĩa</span></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card-subtle" style={{ padding: "12px 14px", background: "var(--orange-tint)", borderColor: "var(--orange-line)" }}>
          <div className="card-title" style={{ color: "var(--orange)", fontSize: 14.8, marginBottom: 4 }}>
            Điểm tinh tế ở C2: vì sao 95% CI là [−3,51; −0,003] pp nhưng <MathTex tex={String.raw`p_{\text{Holm}} = 0{,}0500`} />?
          </div>
          <p className="card-text" style={{ fontSize: 13.6, lineHeight: 1.46 }}>
            Trong <code>bootstrap.py</code> (không cộng làm mịn <MathTex tex={String.raw`+1/(B+1)`} />), hiệu gốc C2 = −1,5975 pp (làm tròn 2 chữ số thành <strong>−1,60 pp</strong>, tách biệt với độ tụt 3-seed CV của M5 là −1,5920 pp → −1,59 pp). Trên <MathTex tex={String.raw`B = 2\,000`} /> lượt có đúng 50 lượt <MathTex tex={String.raw`\Delta^{(b)} \ge 0`} /> nên <MathTex tex={String.raw`p_{\text{raw}} = \frac{2 \times 50}{2\,000} = 0{,}0500`} /> (và <MathTex tex={String.raw`p_{\text{Holm}} = 0{,}0500`} />), không thỏa quy tắc <MathTex tex={String.raw`p_{\text{Holm}} < 0{,}05`} />. Cận trên <code>−0,003 pp</code> (−0,0027 pp) xuất phát từ nội suy tuyến tính <code>np.quantile(..., 0,975)</code> giữa phần tử thứ 1.950 (âm) và 1.951 (≥ 0).
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX K: Interactive Temperature Scaling Lab & Dev/Test Reliability
   ========================================================================= */
export function AppendixK() {
  const m4Dev = EV.reviewguard.calibration.devInSample.M4;
  const m4Test = EV.reviewguard.calibration.testHeldOut.M4;
  const [temp, setTemp] = useState<number>(m4Dev.temperature);
  const [splitView, setSplitView] = useState<"test" | "dev">("test");
  const [scenario, setScenario] = useState<"borderline" | "confident">("borderline");

  const logits: readonly [number, number, number, number] =
    scenario === "borderline" ? [1.3, 0.05, 0.15, 0.02] : [3.2, -0.8, -0.4, -1.1];

  const rawRes = useMemo(() => softmaxWithTemp(logits, 1.0), [logits]);
  const calRes = useMemo(() => softmaxWithTemp(logits, temp), [logits, temp]);
  const tempDisplayTex =
    Math.abs(temp - m4Dev.temperature) < 1e-6
      ? m4Dev.temperature.toFixed(6).replace(".", "{,}")
      : temp.toFixed(2).replace(".", "{,}");

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-6 card card-accent-amber" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10, padding: "14px 18px" }}>
        <div>
          <div style={{ marginBottom: 6 }}>
            <span className="sim-badge">Interactive Lab: Temperature Scaling (Educational Simulation)</span>
          </div>
          <div className="formula-box" style={{ padding: "8px 12px", marginBottom: 8, fontSize: 15.5 }}>
            <MathTex display tex={String.raw`p_c(T) = \frac{\exp(z_c / T)}{\sum_{j=0}^{3} \exp(z_j / T)},\qquad T > 0 \implies \arg\max_c p_c(T) = \arg\max_c z_c`} />
          </div>

          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 8 }}>
            <button type="button" className={`btn-chip${scenario === "borderline" ? " is-active" : ""}`} onClick={() => setScenario("borderline")}>
              Ca ranh giới (chuyển MIXED)
            </button>
            <button type="button" className={`btn-chip${scenario === "confident" ? " is-active" : ""}`} onClick={() => setScenario("confident")}>
              Ca tự tin cao (giảm overconfidence)
            </button>
            <button type="button" className="btn-chip" onClick={() => setTemp(m4Dev.temperature)}>
              Reset <MathTex tex="T = 1{,}212031" /> (M4)
            </button>
          </div>

          <label style={{ display: "block", fontSize: 13.8, fontWeight: 700, marginBottom: 8 }}>
            Nhiệt độ <strong><MathTex tex={`T = ${tempDisplayTex}`} /></strong>{" "}
            <span style={{ fontWeight: 500, color: "var(--muted)" }}>(<MathTex tex="T = 1" />: raw; <MathTex tex="T > 1" />: làm mềm; <MathTex tex="T < 1" />: làm nhọn)</span>
            <input type="range" className="vt-range" min={0.4} max={2.8} step={0.01} value={temp} onChange={(e) => setTemp(Number(e.target.value))} style={{ width: "100%", marginTop: 4 }} />
          </label>

          <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
            {LABELS.map((lbl, idx) => (
              <div key={lbl} style={{ display: "grid", gridTemplateColumns: "86px 1fr 132px", alignItems: "center", gap: 8 }}>
                <span className="mono" style={{ fontSize: 13.2, fontWeight: 700 }}>{lbl}</span>
                <div style={{ height: 12, background: "var(--line)", overflow: "hidden", position: "relative" }}>
                  <div style={{ width: `${calRes.probs[idx] * 100}%`, height: "100%", background: idx === 0 ? "var(--teal)" : "var(--orange)", transition: "width 120ms ease" }} />
                </div>
                <span className="mono" style={{ fontSize: 12.8, textAlign: "right" }}>
                  {fmtPct(rawRes.probs[idx], 1)} → <strong>{fmtPct(calRes.probs[idx], 1)}</strong>
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="card-subtle" style={{ padding: "10px 12px", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
          <div style={{ fontSize: 13.5 }}>
            <strong><MathTex tex="\arg\max" />:</strong> <span className="mono">{rawRes.label} → {calRes.label}</span> (bất biến 100%)
          </div>
          <div style={{ fontSize: 13.5 }}>
            <strong><MathTex tex={String.raw`q = 1 - p_{\text{NO}}`} />:</strong> <span className="mono">{fmtPct(rawRes.q, 1)} → {fmtPct(calRes.q, 1)}</span>
          </div>
          <span className={`pill mono ${calRes.decisionState === "MIXED_EVIDENCE" ? "pill-amber" : "pill-emerald"}`}>
            {calRes.decisionState}
          </span>
        </div>
      </div>

      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8, padding: "14px 18px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div className="eyebrow" style={{ fontSize: 12.5, textTransform: "none" }}>
            ĐỘ TIN CẬY THỰC ĐO (M4, <MathTex tex={`T = ${m4Dev.temperature.toFixed(6).replace(".", "{,}")}`} />)
          </div>
          <div className="vt-toggle-group">
            <button type="button" className={`vt-toggle-btn${splitView === "test" ? " is-active" : ""}`} style={{ padding: "4px 10px", fontSize: 12.5 }} onClick={() => setSplitView("test")}>
              Test (3.963)
            </button>
            <button type="button" className={`vt-toggle-btn${splitView === "dev" ? " is-active" : ""}`} style={{ padding: "4px 10px", fontSize: 12.5 }} onClick={() => setSplitView("dev")}>
              Dev (1.589)
            </button>
          </div>
        </div>

        <div style={{ maxHeight: 370, display: "flex", alignItems: "center" }}>
          <ReliabilityDiagram
            rawBins={splitView === "test" ? m4Test.raw.topClass : m4Dev.raw.topClass}
            calBins={splitView === "test" ? m4Test.calibrated.topClass : m4Dev.calibrated.topClass}
            rawEce={splitView === "test" ? m4Test.raw.ece15Top : m4Dev.raw.ece15Top}
            calEce={splitView === "test" ? m4Test.calibrated.ece15Top : m4Dev.calibrated.ece15Top}
            title={splitView === "test" ? "Độ tin cậy M4 trên Test độc lập (lớp cao nhất)" : "Độ tin cậy M4 trên Dev (in-sample, khớp T)"}
            yLabel="Độ chính xác thực nghiệm (Top-Class)"
          />
        </div>

        <div className="card-subtle" style={{ padding: "9px 12px", fontSize: 13 }}>
          <div style={{ marginBottom: 4 }}>
            <MathTex tex={String.raw`\operatorname{ECE}_{15} = \sum_{b=1}^{15} \frac{|B_b|}{N}\,\left|\operatorname{acc}(B_b) - \operatorname{conf}(B_b)\right|`} />
          </div>
          <strong>Chuyển trạng thái thực đo trên Dev:</strong> {m4Dev.changedStateRows} dòng chuyển <code>NO_SPAM_TOP → MIXED_EVIDENCE</code> (khi <MathTex tex="p_{\text{NO}} < 0{,}50" /> nhưng vẫn là <MathTex tex="\arg\max" />). Hiệu chỉnh ở cấp tập dữ liệu, không bảo đảm cho từng dự đoán đơn lẻ.
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX L: ReviewInsight Multi-label & 10-Aspect Domain Shift Table
   ========================================================================= */
export function AppendixL() {
  const shift = EV.reviewinsight.i2DomainShiftBreakdown;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-7 card" style={{ padding: "14px 18px" }}>
        <div className="eyebrow eyebrow--blue" style={{ fontSize: 12.8, marginBottom: 8 }}>
          Phân rã dịch chuyển miền I2 theo đủ 10 khía cạnh (UIT Test vs Eval Primary)
        </div>
        <table className="vt-table vt-table--compact" style={{ fontSize: 13.2 }}>
          <thead>
            <tr>
              <th style={{ padding: "6px 8px" }}>Khía cạnh (Aspect)</th>
              <th className="num" style={{ padding: "6px 8px" }}>UIT Test F1 (n)</th>
              <th className="num" style={{ padding: "6px 8px" }}>Eval Primary F1 (n)</th>
              <th className="num" style={{ padding: "6px 8px" }}>Chênh lệch <MathTex tex="\Delta" /></th>
            </tr>
          </thead>
          <tbody>
            {shift.perAspect.map((r) => (
              <tr key={r.aspect} className={r.delta <= -0.2 ? "row-highlight" : ""}>
                <td style={{ padding: "5px 8px" }}><strong className="mono">{r.aspect}</strong></td>
                <td className="num" style={{ padding: "5px 8px" }}>{fmtPct(r.uitF1)} ({fmtInt(r.uitSupport)})</td>
                <td className="num" style={{ padding: "5px 8px" }}>{fmtPct(r.evalF1)} ({fmtInt(r.evalSupport)})</td>
                <td className="num" style={{ padding: "5px 8px", color: r.delta < 0 ? "var(--orange)" : r.delta > 0 ? "var(--teal)" : "var(--muted)", fontWeight: 800 }}>
                  {fmtPp(r.delta)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="col-5" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
        <div className="card card-accent-blue" style={{ padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.8, marginBottom: 6 }}>So sánh 4 mô hình ReviewInsight (Pair Micro-F1, 30 cặp)</div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 13 }}>
            <thead>
              <tr>
                <th style={{ padding: "5px 6px" }}>Mô hình</th>
                <th className="num" style={{ padding: "5px 6px" }}>UIT Test (2.225)</th>
                <th className="num" style={{ padding: "5px 6px" }}>Eval Primary (214)</th>
              </tr>
            </thead>
            <tbody>
              {(["I2", "I1", "I0", "IB"] as const).map((id) => {
                const u = EV.reviewinsight.uitTest.find((x) => x.model === id);
                const e = EV.reviewinsight.evalPrimaryGoldNoSpam.find((x) => x.model === id);
                return (
                  <tr key={id} className={id === "I2" ? "row-highlight" : ""}>
                    <td style={{ padding: "4px 6px" }}><strong>{id}</strong> {id === "I2" ? "(PhoBERT Sigmoid/BCE)" : id === "I1" ? "(TF-IDF)" : id === "I0" ? "(Từ điển)" : "(Majority)"}</td>
                    <td className="num" style={{ padding: "4px 6px" }}>{u ? fmtPct(u.pairMicroF1) : "-"}</td>
                    <td className="num" style={{ padding: "4px 6px" }}><strong>{e ? fmtPct(e.pairMicroF1) : "-"}</strong></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="card card-accent-amber" style={{ padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.8, marginBottom: 4 }}>Bản chất dịch chuyển miền của I2</div>
          <p className="card-text" style={{ fontSize: 13.4, lineHeight: 1.44 }}>
            I2 huấn luyện trên UIT-ViSD4SA (điện thoại, đa nhãn 30 Sigmoid + BCEWithLogitsLoss, <MathTex tex="\tau = 0{,}50" />) rồi áp sang VietTrust-Eval (đa loại sản phẩm trong danh mục <em>Điện Thoai - Máy Tính</em>). <strong>Bằng chứng thực đo:</strong> Precision giảm vừa phải (<strong className="mono">{fmtPct(shift.uitPrecision)} → {fmtPct(shift.evalPrimaryPrecision)}</strong>, −8,35 pp từ số gốc), còn Recall sụt mạnh (<strong className="mono">{fmtPct(shift.uitRecall)} → {fmtPct(shift.evalPrimaryRecall)}</strong>, −24,97 pp). <strong>Giả thuyết cần kiểm chứng (chưa có ablation tách riêng):</strong> khác biệt từ vựng và cách diễn đạt khía cạnh ngoài miền điện thoại.
          </p>
        </div>
        <div className="card card-accent-violet" style={{ flex: 1, padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.8, marginBottom: 4 }}>Chọn mệnh đề bằng chứng &amp; Baseline I0</div>
          <ul className="clean-list" style={{ gap: 5 }}>
            <li style={{ fontSize: 13.2 }}><span className="list-dot" style={{ background: "var(--purple)" }} /><span><strong>Tỷ lệ trùng khớp mệnh đề bằng chứng (evidence span hit rate, D-113):</strong> đo trên các cặp dự đoán đúng của I2 bằng cách chấm raw logit từng mệnh đề con tách theo dấu câu → đạt <strong>95,50%</strong> trên UIT Test (5.013/5.249 cặp) và <strong>90,43%</strong> trên VietTrust-Eval Primary (312/345 cặp).</span></li>
            <li style={{ fontSize: 13.2 }}><span className="list-dot" style={{ background: "var(--purple)" }} /><span><strong>Baseline I0 (D-49):</strong> kiểm tra phủ định cửa sổ 3 từ dùng <code>lexicon_v1.yaml</code> khóa trước G2a (không sửa từ Eval).</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX M: Routing, MatchGate & Aggregation Interactive Rule Tester
   ========================================================================= */
export function AppendixM() {
  const [preset, setPreset] = useState<"product" | "service" | "flagged" | "mixed">("product");
  const [matchStatus, setMatchStatus] = useState<MatchStatus>("MISMATCH");
  const [relMode, setRelMode] = useState<"display_only" | "active">("display_only");

  const presetProbs: Record<typeof preset, readonly [number, number, number, number]> = {
    product: [0.89, 0.03, 0.05, 0.03],
    service: [0.12, 0.04, 0.79, 0.05],
    flagged: [0.05, 0.06, 0.03, 0.86],
    mixed: [0.46, 0.14, 0.24, 0.16],
  };

  const routed = useMemo(() => routeReviewV1(presetProbs[preset], matchStatus, relMode), [preset, matchStatus, relMode]);
  const mg = EV.matchgate;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-6 card card-accent-amber" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12, padding: "16px 20px" }}>
        <div>
          <div style={{ marginBottom: 8 }}>
            <span className="sim-badge">Interactive Rule Tester: routing_v1 + relevance_v1</span>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 10 }}>
            <button type="button" className={`btn-chip${preset === "product" ? " is-active" : ""}`} onClick={() => setPreset("product")}>NO-SPAM cao (0,89)</button>
            <button type="button" className={`btn-chip${preset === "service" ? " is-active" : ""}`} onClick={() => setPreset("service")}>SPAM-2 dịch vụ (0,79)</button>
            <button type="button" className={`btn-chip${preset === "flagged" ? " is-active" : ""}`} onClick={() => setPreset("flagged")}>SPAM-3 không liên quan (0,86)</button>
            <button type="button" className={`btn-chip${preset === "mixed" ? " is-active" : ""}`} onClick={() => setPreset("mixed")}>MIXED (<MathTex tex="p_{\text{NO}} = 0{,}46" />)</button>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 12, alignItems: "center" }}>
            <span style={{ fontSize: 13.2, fontWeight: 700 }}>MatchGate:</span>
            {(["MATCH", "MISMATCH", "UNCERTAIN"] as const).map((s) => (
              <button key={s} type="button" className={`btn-chip${matchStatus === s ? " is-active" : ""}`} onClick={() => setMatchStatus(s)}>{s}</button>
            ))}
            <span style={{ fontSize: 13.2, fontWeight: 700, marginLeft: 6 }}>Mode:</span>
            {(["display_only", "active"] as const).map((m) => (
              <button key={m} type="button" className={`btn-chip${relMode === m ? " is-active" : ""}`} onClick={() => setRelMode(m)}>{m}</button>
            ))}
          </div>

          <div className="card-subtle" style={{ padding: "12px 14px", background: "var(--white)" }}>
            <div className="grid-2" style={{ gap: 10 }}>
              <div><span style={{ fontSize: 12.2, color: "var(--muted)" }}>Predicted label (bất biến bởi MatchGate)</span><div className="mono" style={{ fontSize: 17, fontWeight: 800 }}>{routed.label}</div></div>
              <div><span style={{ fontSize: 12.2, color: "var(--muted)" }}>Decision state (từ p hiệu chỉnh)</span><div className="mono" style={{ fontSize: 17, fontWeight: 800 }}>{routed.decisionState}</div></div>
              <div><span style={{ fontSize: 12.2, color: "var(--muted)" }}>Bucket đầu ra của routing_v1</span><div className="mono" style={{ fontSize: 18, fontWeight: 900, color: "var(--blue)" }}>{routed.bucket}</div></div>
              <div><span style={{ fontSize: 12.2, color: "var(--muted)" }}>Chạy ReviewInsight / MatchGate?</span><div style={{ fontSize: 13.8, fontWeight: 700 }}>{routed.bucket === "product" || routed.bucket === "context_mismatch" ? "Chạy I2 + MatchGate" : routed.bucket === "service" ? "Chỉ chạy I2 (SER&ACC)" : "Không chạy I2/MatchGate"}</div></div>
            </div>
          </div>
        </div>

        <div className="card-subtle" style={{ padding: "11px 14px", fontSize: 13.6 }}>
          <strong>Nguyên tắc tách nhiệm vụ (PROJECT_SPEC §6.2):</strong> MatchGate không bao giờ đổi nhãn <code>SPAM</code> và không bị tính làm xác suất khớp từ <MathTex tex="p_{\text{NO}}" />.
        </div>
      </div>

      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow eyebrow--purple" style={{ fontSize: 12.8, marginBottom: 8 }}>
            Cổng thăng hạng MatchGate &amp; kết quả E09 (display_only)
          </div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 13.8 }}>
            <thead>
              <tr>
                <th>Tập kiểm tra MatchGate</th>
                <th className="num">Coverage</th>
                <th className="num">Precision</th>
                <th className="num">Recall</th>
                <th className="num">FRR</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Natural (302 dòng, 2 mismatch)</strong></td>
                <td className="num">{fmtPct(mg.natural.coverage)}</td>
                <td className="num">-</td>
                <td className="num">-</td>
                <td className="num"><strong>{fmtPct(mg.natural.false_rejection)}</strong> (3/247)</td>
              </tr>
              <tr className="row-highlight">
                <td><strong>Swap Stress Test (89 mismatch)</strong></td>
                <td className="num">{fmtPct(mg.swap.coverage)}</td>
                <td className="num"><strong>{fmtPct(mg.swap.precision)}</strong></td>
                <td className="num">{fmtPct(mg.swap.recall)}</td>
                <td className="num">{fmtPct(mg.swap.false_rejection)}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card-subtle" style={{ padding: "12px 14px" }}>
          <div className="card-title" style={{ fontSize: 14.8, marginBottom: 4 }}>Vì sao giữ MatchGate ở chế độ <code>display_only</code> (ML_SPEC §17.7)?</div>
          <p className="card-text" style={{ fontSize: 13.5, lineHeight: 1.46 }}>
            Cổng chính sách N19 trước G2a trên <strong>{mg.devPolicy.products} sản phẩm Dev</strong> giữ lại ({mg.devPolicy.items} mục) yêu cầu đồng thời <strong><MathTex tex="\operatorname{FRR} \le 5\%" /></strong>, <strong>≥ 10 cặp swap</strong> và <strong>Swap Recall ≥ 30%</strong> để bật <code>active</code>. Thực đo Dev: Swap Recall đạt <strong>{fmtPct(mg.devPolicy.swapRecall)}</strong> ({mg.devPolicy.swapGoldMismatchDetected}/{mg.devPolicy.swapGoldMismatch}, <strong>đạt</strong> ≥ 30%), nhưng tỷ lệ báo nhầm gold-MATCH là <strong><MathTex tex="\operatorname{FRR}" /> = {fmtPct(mg.devPolicy.falseRejection)}</strong> ({mg.devPolicy.goldMatchRejected}/{mg.devPolicy.goldMatch}, <strong>vượt</strong> ≤ 5%) nên khóa <code>display_only</code> (<strong>D-114</strong>). Đánh giá độc lập <strong>Test E09</strong> đạt nhận diện loại SP <strong>{fmtPct(mg.targetTypesTest30.accuracy)}</strong> (22/30 SP), Swap Precision <strong>{fmtPct(mg.swap.precision)}</strong>, Swap Recall <strong>{fmtPct(mg.swap.recall)}</strong> và Natural FRR <strong>{fmtPct(mg.natural.false_rejection)}</strong>; mức giảm −7,04 pp sai SP là thử nghiệm giả định active (<code>P1+R</code>).
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX N: End-to-End Policies & Dual Gold References
   ========================================================================= */
export function AppendixN() {
  const e2e = EV.endToEnd;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14, flex: 1 }}>
      <div className="grid-12" style={{ gap: 16, alignItems: "stretch" }}>
        <div className="col-7 card" style={{ padding: "14px 18px" }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 12.6, marginBottom: 8, textTransform: "none" }}>
            CHUẨN 1: <MathTex tex="C^*" /> SPAM (85 NHẬN ĐỊNH, 30 SP TEST, <MathTex tex="m_{\min} = 2" />)
          </div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 13.4 }}>
            <thead>
              <tr>
                <th>Chính sách (C* spam)</th>
                <th className="num">Nhiễm spam</th>
                <th className="num">Precision</th>
                <th className="num">Recall</th>
                <th className="num">Claim F1</th>
                <th className="num">Abst.</th>
              </tr>
            </thead>
            <tbody>
              {e2e.spamReference.map((p) => (
                <tr key={p.policy} className={p.policy === "P1" ? "row-highlight" : ""}>
                  <td><strong>{p.policy}</strong>: {p.labelVi}</td>
                  <td className="num" style={{ color: p.contamination > 0.1 ? "var(--orange)" : "var(--teal)", fontWeight: 800 }}>
                    {fmtPct(p.contamination)}
                  </td>
                  <td className="num">{fmtPct(p.precision)}</td>
                  <td className="num">{fmtPct(p.recall)}</td>
                  <td className="num"><strong>{fmtPct(p.f1)}</strong></td>
                  <td className="num">{fmtPct(p.abstention)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="col-5 card card-accent-violet" style={{ padding: "14px 18px", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
          <div>
            <div className="eyebrow eyebrow--purple" style={{ fontSize: 12.6, marginBottom: 6, textTransform: "none" }}>
              CHUẨN 2: <MathTex tex="C^*_{\text{rel}}" /> MATCH (91 NHẬN ĐỊNH)
            </div>
            <table className="vt-table vt-table--compact" style={{ fontSize: 13.2 }}>
              <thead>
                <tr>
                  <th>Chính sách</th>
                  <th className="num">Precision</th>
                  <th className="num">Recall</th>
                  <th className="num">Claim F1</th>
                </tr>
              </thead>
              <tbody>
                {e2e.matchReference.map((p) => (
                  <tr key={p.policy} className={p.policy === "P1" ? "row-highlight" : ""}>
                    <td><strong>{p.policy}</strong> ({p.displayed} hiển thị)</td>
                    <td className="num">{fmtPct(p.precision)}</td>
                    <td className="num">{fmtPct(p.recall)}</td>
                    <td className="num"><strong>{fmtPct(p.f1)}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-subtle" style={{ padding: "9px 12px", fontSize: 12.8, color: "var(--ink-700)" }}>
            <strong>Phân biệt 2 chuẩn (F06):</strong> Recall giữ nguyên 75,29% chỉ đúng trên chuẩn <code>C* spam</code> (85 nhận định); trên chuẩn <code>C*_rel match</code> (91 nhận định), Recall P1 giảm nhẹ −1,10 pp (74,73% → 73,63%) trong khi Precision tăng lên 88,16% và F1 tăng lên 80,24%.
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ gap: 18, flex: 1 }}>
        <div className="card card-accent-amber" style={{ padding: "14px 18px" }}>
          <div className="card-title" style={{ color: "var(--orange)", fontSize: 14.8 }}>Phân biệt quan trọng: Aggregate <MathTex tex="\Delta" /> vs Paired <MathTex tex="\Delta" /> (29 SP)</div>
          <p className="card-text" style={{ fontSize: 13.8 }}>
            Trên chuẩn <MathTex tex="C^*" /> spam, Precision gộp 30 SP tăng từ 80,00% (P0) → 84,21% (P1), tức hiệu tổng hợp <strong>+4,21 pp</strong> (P1 có 1/30 SP bỏ trống). Khi ghép cặp theo từng sản phẩm (29/30 SP có ít nhất 1 nhận định ở cả hai chính sách), chênh lệch ghép cặp là <strong>+{(e2e.pairedSpam["P1-P0"].precision.estimate * 100).toFixed(2).replace(".", ",")} pp</strong> [0,00; +5,82]. Giao thức C4 chỉ báo 95% CI mô tả, không chạy p-value.
          </p>
        </div>
        <div className="card card-accent-emerald" style={{ padding: "14px 18px" }}>
          <div className="card-title" style={{ fontSize: 14.8 }}>Tại sao <MathTex tex="P_{\text{rand}}" /> sụp Recall −10,12 pp và Oracle <MathTex tex="P^*" /> chỉ đạt F1 80,25%?</div>
          <p className="card-text" style={{ fontSize: 13.8 }}>
            Bỏ ngẫu nhiên 24,5% review làm giảm mạnh số nhận định đạt ngưỡng <MathTex tex="m_{\min} = 2" /> (80 → 66,55), kéo Recall sụt sâu (75,29% → <strong>65,18%</strong>) trong khi nhiễm spam vẫn gấp 2,3× P1 (<strong>10,46% vs 4,59%</strong>). Oracle <MathTex tex="P^*" /> chỉ tăng nhẹ F1 (+0,75 pp, CI [−1,73; +3,77] chứa 0) vì nút thắt chính nằm ở ReviewInsight I2 (28/33 lỗi đơn độc theo E06).
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX O: E06 Error Slices & Full 4×4 Robustness Table
   ========================================================================= */
export function AppendixO() {
  const { macroF1Rows, noSpamRecallRows } = partitionRobustnessEntries(EV.reviewguard.robustness);
  const e06 = EV.errorAnalysisE06;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12, flex: 1 }}>
      <div className="card" style={{ padding: "14px 18px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <div className="eyebrow eyebrow--orange" style={{ fontSize: 12.6 }}>
            Độ vững nhiễu E05: tách rõ hai thước đo &amp; hai tập mẫu (4 mô hình)
          </div>
          <span className="mono" style={{ fontSize: 12.5, color: "var(--muted)" }}>Không gộp Macro-F1 (3.963) với NO-SPAM Recall (2.911)</span>
        </div>
        <table className="vt-table vt-table--compact" style={{ fontSize: 13.2 }}>
          <thead>
            <tr>
              <th>Phép nhiễu có kiểm soát</th>
              <th>Độ đo &amp; Tập mẫu</th>
              <th className="num">M4 (PhoBERT)</th>
              <th className="num">M5 (ContextTrust)</th>
              <th className="num">M4-B (BamiBERT)</th>
              <th className="num">M4-V (ViSoBERT)</th>
            </tr>
          </thead>
          <tbody>
            {macroF1Rows.map((r) => (
              <tr key={r.perturbation} className={r.perturbation === "no_diacritics" ? "row-highlight" : ""}>
                <td><strong>{r.labelVi}</strong></td>
                <td><span className="pill pill-blue" style={{ fontSize: 11.2, padding: "1px 7px" }}><MathTex tex="\Delta\operatorname{Macro-F1}" /> (n=3.963)</span></td>
                {(["M4", "M5", "M4-B", "M4-V"] as const).map((m) => {
                  const rec = r.models[m];
                  return (
                    <td key={m} className="num">
                      {fmtPct(rec.perturbed)}{" "}
                      <span style={{ color: rec.delta <= -0.1 ? "var(--orange)" : "var(--muted)", fontWeight: 700 }}>
                        ({fmtPp(rec.delta)})
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
            {noSpamRecallRows.map((r) => (
              <tr key={r.perturbation} style={{ background: "var(--orange-tint)" }}>
                <td><strong>{r.labelVi}</strong></td>
                <td><span className="pill pill-amber" style={{ fontSize: 11.2, padding: "1px 7px" }}><MathTex tex="\Delta\text{NO-SPAM Recall}" /> (n=2.911)</span></td>
                {(["M4", "M5", "M4-B", "M4-V"] as const).map((m) => {
                  const rec = r.models[m];
                  return (
                    <td key={m} className="num">
                      {fmtPct(rec.perturbed)}{" "}
                      <span style={{ color: rec.delta < 0 ? "var(--orange)" : "var(--teal)", fontWeight: 700 }}>
                        ({fmtPp(rec.delta)})
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid-3" style={{ flex: 1, gap: 14 }}>
        <div className="card card-accent-violet" style={{ padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.5, color: "var(--purple)", marginBottom: 4 }}>Phân rã 33 lỗi đầu cuối E06 (F05)</div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 12.8 }}>
            <thead>
              <tr>
                <th style={{ padding: "5px 6px" }}>Nhóm nguyên nhân</th>
                <th className="num" style={{ padding: "5px 6px" }}>Sai (12)</th>
                <th className="num" style={{ padding: "5px 6px" }}>Sót (21)</th>
                <th className="num" style={{ padding: "5px 6px" }}>Tổng</th>
              </tr>
            </thead>
            <tbody>
              <tr className="row-highlight">
                <td style={{ padding: "4px 6px" }}><strong>Chỉ I2</strong></td>
                <td className="num" style={{ padding: "4px 6px" }}>9</td>
                <td className="num" style={{ padding: "4px 6px" }}>19</td>
                <td className="num" style={{ padding: "4px 6px" }}><strong>28 (84,8%)</strong></td>
              </tr>
              <tr>
                <td style={{ padding: "4px 6px" }}><strong>Phối hợp I2+M4</strong></td>
                <td className="num" style={{ padding: "4px 6px" }}>1 (U10)</td>
                <td className="num" style={{ padding: "4px 6px" }}>2 (both)</td>
                <td className="num" style={{ padding: "4px 6px" }}><strong>3 (9,1%)</strong></td>
              </tr>
              <tr>
                <td style={{ padding: "4px 6px" }}><strong>Chỉ M4</strong></td>
                <td className="num" style={{ padding: "4px 6px" }}>2 (U02,U09)</td>
                <td className="num" style={{ padding: "4px 6px" }}>0</td>
                <td className="num" style={{ padding: "4px 6px" }}><strong>2 (6,1%)</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="card card-accent-blue" style={{ padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.5, marginBottom: 4 }}>Lát cắt sàn TMĐT (E06)</div>
          <p className="card-text" style={{ fontSize: 13.5, lineHeight: 1.44 }}>
            • <strong>Shopee (n={fmtInt(e06.platformTestMacroF1.shopee.n)}):</strong> M4 <strong>{fmtPct(e06.platformTestMacroF1.shopee.M4)}</strong> vs M5 {fmtPct(e06.platformTestMacroF1.shopee.M5)} (−1,28 pp).<br />
            • <strong>Tiki (n={fmtInt(e06.platformTestMacroF1.tiki.n)}):</strong> M4 <strong>{fmtPct(e06.platformTestMacroF1.tiki.M4)}</strong> vs M5 <strong style={{ color: "var(--orange)" }}>{fmtPct(e06.platformTestMacroF1.tiki.M5)} (−7,94 pp)</strong>.<br />
            Mô tả Tiki thường dài và theo khuôn thông số, đi kèm SPAM-1 rất hiếm (0,26% trên Train Tiki).
          </p>
        </div>
        <div className="card card-accent-amber" style={{ padding: "12px 16px" }}>
          <div className="card-title" style={{ fontSize: 14.5, marginBottom: 4 }}>Chẩn đoán mô tả Live 2026 (E06)</div>
          <p className="card-text" style={{ fontSize: 13.5, lineHeight: 1.44 }}>
            Trên Live v1 (178 dòng, 49 lỗi), <strong>35/49 lỗi</strong> là NO-SPAM bị xếp <code>SPAM-3</code>. Phân tách mô tả theo độ dài: câu siêu ngắn <strong>≤ 5 từ ({e06.anchorAndLiveInsight.liveShortLe5Rows} dòng)</strong> đạt Accuracy <strong>{fmtPct(e06.anchorAndLiveInsight.liveShortLe5Acc)}</strong>, trong khi <strong>6–20 từ ({e06.anchorAndLiveInsight.liveMid6To20Rows} dòng)</strong> đạt <strong>{fmtPct(e06.anchorAndLiveInsight.liveMid6To20Acc)}</strong> (mối liên hệ mô tả, không kết luận nhân quả đơn lẻ).
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX P: System Architecture, Security & Azure Release-3 Operations
   ========================================================================= */
export function AppendixP() {
  const sp = R3.r05;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch", gap: 20 }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 12.8, marginBottom: 8 }}>
            Chuỗi bảo mật &amp; đóng gói release-3 ({R3.bundleId})
          </div>
          <ul className="clean-list" style={{ gap: 8 }}>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" /><span><strong>Trọng số an toàn:</strong> chỉ nạp <code>safetensors</code> (không pickle) và mảng cổ điển <code>.npy</code> với <code>allow_pickle=False</code>. Kiểm chứng SHA-256 toàn bundle trước khi <code>/readyz</code> trả HTTP 200 (tamper 1 byte fail-closed).</span></li>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" /><span><strong>Bảo vệ XSS &amp; CSP chặt:</strong> header <code>default-src &apos;self&apos;; object-src &apos;none&apos;; frame-ancestors &apos;none&apos;</code>; giao diện tuyệt đối không dùng <code>innerHTML</code>, tự chủ font <code>woff2</code> (0 CDN), thêm tiền tố công thức khi xuất CSV.</span></li>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" /><span><strong>Bản vá bảo mật D-128/D-129 &amp; R06:</strong> <code>{R3.audit.appFilesAllowed}/{R3.audit.appFilesAllowed}</code> tệp <code>/app</code> khớp allowlist, non-root UID 10001, quét <code>{R3.audit.layersScanned}</code> lớp OCI / <code>{fmtInt(R3.audit.layerFilesScanned)}</code> tệp cho <code>{R3.audit.credentialMatchesOutsideHfXet}</code> credential, <code>VIETTRUST_ENABLE_PRODUCT_IMPORT=0</code> tắt SSRF trên cloud.</span></li>
            <li style={{ fontSize: 13.8 }}><span className="list-dot" /><span><strong>Quyền riêng tư (SYSTEM_SPEC §6):</strong> không lưu database, không ghi văn bản review của người dùng vào log container.</span></li>
          </ul>
        </div>
        <div className="card-subtle" style={{ padding: "11px 14px", fontSize: 13.4 }}>
          <strong>Phiên bản công khai &amp; Rollback:</strong> Azure Container Apps đang chạy <strong>{R3.tag}</strong> (<code>{R3.bundleId}</code>, commit <code>{R3.shortCommit}</code>, Web App v2 + D-131, <strong>M4 + I2</strong>, MatchGate <code>display_only</code>, 6/6 trang xanh). ACR giữ nguyên <strong>{R3.rollback.tag}</strong> (<code>{R3.rollback.bundleId}</code>) làm rollback đã duyệt (loại <code>release-1</code>).
        </div>
      </div>

      <div className="col-6 card card-accent-emerald" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10, padding: "16px 20px" }}>
        <div>
          <div className="eyebrow" style={{ fontSize: 12.6, marginBottom: 8 }}>
            Kiểm định vận hành {R3.tag} (R03 Docker / R04 Cold-start / R05 Azure 5 phút)
          </div>
          <table className="vt-table vt-table--compact" style={{ fontSize: 13.4 }}>
            <thead>
              <tr>
                <th>Hạng mục kiểm đo ({R3.tag})</th>
                <th className="num">Thực đo</th>
                <th className="num">Ngân sách</th>
                <th>Đạt?</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>R04</strong> Cold start từ 0 replica → <code>/readyz</code></td>
                <td className="num"><strong>{R3.coldStartS.toFixed(2).replace(".", ",")}s</strong></td>
                <td className="num">≤ {R3.coldStartBudgetS}s</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
              <tr>
                <td><strong>R03</strong> RAM đỉnh Docker cục bộ 60s (<code>VmHWM</code> / <code>cgroup</code>)</td>
                <td className="num"><strong>{R3.memory.procSumVmHwmGiB.toFixed(2).replace(".", ",")} GiB</strong> ({R3.memory.cgroupPeakGiB.toFixed(2).replace(".", ",")} GiB)</td>
                <td className="num">≤ {R3.memory.budgetGiB.toFixed(1).replace(".", ",")} GiB</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
              <tr>
                <td><strong>R05</strong> <code>/api/v1/analyze</code> p95</td>
                <td className="num"><strong>{sp.endpoints.analyze.p95s.toFixed(4).replace(".", ",")}s</strong> (p50 {sp.endpoints.analyze.p50s.toFixed(4).replace(".", ",")})</td>
                <td className="num">≤ {sp.endpoints.analyze.budgetS.toFixed(1).replace(".", ",")}s</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
              <tr>
                <td><code>/api/v1/explain</code> p95</td>
                <td className="num"><strong>{sp.endpoints.explain.p95s.toFixed(4).replace(".", ",")}s</strong> (p50 {sp.endpoints.explain.p50s.toFixed(4).replace(".", ",")})</td>
                <td className="num">≤ {sp.endpoints.explain.budgetS}s</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
              <tr>
                <td><code>/api/v1/product/analyze</code> (50 review) p95</td>
                <td className="num"><strong>{sp.endpoints.product50.p95s.toFixed(4).replace(".", ",")}s</strong> (p50 {sp.endpoints.product50.p50s.toFixed(4).replace(".", ",")})</td>
                <td className="num">≤ {sp.endpoints.product50.budgetS}s</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
              <tr>
                <td><code>/api/v1/batch</code> (200 review) max</td>
                <td className="num"><strong>{sp.endpoints.batch200.maxS.toFixed(4).replace(".", ",")}s</strong> (p50 {sp.endpoints.batch200.p50s.toFixed(4).replace(".", ",")})</td>
                <td className="num">≤ {sp.endpoints.batch200.budgetS}s</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 11.2, padding: "1px 7px" }}>PASS</span></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card-subtle" style={{ padding: "10px 14px", fontSize: 13.2, lineHeight: 1.44 }}>
          <strong>Phạm vi &amp; diễn giải đúng R05 ({R3.tag}, 5 phút, {sp.concurrentUsers} user đồng thời):</strong> {sp.totalRequests} yêu cầu → <strong className="mono">{sp.http200}</strong> HTTP 200 thành công, <strong className="mono">{sp.http429}</strong> HTTP 429 (chủ động từ chối do rate-limit chống quá tải, không gọi là &ldquo;100% thành công&rdquo;), <strong className="mono">{sp.http5xx}</strong> lỗi 5xx/timeout; chỉ chứng minh tải nhẹ 2 user trong 5 phút, chưa đo tải lớn sản xuất.
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX Q: Academic References / Bibliography (Verified from references.bib)
   ========================================================================= */
export function AppendixQ() {
  const refGroups = [
    {
      title: "1. Bộ dữ liệu & Bài toán đánh giá tiếng Việt",
      color: "var(--teal)",
      items: [
        { cite: "Dinh, Luu & Nguyen (2022)", detail: "Detecting Spam Reviews on Vietnamese E-Commerce Websites. ACIIDS 2022, Springer, pp. 595–607. (ViSpamReviews)" },
        { cite: "Dinh & Luu (2024)", detail: "Metadata Integration for Spam Reviews Detection on Vietnamese E-Commerce Websites. Int. J. Asian Language Processing, 34(1), 2450002." },
        { cite: "Kim Thi-Thanh Nguyen et al. (2021)", detail: "Span Detection for Aspect-Based Sentiment Analysis in Vietnamese. PACLIC 35, pp. 318–328. (UIT-ViSD4SA)" },
        { cite: "Phan et al. (2021)", detail: "SA2SL: From Aspect-Based Sentiment Analysis to Social Listening System for Business Intelligence. KSEM 2021, Springer, pp. 647–658. (UIT-ViSFD, loại trừ rò rỉ)" },
        { cite: "Jindal & Liu (2008)", detail: "Opinion Spam and Analysis. ACM WSDM 2008, pp. 219–230." },
      ],
    },
    {
      title: "2. Mô hình ngôn ngữ & Học sâu",
      color: "var(--blue)",
      items: [
        { cite: "Vaswani et al. (2017)", detail: "Attention Is All You Need (Scaled Dot-Product Attention). NeurIPS 2017, pp. 5998–6008." },
        { cite: "Nguyen & Nguyen (2020)", detail: "PhoBERT: Pre-trained language models for Vietnamese. Findings of EMNLP 2020, pp. 1037–1042. (MIT)" },
        { cite: "Vu et al. (2018)", detail: "VnCoreNLP: A Vietnamese Natural Language Processing Toolkit. NAACL-HLT 2018, pp. 56–60. (RDRSegmenter)" },
        { cite: "Nguyen et al. (2023)", detail: "ViSoBERT: A Pre-Trained Language Model for Vietnamese Social Media Text Processing. EMNLP 2023." },
        { cite: "Nguyen et al. (2026)", detail: "BamiBERT: A New BERT-based Language Model for Vietnamese. arXiv:2607.02259." },
        { cite: "Loshchilov & Hutter (2019)", detail: "Decoupled Weight Decay Regularization (AdamW). ICLR 2019." },
        { cite: "Menon et al. (2021)", detail: "Long-tail Learning via Logit Adjustment. ICLR 2021." },
      ],
    },
    {
      title: "3. Hiệu chỉnh, Giải thích & Thống kê",
      color: "var(--purple)",
      items: [
        { cite: "Guo et al. (2017)", detail: "On Calibration of Modern Neural Networks (Temperature Scaling). ICML 2017, pp. 1321–1330." },
        { cite: "Efron & Tibshirani (1993)", detail: "An Introduction to the Bootstrap. Chapman & Hall." },
        { cite: "Holm (1979)", detail: "A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65–70." },
        { cite: "Cohen (1960) / Wilson (1927)", detail: "A Coefficient of Agreement for Nominal Scales (κ, Educ. Psychol. Meas. 20) & Probable Inference (JASA 22)." },
        { cite: "Cortes & Vapnik (1995) / Ke et al. (2017)", detail: "Support-Vector Networks (Machine Learning 20) & LightGBM (NIPS 2017)." },
        { cite: "Zeiler & Fergus (2014)", detail: "Visualizing and Understanding Convolutional Networks (Mask Occlusion). ECCV 2014." },
      ],
    },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 22, flex: 1, alignItems: "stretch" }}>
      {refGroups.map((g) => (
        <div key={g.title} className="card" style={{ borderTop: `4px solid ${g.color}`, padding: "18px 20px", display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ fontSize: 16.5, fontWeight: 760, color: g.color }}>{g.title}</div>
          <ul className="clean-list" style={{ gap: 11, flex: 1, justifyContent: "space-between" }}>
            {g.items.map((item) => (
              <li key={item.cite} style={{ fontSize: 14.2, lineHeight: 1.44 }}>
                <span className="list-dot" style={{ background: g.color, marginTop: 7 }} />
                <span>
                  <strong style={{ color: "var(--ink)" }}>{item.cite}:</strong> {item.detail}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
