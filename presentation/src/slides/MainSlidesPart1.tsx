import { useState } from "react";
import { MathTex } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";

/* ============================================================================
   SLIDE 01: SIGNATURE OPENING HERO (AUDIENCE-FIRST, NATURAL TOP-TO-BOTTOM FLOW)
   Clearly shows Input -> Filtering & Separation -> Verified Evidence Report
   without premature internal jargon (full pipeline explained on Slide 04).
   ============================================================================ */
export function Slide01Hero({ onJump }: { onJump: (id: string) => void }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "0.94fr 1.06fr", gap: 38, height: "100%", alignItems: "center" }}>
      {/* Left editorial narrative column (airy Lab 3 V5 opening composition) */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", padding: "10px 0 6px 4px" }}>
        {/* Institutional top badge */}
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <svg width="36" height="40" viewBox="0 0 36 40" aria-hidden="true">
            <defs>
              <linearGradient id="vtShieldGrad" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#1b4fd8" />
                <stop offset="100%" stopColor="#0a8465" />
              </linearGradient>
            </defs>
            <path d="M 3 2 H 33 A 2 2 0 0 1 35 4 V 24 C 35 30 25 36 18 39 C 11 36 1 30 1 24 V 4 A 2 2 0 0 1 3 2 Z" fill="url(#vtShieldGrad)" />
            <text x="18" y="25" textAnchor="middle" fill="#ffffff" fontSize="19" fontWeight="800" fontFamily="Be Vietnam Pro, sans-serif">
              V
            </text>
          </svg>
          <span style={{ fontFamily: "var(--font-display)", fontSize: 16.5, fontWeight: 700, letterSpacing: "0.08em", color: "var(--ink-700)", textTransform: "uppercase" }}>
            Nhập môn Học Máy
          </span>
          <span style={{ width: 1.5, height: 18, background: "#cbd5e1", display: "inline-block" }} />
          <span style={{ fontFamily: "var(--font-display)", fontSize: 16.5, fontWeight: 700, letterSpacing: "0.07em", color: "var(--blue-brand)", textTransform: "uppercase" }}>
            Đồ án cuối kỳ
          </span>
        </div>

        {/* Center Hero Typography Block */}
        <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
          <div>
            <h1
              style={{
                margin: 0,
                fontFamily: "var(--font-display)",
                fontSize: 94,
                fontWeight: 800,
                letterSpacing: "-0.032em",
                lineHeight: 1.0,
                color: "var(--ink-950)",
              }}
            >
              Viet
              <span className="hero-trust-word">
                Trust
              </span>
            </h1>
            <p
              style={{
                margin: "20px 0 0",
                fontFamily: "var(--font-display)",
                fontSize: 35,
                fontWeight: 700,
                color: "var(--ink-900)",
                lineHeight: 1.25,
                letterSpacing: "-0.02em",
                maxWidth: 740,
              }}
            >
              Lọc nhiễu và tổng hợp đánh giá sản phẩm tiếng Việt có bằng chứng
            </p>
          </div>

          <p style={{ margin: 0, fontSize: 22, color: "var(--ink-700)", lineHeight: 1.54, maxWidth: 720 }}>
            Tự động <strong style={{ color: "var(--blue-700)", fontWeight: 700 }}>tách bình luận nhiễu và lời khen giao hàng</strong> khỏi nhận xét về sản phẩm, rồi{" "}
            <strong style={{ color: "var(--emerald-700)", fontWeight: 700 }}>tổng hợp điểm mạnh, điểm yếu gắn trích dẫn gốc</strong>. Trọng tâm Học máy: kiểm chứng vai trò ngữ cảnh trên sản phẩm mới.
          </p>

          {/* Opening Example Quote Card (Callback echoes on Slide 16!) */}
          <div
            className="stagger-2"
            style={{
              position: "relative",
              display: "flex",
              alignItems: "center",
              gap: 18,
              padding: "20px 24px",
              borderRadius: 18,
              background: "#ffffff",
              border: "1.5px solid rgba(147, 197, 253, 0.9)",
              boxShadow: "0 16px 34px -20px rgba(27, 79, 216, 0.2)",
              maxWidth: 730,
            }}
          >
            <div style={{ width: 46, height: 46, borderRadius: 12, background: "var(--blue-bg)", display: "grid", placeItems: "center", flexShrink: 0 }}>
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1b4fd8" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
            </div>
            <div>
              <div style={{ fontSize: 12.5, fontWeight: 800, letterSpacing: "0.08em", color: "var(--blue-700)", marginBottom: 4 }}>
                VÍ DỤ ĐÁNH GIÁ ĐẦU VÀO (TRONG 1–100 BÌNH LUẬN SẢN PHẨM)
              </div>
              <p style={{ margin: 0, fontSize: 21, fontWeight: 500, color: "var(--ink-900)", lineHeight: 1.38 }}>
                “<strong style={{ color: "var(--emerald-700)", fontWeight: 700 }}>Pin dùng cả ngày ổn</strong>, màn hình sắc nét nhưng{" "}
                <strong style={{ color: "var(--rose-700)", fontWeight: 700 }}>loa hơi nhỏ</strong>.”
              </p>
            </div>
            <span
              aria-hidden="true"
              style={{
                position: "absolute",
                right: -7,
                top: "50%",
                transform: "translateY(-50%)",
                width: 13,
                height: 13,
                borderRadius: 99,
                background: "#1b4fd8",
                border: "3px solid #ffffff",
              }}
            />
          </div>
        </div>

        {/* Clean Author & Advisor Footer */}
        <div style={{ paddingTop: 18, borderTop: "1px solid var(--slate-line)", display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 16 }}>
          <div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 21.5, fontWeight: 700, color: "var(--ink-950)" }}>
              Thái Quang Huy <span className="num-tabular" style={{ fontSize: 17.5, fontWeight: 500, color: "var(--ink-600)" }}>(24127177)</span>{" "}
              &amp; Nguyễn Văn Minh <span className="num-tabular" style={{ fontSize: 17.5, fontWeight: 500, color: "var(--ink-600)" }}>(24127205)</span>
            </div>
            <div style={{ fontSize: 17.5, color: "var(--ink-600)", marginTop: 6 }}>
              GVHD: <strong style={{ color: "var(--ink-900)" }}>TS. Bùi Tiến Lên</strong>, Khoa CNTT, ĐH Khoa học Tự nhiên, ĐHQG-HCM
            </div>
          </div>
          <button
            type="button"
            className="btn-chip"
            style={{ fontSize: 16, padding: "9px 18px", color: "var(--blue-700)", borderColor: "var(--blue-border)", background: "var(--blue-bg)" }}
            onClick={() => onJump("s02")}
          >
            Bắt đầu →
          </button>
        </div>
      </div>

      {/* Right: Iconic Bespoke Hero Illustration (Natural Top-to-Bottom Input -> Filter -> Evidence Report) */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%" }}>
        <svg viewBox="0 0 960 820" width="100%" style={{ maxHeight: 820 }} role="img" aria-label="Minh họa luồng giá trị của VietTrust từ đánh giá hỗn tạp qua bộ lọc và tách khía cạnh tới báo cáo sản phẩm có bằng chứng">
          <defs>
            <pattern id="heroDotGrid" width="32" height="32" patternUnits="userSpaceOnUse">
              <circle cx="16" cy="16" r="1.25" fill="rgba(148,163,184,0.34)" />
            </pattern>
            <linearGradient id="heroPrismGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#1b4fd8" />
              <stop offset="100%" stopColor="#0a8465" />
            </linearGradient>
            <linearGradient id="heroSoftGlow" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#eff6ff" />
              <stop offset="100%" stopColor="#f0fdf9" />
            </linearGradient>
            <filter id="heroCardShadow" x="-10%" y="-10%" width="120%" height="130%">
              <feDropShadow dx="0" dy="10" stdDeviation="12" floodColor="#0c172a" floodOpacity="0.08" />
            </filter>
            <marker id="heroDownBlue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M 0 1 L 10 5 L 0 9 Z" fill="#1b4fd8" />
            </marker>
            <marker id="heroDownEmerald" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M 0 1 L 10 5 L 0 9 Z" fill="#0a8465" />
            </marker>
            <marker id="heroDownAmber" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
              <path d="M 0 1 L 10 5 L 0 9 Z" fill="#d97706" />
            </marker>
            <marker id="heroSideRose" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto">
              <path d="M 0 1 L 10 5 L 0 9 Z" fill="#d91c48" />
            </marker>
          </defs>

          {/* Soft porcelain architectural backdrop */}
          <rect x="14" y="14" width="932" height="792" rx="30" fill="url(#heroSoftGlow)" stroke="#d7e3f4" strokeWidth="1.5" />
          <rect x="24" y="24" width="912" height="772" rx="24" fill="url(#heroDotGrid)" opacity="0.6" />

          {/* STEP 1 (TOP): MIXED RAW REVIEWS INPUT */}
          <text x="54" y="58" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="800" letterSpacing="0.09em" fill="#4c5f79">
            1. ĐẦU VÀO: DANH SÁCH ĐÁNH GIÁ HỖN TẠP (1–100 BÌNH LUẬN)
          </text>

          <g className="stagger-1" filter="url(#heroCardShadow)">
            {/* Review chip 1: Product */}
            <rect x="52" y="76" width="276" height="114" rx="16" fill="#ffffff" stroke="#6ee7b7" strokeWidth="2.2" />
            <rect x="52" y="76" width="8" height="114" rx="4" fill="#0a8465" />
            <rect x="74" y="92" width="154" height="24" rx="7" fill="#ecfdf6" />
            <text x="151" y="108" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#046c50">NHẬN XÉT SẢN PHẨM</text>
            <text x="74" y="142" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="700" fill="#0c172a">“Pin ổn, màn nét,</text>
            <text x="74" y="166" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="600" fill="#33455e">nhưng loa hơi nhỏ.”</text>

            {/* Review chip 2: Service */}
            <rect x="342" y="76" width="276" height="114" rx="16" fill="#ffffff" stroke="#fcd34d" strokeWidth="2.2" />
            <rect x="342" y="76" width="8" height="114" rx="4" fill="#d97706" />
            <rect x="364" y="92" width="154" height="24" rx="7" fill="#fffbeb" />
            <text x="441" y="108" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#b45309">CHỈ KHEN SHOP</text>
            <text x="364" y="142" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="700" fill="#0c172a">“Giao hàng nhanh,</text>
            <text x="364" y="166" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="600" fill="#33455e">bọc chống sốc kỹ.”</text>

            {/* Review chip 3: Spam / Noise */}
            <rect x="632" y="76" width="276" height="114" rx="16" fill="#ffffff" stroke="#fda4af" strokeWidth="2.2" />
            <rect x="632" y="76" width="8" height="114" rx="4" fill="#d91c48" />
            <rect x="654" y="92" width="154" height="24" rx="7" fill="#fff1f3" />
            <text x="731" y="108" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#b3123a">NHIỄU / NHẬN XU</text>
            <text x="654" y="142" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="700" fill="#0c172a">“Okok 5 sao nhận</text>
            <text x="654" y="166" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="600" fill="#33455e">xu 😍😍😍 asdf...”</text>
          </g>

          {/* Smooth converging paths from the 3 reviews into VietTrust Shield Engine */}
          <path d="M 190 192 C 190 236, 250 244, 274 278" fill="none" stroke="#0a8465" strokeWidth="3.2" className="flow-dash" markerEnd="url(#heroDownEmerald)" />
          <path d="M 480 192 C 480 232, 386 238, 386 274" fill="none" stroke="#1b4fd8" strokeWidth="3.4" className="flow-dash" markerEnd="url(#heroDownBlue)" />
          <path d="M 770 192 C 770 236, 560 244, 520 278" fill="none" stroke="#d91c48" strokeWidth="3" strokeDasharray="6 5" markerEnd="url(#heroSideRose)" />

          {/* STEP 2 (CENTER): ICONIC VIETTRUST CORE FILTER & ROUTER ENGINE */}
          <g className="stagger-2" filter="url(#heroCardShadow)">
            <rect x="52" y="282" width="596" height="162" rx="22" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.8" />
            {/* Iconic Shield Prism Emblem */}
            <rect x="76" y="308" width="96" height="110" rx="18" fill="url(#heroPrismGrad)" />
            <path d="M 100 334 H 148 L 131 362 V 390 L 117 398 V 362 Z" fill="none" stroke="#ffffff" strokeWidth="4" strokeLinejoin="round" />
            <circle cx="124" cy="347" r="4" fill="#a7f3d0" />

            <text x="194" y="322" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="800" letterSpacing="0.08em" fill="#1540b8">
              2. BỘ LỌC &amp; PHÂN TÁCH VIETTRUST
            </text>
            <text x="194" y="355" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">
              Lọc nhiễu, phân nhóm &amp; trích khía cạnh
            </text>
            <text x="194" y="386" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="500" fill="#33455e">
              Mô hình học sâu tiếng Việt hiệu chỉnh xác suất
            </text>
            <rect x="194" y="402" width="186" height="28" rx="8" fill="#eff5ff" stroke="#93c5fd" strokeWidth="1.2" />
            <text x="287" y="421" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#1540b8">Không xóa ngầm</text>
            <rect x="394" y="402" width="206" height="28" rx="8" fill="#ecfdf6" stroke="#6ee7b7" strokeWidth="1.2" />
            <text x="497" y="421" textAnchor="middle" fontFamily="var(--font-display)" fontSize="13.5" fontWeight="700" fill="#046c50">Tách riêng dịch vụ</text>
          </g>

          {/* Transparent Side Branch for Filtered Noise (Never Silently Deleted!) */}
          <path d="M 650 363 H 690" fill="none" stroke="#d91c48" strokeWidth="2.8" strokeDasharray="6 4" markerEnd="url(#heroSideRose)" />
          <g className="stagger-3" filter="url(#heroCardShadow)">
            <rect x="698" y="294" width="210" height="138" rx="18" fill="#fff1f3" stroke="#fda4af" strokeWidth="2" />
            <text x="716" y="326" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#b3123a">
              TÁCH RIÊNG MINH BẠCH
            </text>
            <text x="716" y="356" fontFamily="var(--font-display)" fontSize="17" fontWeight="800" fill="#0c172a">
              Nhiễu &amp; Chưa rõ
            </text>
            <text x="716" y="384" fontFamily="var(--font-sans)" fontSize="13.5" fontWeight="500" fill="#4c5f79">
              Không đưa vào bằng chứng
            </text>
            <text x="716" y="406" fontFamily="var(--font-sans)" fontSize="13.5" fontWeight="500" fill="#4c5f79">
              nhưng vẫn thống kê đủ
            </text>
          </g>

          {/* Clean Twin Output Arrows down into Evidence Report */}
          <path d="M 284 446 V 510" fill="none" stroke="#0a8465" strokeWidth="3.6" className="flow-dash" markerEnd="url(#heroDownEmerald)" />
          <rect x="160" y="464" width="112" height="26" rx="7" fill="#ecfdf6" stroke="#6ee7b7" />
          <text x="216" y="481" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#046c50">Nhánh Sản phẩm</text>

          <path d="M 520 446 C 520 482, 748 474, 748 510" fill="none" stroke="#d97706" strokeWidth="3.2" markerEnd="url(#heroDownAmber)" />
          <rect x="592" y="464" width="116" height="26" rx="7" fill="#fffbeb" stroke="#fcd34d" />
          <text x="650" y="481" textAnchor="middle" fontFamily="var(--font-display)" fontSize="12.5" fontWeight="800" fill="#b45309">Nhánh Dịch vụ</text>

          {/* STEP 3 (BOTTOM): SIGNATURE FOLDED-CORNER EVIDENCE-BASED PRODUCT REPORT */}
          <g className="stagger-4" filter="url(#heroCardShadow)">
            {/* Folded-corner main report sheet */}
            <path d="M 52 518 H 872 L 908 554 V 766 A 18 18 0 0 1 890 784 H 70 A 18 18 0 0 1 52 766 Z" fill="#ffffff" stroke="#0a8465" strokeWidth="2.8" />
            <path d="M 872 518 V 554 H 908 Z" fill="#d1fae5" stroke="#0a8465" strokeWidth="2" strokeLinejoin="round" />

            <text x="80" y="554" fontFamily="var(--font-display)" fontSize="14" fontWeight="800" letterSpacing="0.08em" fill="#046c50">
              3. ĐẦU RA: BÁO CÁO SẢN PHẨM CÓ BẰNG CHỨNG
            </text>
            <text x="80" y="586" fontFamily="var(--font-display)" fontSize="21.5" fontWeight="800" fill="#0c172a">
              Mọi nhận định gắn trích dẫn gốc (ngưỡng ≥ 2 đánh giá đồng thuận)
            </text>

            {/* Three crisp report pillars inside sheet */}
            <rect x="80" y="608" width="268" height="114" rx="14" fill="#ecfdf6" stroke="#6ee7b7" strokeWidth="1.6" />
            <text x="98" y="636" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="800" fill="#046c50">✓ Điểm mạnh nổi bật</text>
            <text x="98" y="664" fontFamily="var(--font-sans)" fontSize="15" fontWeight="600" fill="#0c172a">Pin, Màn hình sắc nét</text>
            <text x="98" y="692" fontFamily="var(--font-sans)" fontSize="14" fontWeight="500" fill="#33455e">Kèm trích dẫn nguyên văn</text>

            <rect x="364" y="608" width="246" height="114" rx="14" fill="#fff1f3" stroke="#fda4af" strokeWidth="1.6" />
            <text x="382" y="636" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="800" fill="#b3123a">! Điểm cần lưu ý</text>
            <text x="382" y="664" fontFamily="var(--font-sans)" fontSize="15" fontWeight="600" fill="#0c172a">Loa ngoài hơi nhỏ</text>
            <text x="382" y="692" fontFamily="var(--font-sans)" fontSize="14" fontWeight="500" fill="#33455e">Tự động ẩn nếu chỉ 1 ý kiến</text>

            <rect x="626" y="608" width="256" height="114" rx="14" fill="#fffbeb" stroke="#fcd34d" strokeWidth="1.6" />
            <text x="644" y="636" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="800" fill="#b45309">★ Dịch vụ &amp; giao hàng</text>
            <text x="644" y="664" fontFamily="var(--font-sans)" fontSize="15" fontWeight="600" fill="#0c172a">Tách riêng khỏi sản phẩm</text>
            <text x="644" y="692" fontFamily="var(--font-sans)" fontSize="14" fontWeight="500" fill="#33455e">Không làm lệch chất lượng hàng</text>

            {/* Bottom boundary badge inside report */}
            <text x="80" y="758" fontFamily="var(--font-sans)" fontSize="13.5" fontWeight="600" fill="#4c5f79">
              Ranh giới minh bạch: không chấm điểm sao / tin cậy, không dùng LLM tóm tắt tự do, không lưu dữ liệu cá nhân.
            </text>
          </g>
        </svg>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 02: PROBLEM & MOTIVATION
   Relatable Real-World Mixed Review Stream + Explicit Scope & Non-Goals
   ============================================================================ */
export function Slide02Problem({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const streams = [
    {
      code: "NO-SPAM",
      pct: "73,6%",
      title: "Nhận xét về sản phẩm",
      quote: "“Pin dùng cả ngày ổn, màn hình sắc nét nhưng loa hơi nhỏ.”",
      hl: "Pin dùng cả ngày ổn",
      dest: "Giữ làm bằng chứng",
      accent: "var(--emerald-600)",
      bg: "var(--emerald-bg)",
      border: "var(--emerald-border)",
      hlClass: "token-hl-emerald",
    },
    {
      code: "SPAM-2",
      pct: "7,7%",
      title: "Chỉ khen shop và giao hàng",
      quote: "“Shop giao siêu nhanh, bọc chống sốc cẩn thận, tư vấn nhiệt tình.”",
      hl: "giao siêu nhanh",
      dest: "Tách mục Dịch vụ",
      accent: "var(--amber-600)",
      bg: "var(--amber-bg)",
      border: "var(--amber-border)",
      hlClass: "token-hl-amber",
    },
    {
      code: "SPAM-1",
      pct: "1,4%",
      title: "Quảng cáo hoặc sao chép mô tả",
      quote: "“Chống ồn chủ động pin 30 giờ [chép nguyên mô tả bán hàng]”",
      hl: "[chép nguyên mô tả bán hàng]",
      dest: "Tách riêng (1,4%)",
      accent: "var(--violet-600)",
      bg: "var(--violet-bg)",
      border: "var(--violet-border)",
      hlClass: "token-hl-violet",
    },
    {
      code: "SPAM-3",
      pct: "17,3%",
      title: "Không phải nhận xét sản phẩm",
      quote: "“Okok 5 sao nhận xu 😍😍😍 asdfghjkl...”",
      hl: "5 sao nhận xu",
      dest: "Loại khỏi bằng chứng",
      accent: "var(--rose-600)",
      bg: "var(--rose-bg)",
      border: "var(--rose-border)",
      hlClass: "token-hl-rose",
    },
  ];

  // Static unified composition (VT-07): preserves BOTH real scenario AND scope/non-goals cleanly on 1 page
  if (staticMode) {
    return (
      <div style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 32, height: "100%", alignItems: "stretch" }}>
        <div className="stage-canvas" style={{ padding: "22px 26px", justifyContent: "space-between", gap: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 12, borderBottom: "1px solid var(--slate-border)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 5, background: "var(--amber-bg)", border: "1px solid var(--amber-border)", borderRadius: 11, padding: "5px 12px" }}>
                <span className="num-display" style={{ fontSize: 28, color: "var(--amber-700)" }}>4,9</span>
                <span style={{ fontSize: 19, color: "#f59e0b" }}>★★★★★</span>
              </div>
              <div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)" }}>
                  Thực tế dữ liệu: 93,3% chấm 5 sao (Train), 26,4% là nhiễu (P_bench)
                </div>
                <div style={{ fontSize: 14.5, color: "var(--ink-600)" }}>
                  5.236 / 19.836 bình luận ViSpamReviews là nhiễu; Train 13.322/14.284 chấm 5 sao (lệch lớp 49,8 : 1)
                </div>
              </div>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12, flex: 1, justifyContent: "center" }}>
            {streams.map((s) => {
              const parts = s.quote.split(s.hl);
              return (
                <div
                  key={s.code}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 176px",
                    gap: 14,
                    alignItems: "center",
                    padding: "13px 18px",
                    borderRadius: 13,
                    background: "#ffffff",
                    border: `1px solid ${s.border}`,
                    borderLeft: `5px solid ${s.accent}`,
                  }}
                >
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                      <span className="mono" style={{ fontSize: 13, fontWeight: 700, color: s.accent, background: s.bg, padding: "2px 8px", borderRadius: 6 }}>{s.code}</span>
                      <span style={{ fontFamily: "var(--font-display)", fontSize: 17.5, fontWeight: 700, color: "var(--ink-950)" }}>{s.title}</span>
                    </div>
                    <div style={{ fontSize: 16.5, color: "var(--ink-800)", lineHeight: 1.38 }}>
                      {parts[0]}<span className={`token-hl ${s.hlClass}`}>{s.hl}</span>{parts[1]}
                    </div>
                  </div>
                  <div style={{ textAlign: "right", borderLeft: "1px solid var(--slate-soft)", paddingLeft: 12 }}>
                    <div className="num-display" style={{ fontSize: 27, color: s.accent }}>{s.pct}</div>
                    <div style={{ fontSize: 13.5, fontWeight: 600, color: "var(--ink-600)", marginTop: 2 }}>{s.dest}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18, height: "100%" }}>
          <div style={{ flex: 1, padding: "22px 26px", borderRadius: 18, background: "rgba(236, 253, 246, 0.72)", border: "1.5px solid var(--emerald-border)", borderTop: "5px solid var(--emerald-600)", display: "flex", flexDirection: "column", gap: 14 }}>
            <p className="editorial-kicker editorial-kicker--emerald">VIETTRUST THỰC HIỆN</p>
            <ul className="clean-list" style={{ gap: 12 }}>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--emerald-600)" }} /><span><strong>Lọc nhiễu có hiệu chỉnh xác suất</strong>, công khai đủ 5 nhóm thay vì xóa ngầm.</span></li>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--emerald-600)" }} /><span><strong>Tách riêng Dịch vụ &amp; giao hàng</strong> để khen shop không trộn vào chất lượng sản phẩm.</span></li>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--emerald-600)" }} /><span><strong>Chỉ lập nhận định khi ≥ 2 đánh giá đồng thuận</strong>, kèm tối đa 3 câu trích dẫn gốc.</span></li>
            </ul>
          </div>

          <div style={{ flex: 1, padding: "22px 26px", borderRadius: 18, background: "rgba(255, 241, 243, 0.65)", border: "1.5px solid var(--rose-border)", borderTop: "5px solid var(--rose-600)", display: "flex", flexDirection: "column", gap: 14 }}>
            <p className="editorial-kicker editorial-kicker--rose">RANH GIỚI KHOA HỌC (KHÔNG LÀM)</p>
            <ul className="clean-list" style={{ gap: 12 }}>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--rose-600)" }} /><span><strong>Không chấm “điểm tin cậy 8,9/10”:</strong> không có nhãn chuẩn khách quan để kiểm định.</span></li>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--rose-600)" }} /><span><strong>Không xác minh chân thực hay kết tội gian lận:</strong> NO-SPAM chỉ là quy ước nhận xét sản phẩm (κ = 0,68), đầu ra chỉ hỗ trợ xem xét.</span></li>
              <li style={{ fontSize: 18 }}><span className="list-dot" style={{ background: "var(--rose-600)" }} /><span><strong>Không dùng LLM tóm tắt tự do &amp; không lưu PII:</strong> tránh bịa câu và không lưu bình luận trên máy chủ.</span></li>
            </ul>
          </div>
        </div>
      </div>
    );
  }

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 40, height: "100%", alignItems: "stretch" }}>
        {/* Left: Authentic E-commerce Review Feed Illusion */}
        <div className="stage-canvas" style={{ padding: "24px 28px", justifyContent: "space-between", gap: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 14, borderBottom: "1px solid var(--slate-border)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 6, background: "var(--amber-bg)", border: "1px solid var(--amber-border)", borderRadius: 12, padding: "6px 14px" }}>
                <span className="num-display" style={{ fontSize: 32, color: "var(--amber-700)" }}>4,9</span>
                <span style={{ fontSize: 22, color: "#f59e0b" }}>★★★★★</span>
              </div>
              <div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 19, fontWeight: 700, color: "var(--ink-950)" }}>
                  Trang đánh giá sản phẩm trên sàn TMĐT Việt Nam
                </div>
                <div style={{ fontSize: 15.5, color: "var(--ink-500)" }}>
                  Bốn dạng nội dung trộn lẫn trong cùng danh sách bình luận
                </div>
              </div>
            </div>
            <span className="pill pill-rose">26,4% là nhiễu</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 16, flex: 1, justifyContent: "space-evenly" }}>
            {streams.map((s, idx) => {
              const parts = s.quote.split(s.hl);
              return (
                <div
                  key={s.code}
                  className={`stagger-${idx + 1}`}
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 186px",
                    gap: 16,
                    alignItems: "center",
                    padding: "16px 20px",
                    borderRadius: 14,
                    background: "#ffffff",
                    border: `1px solid ${s.border}`,
                    borderLeft: `5px solid ${s.accent}`,
                  }}
                >
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 6 }}>
                      <span className="mono" style={{ fontSize: 13.5, fontWeight: 700, color: s.accent, background: s.bg, padding: "2px 9px", borderRadius: 6 }}>
                        {s.code}
                      </span>
                      <span style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)" }}>
                        {s.title}
                      </span>
                    </div>
                    <div style={{ fontSize: 17.5, color: "var(--ink-800)", lineHeight: 1.42 }}>
                      {parts[0]}
                      <span className={`token-hl ${s.hlClass}`}>{s.hl}</span>
                      {parts[1]}
                    </div>
                  </div>
                  <div style={{ textAlign: "right", borderLeft: "1px solid var(--slate-soft)", paddingLeft: 14 }}>
                    <div className="num-display" style={{ fontSize: 30, color: s.accent }}>{s.pct}</div>
                    <div style={{ fontSize: 14, fontWeight: 600, color: "var(--ink-600)", marginTop: 4 }}>{s.dest}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right: Open Editorial Evidence & Focal Question */}
        <div className="canvas-open" style={{ justifyContent: "space-between", padding: "6px 0", gap: 22 }}>
          {/* Corpus Composition Bar */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 10 }}>
              <p className="editorial-kicker">PHÂN BỐ TOÀN BỘ P_BENCH (n = 19.836)</p>
              <span style={{ fontSize: 15.5, fontWeight: 600, color: "var(--ink-500)" }}>Shopee &amp; Tiki</span>
            </div>
            <div style={{ display: "flex", height: 34, borderRadius: 10, overflow: "hidden", background: "#e2e8f0" }}>
              <div className="bar-grow" style={{ width: "73.6%", background: "var(--emerald-600)", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 15, fontWeight: 700 }}>
                NO-SPAM 73,6%
              </div>
              <div className="bar-grow" style={{ width: "1.4%", background: "var(--violet-600)" }} title="SPAM-1: 1,4%" />
              <div className="bar-grow" style={{ width: "7.7%", background: "var(--amber-600)", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 14, fontWeight: 700 }}>
                7,7%
              </div>
              <div className="bar-grow" style={{ width: "17.3%", background: "var(--rose-600)", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 15, fontWeight: 700 }}>
                17,3%
              </div>
            </div>
            <div style={{ fontSize: 15.5, color: "var(--ink-600)", marginTop: 8 }}>
              <strong style={{ color: "var(--rose-700)" }}>5.236 / 19.836 đánh giá (26,4%)</strong> không phản ánh chất lượng sản phẩm (NO-SPAM là quy ước nhận xét sản phẩm, không xác minh chân thực).
            </div>
          </div>

          {/* Two Monumental Proportional Stats with Explicit Denominators (F01: Train population kept strictly separate from E08!) */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22, padding: "22px 0", borderTop: "1px solid var(--slate-line)", borderBottom: "1px solid var(--slate-line)" }}>
            <div className="stagger-2">
              <div className="num-display" style={{ fontSize: 60, color: "var(--rose-600)" }}>93,3%</div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)", marginTop: 10 }}>
                Chấm 5 sao (tập Train)
              </div>
              <div style={{ fontSize: 15.5, color: "var(--ink-600)", marginTop: 4, lineHeight: 1.4 }}>
                13.322 / 14.284 dòng Train chấm 5 sao; điểm sao bão hòa, mất sức phân biệt.
              </div>
            </div>
            <div className="stagger-3" style={{ borderLeft: "1px solid var(--slate-line)", paddingLeft: 22 }}>
              <div className="num-display" style={{ fontSize: 60, color: "var(--violet-600)" }}>49,8 : 1</div>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)", marginTop: 10 }}>
                Lệch lớp cực mạnh (Train)
              </div>
              <div style={{ fontSize: 15.5, color: "var(--ink-600)", marginTop: 4, lineHeight: 1.4 }}>
                10.507 NO-SPAM so với 211 SPAM-1 (1,48%); buộc dùng Macro-F1 thay Accuracy.
              </div>
            </div>
          </div>

          {/* Driving Question Focal Callout */}
          <div
            className="stagger-4"
            style={{
              borderLeft: "5px solid var(--blue-brand)",
              padding: "18px 24px",
              background: "linear-gradient(90deg, rgba(239,245,255,0.92) 0%, rgba(255,255,255,0.5) 100%)",
              borderRadius: "0 16px 16px 0",
            }}
          >
            <p className="editorial-kicker" style={{ marginBottom: 8 }}>CÂU HỎI ĐỘNG LỰC</p>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 29, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.3, letterSpacing: "-0.02em" }}>
              Làm sao tách nhận xét chất lượng sản phẩm khỏi{" "}
              <span style={{ color: "var(--rose-600)" }}>26,4% nội dung nhiễu</span> mà không tạo{" "}
              <span style={{ color: "var(--blue-brand)" }}>“điểm tin cậy”</span> cảm tính?
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Clean Architectural Split for Scope & Scientific Boundaries (Balanced Vertical Fill)
  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 44, height: "100%", alignItems: "stretch" }}>
      <div className="canvas-open" style={{ height: "100%", justifyContent: "space-between", gap: 24, padding: "32px 36px", background: "rgba(236, 253, 246, 0.65)", borderTop: "4px solid var(--emerald-600)", borderRadius: "0 0 18px 18px" }}>
        <div>
          <p className="editorial-kicker editorial-kicker--emerald">VIETTRUST THỰC HIỆN</p>
          <h2 className="editorial-heading" style={{ marginTop: 10 }}>Tổng hợp minh bạch, kiểm chứng được</h2>
        </div>
        <ul className="clean-list" style={{ gap: 24, flex: 1, justifyContent: "center" }}>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
            <span><strong>Lọc đánh giá nhiễu có hiệu chỉnh xác suất</strong> và giữ lại toàn bộ đánh giá theo từng nhóm minh bạch.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
            <span><strong>Tách riêng mục Dịch vụ &amp; giao hàng</strong> để lời khen đóng gói không làm sai lệch đánh giá chất lượng máy.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
            <span><strong>Chỉ lập điểm mạnh, điểm yếu khi ≥ 2 đánh giá đồng thuận</strong>, kèm tối đa 3 câu gốc gạch chân.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--emerald-600)" }} />
            <span><strong>Cảnh báo khi dữ liệu mỏng hoặc danh mục mới</strong> thay vì đoán mò.</span>
          </li>
        </ul>
        <div style={{ padding: "12px 16px", borderRadius: 12, background: "#ffffff", border: "1px solid var(--emerald-border)", fontSize: 16.5, color: "var(--emerald-700)", fontWeight: 600 }}>
          Mọi nhận định đầu ra sử dụng mẫu cố định gắn câu trích dẫn, kiểm định được trên tập độc lập.
        </div>
      </div>

      <div className="canvas-open" style={{ height: "100%", justifyContent: "space-between", gap: 24, padding: "32px 36px", background: "rgba(255, 241, 243, 0.55)", borderTop: "4px solid var(--rose-600)", borderRadius: "0 0 18px 18px" }}>
        <div>
          <p className="editorial-kicker editorial-kicker--rose">RANH GIỚI KHOA HỌC (KHÔNG LÀM)</p>
          <h2 className="editorial-heading" style={{ marginTop: 10 }}>Tránh tuyên bố không thể kiểm chứng</h2>
        </div>
        <ul className="clean-list" style={{ gap: 24, flex: 1, justifyContent: "center" }}>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--rose-600)" }} />
            <span><strong>Không chấm “điểm tin cậy 8,9/10”:</strong> không tồn tại nhãn chuẩn khách quan để kiểm định con số đó.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--rose-600)" }} />
            <span><strong>Không xác minh chân thực hay kết tội gian lận:</strong> NO-SPAM chỉ là quy ước nhận xét sản phẩm (κ = 0,68), đầu ra chỉ hỗ trợ xem xét.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--rose-600)" }} />
            <span><strong>Không dùng LLM viết tóm tắt tự do:</strong> loại trừ nguy cơ bịa nội dung không xuất hiện trong bình luận.</span>
          </li>
          <li style={{ fontSize: 21 }}>
            <span className="list-dot" style={{ background: "var(--rose-600)" }} />
            <span><strong>Không lưu dữ liệu cá nhân:</strong> xử lý tức thời không cơ sở dữ liệu, không ghi nội dung bình luận vào nhật ký.</span>
          </li>
        </ul>
        <div style={{ padding: "12px 16px", borderRadius: 12, background: "#ffffff", border: "1px solid var(--rose-border)", fontSize: 16.5, color: "var(--rose-700)", fontWeight: 600 }}>
          Phân biệt rạch ròi: phát hiện nội dung không liên quan sản phẩm ≠ kết luận tài khoản mua bán giả mạo.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 03: RESEARCH QUESTIONS (CENTRAL RQ1 ELEVATED ABOVE RQ2-RQ5)
   ============================================================================ */
export function Slide03ResearchQuestions({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const [selected, setSelected] = useState(0);

  const rqs = [
    {
      num: "RQ1",
      short: "Ngữ cảnh sản phẩm",
      tag: "CÂU HỎI NGHIÊN CỨU TRUNG TÂM",
      color: "var(--blue-brand)",
      hex: "#1b4fd8",
      bg: "var(--blue-bg)",
      border: "var(--blue-border)",
      question: "Thêm mô tả và danh mục sản phẩm có thực sự giúp lọc spam trên sản phẩm mới?",
      hypothesis: "Mô hình có ngữ cảnh có thể nhỉnh hơn khi chia ngẫu nhiên theo dòng, nhưng cần kiểm chứng xem lợi ích có duy trì khi đánh giá trên sản phẩm chưa từng thấy hay không.",
      method: "Đối chiếu M4 (chỉ đọc đánh giá) với M5 (kết hợp mô tả + danh mục + copy 5-gram) qua 3 phép kiểm: chia theo dòng, chia 1.637 nhóm sản phẩm mới và xáo trộn mô tả.",
      why: "Phân tách khả năng tổng quát hóa ngữ cảnh trên sản phẩm mới với tín hiệu theo sản phẩm quen mặt.",
      steps: ["Chia theo dòng (cùng SP ở cả hai phía)", "Chia 1.637 nhóm sản phẩm chưa thấy", "Xáo trộn mô tả & phép thử tráo N16"],
      targetSlide: "Slide 11",
    },
    {
      num: "RQ2",
      short: "Mô hình & Hàm mất mát",
      tag: "SO SÁNH KIẾN TRÚC",
      color: "var(--violet-600)",
      hex: "#6d28d9",
      bg: "var(--violet-bg)",
      border: "var(--violet-border)",
      question: "Mô hình cổ điển hay mô hình ngôn ngữ tiếng Việt nào mạnh nhất? Hàm mất mát nào giúp lớp hiếm?",
      hypothesis: "Mô hình ngôn ngữ tiếng Việt vượt TF-IDF cổ điển; cần kiểm định xem trọng số lớp hay hiệu chỉnh logit có cải thiện lớp hiếm SPAM-1 (1,48%) không.",
      method: "Sàng lọc công bằng 39 lượt trên PhoBERT-base, BamiBERT và ViSoBERT; kiểm định bootstrap cụm sản phẩm so với SVM cân bằng.",
      why: "Chọn kiến trúc và hàm mất mát bằng chứng cứ kiểm định chéo thay vì cảm tính hay danh tiếng bài báo.",
      steps: ["Thang cổ điển (M0 đến M3)", "39 lượt sàng lọc 3 Transformer", "Thử nghiệm mất cân bằng L0, L1, L2"],
      targetSlide: "Slide 07 & 10",
    },
    {
      num: "RQ3",
      short: "Độ tin cậy & Nhiễu",
      tag: "ĐỘ TIN CẬY THỰC TẾ",
      color: "var(--amber-600)",
      hex: "#d97706",
      bg: "var(--amber-bg)",
      border: "var(--amber-border)",
      question: "Xác suất dự đoán có đủ tin cậy trước nhiễu tiếng Việt và dữ liệu thực tế năm 2026?",
      hypothesis: "Hiệu chỉnh nhiệt độ giảm sai số độ tin cậy (ECE); xóa dấu tiếng Việt gây sụt mạnh nhất; cần đối chiếu mô tả trên đánh giá Tiki 2026.",
      method: "Học đúng 1 tham số nhiệt độ T trên Dev; kiểm định 4 dạng nhiễu tiếng Việt; chẩn đoán mô tả Live 2026 qua tập neo 167 mẫu.",
      why: "Giao diện hiển thị xác suất và ranh giới 50% nên độ hiệu chỉnh cấp tập dữ liệu rất quan trọng.",
      steps: ["Temperature Scaling (1 tham số T)", "4 dạng nhiễu bảo toàn nhãn", "Chẩn đoán mô tả Live 2026 & tập neo"],
      targetSlide: "Slide 12",
    },
    {
      num: "RQ4",
      short: "Chuyển miền khía cạnh",
      tag: "CHUYỂN MIỀN KHÍA CẠNH",
      color: "var(--emerald-600)",
      hex: "#0a8465",
      bg: "var(--emerald-bg)",
      border: "var(--emerald-border)",
      question: "Mô hình nhận diện khía cạnh học trên điện thoại chuyển sang sàn thương mại điện tử ra sao?",
      hypothesis: "PhoBERT đa nhãn vượt từ điển và TF-IDF trên cả hai miền, nhưng Recall giảm mạnh khi gặp danh mục ngoài điện thoại.",
      method: "Huấn luyện trên 11.122 bình luận UIT-ViSD4SA; đo đồng thời trên tập kiểm tra gốc (2.225) và 214 đánh giá đa sản phẩm.",
      why: "Đo trung thực giới hạn chuyển miền để hiển thị cảnh báo đúng khi người dùng nhập sản phẩm ngoài điện thoại.",
      steps: ["30 cặp (10 khía cạnh × 3 sắc thái)", "Kiểm tra điện thoại vs Sàn TMĐT", "Đo tỷ lệ trích trúng câu bằng chứng"],
      targetSlide: "Slide 13",
    },
    {
      num: "RQ5",
      short: "Báo cáo đầu cuối",
      tag: "GIÁ TRỊ BÁO CÁO CUỐI",
      color: "var(--rose-600)",
      hex: "#d91c48",
      bg: "var(--rose-bg)",
      border: "var(--rose-border)",
      question: "Lọc spam và kiểm tra khớp sản phẩm có thực sự giúp báo cáo sản phẩm sạch hơn?",
      hypothesis: "Lọc bằng ReviewGuard giảm bằng chứng nhiễm spam mà không làm tụt Recall nhận định như lọc ngẫu nhiên.",
      method: "Đánh giá đầu cuối trên 30 sản phẩm độc lập qua 4 chiến lược lọc (95% bootstrap CI) và kiểm tra sức ép 302 cặp tráo sản phẩm.",
      why: "Kiểm chứng giá trị thực tế ở tầng báo cáo sản phẩm, không dừng ở điểm F1 từng bình luận.",
      steps: ["4 chiến lược lọc (P0, Ngẫu nhiên, P1, P*)", "Khoảng tin cậy bootstrap 30 SP (C4)", "Kiểm toán nguồn lỗi 12 sai và 21 sót"],
      targetSlide: "Slide 15",
    },
  ];

  // Static unified view (VT-07): central RQ1 hero + all 4 supporting RQs + 3-tier verification strip
  if (staticMode) {
    const rq1 = rqs[0];
    const supportRqs = rqs.slice(1);
    return (
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 18 }}>
        {/* Dominant Centerpiece: RQ1 */}
        <div
          style={{
            padding: "24px 30px",
            borderRadius: 18,
            background: "linear-gradient(135deg, #eff5ff 0%, #ffffff 65%)",
            border: "2.2px solid var(--blue-border)",
            borderLeft: "8px solid var(--blue-brand)",
            display: "grid",
            gridTemplateColumns: "1.35fr 0.65fr",
            gap: 28,
            alignItems: "center",
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
              <span className="mono" style={{ fontSize: 16, fontWeight: 800, color: "#fff", background: "var(--blue-brand)", padding: "3px 12px", borderRadius: 7 }}>RQ1</span>
              <span style={{ fontSize: 14.5, fontWeight: 800, letterSpacing: "0.08em", color: "var(--blue-700)" }}>{rq1.tag}</span>
              <span className="mono" style={{ fontSize: 14, color: "var(--ink-500)", marginLeft: "auto" }}>{rq1.targetSlide}</span>
            </div>
            <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 31, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.24 }}>
              {rq1.question}
            </h2>
            <p style={{ margin: "10px 0 0", fontSize: 18, color: "var(--ink-700)", lineHeight: 1.45 }}>
              {rq1.method}
            </p>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            {rq1.steps.map((st, idx) => (
              <div key={st} style={{ display: "flex", alignItems: "center", gap: 10, padding: "9px 14px", borderRadius: 10, background: "#ffffff", border: "1.5px solid var(--blue-border)" }}>
                <span className="mono" style={{ width: 24, height: 24, borderRadius: 6, background: "var(--blue-bg)", color: "var(--blue-700)", display: "grid", placeItems: "center", fontSize: 13.5, fontWeight: 800 }}>{idx + 1}</span>
                <span style={{ fontSize: 16, fontWeight: 600, color: "var(--ink-900)" }}>{st}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Subordinate 4 Supporting RQs */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14, flex: 1 }}>
          {supportRqs.map((item) => (
            <div
              key={item.num}
              style={{
                padding: "18px 20px",
                borderRadius: 15,
                background: "#ffffff",
                border: `1.5px solid ${item.border}`,
                borderTop: `4px solid ${item.color}`,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                gap: 10,
              }}
            >
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                  <span className="mono" style={{ fontSize: 15, fontWeight: 800, color: item.color, background: item.bg, padding: "2px 9px", borderRadius: 6 }}>{item.num}</span>
                  <span style={{ fontSize: 13.5, fontWeight: 600, color: "var(--ink-500)" }}>{item.targetSlide}</span>
                </div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 18, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.32 }}>
                  {item.question}
                </div>
              </div>
              <div style={{ fontSize: 15, color: "var(--ink-600)", lineHeight: 1.42, borderTop: "1px solid var(--slate-soft)", paddingTop: 10 }}>
                {item.steps.join(" → ")}
              </div>
            </div>
          ))}
        </div>

        {/* Compact 3-Tier Evaluation Architecture Ribbon */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 14 }}>
          {[
            { t: "Tầng 1: ReviewGuard (RQ1–RQ3)", s: "3.963 đánh giá Test + 1.637 nhóm SP + 4 nhiễu + Live 2026", c: "var(--blue-brand)", bg: "var(--blue-bg)" },
            { t: "Tầng 2: ReviewInsight (RQ4)", s: "2.225 điện thoại UIT + 214 sàn TMĐT + độ trúng mệnh đề", c: "var(--violet-600)", bg: "var(--violet-bg)" },
            { t: "Tầng 3: Báo cáo cuối & MatchGate (RQ5)", s: "30 sản phẩm (4 chiến lược P0/P_rand/P1/P*) + 302 cặp tráo", c: "var(--emerald-600)", bg: "var(--emerald-bg)" },
          ].map((b) => (
            <div key={b.t} style={{ padding: "12px 16px", borderRadius: 12, background: b.bg, borderLeft: `4px solid ${b.c}` }}>
              <div style={{ fontSize: 15.5, fontWeight: 800, color: "var(--ink-950)" }}>{b.t}</div>
              <div style={{ fontSize: 14.5, color: "var(--ink-700)", marginTop: 3 }}>{b.s}</div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  const active = rqs[selected];

  if (step === 0) {
    const rq1 = rqs[0];
    const supports = rqs.slice(1);
    const isRq1Selected = selected === 0;
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 20 }}>
        {/* Dominant Centerpiece Band: Focused Active Question (defaults to Central RQ1) with balanced visual density */}
        <div
          key={active.num}
          className="reveal-block"
          style={{
            flex: 1,
            display: "grid",
            gridTemplateColumns: "1.26fr 0.74fr",
            gap: 30,
            alignItems: "stretch",
          }}
        >
          {/* Left: High-emphasis focal question + hypothesis + scientific link */}
          <div
            className="stage-canvas"
            style={{
              borderLeft: `7px solid ${active.color}`,
              borderColor: isRq1Selected ? "var(--blue-border)" : active.border,
              borderRadius: "10px 20px 20px 10px",
              justifyContent: "center",
              gap: 24,
              padding: "30px 36px",
              background: isRq1Selected
                ? "linear-gradient(135deg, #f5f9ff 0%, #ffffff 55%)"
                : "#ffffff",
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <span className="mono" style={{ fontSize: 18, fontWeight: 800, color: "#fff", background: active.color, padding: "5px 14px", borderRadius: 9 }}>
                    {active.num}
                  </span>
                  <span style={{ fontFamily: "var(--font-display)", fontSize: 15, fontWeight: 800, letterSpacing: "0.09em", color: active.color }}>
                    {active.tag}
                  </span>
                </div>
                <span className="pill pill-slate mono" style={{ fontSize: 14 }}>{active.targetSlide}</span>
              </div>

              <h2 className="editorial-heading" style={{ fontSize: isRq1Selected ? 40 : 36, lineHeight: 1.2 }}>
                {active.question}
              </h2>

              <div className="editorial-divider" />

              <div>
                <p className="editorial-kicker editorial-kicker--slate" style={{ marginBottom: 8 }}>
                  GIẢ THUYẾT CẦN KIỂM CHỨNG
                </p>
                <p className="editorial-body" style={{ fontSize: 22, lineHeight: 1.54 }}>{active.hypothesis}</p>
              </div>
            </div>

            <div className="callout-strip" style={{ borderLeftColor: active.color, background: active.bg, fontSize: 19 }}>
              <strong>Vai trò trong toàn đề tài:</strong> {active.why}
            </div>
          </div>

          {/* Right: Structured Experimental Protocol Blueprint (balanced spacing, no dead void) */}
          <div className="stage-canvas stage-canvas--tinted" style={{ justifyContent: "center", gap: 24, padding: "28px 30px" }}>
            <div>
              <p className="editorial-kicker" style={{ color: active.color }}>THIẾT KẾ THỰC NGHIỆM TRẢ LỜI</p>
              <p className="editorial-body" style={{ fontSize: 19.5, marginTop: 10, color: "var(--ink-800)", lineHeight: 1.5 }}>
                {active.method}
              </p>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <p className="editorial-kicker editorial-kicker--slate">TRÌNH TỰ KIỂM CHỨNG ({active.num})</p>
              {active.steps.map((st, sIdx) => (
                <div
                  key={st}
                  className={`stagger-${sIdx + 1}`}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 14,
                    padding: "13px 16px",
                    borderRadius: 12,
                    background: "#ffffff",
                    border: `1.5px solid ${active.border}`,
                  }}
                >
                  <span
                    className="num-display"
                    style={{
                      width: 32,
                      height: 32,
                      borderRadius: 9,
                      background: active.bg,
                      color: active.color,
                      display: "grid",
                      placeItems: "center",
                      fontSize: 16,
                      flexShrink: 0,
                    }}
                  >
                    {sIdx + 1}
                  </span>
                  <span style={{ fontSize: 18, fontWeight: 600, color: "var(--ink-900)" }}>{st}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom Axis Strip: Central RQ1 anchor explicitly linked to 4 Supporting RQs (reduces visual competition) */}
        <div style={{ display: "grid", gridTemplateColumns: "1.45fr 28px repeat(4, 1fr)", gap: 10, alignItems: "stretch" }}>
          <button
            type="button"
            onClick={() => setSelected(0)}
            style={{
              textAlign: "left",
              padding: "14px 18px",
              borderRadius: 14,
              border: selected === 0 ? "2.5px solid var(--blue-brand)" : "2px solid var(--blue-border)",
              background: selected === 0 ? "var(--blue-bg)" : "#f6faff",
              boxShadow: selected === 0 ? "0 10px 22px -14px rgba(27, 79, 216, 0.35)" : "none",
              cursor: "pointer",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 6,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span className="mono" style={{ fontSize: 14.5, fontWeight: 800, color: "#ffffff", background: "var(--blue-brand)", padding: "3px 10px", borderRadius: 7 }}>
                RQ1 TRUNG TÂM
              </span>
              <span style={{ fontSize: 13.5, fontWeight: 700, color: "var(--blue-700)" }}>{rq1.targetSlide}</span>
            </div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 800, color: "var(--ink-950)" }}>
              {rq1.short} (SP chưa thấy)
            </div>
          </button>

          <div style={{ display: "grid", placeItems: "center", fontSize: 22, fontWeight: 800, color: "var(--ink-400)" }} aria-hidden="true">
            ←
          </div>

          {supports.map((item, sIdx) => {
            const idx = sIdx + 1;
            const isSel = idx === selected;
            const roleMap = ["Nền tảng mô hình", "Bảo chứng tin cậy", "Chuyển miền khía cạnh", "Giá trị báo cáo cuối"];
            return (
              <button
                key={item.num}
                type="button"
                onClick={() => setSelected(idx)}
                style={{
                  textAlign: "left",
                  padding: "12px 15px",
                  borderRadius: 14,
                  border: isSel ? `2.4px solid ${item.color}` : "1.5px solid var(--slate-border)",
                  background: isSel ? item.bg : "#ffffff",
                  boxShadow: isSel ? "0 10px 20px -14px rgba(12, 23, 42, 0.2)" : "none",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: 4,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className="mono" style={{ fontSize: 14, fontWeight: 800, color: isSel ? "#ffffff" : item.color, background: isSel ? item.color : item.bg, padding: "2px 9px", borderRadius: 6 }}>
                    {item.num}
                  </span>
                  <span style={{ fontSize: 12.5, fontWeight: 600, color: "var(--ink-500)" }}>{item.targetSlide}</span>
                </div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 16.5, fontWeight: 700, color: isSel ? "var(--ink-950)" : "var(--ink-800)" }}>
                  {item.short}
                </div>
                <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--ink-500)" }}>
                  Hỗ trợ: {roleMap[sIdx]}
                </div>
              </button>
            );
          })}
        </div>
      </div>
    );
  }

  // Step 1: Three-Tier Scientific Verification Flow
  const tiers = [
    {
      num: "01",
      title: "Tầng lọc spam từng đánh giá",
      rqs: "Trả lời RQ1, RQ2 và RQ3",
      scale: "3.963 đánh giá kiểm tra",
      color: "var(--blue-brand)",
      bg: "var(--blue-bg)",
      border: "var(--blue-border)",
      points: [
        "Đối chiếu mô hình cổ điển với 3 mô hình ngôn ngữ tiếng Việt.",
        "Kiểm soát học thuộc sản phẩm bằng tách nhóm sản phẩm và xáo mô tả.",
        "Đo hiệu chỉnh xác suất (ECE), độ vững nhiễu và dịch chuyển 2026.",
      ],
    },
    {
      num: "02",
      title: "Tầng trích xuất khía cạnh",
      rqs: "Trả lời RQ4",
      scale: "2.225 điện thoại + 214 sàn TMĐT",
      color: "var(--violet-600)",
      bg: "var(--violet-bg)",
      border: "var(--violet-border)",
      points: [
        "Phân loại đa nhãn 30 cặp (10 khía cạnh × 3 sắc thái).",
        "Đo chuyển miền từ điện thoại sang đa loại sản phẩm trong danh mục Điện Thoai - Máy Tính.",
        "Kiểm định tỷ lệ trích trúng mệnh đề bằng chứng gốc.",
      ],
    },
    {
      num: "03",
      title: "Tầng báo cáo sản phẩm đầu cuối",
      rqs: "Trả lời RQ5",
      scale: "30 sản phẩm + 302 cặp tráo",
      color: "var(--emerald-600)",
      bg: "var(--emerald-bg)",
      border: "var(--emerald-border)",
      points: [
        "So sánh 4 chiến lược lọc bằng dự đoán chéo không rò rỉ.",
        "Kiểm tra sức ép khớp sản phẩm trên cặp ghép chéo sai loại.",
        "Phân rã nguyên nhân gốc cho từng nhận định sai hoặc bị sót.",
      ],
    },
  ];

  const tierFooters = [
    "Đối chứng chính: Slide 07, 10, 11, 12",
    "Đối chứng chính: Slide 13 & Phụ lục L",
    "Đối chứng chính: Slide 13, 15 & Phụ lục M, N",
  ];

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 22 }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 26, flex: 1, alignItems: "stretch" }}>
        {tiers.map((t, idx) => (
          <div
            key={t.num}
            className={`stagger-${idx + 1}`}
            style={{
              background: "#ffffff",
              border: `1.5px solid ${t.border}`,
              borderTop: `5px solid ${t.color}`,
              borderRadius: 18,
              padding: "28px 30px",
              boxShadow: "var(--shadow-card)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 24,
            }}
          >
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
                <span className="mono" style={{ fontSize: 15, fontWeight: 700, color: "#fff", background: t.color, padding: "4px 12px", borderRadius: 8 }}>
                  TẦNG {t.num}
                </span>
                <span style={{ fontFamily: "var(--font-display)", fontSize: 15, fontWeight: 700, color: t.color }}>{t.rqs}</span>
              </div>
              <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 28, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.24 }}>
                {t.title}
              </h2>
              <div style={{ marginTop: 14, display: "inline-block", fontSize: 15.5, fontWeight: 700, color: t.color, background: t.bg, padding: "5px 12px", borderRadius: 8 }}>
                {t.scale}
              </div>
            </div>

            <ul className="clean-list" style={{ gap: 22, flex: 1, justifyContent: "center" }}>
              {t.points.map((b) => (
                <li key={b} style={{ fontSize: 20 }}>
                  <span className="list-dot" style={{ background: t.color }} />
                  <span>{b}</span>
                </li>
              ))}
            </ul>

            <div style={{ paddingTop: 14, borderTop: "1px solid var(--slate-soft)", fontSize: 15, fontWeight: 700, color: t.color }}>
              {tierFooters[idx]}
            </div>
          </div>
        ))}
      </div>

      <div className="callout-strip" style={{ fontSize: 20 }}>
        <strong>Nguyên tắc khoa học:</strong> Giả thuyết là dự đoán cần kiểm định, không phải kết quả hứa trước. Kết quả âm tính được kiểm soát chặt mang giá trị học thuật ngang bằng kết quả dương tính.
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 04: END-TO-END SYSTEM SOLUTION
   Interactive Animated 6-Stage Dataflow + Folded-Corner Evidence Sheet Output
   ============================================================================ */
type BranchTrace = "all" | "product" | "service" | "flagged" | "uncertain";

export function Slide04SystemSolution({ step }: { step: number }) {
  const [branch, setBranch] = useState<BranchTrace>("all");

  const showInsight = branch === "all" ? step >= 1 : branch === "product" || branch === "service";
  const showMatch = branch === "all" ? step >= 1 : branch === "product";
  const showAgg = branch === "all" ? step >= 2 : true;

  const branchNotes: Record<BranchTrace, string> = {
    all: "Chọn từng loại đánh giá ở thanh trên để quan sát nhánh rẽ điều kiện và các khâu được bỏ qua có chủ đích.",
    product: "Nhận xét về sản phẩm (NO_SPAM_TOP) → chạy đủ 6 khâu: trích 10 khía cạnh, gắn cờ MatchGate display_only và đóng góp Điểm mạnh / Điểm yếu.",
    service: "Khen giao hàng (SPAM-2) → trích khía cạnh dịch vụ rồi tách sang mục Dịch vụ & người bán (bỏ qua MatchGate).",
    flagged: "Quảng cáo hoặc rác (SPAM-1, SPAM-3) → bỏ qua ReviewInsight và MatchGate; chỉ đếm ở thanh chất lượng, tuyệt đối không làm bằng chứng.",
    uncertain: "Xác suất phân tán (Chưa rõ ràng) → bỏ qua ReviewInsight và MatchGate; liệt kê thu gọn để người đọc tự kiểm tra.",
  };

  const options: Array<[BranchTrace, string]> = [
    ["all", "Toàn bộ luồng"],
    ["product", "Nhận xét SP → Tổng hợp"],
    ["service", "Khen giao hàng → Dịch vụ"],
    ["flagged", "Quảng cáo / rác → Tách riêng"],
    ["uncertain", "Mơ hồ → Chưa rõ ràng"],
  ];

  const isProductActive = branch === "all" || branch === "product";
  const isServiceActive = branch === "all" || branch === "service";
  const isSideActive = branch === "all" || branch === "flagged" || branch === "uncertain";

  return (
    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 16 }}>
      {/* Sleek interactive branch switcher */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <span className="editorial-kicker editorial-kicker--slate" style={{ marginRight: 6 }}>THEO DÕI NHÁNH:</span>
          {options.map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`btn-chip${branch === key ? " is-active" : ""}`}
              style={{ padding: "7px 14px", fontSize: 15.5 }}
              onClick={() => setBranch(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <span className="pill pill-blue" style={{ fontSize: 14.5 }}>
          {branch === "all" ? `Giai đoạn ${step + 1} / 3` : "Đang mô phỏng nhánh rẽ thực tế"}
        </span>
      </div>

      {/* Main spacious interactive SVG pipeline with Folded Document Cutout Output */}
      <div className="stage-canvas" style={{ flex: 1, justifyContent: "space-between", padding: "20px 26px", background: "#ffffff" }}>
        <svg viewBox="0 0 1720 475" width="100%" style={{ flex: 1 }} role="img" aria-label="Đường ống xử lý 6 khâu của VietTrust với nhánh rẽ điều kiện">
          <defs>
            <marker id="arB" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#1b4fd8" /></marker>
            <marker id="arE" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#0a8465" /></marker>
            <marker id="arA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#d97706" /></marker>
            <marker id="arR" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#d91c48" /></marker>
            <marker id="arV" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="#6d28d9" /></marker>
            <filter id="pipeSh" x="-10%" y="-10%" width="120%" height="128%"><feDropShadow dx="0" dy="8" stdDeviation="8" floodColor="#0c172a" floodOpacity="0.06" /></filter>
          </defs>

          {/* 1. Đầu vào */}
          <g className="svg-stage-group" filter="url(#pipeSh)">
            <rect x="14" y="126" width="212" height="184" rx="16" fill="#ffffff" stroke="#93c5fd" strokeWidth="2.2" />
            <rect x="14" y="126" width="212" height="40" rx="16" fill="#eff5ff" />
            <rect x="14" y="150" width="212" height="16" fill="#eff5ff" />
            <text x="120" y="151" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#1540b8">1. ĐẦU VÀO</text>
            <text x="120" y="202" textAnchor="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">Sản phẩm &amp;</text>
            <text x="120" y="230" textAnchor="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">Đánh giá</text>
            <text x="120" y="264" textAnchor="middle" fontSize="16" fontWeight="600" fill="#33455e">1–100 bình luận</text>
            <text x="120" y="290" textAnchor="middle" fontSize="15" fontWeight="500" fill="#647690">Chuẩn hóa giữ dấu</text>
          </g>

          <line x1="228" y1="218" x2="272" y2="218" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arB)" />

          {/* 2. ReviewGuard */}
          <g className="svg-stage-group" filter="url(#pipeSh)">
            <rect x="278" y="106" width="276" height="224" rx="16" fill="#eff5ff" stroke="#1b4fd8" strokeWidth="2.6" />
            <text x="416" y="142" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#1540b8">2. LỌC NHIỄU (REVIEWGUARD)</text>
            <text x="416" y="178" textAnchor="middle" fontFamily="var(--font-display)" fontSize="23" fontWeight="800" fill="#0c172a">Phân loại 4 lớp spam</text>
            <rect x="306" y="196" width="220" height="32" rx="8" fill="#ffffff" stroke="#bfd5ff" />
            <text x="416" y="217" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#1b4fd8">PhoBERT-base (chỉ đọc)</text>
            <text x="416" y="256" textAnchor="middle" fontSize="16" fontWeight="600" fill="#1e2d44">1 phân phối xác suất hiệu chỉnh</text>
            <text x="416" y="284" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15" fontWeight="600" fill="#33455e">P(spam) = 1 − p_NO</text>
            <text x="416" y="312" textAnchor="middle" fontSize="15" fontWeight="500" fill="#647690">Chạy trên MỌI đánh giá hợp lệ</text>
          </g>

          <line x1="556" y1="218" x2="598" y2="218" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arB)" />

          {/* 3. Router */}
          <g className="svg-stage-group" filter="url(#pipeSh)">
            <rect x="604" y="122" width="194" height="192" rx="16" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.4" />
            <text x="701" y="156" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#1540b8">3. ĐỊNH TUYẾN</text>
            <text x="701" y="192" textAnchor="middle" fontFamily="var(--font-display)" fontSize="23" fontWeight="800" fill="#0c172a">Router</text>
            <text x="701" y="224" textAnchor="middle" fontSize="16" fontWeight="500" fill="#4c5f79">Luật tất định</text>
            <rect x="626" y="240" width="150" height="28" rx="8" fill="#ecfdf6" stroke="#6ee7b7" />
            <text x="701" y="259" textAnchor="middle" fontSize="14.5" fontWeight="700" fill="#046c50">Không xóa dữ liệu</text>
            <text x="701" y="294" textAnchor="middle" fontSize="13.5" fontWeight="600" fill="#4c5f79">5 nhóm schema (4 nhánh mở)</text>
          </g>

          {/* Branch 1: Product */}
          <path d="M 800 182 C 852 182, 854 106, 908 106" fill="none" stroke="#0a8465" strokeWidth={isProductActive ? 4 : 2} opacity={isProductActive ? 1 : 0.2} className={isProductActive ? "flow-dash" : ""} markerEnd="url(#arE)" />
          <text x="854" y="88" textAnchor="middle" fontFamily="var(--font-display)" fontSize="15" fontWeight="700" fill="#046c50" opacity={isProductActive ? 1 : 0.3}>Sản phẩm</text>

          {/* Branch 2: Service */}
          <path d="M 800 226 L 908 226" fill="none" stroke="#d97706" strokeWidth={isServiceActive ? 4 : 2} opacity={isServiceActive ? 1 : 0.2} className={isServiceActive ? "flow-dash" : ""} markerEnd="url(#arA)" />
          <text x="854" y="212" textAnchor="middle" fontFamily="var(--font-display)" fontSize="15" fontWeight="700" fill="#b45309" opacity={isServiceActive ? 1 : 0.3}>Dịch vụ</text>

          {/* Branch 3: Flagged / Uncertain */}
          <path d="M 701 316 C 701 398, 748 398, 816 398" fill="none" stroke="#d91c48" strokeWidth={isSideActive ? 4 : 2} opacity={isSideActive ? 1 : 0.2} className={isSideActive ? "flow-dash" : ""} markerEnd="url(#arR)" />

          {/* 4. ReviewInsight */}
          <g className={`svg-stage-group ${showInsight ? "is-spotlight" : "is-dimmed"}`} filter="url(#pipeSh)">
            <rect x="916" y="20" width="268" height="258" rx="16" fill="#f5f3ff" stroke="#6d28d9" strokeWidth="2.5" />
            <text x="1050" y="54" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#5b21b6">4. KHÍA CẠNH &amp; CẢM XÚC</text>
            <text x="1050" y="86" textAnchor="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">ReviewInsight</text>
            <text x="1050" y="112" textAnchor="middle" fontSize="15.5" fontWeight="600" fill="#5b21b6">30 cặp (10 khía cạnh × 3 cực)</text>
            <rect x="936" y="128" width="228" height="60" rx="11" fill="#ecfdf6" stroke="#6ee7b7" strokeWidth="1.5" opacity={isProductActive ? 1 : 0.35} />
            <text x="1050" y="153" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#064e3b">Nhánh Sản phẩm</text>
            <text x="1050" y="175" textAnchor="middle" fontSize="14.5" fontWeight="500" fill="#046c50">9 khía cạnh máy + Dịch vụ</text>
            <rect x="936" y="200" width="228" height="60" rx="11" fill="#fffbeb" stroke="#fcd34d" strokeWidth="1.5" opacity={isServiceActive ? 1 : 0.35} />
            <text x="1050" y="225" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#78350f">Nhánh Dịch vụ (SPAM-2)</text>
            <text x="1050" y="247" textAnchor="middle" fontSize="14.5" fontWeight="500" fill="#b45309">Chỉ trích khía cạnh dịch vụ</text>
          </g>
          {!showInsight && branch !== "all" && (
            <g>
              <rect x="986" y="132" width="128" height="36" rx="18" fill="#33455e" />
              <text x="1050" y="155" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="700" fill="#ffffff">BỎ QUA</text>
            </g>
          )}

          {/* Edge 4 -> 5 */}
          <line x1="1186" y1="106" x2="1228" y2="106" stroke="#6d28d9" strokeWidth={showMatch ? 3.5 : 2} opacity={showMatch ? 1 : 0.2} markerEnd="url(#arV)" />

          {/* 5. MatchGate */}
          <g className={`svg-stage-group ${showMatch ? "is-spotlight" : "is-dimmed"}`} filter="url(#pipeSh)">
            <rect x="1234" y="20" width="206" height="174" rx="16" fill="#fffbeb" stroke="#d97706" strokeWidth="2.5" />
            <text x="1337" y="54" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#b45309">5. KHỚP SẢN PHẨM</text>
            <text x="1337" y="88" textAnchor="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">MatchGate</text>
            <text x="1337" y="120" textAnchor="middle" fontSize="15.5" fontWeight="600" fill="#92400e">Chỉ chạy nhóm Sản phẩm</text>
            <text x="1337" y="148" textAnchor="middle" fontSize="15" fontWeight="700" fill="#b45309">display_only (chỉ gắn cờ)</text>
            <text x="1337" y="174" textAnchor="middle" fontSize="14" fontWeight="500" fill="#78350f">Không xóa, không đổi spam</text>
          </g>
          {!showMatch && branch !== "all" && (
            <g>
              <rect x="1273" y="90" width="128" height="36" rx="18" fill="#33455e" />
              <text x="1337" y="113" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="700" fill="#ffffff">BỎ QUA</text>
            </g>
          )}

          {/* Service arrow to Output */}
          <path d="M 1186 232 L 1474 232" fill="none" stroke="#d97706" strokeWidth={isServiceActive && showAgg ? 3.5 : 2} opacity={isServiceActive && showAgg ? 1 : 0.2} markerEnd="url(#arA)" />

          {/* MatchGate -> Output */}
          <path d="M 1442 106 L 1474 132" fill="none" stroke="#0a8465" strokeWidth={isProductActive && showAgg ? 3.5 : 2} opacity={isProductActive && showAgg ? 1 : 0.2} markerEnd="url(#arE)" />

          {/* Side bucket: Flagged & Uncertain */}
          <g className={`svg-stage-group ${isSideActive ? "is-spotlight" : "is-dimmed"}`}>
            <rect x="822" y="330" width="618" height="128" rx="16" fill="#fff1f3" stroke="#fda4af" strokeWidth="2.2" />
            <text x="1131" y="362" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14.5" fontWeight="700" fill="#b3123a">
              NHÓM TÁCH RIÊNG: BỎ QUA KHÍA CẠNH &amp; KHỚP SẢN PHẨM
            </text>
            <text x="1131" y="394" textAnchor="middle" fontSize="17.5" fontWeight="700" fill="#0c172a">
              Cần thận trọng (quảng cáo, rác) &amp; Chưa rõ ràng (phân tán)
            </text>
            <text x="1131" y="422" textAnchor="middle" fontSize="15.5" fontWeight="500" fill="#9f1239">
              Vẫn đếm công khai trên thanh chất lượng để đối chiếu,
            </text>
            <text x="1131" y="444" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#b3123a">
              tuyệt đối không đưa vào bằng chứng sản phẩm.
            </text>
          </g>
          <path d="M 1442 394 L 1474 366" fill="none" stroke="#d91c48" strokeWidth={isSideActive && showAgg ? 3.2 : 1.8} strokeDasharray="6 5" opacity={isSideActive && showAgg ? 1 : 0.2} markerEnd="url(#arR)" />

          {/* 6. Folded-Corner Product Report Cutout (Signature VietTrust Output Sheet) */}
          <g className={`svg-stage-group ${showAgg ? "is-spotlight" : "is-dimmed"}`} filter="url(#pipeSh)">
            <path d="M 1482 32 H 1672 L 1708 68 V 412 A 16 16 0 0 1 1692 428 H 1498 A 16 16 0 0 1 1482 412 V 48 A 16 16 0 0 1 1482 32 Z" fill="#ffffff" stroke="#0a8465" strokeWidth="2.8" />
            <path d="M 1672 32 L 1708 68 H 1672 Z" fill="#d1fae5" stroke="#0a8465" strokeWidth="2" strokeLinejoin="round" />
            <text x="1584" y="68" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#046c50">6. TỔNG HỢP</text>
            <text x="1584" y="102" textAnchor="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill="#0c172a">Báo cáo SP</text>
            <text x="1584" y="130" textAnchor="middle" fontSize="15.5" fontWeight="700" fill="#0a8465">Ngưỡng ≥ 2 đánh giá</text>
            <line x1="1506" y1="150" x2="1684" y2="150" stroke="#a7f3d0" strokeWidth="1.5" />

            <rect x="1504" y="168" width="182" height="66" rx="10" fill="#ecfdf6" stroke="#a7f3d0" />
            <text x="1595" y="196" textAnchor="middle" fontSize="16" fontWeight="700" fill="#064e3b">✓ Điểm mạnh / yếu</text>
            <text x="1595" y="219" textAnchor="middle" fontSize="14.5" fontWeight="500" fill="#33455e">Kèm ≤ 3 câu gốc</text>

            <rect x="1504" y="248" width="182" height="66" rx="10" fill="#fffbeb" stroke="#fde68a" />
            <text x="1595" y="276" textAnchor="middle" fontSize="16" fontWeight="700" fill="#92400e">✓ Mục Dịch vụ riêng</text>
            <text x="1595" y="299" textAnchor="middle" fontSize="14.5" fontWeight="500" fill="#33455e">Không lẫn máy</text>

            <rect x="1504" y="328" width="182" height="66" rx="10" fill="#eff5ff" stroke="#bfd5ff" />
            <text x="1595" y="356" textAnchor="middle" fontSize="16" fontWeight="700" fill="#1540b8">✓ Thanh chất lượng</text>
            <text x="1595" y="379" textAnchor="middle" fontSize="14.5" fontWeight="500" fill="#33455e">Cảnh báo minh bạch</text>
          </g>
        </svg>

        <div className="callout-strip" style={{ marginTop: 8, fontSize: 18.5 }}>
          <strong>Luồng thực thi:</strong> {branchNotes[branch]}
        </div>
      </div>

      {/* 3 crisp bottom architectural guarantees */}
      <div className="grid-3" style={{ gap: 24 }}>
        <div style={{ borderLeft: "4px solid var(--blue-brand)", paddingLeft: 16 }}>
          <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)" }}>1 nguồn xác suất duy nhất</div>
          <div style={{ fontSize: 16.5, color: "var(--ink-600)", marginTop: 3 }}>Không chạy mô hình nhị phân phụ; mọi trạng thái tính từ 4 xác suất.</div>
        </div>
        <div style={{ borderLeft: "4px solid var(--violet-600)", paddingLeft: 16 }}>
          <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)" }}>Tách bạch trách nhiệm</div>
          <div style={{ fontSize: 16.5, color: "var(--ink-600)", marginTop: 3 }}>Phân tích khía cạnh chỉ chạy trên Sản phẩm và Dịch vụ; MatchGate không sửa nhãn spam.</div>
        </div>
        <div style={{ borderLeft: "4px solid var(--emerald-600)", paddingLeft: 16 }}>
          <div style={{ fontFamily: "var(--font-display)", fontSize: 18.5, fontWeight: 700, color: "var(--ink-950)" }}>Không bịa nhận định</div>
          <div style={{ fontSize: 16.5, color: "var(--ink-600)", marginTop: 3 }}>Chỉ hiển thị điểm mạnh, điểm yếu khi có ít nhất 2 đánh giá đồng thuận kèm câu trích dẫn.</div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 05: DATASETS & THREE LEAKAGE DISCOVERIES
   Lab 3 V5 Slide 06 Proportional Split Bars + Visual Venn & Token Audit
   ============================================================================ */
export function Slide05DatasetsAudit({ step }: { step: number }) {
  const ds = EV.datasets;
  const train = ds.vispamreviews.splits.train;
  const classBars = [
    { label: "Nhận xét sản phẩm (NO-SPAM)", count: train["NO-SPAM"], pct: 73.56, color: "var(--emerald-600)" },
    { label: "Không phải nhận xét (SPAM-3)", count: train["SPAM-3"], pct: 17.24, color: "var(--rose-600)" },
    { label: "Chỉ nói shop/giao (SPAM-2)", count: train["SPAM-2"], pct: 7.72, color: "var(--amber-600)" },
    { label: "Quảng cáo / chép mô tả (SPAM-1)", count: train["SPAM-1"], pct: 1.48, color: "var(--violet-600)" },
  ];

  const datasetSplits = [
    {
      name: "ViSpamReviews",
      sub: "Shopee & Tiki công khai (Lọc spam 4 lớp)",
      total: "19.836",
      segs: [
        { lbl: "Train 14.284", pct: 72.0, color: "var(--blue-600)" },
        { lbl: "Dev 1.589", pct: 8.0, color: "var(--amber-600)" },
        { lbl: "Test 3.963", pct: 20.0, color: "var(--emerald-600)" },
      ],
    },
    {
      name: "UIT-ViSD4SA",
      sub: "Bình luận điện thoại (30 cặp khía cạnh × sắc thái)",
      total: "11.122",
      segs: [
        { lbl: "Train 7.785", pct: 70.0, color: "var(--violet-600)" },
        { lbl: "Dev 1.112", pct: 10.0, color: "var(--amber-600)" },
        { lbl: "Test 2.225", pct: 20.0, color: "var(--emerald-600)" },
      ],
    },
    {
      name: "VietTrust-Eval",
      sub: "40 SP đa loại (Dev A04 mù 2 người; Test A05/A06 có rà nháp AI, D-119/D-120)",
      total: "386",
      segs: [
        { lbl: "Dev 84 (10 SP)", pct: 22.0, color: "var(--amber-600)" },
        { lbl: "Test 302 (30 SP)", pct: 78.0, color: "var(--emerald-600)" },
      ],
    },
    {
      name: "VietTrust-Swap",
      sub: "Ghép chéo bình luận sang sản phẩm khác (Thử sức ép MatchGate)",
      total: "386 cặp",
      segs: [
        { lbl: "Dev 84", pct: 22.0, color: "var(--amber-600)" },
        { lbl: "Test 302", pct: 78.0, color: "var(--rose-600)" },
      ],
    },
    {
      name: "Live 2026 & Tập neo",
      sub: "Tiki Live v1 (178) + v3 (37) + Tập neo (167); chỉ chẩn đoán, không huấn luyện",
      total: "178 + 37 + 167",
      segs: [
        { lbl: "Live v1: 178", pct: 46.6, color: "var(--rose-600)" },
        { lbl: "v3: 37", pct: 9.7, color: "#9f1239" },
        { lbl: "Anchor: 167", pct: 43.7, color: "#475569" },
      ],
    },
  ];

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.14fr 0.86fr", gap: 42, height: "100%", alignItems: "stretch" }}>
        {/* Left: Open Canvas Proportional Dataset Split Bars (Lab 3 V5 Slide 06 Aesthetic!) */}
        <div className="canvas-open" style={{ justifyContent: "flex-start", gap: 28, padding: "8px 0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 12, borderBottom: "1px solid var(--slate-line)" }}>
            <p className="editorial-kicker">NĂM TẬP DỮ LIỆU VÀ VAI TRÒ TÁCH BIỆT</p>
            <div style={{ display: "flex", gap: 14, fontSize: 14.5, fontWeight: 600, color: "var(--ink-600)" }}>
              <span><span style={{ color: "var(--blue-600)" }}>●</span> Train</span>
              <span><span style={{ color: "var(--amber-600)" }}>●</span> Dev</span>
              <span><span style={{ color: "var(--emerald-600)" }}>●</span> Test</span>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
            {datasetSplits.map((d, idx) => (
              <div key={d.name} className={`stagger-${Math.min(idx + 1, 5)}`}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 6 }}>
                  <div>
                    <span style={{ fontFamily: "var(--font-display)", fontSize: 21, fontWeight: 800, color: "var(--ink-950)" }}>{d.name}</span>
                    <span style={{ fontSize: 16, color: "var(--ink-600)", marginLeft: 12 }}>{d.sub}</span>
                  </div>
                  <span className="num-display" style={{ fontSize: 21, color: "var(--ink-900)" }}>{d.total}</span>
                </div>
                <div style={{ display: "flex", height: 14, borderRadius: 99, overflow: "hidden", gap: 3, background: "transparent" }}>
                  {d.segs.map((sg) => (
                    <div key={sg.lbl} className="bar-grow" style={{ width: `${sg.pct}%`, background: sg.color, borderRadius: 99 }} />
                  ))}
                </div>
                <div style={{ display: "flex", gap: 18, marginTop: 5, fontSize: 14.5, fontWeight: 600, color: "var(--ink-500)" }}>
                  {d.segs.map((sg) => (
                    <span key={sg.lbl} style={{ color: sg.color }}>{sg.lbl}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Monumental Class Imbalance Spotlight */}
        <div className="stage-canvas stage-canvas--tinted" style={{ justifyContent: "flex-start", gap: 28, padding: "28px 32px" }}>
          <div>
            <p className="editorial-kicker editorial-kicker--rose">MẤT CÂN BẰNG LỚP TRÊN TRAIN (n = 14.284)</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 16, marginTop: 10 }}>
              <span className="num-display" style={{ fontSize: 70, color: "var(--rose-600)" }}>49,8 : 1</span>
              <span style={{ fontFamily: "var(--font-display)", fontSize: 19.5, fontWeight: 700, color: "var(--ink-700)" }}>NO-SPAM / SPAM-1</span>
            </div>
            <p className="editorial-sub" style={{ marginTop: 10, fontSize: 17.5 }}>
              Tập Dev chỉ có đúng <strong style={{ color: "var(--ink-950)" }}>17 mẫu SPAM-1</strong> (1.589 dòng), quá mỏng để chọn siêu tham số hay dừng sớm.
            </p>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {classBars.map((b) => (
              <div key={b.label}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 17.5, fontWeight: 600, marginBottom: 6 }}>
                  <span style={{ color: "var(--ink-900)" }}>{b.label}</span>
                  <span className="num-tabular" style={{ fontWeight: 700, color: b.color }}>
                    {b.count.toLocaleString("vi-VN")} ({b.pct.toFixed(2).replace(".", ",")}%)
                  </span>
                </div>
                <div style={{ height: 13, borderRadius: 99, background: "#e2e8f0", overflow: "hidden" }}>
                  <div className="bar-grow" style={{ width: `${Math.max(2.4, b.pct)}%`, height: "100%", borderRadius: 99, background: b.color }} />
                </div>
              </div>
            ))}
          </div>

          <div className="callout-strip callout-strip--amber" style={{ marginTop: "auto", fontSize: 17 }}>
            <strong>Tín hiệu sao chép mô tả (Train):</strong> 10,4% đánh giá SPAM-1 chép &gt; 80% cụm 5 ký tự từ mô tả sản phẩm, so với chỉ 0,02% ở NO-SPAM.
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Visual 3-Discovery Leakage Audit (200-Circle Waffle + Venn Overlap + Token Erasure)
  const totalDots = 200;
  const seenDots = 199;

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.06fr 0.94fr", gap: 40, height: "100%", alignItems: "stretch" }}>
      {/* Left: Open 200-Dot Circular Waffle Matrix */}
      <div className="stage-canvas" style={{ padding: "26px 32px", justifyContent: "space-between", background: "#ffffff" }}>
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <p className="editorial-kicker editorial-kicker--rose">PHÁT HIỆN 1 (CẤU TRÚC SPLIT): CHỒNG LẤN SP TRAIN ↔ TEST</p>
            <span className="num-tabular" style={{ fontSize: 17, fontWeight: 700, color: "var(--rose-700)" }}>3.935 / 3.963 dòng</span>
          </div>
          <h2 className="editorial-heading" style={{ fontSize: 30, marginTop: 8 }}>
            <span className="num-display" style={{ color: "var(--rose-600)", fontSize: 38 }}>99,3%</span> đánh giá Test thuộc sản phẩm từng xuất hiện trong Train
          </h2>
        </div>

        {/* Clean 20x10 Circular Dot Matrix */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(20, 1fr)",
            gap: 9,
            padding: "16px 18px",
            background: "var(--slate-bg)",
            borderRadius: 16,
            border: "1px solid var(--slate-border)",
          }}
          aria-label="Biểu đồ 200 chấm tròn minh họa 99,3% đánh giá kiểm tra dùng chung sản phẩm với tập huấn luyện"
        >
          {Array.from({ length: totalDots }, (_, i) => {
            const isUnseen = i >= seenDots;
            return (
              <div
                key={i}
                style={{
                  aspectRatio: "1 / 1",
                  borderRadius: 99,
                  background: isUnseen ? "var(--emerald-600)" : "#e11d48",
                  opacity: isUnseen ? 1 : 0.82,
                  boxShadow: isUnseen ? "0 0 0 4px #a7f3d0" : "none",
                }}
              />
            );
          })}
        </div>

        <div style={{ display: "flex", gap: 26, fontSize: 17, fontWeight: 600 }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 9, color: "var(--rose-700)" }}>
            <span style={{ width: 14, height: 14, borderRadius: 99, background: "#e11d48", display: "inline-block" }} />
            Sản phẩm đã thấy trong Train (99,3%)
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 9, color: "var(--emerald-700)" }}>
            <span style={{ width: 14, height: 14, borderRadius: 99, background: "var(--emerald-600)", boxShadow: "0 0 0 3px #a7f3d0", display: "inline-block" }} />
            Sản phẩm mới hoàn toàn (0,7%)
          </span>
        </div>

        <p className="editorial-sub" style={{ fontSize: 17, lineHeight: 1.48 }}>
          <strong>Phân biệt quan trọng:</strong> 99,3% không tự chứng minh label leakage hay học thuộc, nhưng Test chỉ đo <em>held-out reviews</em>. Cộng 25 cụm dùng chung mô tả mẫu →{" "}
          <strong style={{ color: "var(--ink-950)" }}>lập Group CV theo 1.637 nhóm sản phẩm (D-23)</strong> trên Train để đo sản phẩm chưa thấy.
        </p>
      </div>

      {/* Right: Visual Diagrams separating Leakage Risk (#2) from Preprocessing Defect (#3) */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
        {/* Discovery 2 with Non-Clipping Venn Diagram SVG */}
        <div className="stage-canvas" style={{ flex: 1, justifyContent: "space-between", gap: 16, padding: "24px 28px", borderColor: "var(--violet-border)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <span className="editorial-kicker editorial-kicker--violet">PHÁT HIỆN 2 (RỦI RO RÒ RỈ): TRÙNG DỮ LIỆU KHÍA CẠNH</span>
            <span className="num-display" style={{ fontSize: 28, color: "var(--violet-700)" }}>10.093 câu</span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "290px 1fr", gap: 20, alignItems: "center", flex: 1 }}>
            <svg viewBox="0 0 296 146" width="100%" aria-hidden="true">
              <circle cx="96" cy="73" r="62" fill="#ede9fe" stroke="#6d28d9" strokeWidth="2.4" fillOpacity="0.82" />
              <circle cx="200" cy="73" r="62" fill="#ffe4e8" stroke="#d91c48" strokeWidth="2.4" fillOpacity="0.78" />
              <text x="69" y="69" textAnchor="middle" fontSize="13" fontWeight="800" fill="#4c1d95">UIT-</text>
              <text x="69" y="86" textAnchor="middle" fontSize="12.5" fontWeight="800" fill="#4c1d95">ViSD4SA</text>
              <text x="227" y="69" textAnchor="middle" fontSize="13" fontWeight="800" fill="#9f1239">UIT-</text>
              <text x="227" y="86" textAnchor="middle" fontSize="12.5" fontWeight="800" fill="#9f1239">ViSFD</text>
              <rect x="112" y="57" width="72" height="32" rx="16" fill="#ffffff" stroke="#7c3aed" strokeWidth="1.8" />
              <text x="148" y="78" textAnchor="middle" fontFamily="var(--font-display)" fontSize="15" fontWeight="800" fill="#0c172a">10.093</text>
            </svg>
            <div style={{ fontSize: 18.5, color: "var(--ink-800)", lineHeight: 1.5 }}>
              Hai tập trùng <strong>10.093/11.122 câu</strong> nhưng chỉ 5.398 câu cùng tập chia.{" "}
              <strong style={{ color: "var(--violet-700)" }}>Quyết định:</strong> cấm dùng UIT-ViSFD để chặn rò rỉ Test trực tiếp.
            </div>
          </div>
        </div>

        {/* Discovery 3 with Visual Token Erasure (Preprocessing Defect, Separate from Leakage) */}
        <div className="stage-canvas" style={{ flex: 1, justifyContent: "space-between", gap: 16, padding: "24px 28px", borderColor: "var(--amber-border)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <span className="editorial-kicker editorial-kicker--amber">PHÁT HIỆN 3 (TIỀN XỬ LÝ): XÓA TỪ DỪNG BÀI BÁO GỐC</span>
            <span className="num-display" style={{ fontSize: 28, color: "var(--amber-700)" }}>34 dòng rỗng</span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", padding: "16px 20px", background: "var(--amber-bg)", borderRadius: 14, border: "1px solid var(--amber-border)" }}>
            <span style={{ fontSize: 16, fontWeight: 700, color: "var(--ink-600)", marginRight: 4 }}>Ví dụ:</span>
            {["“Hàng", "rất", "tốt,", "không", "bị", "lỗi”"].map((w) => {
              const erased = w === "rất" || w === "tốt," || w === "không" || w === "bị";
              return (
                <span
                  key={w}
                  style={{
                    padding: "5px 12px",
                    borderRadius: 8,
                    fontSize: 18,
                    fontWeight: 700,
                    background: erased ? "#ffe4e8" : "#ffffff",
                    color: erased ? "#b3123a" : "var(--ink-950)",
                    textDecoration: erased ? "line-through" : "none",
                    border: erased ? "1px solid #fda4af" : "1px solid var(--slate-border)",
                  }}
                >
                  {w}
                </span>
              );
            })}
            <span style={{ fontSize: 16.5, fontWeight: 700, color: "var(--rose-700)", marginLeft: 4 }}>→ Đảo nghĩa!</span>
          </div>

          <div style={{ fontSize: 19, color: "var(--ink-800)", lineHeight: 1.5 }}>
            <strong style={{ color: "var(--amber-700)" }}>Quyết định:</strong> chỉ dùng văn bản thô chuẩn hóa nhẹ (giữ dấu câu, emoji, chữ hoa và từ phủ định).
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 06: ACCURACY TRAP & SEALED EXPERIMENTAL PROTOCOL
   4-Class Breakdown Exposure + Chronological SHA-256 Lock Timeline SVG
   ============================================================================ */
export function Slide06MetricsAndProtocol({ step }: { step: number }) {
  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 44, height: "100%", alignItems: "center" }}>
        {/* Left: Visual Accuracy Trap Breakdown */}
        <div className="stage-canvas" style={{ padding: "28px 34px", gap: 22, background: "#ffffff" }}>
          <p className="editorial-kicker editorial-kicker--rose">BASELINE DỰ ĐOÁN LỚP ĐA SỐ M0 (TRÊN n = 3.963 MẪU TEST)</p>

          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                <span style={{ fontFamily: "var(--font-display)", fontSize: 23, fontWeight: 700, color: "var(--amber-700)" }}>Accuracy (Độ chính xác tổng)</span>
                <span className="num-display" style={{ fontSize: 54, color: "var(--amber-600)" }}>73,45%</span>
              </div>
              <div style={{ height: 28, borderRadius: 10, background: "#eef2f7", overflow: "hidden" }}>
                <div className="bar-grow" style={{ width: "73.45%", height: "100%", background: "linear-gradient(90deg, #f59e0b, #d97706)", borderRadius: 10 }} />
              </div>
              <div style={{ fontSize: 16, color: "var(--amber-700)", fontWeight: 600, marginTop: 6 }}>
                2.911 / 3.963 mẫu Test là NO-SPAM (Weighted-F1 62,21%) dù bỏ sót 100% spam!
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                <span style={{ fontFamily: "var(--font-display)", fontSize: 23, fontWeight: 700, color: "var(--blue-700)" }}>Macro-F1 (Thước đo chính)</span>
                <span className="num-display" style={{ fontSize: 54, color: "var(--rose-600)" }}>21,17%</span>
              </div>
              <div style={{ height: 28, borderRadius: 10, background: "#eef2f7", overflow: "hidden" }}>
                <div className="bar-grow" style={{ width: "21.17%", height: "100%", background: "linear-gradient(90deg, #f43f5e, #b3123a)", borderRadius: 10 }} />
              </div>
            </div>

            {/* 4-Class F1 exposure strip */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10 }}>
              {[
                { cls: "NO-SPAM", f1: "84,7%", ok: true },
                { cls: "SPAM-1", f1: "0,0%", ok: false },
                { cls: "SPAM-2", f1: "0,0%", ok: false },
                { cls: "SPAM-3", f1: "0,0%", ok: false },
              ].map((c) => (
                <div key={c.cls} style={{ textAlign: "center", padding: "10px 8px", borderRadius: 10, background: c.ok ? "var(--emerald-bg)" : "var(--rose-bg)", border: `1px solid ${c.ok ? "var(--emerald-border)" : "var(--rose-border)"}` }}>
                  <div className="mono" style={{ fontSize: 13.5, fontWeight: 700, color: c.ok ? "var(--emerald-700)" : "var(--rose-700)" }}>{c.cls}</div>
                  <div className="num-display" style={{ fontSize: 26, color: c.ok ? "var(--emerald-700)" : "var(--rose-600)", marginTop: 4 }}>{c.f1}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="formula-box">
            <MathTex display tex={String.raw`\text{Macro-F1} = \frac{1}{4}\sum_{c \in \{\text{NO},\, \text{S1},\, \text{S2},\, \text{S3}\}} \text{F1}_c`} />
          </div>
        </div>

        {/* Right: Clean Editorial 3-Tier Metric Contract */}
        <div className="editorial-col" style={{ gap: 26 }}>
          <div>
            <p className="editorial-kicker">BỘ THƯỚC ĐO ĐÚNG TỪNG TẦNG BÀI TOÁN</p>
            <h2 className="editorial-heading" style={{ marginTop: 8 }}>Mỗi tầng đo đúng mục tiêu thực tế</h2>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={{ borderLeft: "4px solid var(--blue-brand)", paddingLeft: 20 }}>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 700, color: "var(--ink-950)" }}>1. Lọc spam: Macro-F1 (4 lớp)</div>
              <div style={{ fontSize: 18.5, color: "var(--ink-700)", marginTop: 5, lineHeight: 1.48 }}>
                Trọng số ngang nhau cho lớp hiếm SPAM-1 (1,48% Train / 1,36% Test) và lớp phổ biến NO-SPAM.
              </div>
            </div>
            <div style={{ borderLeft: "4px solid var(--violet-600)", paddingLeft: 20 }}>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 700, color: "var(--ink-950)" }}>2. Khía cạnh: Pair Micro-F1 (30 cặp)</div>
              <div style={{ fontSize: 18.5, color: "var(--ink-700)", marginTop: 5, lineHeight: 1.48 }}>
                Đo chính xác tổ hợp 10 khía cạnh × 3 sắc thái, kèm tỷ lệ trích trúng mệnh đề bằng chứng.
              </div>
            </div>
            <div style={{ borderLeft: "4px solid var(--emerald-600)", paddingLeft: 20 }}>
              <div style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 700, color: "var(--ink-950)" }}>3. Báo cáo sản phẩm: Nhiễm spam &amp; Claim F1</div>
              <div style={{ fontSize: 18.5, color: "var(--ink-700)", marginTop: 5, lineHeight: 1.48 }}>
                Đo tỷ lệ câu bằng chứng bị lẫn spam, độ chính xác và độ bao phủ nhận định so với nhãn chuẩn.
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Sealed 4-Stage Chronological Experimental Timeline SVG + Accurate Branch & Statistical Scope (F02)
  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%", gap: 14 }}>
      <div className="stage-canvas" style={{ flex: 1, justifyContent: "space-between", padding: "18px 26px", gap: 12, background: "#ffffff" }}>
        <svg viewBox="0 0 1680 442" width="100%" style={{ flex: 1 }} role="img" aria-label="Quy trình thực nghiệm 4 giai đoạn niêm phong cho ReviewGuard M4/M5 chống rò rỉ tập kiểm tra">
          <defs>
            <marker id="arProt" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
              <path d="M0 1 L10 5 L0 9 Z" fill="#1b4fd8" />
            </marker>
          </defs>

          {/* Top phase banner: Development vs Sealed Evaluation (explicitly scoped to M4/M5) */}
          <rect x="20" y="10" width="388" height="34" rx="9" fill="#eff5ff" stroke="#93c5fd" />
          <text x="214" y="32" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#1540b8">
            NHÁNH CHÍNH M4 / M5: CHỈ DÙNG TRAIN
          </text>

          <rect x="850" y="10" width="810" height="34" rx="9" fill="#ecfdf6" stroke="#6ee7b7" />
          <text x="1255" y="32" textAnchor="middle" fontFamily="var(--font-display)" fontSize="14" fontWeight="700" fill="#046c50">
            SAU KHÓA THIẾT KẾ (design-freeze): MỞ DEV HIỆU CHỈNH &amp; CHẤM TEST ĐÚNG 1 LẦN
          </text>

          {/* Vertical SHA-256 Sealed Freeze Wall (terminates cleanly above no-backflow barrier) */}
          <line x1="636" y1="10" x2="636" y2="388" stroke="#6d28d9" strokeWidth="3" strokeDasharray="8 6" />

          {/* Stage 1: Train CV */}
          <g className="stagger-1">
            <rect x="20" y="64" width="388" height="308" rx="18" fill="#ffffff" stroke="#1b4fd8" strokeWidth="2.4" />
            <rect x="20" y="64" width="388" height="10" rx="5" fill="#1b4fd8" />
            <text x="48" y="108" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="700" fill="#1b4fd8">GIAI ĐOẠN 01</text>
            <text x="48" y="142" fontFamily="var(--font-display)" fontSize="24" fontWeight="800" fill="#0c172a">Phát triển trên Train</text>
            <rect x="48" y="158" width="186" height="30" rx="8" fill="#eff5ff" />
            <text x="141" y="178" textAnchor="middle" fontSize="15" fontWeight="700" fill="#1540b8">14.284 đánh giá</text>
            <text x="48" y="218" fontSize="16.5" fill="#33455e">• Kiểm định chéo 2 chế độ:</text>
            <text x="64" y="243" fontSize="16.5" fontWeight="600" fill="#0c172a">Chia dòng &amp; 1.637 nhóm SP</text>
            <text x="48" y="276" fontSize="16.5" fill="#33455e">• Sàng lọc 3 backbone (39 lượt)</text>
            <text x="48" y="308" fontSize="16.5" fill="#33455e">• Khóa loss L0 &amp; final_epochs = 2</text>
            <text x="48" y="340" fontSize="16.5" fill="#33455e">• Chốt triển khai M4 (D-116)</text>
          </g>

          <line x1="412" y1="218" x2="452" y2="218" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arProt)" />

          {/* Stage 2: Design Freeze Seal */}
          <g className="stagger-2">
            <rect x="460" y="80" width="352" height="276" rx="18" fill="#f5f3ff" stroke="#6d28d9" strokeWidth="3" />
            <circle cx="636" cy="124" r="22" fill="#6d28d9" />
            <path d="M 628 124 V 119 A 8 8 0 0 1 644 119 V 124" fill="none" stroke="#ffffff" strokeWidth="2.6" />
            <rect x="625" y="123" width="22" height="16" rx="4" fill="#ffffff" />
            <text x="636" y="172" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="700" fill="#5b21b6">GIAI ĐOẠN 02</text>
            <text x="636" y="204" textAnchor="middle" fontFamily="var(--font-display)" fontSize="23" fontWeight="800" fill="#0c172a">Khóa thiết kế (G2)</text>
            <text x="636" y="236" textAnchor="middle" fontSize="16.5" fontWeight="600" fill="#4c1d95">Niêm phong SHA-256 (freeze.md)</text>
            <text x="636" y="268" textAnchor="middle" fontSize="16" fill="#33455e">Chốt M4 + I2, luật định tuyến,</text>
            <text x="636" y="294" textAnchor="middle" fontSize="16" fill="#33455e">MatchGate &amp; danh mục kiểm định</text>
            <text x="636" y="330" textAnchor="middle" fontSize="15" fontWeight="700" fill="#b3123a">Khóa cấu hình và trọng số trước Test</text>
          </g>

          <line x1="816" y1="218" x2="854" y2="218" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arProt)" />

          {/* Stage 3: Dev One-Time Calibration (M4/M5) */}
          <g className="stagger-3">
            <rect x="862" y="64" width="374" height="308" rx="18" fill="#ffffff" stroke="#d97706" strokeWidth="2.4" />
            <rect x="862" y="64" width="374" height="10" rx="5" fill="#d97706" />
            <text x="890" y="108" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="700" fill="#b45309">GIAI ĐOẠN 03 (G3)</text>
            <text x="890" y="142" fontFamily="var(--font-display)" fontSize="24" fontWeight="800" fill="#0c172a">Hiệu chỉnh Dev (M4/M5)</text>
            <rect x="890" y="158" width="236" height="30" rx="8" fill="#fffbeb" />
            <text x="1008" y="178" textAnchor="middle" fontSize="15" fontWeight="700" fill="#b45309">1.589 mẫu (mở 1 lần)</text>
            <text x="890" y="218" fontSize="16.5" fill="#33455e">• Khớp đúng 1 tham số nhiệt độ T:</text>
            <text x="906" y="244" fontFamily="var(--font-mono)" fontSize="16" fontWeight="700" fill="#0c172a">T_M4 = 1,212031; T_M5 = 1,342032</text>
            <text x="890" y="278" fontSize="16.5" fill="#33455e">• Giữ nguyên 100% nhãn argmax</text>
            <text x="890" y="310" fontSize="16.5" fill="#33455e">• M4 và M5 không dùng Dev để</text>
            <text x="906" y="336" fontSize="16.5" fill="#33455e">chọn kiến trúc hay siêu tham số</text>
          </g>

          <line x1="1240" y1="218" x2="1278" y2="218" stroke="#1b4fd8" strokeWidth="3.2" markerEnd="url(#arProt)" />

          {/* Stage 4: Single Coordinated Test Event */}
          <g className="stagger-4">
            <rect x="1286" y="64" width="374" height="308" rx="18" fill="#ecfdf6" stroke="#0a8465" strokeWidth="2.8" />
            <rect x="1286" y="64" width="374" height="10" rx="5" fill="#0a8465" />
            <text x="1314" y="108" fontFamily="var(--font-mono)" fontSize="14.5" fontWeight="700" fill="#046c50">GIAI ĐOẠN 04 (G4)</text>
            <text x="1314" y="142" fontFamily="var(--font-display)" fontSize="24" fontWeight="800" fill="#0c172a">Sự kiện Test đồng bộ</text>
            <rect x="1314" y="158" width="236" height="30" rx="8" fill="#ffffff" stroke="#6ee7b7" />
            <text x="1432" y="178" textAnchor="middle" fontSize="15" fontWeight="700" fill="#046c50">4 tập kiểm tra (chạy 1 lần)</text>
            <text x="1314" y="218" fontSize="16.5" fill="#1e2d44">• ViSpamReviews Test (3.963)</text>
            <text x="1314" y="248" fontSize="16.5" fill="#1e2d44">• UIT-ViSD4SA Test (2.225)</text>
            <text x="1314" y="278" fontSize="16.5" fill="#1e2d44">• VietTrust-Eval &amp; Swap (30 SP)</text>
            <text x="1314" y="308" fontSize="16.5" fill="#1e2d44">• Live 2026 &amp; 4 phép nhiễu TV</text>
            <text x="1314" y="344" fontSize="15.5" fontWeight="700" fill="#046c50">Đã niêm phong biên nhận G4</text>
          </g>

          {/* Explicit No-Backflow Barrier Arrow */}
          <path d="M 1473 378 C 1473 426, 214 426, 214 378" fill="none" stroke="#d91c48" strokeWidth="2.2" strokeDasharray="6 5" opacity="0.7" />
          <rect x="706" y="398" width="464" height="30" rx="15" fill="#fff1f3" stroke="#fda4af" />
          <text x="938" y="418" textAnchor="middle" fontSize="14.5" fontWeight="700" fill="#b3123a">
            ✕ Không tinh chỉnh ngược từ kết quả Test vào thiết kế
          </text>
        </svg>

        {/* Explicit Protocol Scope Separation for Non-M4/M5 Branches (F02) */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
          <div style={{ padding: "10px 14px", borderRadius: 11, background: "var(--amber-bg)", border: "1px solid var(--amber-border)", fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.4 }}>
            <strong style={{ color: "var(--amber-700)" }}>Ngoại lệ R1 (tái lập tác giả):</strong> dùng Dev cho early stopping theo đúng bài báo gốc, <strong>không</strong> dùng cho quyết định thiết kế.
          </div>
          <div style={{ padding: "10px 14px", borderRadius: 11, background: "var(--violet-bg)", border: "1px solid var(--violet-border)", fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.4 }}>
            <strong style={{ color: "var(--violet-700)" }}>Nhánh ReviewInsight (I2):</strong> huấn luyện và chọn siêu tham số trên UIT-ViSD4SA Dev (1.112) &amp; Eval Dev (10 SP) trước <code>insight-freeze</code>.
          </div>
          <div style={{ padding: "10px 14px", borderRadius: 11, background: "var(--blue-bg)", border: "1px solid var(--blue-border)", fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.4 }}>
            <strong style={{ color: "var(--blue-700)" }}>Nhánh MatchGate (luật):</strong> chốt chế độ <code>display_only</code> trên 5 SP Eval Dev giữ lại tại cổng N19 (D-114).
          </div>
        </div>
      </div>

      <div className="callout-strip callout-strip--emerald" style={{ fontSize: 17.5, lineHeight: 1.45 }}>
        <strong>Phạm vi kiểm định thống kê:</strong> Cluster Bootstrap (B = 2.000) + hiệu chỉnh Holm–Bonferroni <strong>chỉ áp dụng cho họ chính &#123;C1, C2&#125;</strong>; Wilson 95% CI cho recall từng lớp; review-level bootstrap cho UIT-ViSD4SA; C4 đầu cuối chỉ báo 95% CI mô tả (không chạy p-value).
      </div>
    </div>
  );
}
