import { useMemo, useState } from "react";
import { LearningCurveChart } from "../components/Charts";
import { MathTex } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import { RELEASE3_DEPLOYED as R3 } from "../data/release3";
import {
  computeMetricsFromConfusion,
  copyContainment5Gram,
  fmtInt,
  fmtPct,
  LABELS,
  projectLightV2,
  selectDescriptionWindows,
} from "../lib/math";

/* =========================================================================
   APPENDIX A: Dataset Audit & Leakage Findings
   ========================================================================= */
export function AppendixA() {
  const vs = EV.datasets.vispamreviews;
  const uit = EV.datasets.uitVisd4sa;
  const ve = EV.datasets.viettrustEval;
  const vl = EV.datasets.viettrustLive;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-7 card" style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        <div>
          <span className="pill pill-violet" style={{ marginBottom: 10 }}>5 BỘ DỮ LIỆU & ĐÚNG VAI TRÒ KHOA HỌC</span>
          <table className="vt-table" style={{ fontSize: 15 }}>
            <thead>
              <tr>
                <th>Bộ dữ liệu</th>
                <th>Vai trò chính thức</th>
                <th className="num">Tổng dòng</th>
                <th className="num">Chia tập / SP</th>
              </tr>
            </thead>
            <tbody>
              <tr className="row-highlight">
                <td>ViSpamReviews (P_bench)</td>
                <td>Huấn luyện, CV, hiệu chỉnh & Test ReviewGuard</td>
                <td className="num">{fmtInt(vs.benchmarkTotal)}</td>
                <td className="num">14.284 / 1.589 / 3.963</td>
              </tr>
              <tr>
                <td>UIT-ViSD4SA</td>
                <td>Huấn luyện & Test ReviewInsight (30 cặp)</td>
                <td className="num">{fmtInt(uit.splits.total)}</td>
                <td className="num">7.785 / 1.112 / 2.225</td>
              </tr>
              <tr>
                <td>VietTrust-Eval</td>
                <td>Đánh giá chuyển miền I2 & đầu cuối E2E (rút từ Train)</td>
                <td className="num">{fmtInt(ve.dev.reviews + ve.test.reviews)}</td>
                <td className="num">Dev 10 SP, Test 30 SP</td>
              </tr>
              <tr>
                <td>VietTrust-Swap</td>
                <td>Stress-test ghép cặp sai sản phẩm cho MatchGate</td>
                <td className="num">{fmtInt(ve.swapDevPairs + ve.swapTestPairs)}</td>
                <td className="num">Dev 84, Test 302 cặp</td>
              </tr>
              <tr>
                <td>VietTrust-Live + Anchor</td>
                <td>Mô tả dịch chuyển thời gian 2026 & lệch người gán (RQ3c)</td>
                <td className="num">{fmtInt(vl.v1Reviews + vl.v3Reviews + vl.anchorRows)}</td>
                <td className="num">178 v1, 37 v3, 167 anchor</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="grid-2" style={{ gap: 14 }}>
          <div className="card-subtle" style={{ padding: 14 }}>
            <div className="card-title" style={{ fontSize: 16 }}>Phân bố lớp theo sàn (Train)</div>
            <table className="vt-table" style={{ fontSize: 14 }}>
              <thead>
                <tr>
                  <th>Sàn</th>
                  <th className="num">NO-SPAM</th>
                  <th className="num">SPAM-1</th>
                  <th className="num">SPAM-2</th>
                  <th className="num">SPAM-3</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong>Shopee</strong> ({fmtInt(vs.platformTrainRows.shopee)})</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.shopee["NO-SPAM"], 1)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.shopee["SPAM-1"], 2)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.shopee["SPAM-2"], 1)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.shopee["SPAM-3"], 1)}</td>
                </tr>
                <tr>
                  <td><strong>Tiki</strong> ({fmtInt(vs.platformTrainRows.tiki)})</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.tiki["NO-SPAM"], 1)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.tiki["SPAM-1"], 2)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.tiki["SPAM-2"], 1)}</td>
                  <td className="num">{fmtPct(vs.platformTrainShares.tiki["SPAM-3"], 1)}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="card-subtle" style={{ padding: 14 }}>
            <div className="card-title" style={{ fontSize: 16 }}>Kiểm định trùng lặp & biên độ đồng thuận</div>
            <ul className="clean-list" style={{ gap: 6 }}>
              <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span>Trùng khớp chính xác ViSpam ↔ UIT-ViSD4SA: <strong className="mono">{uit.vispamExactOverlap}</strong> dòng.</span></li>
              <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span>Điểm tham chiếu đồng thuận ViSpam (D-36): κ nhị phân <strong className="mono">{vs.kappaBinaryAuthor}</strong>, κ 4 lớp <strong className="mono">{vs.kappaFourClassAuthor}</strong> (không gọi là “trần tuyệt đối”).</span></li>
              <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span>Hiệu chuẩn gán nhãn nhóm trên UIT-ViSD4SA: F1 <strong className="mono">{fmtPct(ve.calibAnnotatorUitF1.annotatorA, 1)}</strong> &amp; <strong className="mono">{fmtPct(ve.calibAnnotatorUitF1.annotatorB, 1)}</strong>.</span></li>
            </ul>
          </div>
        </div>
      </div>

      <div className="col-5" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div className="card card-accent-rose">
          <div className="card-title" style={{ color: "var(--rose-700)" }}>3 phát hiện kiểm toán (tách cấu trúc, rò rỉ &amp; tiền xử lý)</div>
          <ul className="clean-list" style={{ gap: 9 }}>
            <li style={{ fontSize: 15 }}>
              <span className="list-dot" style={{ background: "var(--rose-600)" }} />
              <span><strong>Chồng lấn sản phẩm 99,3% (cấu trúc split):</strong> {fmtInt(vs.overlapWithTrain.testRows)}/{fmtInt(vs.overlapWithTrain.testTotal)} dòng Test ({String(vs.overlapWithTrain.testPct).replace(".", ",")}%) thuộc sản phẩm có trong Train; không tự chứng minh leakage/học thuộc nhưng buộc dùng Group CV (1.637 nhóm, D-23) cho sản phẩm mới.</span>
            </li>
            <li style={{ fontSize: 15 }}>
              <span className="list-dot" style={{ background: "var(--rose-600)" }} />
              <span><strong>Cấm UIT-ViSFD (rủi ro rò rỉ trực tiếp):</strong> {fmtInt(uit.visfdOverlapTexts)}/{fmtInt(uit.splits.total)} câu UIT-ViSD4SA trùng với UIT-ViSFD nhưng chỉ {fmtInt(uit.visfdSameSplitTexts)} nằm cùng tập chia → trộn thêm gây rò rỉ Test trực tiếp.</span>
            </li>
            <li style={{ fontSize: 15 }}>
              <span className="list-dot" style={{ background: "var(--amber-600)" }} />
              <span><strong>19.870 thô → 19.836 P_bench (lỗi tiền xử lý):</strong> {vs.droppedStopwordRows} dòng bị rỗng sau bộ lọc stopword gốc. Nhóm giữ quần thể chuẩn 19.836 nhưng <strong>chỉ đọc cột raw</strong> (không huấn luyện trên <code>clean_*</code>).</span>
            </li>
          </ul>
        </div>
        <div className="card card-accent-amber" style={{ flex: 1 }}>
          <div className="card-title" style={{ color: "var(--amber-700)" }}>Công khai quy trình gán nhãn (D-119/D-120) &amp; giới hạn</div>
          <p className="card-text" style={{ fontSize: 14.8 }}>
            1. <strong>Quy trình gán nhãn minh bạch (D-119, D-120):</strong> A04 (Eval Dev, 10 SP / 84 review) gán mù 2 người; A05/A06 (Eval Test 30 SP, Swap, Live, Anchor) SV1 gán độc lập, SV2 rà từng dòng bản nháp AI local, 570 bất đồng thống nhất từ đề xuất AI đã hai thành viên duyệt.<br />
            2. <strong>Bất đối xứng sàn &amp; UIT-ViSD4SA:</strong> cấm dùng <code>platform</code> làm đầu vào ReviewGuard (SPAM-3 Shopee 27,3% vs Tiki 5,25%); UIT-ViSD4SA có {fmtInt(uit.conflictingPolarityTrain)} dòng Train xung đột cực tính → dùng đa nhãn 30 cặp độc lập.
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX B: Vietnamese NLP & project_light_v2 Interactive Tester
   ========================================================================= */
export function AppendixB() {
  const [rawInput, setRawInput] = useState(
    "Hàng   đẹp &amp; chắc chắn!!!   Giao hàng &quot;siêu nhanh&quot;, không hề ọp ẹp 👍",
  );
  const [descInput, setDescInput] = useState(
    "Tai nghe không dây chống ồn chủ động, hàng đẹp chắc chắn, hộp sạc gọn nhẹ pin trâu 30 giờ.",
  );

  const normalized = useMemo(() => projectLightV2(rawInput), [rawInput]);
  const copyScore = useMemo(() => copyContainment5Gram(rawInput, descInput), [rawInput, descInput]);

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span className="pill pill-blue">CHUỖI TẤT ĐỊNH project_light_v2 (DATA_SPEC §9)</span>
          <span className="pill pill-slate mono">D-38, 1 lượt HTML</span>
        </div>

        <ol style={{ margin: 0, paddingLeft: 20, display: "flex", flexDirection: "column", gap: 8, fontSize: 16, color: "var(--ink-800)", lineHeight: 1.45 }}>
          <li><strong>Giải mã thực thể HTML đúng 1 lượt (D-38):</strong> tránh double-unescape với chuỗi chứa <code>&amp;amp;lt;</code>.</li>
          <li><strong>Chuẩn hóa Unicode NFC:</strong> thống nhất dấu thanh tiếng Việt dựng sẵn vs tổ hợp (tránh vỡ token).</li>
          <li><strong>Gộp khoảng trắng Unicode → 1 dấu cách ASCII</strong> và cắt biên (trim).</li>
          <li><strong>Loại bỏ ký tự điều khiển C0/C1</strong> (<code>U+0000–001F</code>, <code>U+007F–009F</code>).</li>
          <li><strong>Giữ nguyên dấu câu, chữ hoa/thường, emoji và stopword:</strong> dấu câu lặp, emoji và hư từ (<em>không, chưa, chỉ</em>) là tín hiệu cốt lõi của SPAM-3 và phủ định cảm xúc.</li>
        </ol>

        <table className="vt-table" style={{ fontSize: 14.5 }}>
          <thead>
            <tr>
              <th>Nhánh mô hình</th>
              <th>Biến đổi sau <code>project_light_v2</code></th>
              <th>Cắt độ dài</th>
            </tr>
          </thead>
          <tbody>
            <tr className="row-highlight">
              <td><strong>PhoBERT (M4, M5, I2)</strong></td>
              <td>Tách từ bằng <code>VnCoreNLP RDRSegmenter</code> (<code>giao_hàng</code>)</td>
              <td>≤ 254 BPE (cắt theo đơn vị từ)</td>
            </tr>
            <tr>
              <td><strong>ViSoBERT / BamiBERT</strong></td>
              <td>Văn bản thô sau <code>project_light_v2</code> (SentencePiece)</td>
              <td>≤ 254 subword + 2 đặc biệt</td>
            </tr>
            <tr>
              <td><strong>TF-IDF (M1–M2w)</strong></td>
              <td>Giữ nguyên hoa/thường (<code>lowercase=False</code> mặc định; lowercase chỉ ở thử nghiệm phụ D-78 trên M1) + word (1–2) &amp; char_wb (3–5) trong fold</td>
              <td>fit thuần trong tập huấn luyện</td>
            </tr>
          </tbody>
        </table>

        <div className="card-subtle" style={{ padding: 12, fontSize: 14.5, color: "var(--ink-700)" }}>
          <strong>Vì sao không xóa stopword?</strong> Xóa stopword đã làm rỗng {EV.datasets.vispamreviews.droppedStopwordRows} dòng gốc của ViSpamReviews và phá hủy cấu trúc phủ định tiếng Việt (<em>“không tốt” → “tốt”</em>).
        </div>
      </div>

      <div className="col-6 card card-accent-amber" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span className="sim-badge">INTERACTIVE LAB: THỬ TRỰC TIẾP project_light_v2 &amp; COPY 5-GRAM</span>
          </div>
          <label style={{ display: "block", fontSize: 14, fontWeight: 700, color: "var(--ink-700)", marginBottom: 6 }}>
            Văn bản review thô (nhập thử entity HTML, khoảng trắng thừa, emoji):
          </label>
          <textarea
            value={rawInput}
            onChange={(e) => setRawInput(e.target.value)}
            rows={3}
            style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1.5px solid var(--slate-border)", fontSize: 15, fontFamily: "var(--font-sans)", resize: "none" }}
          />
          <label style={{ display: "block", fontSize: 14, fontWeight: 700, color: "var(--ink-700)", margin: "10px 0 6px" }}>
            Mô tả sản phẩm (để tính <code>copy_containment_5gram</code> dùng trong M1c / M5):
          </label>
          <textarea
            value={descInput}
            onChange={(e) => setDescInput(e.target.value)}
            rows={2}
            style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1.5px solid var(--slate-border)", fontSize: 14.5, fontFamily: "var(--font-sans)", resize: "none" }}
          />
        </div>

        <div className="card-subtle" style={{ padding: 14, background: "#f8fafc" }}>
          <div style={{ fontSize: 13, fontWeight: 800, color: "var(--blue-700)", textTransform: "uppercase", marginBottom: 4 }}>
            Đầu ra sau project_light_v2 ({normalized.length} ký tự):
          </div>
          <div className="mono" style={{ fontSize: 14.5, color: "var(--ink-950)", background: "#fff", padding: "8px 10px", borderRadius: 8, border: "1px solid var(--slate-border)", wordBreak: "break-word" }}>
            {normalized || "(rỗng)"}
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 12 }}>
            <span style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink-700)" }}>
              Tỷ lệ chứa char 5-gram trong mô tả (<code>copy_containment</code>):
            </span>
            <span className={`pill mono ${copyScore >= 0.5 ? "pill-rose" : "pill-emerald"}`}>
              {fmtPct(copyScore, 1)}
            </span>
          </div>
        </div>

        <div className="card-subtle" style={{ padding: 12, fontSize: 14.5 }}>
          <strong>Phát hiện thực nghiệm (Train):</strong> SPAM-1 có tỷ lệ chép mô tả &gt; 80% ở mức <strong className="mono">{fmtPct(EV.datasets.vispamreviews.copyContainmentTrain["SPAM-1"].share_gt_0_8, 2)}</strong> (trung bình {fmtPct(EV.datasets.vispamreviews.copyContainmentTrain["SPAM-1"].mean, 1)}) so với chỉ <strong className="mono">{fmtPct(EV.datasets.vispamreviews.copyContainmentTrain["NO-SPAM"].share_gt_0_8, 2)}</strong> ở NO-SPAM.
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX C: TF-IDF & Classical Baselines (M0–M3, M1c)
   ========================================================================= */
export function AppendixC() {
  const models = ["M0", "M3", "M1", "M1w", "M2", "M2w", "M1c"] as const;
  const labels: Record<string, string> = {
    M0: "Majority class (NO-SPAM)",
    M3: "LightGBM (12 đặc trưng thủ công)",
    M1: "TF-IDF word+char + Logistic Reg",
    M1w: "TF-IDF + Logistic Reg (balanced)",
    M2: "TF-IDF + LinearSVC",
    M2w: "TF-IDF + LinearSVC (balanced)",
    M1c: "M1 + ngữ cảnh rẻ (copy_containment + one-hot cat)",
  };
  const lookup = (model: string, manifest: string) =>
    EV.reviewguard.classicalCv.find((r) => r.model === model && r.manifest === manifest);
  const testLookup = (model: string) => EV.reviewguard.testLeaderboard.find((r) => r.model === model);
  const m1Cv5 = lookup("M1", "cv5_row")?.macroF1 ?? 0;
  const m1wCv5 = lookup("M1w", "cv5_row")?.macroF1 ?? 0;
  const m2Cv5 = lookup("M2", "cv5_row")?.macroF1 ?? 0;
  const m2wCv5 = lookup("M2w", "cv5_row")?.macroF1 ?? 0;
  const m2wTest = testLookup("M2w")?.macroF1 ?? 0;
  const m1cCv3 = lookup("M1c", "cv3_row")?.macroF1 ?? 0;
  const m1cGcv3 = lookup("M1c", "gcv3_product")?.macroF1 ?? 0;
  const m1Test = testLookup("M1")?.macroF1 ?? 0;
  const m1cTest = testLookup("M1c")?.macroF1 ?? 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18, flex: 1 }}>
      <div className="card" style={{ flex: 1 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <span className="pill pill-blue">TOÀN BỘ THANG CỔ ĐIỂN TRÊN 4 CHẾ ĐỘ CV (TRAIN) &amp; TEST HELD-OUT</span>
          <span className="pill pill-slate mono">Vectorizer + Normalizer fit thuần trong từng fold</span>
        </div>
        <table className="vt-table" style={{ fontSize: 15.5 }}>
          <thead>
            <tr>
              <th>Mô hình</th>
              <th>Đặc trưng &amp; Bộ phân lớp</th>
              <th className="num">C chọn</th>
              <th className="num">cv5_row</th>
              <th className="num">gcv5_prod</th>
              <th className="num">cv3_row</th>
              <th className="num">gcv3_prod</th>
              <th className="num">Test F1 (n=3.963)</th>
            </tr>
          </thead>
          <tbody>
            {models.map((m) => {
              const r5 = lookup(m, "cv5_row");
              const g5 = lookup(m, "gcv5_product");
              const r3 = lookup(m, "cv3_row");
              const g3 = lookup(m, "gcv3_product");
              const te = testLookup(m);
              return (
                <tr key={m} className={m === "M2w" ? "row-highlight" : ""}>
                  <td><strong>{m}</strong></td>
                  <td>{labels[m]}</td>
                  <td className="num">{r5?.C ?? r3?.C ?? "-"}</td>
                  <td className="num">{r5 ? fmtPct(r5.macroF1) : "-"}</td>
                  <td className="num">{g5 ? fmtPct(g5.macroF1) : "-"}</td>
                  <td className="num">{r3 ? fmtPct(r3.macroF1) : "-"}</td>
                  <td className="num">{g3 ? fmtPct(g3.macroF1) : "-"}</td>
                  <td className="num"><strong>{te ? fmtPct(te.macroF1) : "-"}</strong></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="grid-3">
        <div className="card card-accent-blue">
          <div className="card-title">Tinh chỉnh công bằng trước C1</div>
          <p className="card-text" style={{ fontSize: 15.5 }}>
            Mỗi mô hình tuyến tính quét lưới điều chuẩn <code>C ∈ &#123;0.5, 1, 2&#125;</code> thuần trên <code>cv5_row</code> (mặc định giữ nguyên hoa/thường <code>lowercase=False</code>). <strong>M2w</strong> (LinearSVC cân bằng, <code>C = 0.5</code>) thắng nhánh cổ điển (<code>cv5_row</code> {fmtPct(m2wCv5)}, Test {fmtPct(m2wTest)}) nên làm mốc đối chứng C1 với M4.
          </p>
        </div>
        <div className="card card-accent-emerald">
          <div className="card-title">Vì sao M1w/M2w giúp cổ điển nhưng L1 không giúp PhoBERT?</div>
          <p className="card-text" style={{ fontSize: 15.5 }}>
            Mô hình tuyến tính trên n-gram thưa bị biên quyết định lệch nặng về lớp đa số (73,5%), nên trọng số lớp cân bằng đẩy <code>cv5_row</code> F1 từ {fmtPct(m1Cv5)} → {fmtPct(m1wCv5)} (M1w) và {fmtPct(m2Cv5)} → {fmtPct(m2wCv5)} (M2w). Ngược lại, PhoBERT biểu diễn ngữ nghĩa dày đã tách biên tốt ở L0.
          </p>
        </div>
        <div className="card card-accent-amber">
          <div className="card-title">Đối chứng ngữ cảnh rẻ (M1c vs M1)</div>
          <p className="card-text" style={{ fontSize: 15.5 }}>
            Bổ sung đúng 2 tín hiệu ngữ cảnh rẻ (<code>copy_containment</code> 5-gram + one-hot danh mục, <code>C = 2</code>) được đánh giá trên <code>cv3_row</code> ({fmtPct(m1cCv3)}) và <code>gcv3_product</code> ({fmtPct(m1cGcv3)}); trên Test held-out, M1c ({fmtPct(m1cTest)}) chỉ nhỉnh hơn M1 ({fmtPct(m1Test)}) đúng <strong>+{((m1cTest - m1Test) * 100).toFixed(2)} pp</strong>.
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX D: Transformer Backbone Screen (39 Fits)
   ========================================================================= */
export function AppendixD() {
  const bs = EV.reviewguard.backboneScreen;
  const rows = bs.candidates;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-7 card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <span className="pill pill-blue">SÀNG LỌC N03: 3 BACKBONE × LƯỚI LR × 3 FOLD (cv3_row, 39 LƯỢT FIT)</span>
        </div>
        <table className="vt-table" style={{ fontSize: 15 }}>
          <thead>
            <tr>
              <th>Backbone</th>
              <th className="num">LR</th>
              <th className="num">Macro-F1</th>
              <th className="num">SPAM-1 F1</th>
              <th className="num">SPAM-2 F1</th>
              <th className="num">NLL</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const isWinnerBStar = r.backbone === bs.selectedBackbone && r.selected;
              return (
                <tr key={`${r.backbone}-${r.lr}`} className={isWinnerBStar ? "row-highlight" : ""}>
                  <td><strong>{r.backbone}</strong></td>
                  <td className="num">{r.lr.toExponential(0)}</td>
                  <td className="num"><strong>{fmtPct(r.macroF1)}</strong></td>
                  <td className="num">{fmtPct(r.spam1F1)}</td>
                  <td className="num">{fmtPct(r.spam2F1)}</td>
                  <td className="num">{r.nll.toFixed(4)}</td>
                  <td>
                    {isWinnerBStar ? (
                      <span className="pill pill-emerald" style={{ fontSize: 12.5 }}>Chọn B*</span>
                    ) : r.selected ? (
                      <span className="pill pill-slate" style={{ fontSize: 12 }}>LR tốt nhất</span>
                    ) : (
                      "-"
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="col-5" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div className="card card-accent-blue">
          <div className="card-title">Quy tắc chọn B* &amp; Giấy phép (ML_SPEC §7.3)</div>
          <ul className="clean-list" style={{ gap: 8 }}>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>vinai/phobert-base</strong> (MIT, 135M tham số) đạt cao nhất <strong>{fmtPct(rows.find((r) => r.backbone === "phobert" && r.selected)?.macroF1 ?? 0)}</strong> ở <code>lr = 2e-5</code>, vượt <strong>BamiBERT</strong> ({fmtPct(rows.find((r) => r.backbone === "bamibert" && r.selected)?.macroF1 ?? 0)}, +{(((rows.find((r) => r.backbone === "phobert" && r.selected)?.macroF1 ?? 0) - (rows.find((r) => r.backbone === "bamibert" && r.selected)?.macroF1 ?? 0)) * 100).toFixed(2).replace(".", ",")} pp) và <strong>ViSoBERT</strong> ({fmtPct(rows.find((r) => r.backbone === "visobert" && r.selected)?.macroF1 ?? 0)}, +{(((rows.find((r) => r.backbone === "phobert" && r.selected)?.macroF1 ?? 0) - (rows.find((r) => r.backbone === "visobert" && r.selected)?.macroF1 ?? 0)) * 100).toFixed(2).replace(".", ",")} pp).</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span>Biên phân định đăng ký trước: <strong>0,50 pp</strong> (0,005); PhoBERT thắng rõ biên nên được chọn làm B* cho cả M4 và M5.</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span>Xác nhận trên Test sau này: M4 PhoBERT <strong>77,18%</strong> &gt; M4-B BamiBERT <strong>76,53%</strong> &gt; M4-V ViSoBERT <strong>73,37%</strong>.</span></li>
          </ul>
        </div>
        <div className="card card-accent-amber" style={{ flex: 1 }}>
          <div className="card-title" style={{ color: "var(--amber-700)" }}>Trả lời phản biện về ViSoBERT (79,06) &amp; LLM</div>
          <p className="card-text" style={{ fontSize: 15.5 }}>
            <strong>1. Vì sao không so trực tiếp với 79,06 trong bài báo ViSoBERT?</strong> Bài báo EMNLP 2023 dùng quy trình tách tập/tiền xử lý riêng không khớp P_bench. Trong cùng giao thức kiểm soát của nhóm, PhoBERT dẫn đầu; nhưng ViSoBERT bền hơn khi mất dấu tiếng Việt (−22,11 pp vs −32,31 pp).<br /><br />
            <strong>2. Vì sao không dùng LLM (GPT/Gemini/Llama) để phân loại?</strong> D-28 &amp; SYSTEM_SPEC §7 yêu cầu chạy offline hoàn toàn trong container 2 vCPU / 4 GiB CPU (không GPU, không gửi review ra API ngoài, độ trễ 50 review ≤ {EV.servingPerformance.endpoints.product50.budgetS}s, xác suất hiệu chỉnh tất định).
          </p>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX E: M4 Deep Dive & Word-Mask Occlusion
   ========================================================================= */
export function AppendixE() {
  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <span className="pill pill-blue" style={{ marginBottom: 10 }}>CHI TIẾT KIẾN TRÚC M4 (src/reviewtrust/models/neural.py)</span>
          <div className="formula-box" style={{ marginBottom: 12, padding: "12px 16px" }}>
            <MathTex display tex={"\\begin{aligned}\\mathbf{h}_r &= \\frac{\\sum_{i=1}^{L} m_i \\mathbf{h}_i}{\\max\\!\\left(\\sum_{i=1}^{L} m_i,\\, 1\\right)} \\in \\mathbb{R}^{768} \\\\[6pt] \\mathbf{u} &= \\text{Dropout}_{0,2}\\!\\left(\\text{GELU}\\!\\left(\\text{LayerNorm}(\\mathbf{W}_p \\mathbf{h}_r + \\mathbf{b}_p)\\right)\\right) \\in \\mathbb{R}^{256}\\end{aligned}"} />
          </div>
          <ul className="clean-list" style={{ gap: 10 }}>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Masked Mean Pooling vs <code>&lt;s&gt;</code>/pooler_output (R1):</strong> bỏ qua token đặc biệt (<code>&lt;s&gt;</code>, <code>&lt;/s&gt;</code>, <code>&lt;pad&gt;</code>) bằng <code>content_mask</code> <MathTex tex="m_i \in \{0,1\}" /> giúp gom tín hiệu đều trên review dài thay vì chỉ dồn vào một token đầu.</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Cắt theo đơn vị từ (whole-word-unit truncation):</strong> không cắt đôi từ ghép tách bởi VnCoreNLP (<code>giao_hàng</code>) khi vượt 254 token BPE, tránh tạo subword cụt vô nghĩa.</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Tổng tham số:</strong> <strong className="mono">{fmtInt(EV.reviewguard.architectureParams.M4)}</strong> tham số (PhoBERT-base 135,0M + đầu chiếu 768→256→4 chỉ ~198k tham số).</span></li>
          </ul>
        </div>
        <div className="card-subtle" style={{ padding: 14 }}>
          <div className="card-title" style={{ fontSize: 16 }}>Khác biệt chính giữa M4 và R1 (tái lập tác giả)</div>
          <p className="card-text" style={{ fontSize: 14.5 }}>
            R1 đọc cột <code>clean_tokenized_comment</code> đã xóa stopword, dùng <code>pooler_output</code> và early stopping trên Dev → Test 3-seed đạt <strong>68,35 ± 0,55%</strong>. M4 đọc văn bản thô chuẩn hóa <code>project_light_v2</code> + masked mean pooling + Train-only selection → Test 3-seed đạt <strong>77,07 ± 0,36%</strong> (seed 42: <strong>77,18%</strong>).
          </p>
        </div>
      </div>

      <div className="col-6 card card-accent-violet" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <span className="pill pill-violet" style={{ marginBottom: 10 }}>GIẢI THÍCH ĐỘ NHẠY TỪ: word_mask_occlusion_v1 (ML_SPEC §14)</span>
          <div className="formula-box" style={{ marginBottom: 12, padding: "12px 16px" }}>
            <MathTex display tex={"\\begin{aligned}s_j &= p_{c^*}(x) - p_{c^*}\\!\\left(x_{\\setminus j}\\right) \\\\[4pt] p_{c^*}(x) &= \\text{softmax}\\!\\left(\\frac{\\mathbf{z}(x)}{T}\\right)_{c^*}\\end{aligned}"} />
          </div>
          <ul className="clean-list" style={{ gap: 10 }}>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" style={{ background: "var(--violet-600)" }} /><span><strong>Cơ chế:</strong> lần lượt thay từng đơn vị từ hiển thị <code>display_text</code> (tối đa 128 đơn vị theo <code>MAX_EVALUATED_WORDS</code>) bằng token mặt nạ <code>&lt;mask&gt;</code>, chạy lại M4 với <strong>cùng nhiệt độ T = 1,212031</strong> và đo độ sụt xác suất lớp mục tiêu (lớp <MathTex tex="c^*" /> với <code>NO_SPAM_TOP</code>/<code>SPAM_TOP</code>; hoặc tổng xác suất spam <MathTex tex="q = 1 - p_{\text{NO}}" /> với <code>MIXED_EVIDENCE</code>).</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" style={{ background: "var(--violet-600)" }} /><span><strong>Độ phức tạp thực đo (R05, {R3.tag}):</strong> 1 lượt gọi <code>/api/v1/explain</code> có p50 = <strong className="mono">{R3.r05.endpoints.explain.p50s.toFixed(4).replace(".", ",")}s</strong>, p95 = <strong className="mono">{R3.r05.endpoints.explain.p95s.toFixed(4).replace(".", ",")}s</strong> (ngân sách ≤ {R3.r05.endpoints.explain.budgetS}s).</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" style={{ background: "var(--rose-600)" }} /><span><strong>Giới hạn bắt buộc (ML_SPEC §14):</strong> Occlusion chỉ là <em>độ nhạy cục bộ bậc một</em> (bỏ qua tương tác đa từ), <strong>không phải quan hệ nhân quả</strong> và hoàn toàn khác với <em>mệnh đề bằng chứng khía cạnh</em> của ReviewInsight I2.</span></li>
          </ul>
        </div>
        <div className="card-subtle" style={{ padding: 14, borderColor: "var(--violet-border)", background: "var(--violet-bg)" }}>
          <div style={{ fontSize: 14.5, fontWeight: 700, color: "var(--violet-700)" }}>
            Câu khuyến cáo bắt buộc trên UI ứng dụng:
          </div>
          <div style={{ fontSize: 15, color: "var(--ink-900)", marginTop: 4 }}>
            “Mức ảnh hưởng của từng từ tới xác suất mô hình, không phải nguyên nhân.”
          </div>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX F: M5 ContextTrust & Interactive Window Selector (J, K)
   ========================================================================= */
export function AppendixF() {
  const [J, setJ] = useState(6);
  const [K, setK] = useState(4);
  const selected = useMemo(() => selectDescriptionWindows(J, K), [J, K]);
  const dc = EV.reviewguard.architectureParams.descriptionCache;
  const probe = EV.reviewguard.rq1ContextCv.contextProbeN16;

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <span className="pill pill-violet" style={{ marginBottom: 10 }}>CHÍNH SÁCH CỬA SỔ MÔ TẢ ĐÓNG BĂNG (ML_SPEC §6.2)</span>
          <div className="formula-box" style={{ marginBottom: 12 }}>
            <MathTex display tex={"q_t = \\left\\lfloor \\frac{t\\,(J - 1)}{K - 1} + 0.5 \\right\\rfloor,\\qquad t = 0, 1, \\dots, K-1 \\quad (L = 254,\\; K = 4)"} />
          </div>
          <div className="card-subtle" style={{ padding: 14, background: "var(--amber-bg)", borderColor: "var(--amber-border)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span className="sim-badge">INTERACTIVE CALCULATOR: KIỂM CHỨNG CÔNG THỨC q_t</span>
              <span className="mono" style={{ fontSize: 13.5, fontWeight: 800 }}>J = {J}, K = {K}</span>
            </div>
            <div className="grid-2" style={{ gap: 14, marginBottom: 12 }}>
              <label style={{ fontSize: 14, fontWeight: 700 }}>
                Tổng cửa sổ mô tả J = <strong className="mono">{J}</strong>
                <input type="range" min={1} max={12} value={J} onChange={(e) => setJ(Number(e.target.value))} style={{ width: "100%" }} />
              </label>
              <label style={{ fontSize: 14, fontWeight: 700 }}>
                Ngân sách cửa sổ K = <strong className="mono">{K}</strong>
                <input type="range" min={1} max={6} value={K} onChange={(e) => setK(Number(e.target.value))} style={{ width: "100%" }} />
              </label>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 8 }}>
              {Array.from({ length: J }, (_, idx) => {
                const isSel = selected.includes(idx);
                return (
                  <span
                    key={idx}
                    className={`mono pill ${isSel ? "pill-violet" : "pill-slate"}`}
                    style={{ fontSize: 13.5, opacity: isSel ? 1 : 0.55 }}
                  >
                    W{idx} {isSel ? "✓" : ""}
                  </span>
                );
              })}
            </div>
            <div className="mono" style={{ fontSize: 13.5, color: "var(--ink-700)" }}>
              Chỉ số được chọn: <strong>[{selected.join(", ")}]</strong>. Tỷ lệ cửa sổ được chọn: <strong>{fmtPct(Math.min(J, K) / J, 1)}</strong> (phủ token thật tính theo số token mỗi cửa sổ; kiểm thử chuẩn: J=6, K=3 → [0, 3, 5]).
            </div>
          </div>
        </div>

        <div className="grid-3" style={{ gap: 10 }}>
          <div className="kpi-card">
            <div className="kpi-label">Mô tả riêng biệt (Train)</div>
            <div className="kpi-value" style={{ fontSize: 28 }}>{fmtInt(dc.uniqueDescriptions)}</div>
            <div className="kpi-sub">mã hóa thành {fmtInt(dc.totalWindows)} cửa sổ cache</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Phủ TB / Min</div>
            <div className="kpi-value" style={{ fontSize: 28 }}>{fmtPct(dc.meanCoverage, 1)}</div>
            <div className="kpi-sub">Min: {fmtPct(dc.minCoverage, 1)}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Mô tả &gt; 4 cửa sổ</div>
            <div className="kpi-value" style={{ fontSize: 28 }}>{dc.descriptionsGt4Windows}</div>
            <div className="kpi-sub">trong {fmtInt(dc.uniqueDescriptions)} mô tả Train</div>
          </div>
        </div>
      </div>

      <div className="col-6 card card-accent-rose" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <span className="pill pill-rose" style={{ marginBottom: 10 }}>ĐỐI CHỨNG NGỮ CẢNH N16 &amp; CẮT TỪNG THÀNH PHẦN (cv3_row, seed 42)</span>
          <table className="vt-table" style={{ fontSize: 15 }}>
            <thead>
              <tr>
                <th>Biến thể đối chứng M5</th>
                <th>Thành phần ngữ cảnh giữ lại</th>
                <th className="num">Macro-F1</th>
              </tr>
            </thead>
            <tbody>
              <tr><td><strong>M4 (review-only)</strong></td><td>Không mô tả, không danh mục, không copy_scalar</td><td className="num">{fmtPct(probe.controlsCv3Seed42.M4)}</td></tr>
              <tr className="row-highlight"><td><strong>M5 đầy đủ</strong></td><td>Mô tả + danh mục + copy_containment + tương tác</td><td className="num"><strong>{fmtPct(probe.controlsCv3Seed42.M5_full)}</strong></td></tr>
              <tr><td>M5 chỉ mô tả</td><td>Tắt danh mục (category embedding)</td><td className="num">{fmtPct(probe.controlsCv3Seed42.description_only)}</td></tr>
              <tr><td>M5 chỉ danh mục</td><td>Tắt toàn bộ nhánh mô tả và zero copy_containment</td><td className="num">{fmtPct(probe.controlsCv3Seed42.category_only)}</td></tr>
              <tr><td>M5 bỏ copy_scalar</td><td>Tắt tỷ lệ trùng char 5-gram</td><td className="num">{fmtPct(probe.controlsCv3Seed42.no_copy_signal)}</td></tr>
            </tbody>
          </table>
        </div>

        <div className="card-subtle" style={{ padding: 14, background: "var(--rose-bg)", borderColor: "var(--rose-border)" }}>
          <div className="card-title" style={{ color: "var(--rose-700)", fontSize: 16 }}>
            Kiểm tra đổi ngữ cảnh ngẫu nhiên (Context Probe N16)
          </div>
          <p className="card-text" style={{ fontSize: 15 }}>
            Đo trên toàn bộ <strong className="mono">{fmtInt(probe.goldNoSpamRows)}</strong> dòng <code>gold NO-SPAM</code> của Train bằng mô hình M5 OOF <code>gcv3_product</code> (seed 42, chưa hiệu chỉnh): khi tráo mô tả + danh mục sang sản phẩm ngẫu nhiên khác danh mục, chỉ <strong className="mono">{probe.changedStateRows}</strong> dòng (<strong>{probe.changedStatePct.toFixed(3).replace(".", ",")}%</strong>) đổi trạng thái quyết định (<code>decision_state</code>) và 50 dòng (0,476%) đổi nhãn <code>argmax</code>. Phép thử cho thấy độ nhạy thấp của M5 trước biến đổi tráo ngữ cảnh ở tập con này, không suy ra mô hình bỏ qua hoàn toàn nhánh ngữ cảnh.
          </p>
        </div>

        <div className="card-subtle" style={{ padding: 12, fontSize: 14.5 }}>
          <strong>Lưu ý kiến trúc &amp; phạm vi (ML_SPEC §6.2–§6.3):</strong> M5 khởi tạo lại nhánh đánh giá từ pretrained PhoBERT (không dùng trọng số M4), chỉ <strong>đóng băng bộ mã hóa mô tả</strong> (cache 1.637 mô tả → 3.402 cửa sổ) trong khi <strong>tầng chiếu mô tả 768→256, chú ý và đầu hợp nhất đều được huấn luyện</strong> ({fmtInt(EV.reviewguard.architectureParams.M5Trainable)} tham số). Biến thể fine-tune đồng thời hai encoder (M5-ft) chưa chạy.
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX G: Training, Loss Study (L0–L2) & Real Learning Curves
   ========================================================================= */
export function AppendixG() {
  const ls = EV.reviewguard.lossStudy;
  const lc = EV.reviewguard.learningCurves;
  const m4RowEp2 = lc.M4_cv3_row.find((p) => p.epoch === 2);
  const m4RowEp3 = lc.M4_cv3_row.find((p) => p.epoch === 3);
  const m4RowEp4 = lc.M4_cv3_row.find((p) => p.epoch === 4);
  const m5RowEp2 = lc.M5_cv3_row.find((p) => p.epoch === 2);
  const m4GrpEp2 = lc.M4_gcv3_product.find((p) => p.epoch === 2);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16, flex: 1 }}>
      <div className="grid-2" style={{ flex: 1 }}>
        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <LearningCurveChart
            points={lc.M4_cv3_row}
            title="M4 (PhoBERT-base), cv3_row (Ep 1–4, đủ 9/9 lượt)"
            bestEpoch={EV.reviewguard.architectureParams.M4FinalEpochs}
          />
          <p style={{ margin: "6px 0 0", fontSize: 13.8, color: "var(--ink-600)", lineHeight: 1.44 }}>
            Inner stop NLL (10% tách từ train-fold) chạm đáy tại <strong>Epoch 2 ({m4RowEp2?.stopNllMean.toFixed(4).replace(".", ",")})</strong> rồi tăng ở Ep 3–4 ({m4RowEp3?.stopNllMean.toFixed(4).replace(".", ",")} → {m4RowEp4?.stopNllMean.toFixed(4).replace(".", ",")}) khi train loss giảm về {m4RowEp4?.trainLossMean.toFixed(4).replace(".", ",")}. Ep 5 chỉ còn 2/9 lượt sống sót sau <code>patience = 2</code> nên loại khỏi đường TB để tránh thiên lệch sống sót → khóa <code>final_epochs = 2</code>.
          </p>
        </div>
        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <LearningCurveChart
            points={lc.M5_cv3_row}
            title="M5 (ContextTrust), cv3_row (Ep 1–4, đủ 9/9 lượt)"
            bestEpoch={EV.reviewguard.architectureParams.M5FinalEpochs}
          />
          <p style={{ margin: "6px 0 0", fontSize: 13.8, color: "var(--ink-600)", lineHeight: 1.44 }}>
            M5 đạt đáy inner stop NLL tại <strong>Epoch 2 ({m5RowEp2?.stopNllMean.toFixed(4).replace(".", ",")})</strong> rồi tăng đều sang Ep 3–4 (tương tự M4 trên <code>gcv3_product</code>: đáy Ep 2 ở <strong>{m4GrpEp2?.stopNllMean.toFixed(4).replace(".", ",")}</strong>). Ep 5 chỉ còn 3/9 lượt trước dừng sớm nên loại khỏi đường TB tránh survivorship bias → cùng khóa <code>final_epochs = 2</code>.
          </p>
        </div>
      </div>

      <div className="grid-12">
        <div className="col-7 card">
          <div className="card-title" style={{ fontSize: 16, marginBottom: 8 }}>Nghiên cứu hàm mất mát N04 (PhoBERT, cv3_row, D-103)</div>
          <table className="vt-table" style={{ fontSize: 14.5 }}>
            <thead>
              <tr>
                <th>Hàm mất mát</th>
                <th className="num">Macro-F1</th>
                <th className="num">SPAM-1 F1</th>
                <th className="num">SPAM-2 F1</th>
                <th className="num">NLL</th>
                <th>Quyết định</th>
              </tr>
            </thead>
            <tbody>
              <tr className="row-highlight">
                <td><strong>L0: Plain Cross-Entropy</strong></td>
                <td className="num"><strong>{fmtPct(ls.L0.macroF1)}</strong></td>
                <td className="num">{fmtPct(ls.L0.spam1F1)}</td>
                <td className="num">{fmtPct(ls.L0.spam2F1)}</td>
                <td className="num">{ls.L0.nll.toFixed(4)}</td>
                <td><span className="pill pill-emerald" style={{ fontSize: 12 }}>Giữ L0</span></td>
              </tr>
              <tr>
                <td>L1: Balanced Class Weights</td>
                <td className="num">{fmtPct(ls.L1.macroF1)}</td>
                <td className="num">{fmtPct(ls.L1.spam1F1)}</td>
                <td className="num">{fmtPct(ls.L1.spam2F1)}</td>
                <td className="num">{ls.L1.nll.toFixed(4)}</td>
                <td>Loại (−0,82 pp)</td>
              </tr>
              <tr>
                <td>L2: Logit Adjustment (τ=1)</td>
                <td className="num">{fmtPct(ls.L2.macroF1)}</td>
                <td className="num">{fmtPct(ls.L2.spam1F1)}</td>
                <td className="num">{fmtPct(ls.L2.spam2F1)}</td>
                <td className="num">{ls.L2.nll.toFixed(4)}</td>
                <td>Loại (−1,10 pp)</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="col-5 card card-accent-blue">
          <div className="card-title" style={{ fontSize: 16 }}>Cấu hình tối ưu hóa cố định (ML_SPEC §7.1)</div>
          <ul className="clean-list" style={{ gap: 6 }}>
            <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span><strong>Optimizer:</strong> AdamW (weight decay 0,01), linear warmup 10%, clip grad norm 1,0, batch hiệu dụng <strong>{EV.reviewguard.architectureParams.effectiveBatchSize}</strong>.</span></li>
            <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span><strong>Seed khóa chuẩn:</strong> Production seed <strong>42</strong>; đa seed đánh giá bất ổn định &#123;13, 42, 2026&#125;, <strong>không chọn best seed</strong>.</span></li>
            <li style={{ fontSize: 14.5 }}><span className="list-dot" /><span><strong>Biên đổi loss:</strong> yêu cầu thắng L0 &gt; max(0,50 pp, SD_L0 = <strong>{(ls.margin * 100).toFixed(2)} pp</strong>).</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}

/* =========================================================================
   APPENDIX H: Evaluation Metrics & Interactive Macro-F1 Confusion Lab
   ========================================================================= */
export function AppendixH() {
  const presets = {
    m4: { name: "M4 Test thật (n=3.963)", matrix: EV.reviewguard.m4Test.confusion.map((r) => [...r]) },
    m2w: { name: "M2w Test thật (n=3.963)", matrix: EV.reviewguard.m2wTest.confusion.map((r) => [...r]) },
    m0: {
      name: "M0 Majority (luôn đoán NO-SPAM)",
      matrix: [
        [2911, 0, 0, 0],
        [54, 0, 0, 0],
        [309, 0, 0, 0],
        [689, 0, 0, 0],
      ],
    },
  };
  const [presetKey, setPresetKey] = useState<keyof typeof presets>("m4");
  const [s1TpBoost, setS1TpBoost] = useState(0);

  const activeMatrix = useMemo(() => {
    const base = presets[presetKey].matrix.map((r) => [...r]);
    if (presetKey === "m4" && s1TpBoost !== 0) {
      const delta = Math.max(-base[1][1], Math.min(base[1][0], s1TpBoost));
      base[1][1] += delta;
      base[1][0] -= delta;
    }
    return base;
  }, [presetKey, s1TpBoost]);

  const metrics = useMemo(() => computeMetricsFromConfusion(activeMatrix), [activeMatrix]);

  return (
    <div className="grid-12" style={{ flex: 1, alignItems: "stretch" }}>
      <div className="col-6 card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <span className="pill pill-blue" style={{ marginBottom: 10 }}>CÔNG THỨC CHÍNH THỨC &amp; ĐỐI CHIẾU BÀI BÁO GỐC (ML_SPEC §1)</span>
          <div className="formula-box" style={{ marginBottom: 12 }}>
            <MathTex display tex={"\\text{Macro-F1} = \\frac{1}{4}\\sum_{c=0}^{3} \\text{F1}_c,\\qquad \\text{F1}_c = \\frac{2\\,\\text{TP}_c}{2\\,\\text{TP}_c + \\text{FP}_c + \\text{FN}_c}"} />
          </div>
          <ul className="clean-list" style={{ gap: 9 }}>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Bẫy Accuracy ở dữ liệu mất cân bằng:</strong> Bấm thử preset <strong>M0 Majority</strong> bên phải: Accuracy đạt <strong>73,45%</strong> nhưng Macro-F1 sụp về <strong>21,17%</strong> vì 3 lớp spam đều F1 = 0%.</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Xác minh mã nguồn tác giả (ML_SPEC §1.3):</strong> Bài báo gốc v2 in công thức trung bình điều hòa của Macro-P và Macro-R, nhưng mã nguồn notebook của tác giả gọi đúng <code>f1_score(..., average=&quot;macro&quot;)</code>. Nhóm khóa công thức chuẩn scikit-learn này.</span></li>
            <li style={{ fontSize: 15.5 }}><span className="list-dot" /><span><strong>Độ nhạy lớp hiếm SPAM-1 (n = 54 trên Test):</strong> kéo thanh trượt bên phải để thấy chỉ cần thay đổi <strong>5 dòng SPAM-1</strong> đã dịch Macro-F1 tổng gần 1 điểm phần trăm.</span></li>
          </ul>
        </div>
        <div className="card-subtle" style={{ padding: 12, fontSize: 14.5 }}>
          <strong>ReviewInsight metric:</strong> Pair Micro-F1 trên 30 cặp <code>ASPECT#POLARITY</code> (báo kèm Pair Macro-F1, Aspect Micro/Macro-F1, Polarity Exact Match và Evidence Clause Hit).
        </div>
      </div>

      <div className="col-6 card card-accent-amber" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span className="sim-badge">INTERACTIVE LAB: BỘ TÍNH MACRO-F1 TỪ MA TRẬN 4×4</span>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
            {(Object.keys(presets) as (keyof typeof presets)[]).map((k) => (
              <button
                key={k}
                type="button"
                className={`btn-chip${presetKey === k ? " is-active" : ""}`}
                onClick={() => {
                  setPresetKey(k);
                  setS1TpBoost(0);
                }}
              >
                {presets[k].name}
              </button>
            ))}
          </div>

          {presetKey === "m4" && (
            <div className="card-subtle" style={{ padding: "10px 14px", marginBottom: 12, background: "#fffbeb" }}>
              <label style={{ fontSize: 14, fontWeight: 700, display: "block" }}>
                Thử độ nhạy lớp hiếm SPAM-1 (dịch chuyển TP ↔ FN trên Test, n=54):{" "}
                <strong className="mono">{s1TpBoost >= 0 ? `+${s1TpBoost}` : s1TpBoost} dòng</strong>
                <input
                  type="range"
                  min={-15}
                  max={16}
                  value={s1TpBoost}
                  onChange={(e) => setS1TpBoost(Number(e.target.value))}
                  style={{ width: "100%" }}
                />
              </label>
            </div>
          )}

          <table className="vt-table" style={{ fontSize: 14.5 }}>
            <thead>
              <tr>
                <th>Lớp</th>
                <th className="num">Support</th>
                <th className="num">TP</th>
                <th className="num">Precision</th>
                <th className="num">Recall</th>
                <th className="num">F1</th>
              </tr>
            </thead>
            <tbody>
              {metrics.perClass.map((c, idx) => (
                <tr key={LABELS[idx]} className={idx === 1 ? "row-highlight" : ""}>
                  <td><strong>{LABELS[idx]}</strong></td>
                  <td className="num">{fmtInt(c.support)}</td>
                  <td className="num">{fmtInt(c.tp)}</td>
                  <td className="num">{fmtPct(c.precision)}</td>
                  <td className="num">{fmtPct(c.recall)}</td>
                  <td className="num"><strong>{fmtPct(c.f1)}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="grid-2" style={{ gap: 12 }}>
          <div className="kpi-card" style={{ borderColor: "var(--blue-border)", background: "var(--blue-bg)" }}>
            <div className="kpi-label">Macro-F1 (Chính thức)</div>
            <div className="kpi-value" style={{ fontSize: 32, color: "var(--blue-700)" }}>{fmtPct(metrics.macroF1)}</div>
            <div className="kpi-sub">Trung bình đều 4 lớp (n = {fmtInt(metrics.total)})</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Accuracy (Phụ)</div>
            <div className="kpi-value" style={{ fontSize: 32 }}>{fmtPct(metrics.accuracy)}</div>
            <div className="kpi-sub">Đúng {fmtInt(metrics.correct)} / {fmtInt(metrics.total)}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
