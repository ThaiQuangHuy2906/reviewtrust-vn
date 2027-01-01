import { MathTex, SvgMath } from "../components/MathTex";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";

/* ============================================================================
   SLIDE 01: OPENING HERO (MODERN ACADEMIC EDITORIAL v0.2)
   ============================================================================ */
export function Slide01Hero() {
  return (
    <div style={{ position: "relative", display: "grid", gridTemplateColumns: "690px 1fr", gap: 36, alignItems: "center", flex: 1, paddingBottom: 46 }}>
      <div>
        <div className="eyebrow" style={{ fontSize: 19 }}>Nghiên cứu &amp; Ứng dụng Học máy</div>
        <h1
          style={{
            fontSize: 136,
            letterSpacing: "-7px",
            fontWeight: 800,
            lineHeight: 1.03,
            margin: "14px 0 22px",
            color: "var(--ink)",
          }}
        >
          Viet<span style={{ color: "var(--teal)" }}>Trust</span>
        </h1>
        <p style={{ fontSize: 35, lineHeight: 1.24, fontWeight: 650, letterSpacing: "-1.1px", maxWidth: 660, color: "var(--ink)" }}>
          Lọc nhiễu đánh giá sản phẩm tiếng Việt và tổng hợp báo cáo có bằng chứng.
        </p>
        <p
          style={{
            fontSize: 24,
            lineHeight: 1.42,
            marginTop: 28,
            maxWidth: 620,
            borderLeft: "4px solid var(--orange)",
            paddingLeft: 20,
            color: "var(--muted)",
          }}
        >
          Ngữ cảnh sản phẩm có giúp bộ lọc spam tổng quát hóa tốt hơn trên sản phẩm mới?
        </p>
      </div>

      {/* Right: Clean Conceptual Figure (Explicitly labeled illustrative) */}
      <div style={{ height: 615, display: "flex", alignItems: "center" }}>
        <svg viewBox="0 0 700 620" width="100%" height="100%" role="img" aria-label="Minh họa khái niệm: lọc đánh giá nhiễu, tách đánh giá dịch vụ và tổng hợp nhận định sản phẩm gắn bằng chứng">
          <defs>
            <pattern id="v03HeroGrid" width="28" height="28" patternUnits="userSpaceOnUse">
              <circle cx="1.5" cy="1.5" r="1.25" fill="#b8cecc" />
            </pattern>
          </defs>
          <rect x="34" y="28" width="630" height="546" fill="#e8efea" />
          <rect x="34" y="28" width="630" height="546" fill="url(#v03HeroGrid)" opacity="0.72" />
          <circle cx="402" cy="300" r="192" fill="none" stroke="#a9c5bf" strokeWidth="1.5" />
          <circle cx="402" cy="300" r="152" fill="none" stroke="#b3cfc7" strokeWidth="1.5" strokeDasharray="3 9" />

          <g className="svg-stagger-1" transform="translate(56 98) rotate(-5 165 55)">
            <rect width="318" height="118" fill="#d3ded9" transform="translate(6 8)" />
            <rect width="318" height="118" fill="#ffffff" stroke="#c5d5d0" strokeWidth="1.2" />
            <text x="20" y="31" fontSize="16" fontWeight="700" fill="#54646c" letterSpacing="0.8">ĐÁNH GIÁ 01</text>
            <rect x="17" y="45" width="174" height="31" fill="#deeee5" />
            <text x="22" y="68" fontSize="23" fontWeight="650" fill="#087869">Pin dùng lâu,</text>
            <text x="22" y="98" fontSize="22" fill="#172b38">máy chạy ổn.</text>
          </g>

          <g className="svg-stagger-2" transform="translate(46 254) rotate(2.5 148 52)">
            <rect width="292" height="110" fill="#d3ded9" transform="translate(6 8)" />
            <rect width="292" height="110" fill="#ffffff" stroke="#c5d5d0" strokeWidth="1.2" />
            <text x="20" y="31" fontSize="16" fontWeight="700" fill="#54646c" letterSpacing="0.8">ĐÁNH GIÁ 02</text>
            <text x="20" y="67" fontSize="22.5" fill="#2a4250">Shop giao nhanh.</text>
            <path d="M20 82 H218" stroke="#b4512a" strokeWidth="2.8" />
            <text x="20" y="100" fontSize="14.5" fontWeight="600" fill="#b4512a">Tách sang mục Dịch vụ</text>
          </g>

          <g className="svg-stagger-3" transform="translate(88 410) rotate(-3 135 48)">
            <rect width="270" height="102" fill="#d3ded9" transform="translate(6 8)" />
            <rect width="270" height="102" fill="#ffffff" stroke="#c5d5d0" strokeWidth="1.2" />
            <text x="20" y="30" fontSize="16" fontWeight="700" fill="#54646c" letterSpacing="0.8">ĐÁNH GIÁ 03</text>
            <rect x="17" y="45" width="144" height="31" fill="#deeee5" />
            <text x="22" y="68" fontSize="23" fontWeight="650" fill="#087869">Pin rất bền.</text>
          </g>

          <path className="vt-path-draw" pathLength={1} d="M376 156 C426 156 404 264 462 264 M358 464 C432 464 412 342 462 342" fill="none" stroke="#087869" strokeWidth="3" />
          <path d="M342 308 H397" stroke="#b4512a" strokeWidth="2.4" strokeDasharray="5 7" />
          <circle cx="401" cy="308" r="6" fill="#b4512a" />

          <g className="svg-stagger-4" transform="translate(460 198)">
            <rect width="190" height="216" fill="#9dbbb0" transform="translate(6 8)" />
            <rect width="190" height="216" fill="#ffffff" stroke="#91b5a9" strokeWidth="1.8" />
            <rect width="190" height="9" fill="#087869" />
            <text x="18" y="42" fontSize="15.5" fontWeight="700" fill="#54646c" letterSpacing="0.8">NHẬN ĐỊNH</text>
            <text x="18" y="88" fontSize="32" fontWeight="760" fill="#087869">Pin tốt</text>
            <path d="M18 109 H170" stroke="#cdd7d7" />
            <text x="18" y="143" fontSize="20" fill="#172b38">2 đánh giá</text>
            <text x="18" y="169" fontSize="20" fill="#172b38">đồng thuận</text>
            <circle cx="26" cy="193" r="6.5" fill="#087869" />
            <circle cx="47" cy="193" r="6.5" fill="#087869" />
          </g>

          <text x="34" y="604" fontSize="17.5" fill="#54646c">
            Minh họa khái niệm (không phải suy luận thực tế)
          </text>
        </svg>
      </div>

      <div style={{ position: "absolute", bottom: 16, left: 0, fontSize: 21, lineHeight: 1.48, color: "var(--ink)" }}>
        <strong style={{ fontWeight: 720 }}>Thái Quang Huy &amp; Nguyễn Văn Minh</strong>
        <div style={{ color: "var(--muted)", fontSize: 19.5 }}>GVHD: TS. Bùi Tiến Lên</div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 02: PROBLEM FIRST (4 REVIEWS ALL WITH 5 STARS) -> EMPIRICAL STATS -> SCOPE
   - Clean sequential class order: NO-SPAM, SPAM-1, SPAM-2, SPAM-3 with plain Vietnamese primary.
   - Step 1 replaces plain numbered list with an editorial visual contrast.
   - F15 locked: BOTH interactive and staticMode state "93,3% trên Train (13.322 / 14.284)".
   ============================================================================ */
export function Slide02Problem({ step, staticMode = false }: { step: number; staticMode?: boolean }) {
  const examples = [
    {
      code: "NO-SPAM",
      pct: "73,6%",
      title: "Nhận xét sản phẩm",
      before: "",
      hl: "Pin dùng cả ngày ổn",
      after: ", loa hơi nhỏ.",
      dest: "Giữ làm bằng chứng",
      color: "var(--teal)",
      bg: "#ffffff",
      markCls: "vt-quote-mark",
    },
    {
      code: "SPAM-1",
      pct: "1,4%",
      title: "Quảng cáo / chép mô tả",
      before: "Chống ồn 30h ",
      hl: "[chép nguyên mô tả]",
      after: "",
      dest: "Tách riêng (hiếm)",
      color: "var(--purple)",
      bg: "#ffffff",
      markCls: "vt-quote-mark--purple",
    },
    {
      code: "SPAM-2",
      pct: "7,7%",
      title: "Chỉ khen shop & giao hàng",
      before: "Shop ",
      hl: "giao siêu nhanh",
      after: ", bọc kỹ.",
      dest: "Tách sang Dịch vụ",
      color: "var(--orange)",
      bg: "#ffffff",
      markCls: "vt-quote-mark--orange",
    },
    {
      code: "SPAM-3",
      pct: "17,3%",
      title: "Không phải nhận xét SP",
      before: "Okok ",
      hl: "5 sao nhận xu",
      after: " asdf...",
      dest: "Loại khỏi bằng chứng",
      color: "#8f351e",
      bg: "#ffffff",
      markCls: "vt-quote-mark--orange",
    },
  ];

  if (staticMode) {
    return (
      <div style={{ display: "grid", gridTemplateColumns: "1.16fr 0.84fr", gap: 48, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, paddingBottom: 12, borderBottom: "1px solid var(--line)" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 22 }}>
              <div>
                <span className="num-display" style={{ fontSize: 42, color: "var(--orange)" }}>93,3%</span>
                <span style={{ fontSize: 16, color: "var(--muted)", marginLeft: 8 }}>5 sao trên Train (13.322 / 14.284)</span>
              </div>
              <div style={{ borderLeft: "1px solid var(--line)", paddingLeft: 18 }}>
                <span className="num-display" style={{ fontSize: 42, color: "var(--ink)" }}>26,4%</span>
                <span style={{ fontSize: 16, color: "var(--muted)", marginLeft: 8 }}>nhiễu (5.236 / 19.836)</span>
              </div>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", flex: 1, justifyContent: "space-evenly", gap: 10 }}>
            {examples.map((s) => (
              <div
                key={s.code}
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 164px",
                  gap: 16,
                  alignItems: "center",
                  padding: "13px 16px",
                  background: s.bg,
                  border: "1px solid var(--line)",
                  borderLeft: `5px solid ${s.color}`,
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 4 }}>
                    <span style={{ color: "var(--orange)", fontSize: 16.5, letterSpacing: "1px" }}>★★★★★</span>
                    <span style={{ fontSize: 20, fontWeight: 750, color: "var(--ink)" }}>{s.title}</span>
                    <span className="mono" style={{ fontSize: 16.5, fontWeight: 720, color: s.color }}>{s.code}</span>
                  </div>
                  <div style={{ fontSize: 20.5, color: "var(--ink-800)", lineHeight: 1.34 }}>
                    “{s.before}<span className={s.markCls}>{s.hl}</span>{s.after}”
                  </div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div className="num-display" style={{ fontSize: 30, color: s.color }}>{s.pct}</div>
                  <div style={{ fontSize: 16.5, color: "var(--muted)", marginTop: 2 }}>{s.dest}</div>
                </div>
              </div>
            ))}
          </div>

          <div style={{ fontSize: 16.5, color: "var(--muted)" }}>
            Ví dụ minh họa 4 dạng đánh giá (không trích dữ liệu thô).
          </div>
        </div>

        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
          <div style={{ borderTop: "4px solid var(--teal)", paddingTop: 14 }}>
            <div className="eyebrow" style={{ marginBottom: 12 }}>VietTrust làm</div>
            <ul className="vt-list vt-list--compact" style={{ gap: 13 }}>
              <li style={{ fontSize: 19 }}><span className="vt-dot" /><span><strong>Lọc công khai</strong> 4 nhóm, không xóa ngầm.</span></li>
              <li style={{ fontSize: 19 }}><span className="vt-dot" /><span><strong>Tách riêng Dịch vụ</strong> khỏi chất lượng sản phẩm.</span></li>
              <li style={{ fontSize: 19 }}><span className="vt-dot" /><span><strong>Chỉ lập nhận định khi nhiều đánh giá đồng thuận</strong>, kèm trích dẫn.</span></li>
            </ul>
          </div>

          <div style={{ borderTop: "4px solid var(--orange)", paddingTop: 14 }}>
            <div className="eyebrow eyebrow--orange" style={{ marginBottom: 12 }}>Không làm</div>
            <ul className="vt-list vt-list--compact" style={{ gap: 13 }}>
              <li style={{ fontSize: 19 }}><span className="vt-dot vt-dot--orange" /><span><strong>Không chấm “điểm tin cậy”.</strong></span></li>
              <li style={{ fontSize: 19 }}><span className="vt-dot vt-dot--orange" /><span><strong>Không kết tội gian lận</strong> (chỉ lọc lạc đề văn bản).</span></li>
              <li style={{ fontSize: 19 }}><span className="vt-dot vt-dot--orange" /><span><strong>Không dùng LLM</strong> viết tóm tắt tự do.</span></li>
            </ul>
          </div>
        </div>
      </div>
    );
  }

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.20fr 0.80fr", gap: 44, flex: 1, alignItems: "stretch" }}>
        {/* Left: Example-First Hero (4 Concrete 5-Star Reviews + Single Source of Class Percentages) */}
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
            <span className="vt-kind-tag">Ví dụ minh họa (cả 4 đều chấm 5 sao)</span>
            <span style={{ fontSize: 17.5, color: "var(--muted)", fontWeight: 620 }}>Tỷ lệ trên 19.836 mẫu</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", flex: 1, justifyContent: "space-between", gap: 14 }}>
            {examples.map((s, idx) => (
              <div
                key={s.code}
                className={`stagger-${idx + 1}`}
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 196px",
                  gap: 16,
                  alignItems: "center",
                  flex: 1,
                  padding: "16px 22px",
                  background: s.bg,
                  border: "1px solid var(--line)",
                  borderLeft: `5px solid ${s.color}`,
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "baseline", gap: 11, marginBottom: 6 }}>
                    <span style={{ color: "var(--orange)", fontSize: 17, letterSpacing: "1px" }}>★★★★★</span>
                    <span style={{ fontSize: 23, fontWeight: 770, color: "var(--ink)" }}>{s.title}</span>
                    <span className="mono" style={{ fontSize: 16.5, fontWeight: 740, color: s.color }}>{s.code}</span>
                  </div>
                  <div style={{ fontSize: 24.5, color: "var(--ink-800)", lineHeight: 1.32 }}>
                    “{s.before}<span className={s.markCls}>{s.hl}</span>{s.after}”
                  </div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div className="num-display" style={{ fontSize: 40, color: s.color }}>{s.pct}</div>
                  <div style={{ fontSize: 17.5, color: "var(--muted)", fontWeight: 580, marginTop: 4 }}>{s.dest}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: De-Duplicated Empirical Proof (Zero Repeated 4-Class Breakdown) */}
        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 20 }}>
          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--orange)", padding: "24px 28px", flex: 1, display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <div className="eyebrow eyebrow--orange" style={{ fontSize: 17 }}>Bão hòa điểm sao (Train)</div>
            <div className="num-display" style={{ fontSize: 108, color: "var(--orange)", marginTop: 8 }}>93,3%</div>
            <div style={{ fontSize: 23.5, fontWeight: 740, color: "var(--ink)", marginTop: 8 }}>
              chấm 5 sao <span style={{ fontWeight: 600, color: "var(--muted)" }}>(13.322 / 14.284)</span>
            </div>
            <div style={{ height: 18, background: "#e2e6e3", marginTop: 14 }}>
              <div className="vt-bar-grow" style={{ width: "93.3%", height: "100%", background: "var(--orange)" }} />
            </div>
            <div style={{ fontSize: 19.5, color: "var(--muted)", marginTop: 12, lineHeight: 1.4 }}>
              Điểm sao trung bình không còn phân biệt chất lượng thực.
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "5px solid var(--teal)", padding: "22px 28px", display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="eyebrow eyebrow--muted" style={{ fontSize: 17 }}>Toàn bộ dữ liệu (19.836 mẫu)</div>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
              <span className="num-display" style={{ fontSize: 72, color: "var(--orange)" }}>26,4%</span>
              <span style={{ fontSize: 22.5, fontWeight: 760, color: "var(--ink)" }}>nhiễu (5.236 mẫu)</span>
            </div>
            <div style={{ display: "flex", height: 42, background: "#e2e6e3" }}>
              <div className="vt-bar-grow" style={{ width: "73.6%", background: "var(--teal)", color: "#fff", fontSize: 18.5, fontWeight: 760, display: "grid", placeItems: "center" }}>
                Sản phẩm 73,6%
              </div>
              <div style={{ width: "26.4%", background: "var(--orange)", color: "#fff", fontSize: 18, fontWeight: 760, display: "grid", placeItems: "center" }}>
                26,4%
              </div>
            </div>
            <div style={{ fontSize: 18.5, color: "var(--muted)", lineHeight: 1.38 }}>
              Hơn một phần tư đánh giá không nói về chất lượng sản phẩm.
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: Visual Editorial Contrast (What VietTrust commits to vs Refuses to fabricate)
  const contrasts = [
    {
      avoidBadge: "✕  8,9 / 10 điểm tin cậy",
      avoidTitle: "Không chấm điểm tin cậy số",
      avoidDesc: "Không có nhãn chuẩn để kiểm chứng xếp hạng cảm tính.",
      doBadge: "✓  4 nhóm công khai",
      doTitle: "Lọc công khai 4 nhóm, không xóa ngầm",
      doDesc: "Giữ đầy đủ số đếm từng nhóm để người mua tự kiểm chứng.",
    },
    {
      avoidBadge: "✕  Cảnh báo: Đơn ảo / Gian lận",
      avoidTitle: "Không kết tội gian lận giao dịch",
      avoidDesc: "Chỉ phân loại văn bản lạc đề, không xác minh lịch sử đơn hàng.",
      doBadge: "✓  Mục Dịch vụ tách riêng",
      doTitle: "Tách riêng phản hồi giao hàng / shop",
      doDesc: "Không trộn lời khen đóng gói vào nhận định chất lượng sản phẩm.",
    },
    {
      avoidBadge: "✕  “Sản phẩm rất tốt, đáng mua…”",
      avoidTitle: "Không dùng LLM viết tóm tắt tự do",
      avoidDesc: "Tránh sinh chi tiết không tồn tại hoặc bóp méo trích dẫn gốc.",
      doBadge: "✓  Mẫu câu cố định + trích dẫn",
      doTitle: "Nhận định chỉ lập khi có đồng thuận",
      doDesc: "Mọi điểm mạnh/yếu đều đi kèm số lượt hỗ trợ và câu gốc.",
    },
  ];

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 18 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 56px 1fr", alignItems: "center" }}>
        <div className="eyebrow eyebrow--orange" style={{ fontSize: 17.5, borderBottom: "3.5px solid var(--orange)", paddingBottom: 10 }}>
          Ranh giới khoa học (không thực hiện)
        </div>
        <div />
        <div className="eyebrow" style={{ fontSize: 17.5, borderBottom: "3.5px solid var(--teal)", paddingBottom: 10 }}>
          Nguyên tắc thiết kế của VietTrust
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 18 }}>
        {contrasts.map((c, idx) => (
          <div key={c.doTitle} className={`stagger-${idx + 1}`} style={{ display: "grid", gridTemplateColumns: "1fr 56px 1fr", alignItems: "stretch", flex: 1 }}>
            <div style={{ background: "var(--white)", border: "1px solid var(--orange-line)", borderLeft: "5px solid var(--orange)", padding: "18px 24px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 6 }}>
              <span className="mono" style={{ alignSelf: "flex-start", fontSize: 17.5, fontWeight: 760, color: "var(--orange)", background: "var(--orange-tint)", padding: "4px 11px", textDecoration: "line-through" }}>
                {c.avoidBadge}
              </span>
              <div style={{ fontSize: 25, fontWeight: 770, color: "var(--ink)", marginTop: 4 }}>{c.avoidTitle}</div>
              <div style={{ fontSize: 20.5, color: "var(--muted)", lineHeight: 1.38 }}>{c.avoidDesc}</div>
            </div>

            <div style={{ display: "grid", placeItems: "center", fontSize: 28, fontWeight: 800, color: "var(--teal)" }}>→</div>

            <div style={{ background: "var(--teal-tint)", border: "1.5px solid var(--teal-line)", borderLeft: "5px solid var(--teal)", padding: "18px 24px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 6 }}>
              <span className="mono" style={{ alignSelf: "flex-start", fontSize: 17.5, fontWeight: 760, color: "var(--teal)", background: "#ffffff", border: "1px solid var(--teal-line)", padding: "4px 11px" }}>
                {c.doBadge}
              </span>
              <div style={{ fontSize: 25, fontWeight: 770, color: "var(--ink)", marginTop: 4 }}>{c.doTitle}</div>
              <div style={{ fontSize: 20.5, color: "var(--ink-800)", lineHeight: 1.38 }}>{c.doDesc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 03: ML FORMULATION (SUPERVISED 4-CLASS) & CENTRAL RESEARCH QUESTION
   - Step 0: Full-canvas concrete-example ML input -> model -> 4-class distribution
             (zero dead whitespace, large crisp KaTeX).
   - Step 1: Editorial RQ1 focus with zero pill-badge clutter & zero premature jargon.
   ============================================================================ */
export function Slide03FormulationAndRQ({ step }: { step: number }) {
  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 20 }}>
        <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
          <svg viewBox="0 0 1440 426" width="100%" role="img" aria-label="Công thức hóa Học có giám sát 4 lớp: từ bình luận tiếng Việt và ngữ cảnh tùy chọn qua ReviewGuard tạo một phân phối xác suất duy nhất trên 4 lớp">
            <defs>
              <marker id="v03FormArr" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
                <path d="M0 0 L9 4.5 L0 9 Z" fill="#164f9f" />
              </marker>
              <marker id="v03FormArrTeal" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
                <path d="M0 0 L9 4.5 L0 9 Z" fill="#087869" />
              </marker>
            </defs>

            {/* 1. Concrete Input x */}
            <g className="stagger-1">
              <rect x="0" y="10" width="406" height="404" fill="#ffffff" stroke="#aec6e4" strokeWidth="2" />
              <rect x="0" y="10" width="406" height="8" fill="#164f9f" />
              <text x="26" y="54" fontSize="17" fontWeight="780" fill="#164f9f" letterSpacing="1">1. ĐẦU VÀO</text>
              <SvgMath x={156} y={32} width={52} height={30} tex={String.raw`(\mathbf{x})`} fontSize={19} color="#164f9f" align="left" />

              <rect x="26" y="78" width="354" height="148" fill="#dfe9f6" stroke="#aec6e4" strokeWidth="1.5" />
              <text x="44" y="112" fontSize="22" fontWeight="760" fill="#172b38">Văn bản đánh giá</text>
              <text x="44" y="146" fontSize="18.5" fontStyle="italic" fill="#164f9f">“Pin dùng cả ngày ổn, loa hơi nhỏ.”</text>
              <text x="44" y="182" fontSize="16.5" fill="#54646c">Bình luận tiếng Việt nguyên bản</text>
              <text x="44" y="206" fontSize="16" fill="#54646c">(bắt buộc ở mọi mô hình)</text>

              <rect x="26" y="246" width="354" height="144" fill="#eae5f1" stroke="#c7bbd8" strokeWidth="1.5" strokeDasharray="6 4" />
              <text x="44" y="280" fontSize="21" fontWeight="760" fill="#68538e">+ Ngữ cảnh SP (thử nghiệm)</text>
              <text x="44" y="314" fontSize="18" fill="#172b38">Mô tả &amp; danh mục sản phẩm</text>
              <text x="44" y="352" fontSize="16.5" fontWeight="720" fill="#b4512a">✕ Không dùng điểm sao hay lượt bán</text>
              <text x="44" y="376" fontSize="15.5" fill="#54646c">(tránh thiên lệch theo độ phổ biến)</text>
            </g>

            <line x1="406" y1="212" x2="466" y2="212" stroke="#164f9f" strokeWidth="3.5" markerEnd="url(#v03FormArr)" />

            {/* 2. ReviewGuard Supervised Model */}
            <g className="stagger-2">
              <rect x="478" y="42" width="368" height="340" fill="#164f9f" />
              <text x="662" y="96" textAnchor="middle" fontSize="17" fontWeight="740" fill="#c7dbf2" letterSpacing="1.2">2. HỌC CÓ GIÁM SÁT</text>
              <text x="662" y="152" textAnchor="middle" fontSize="38" fontWeight="800" fill="#ffffff">ReviewGuard</text>
              <text x="662" y="192" textAnchor="middle" fontSize="22" fill="#dfe9f6">Phân loại đa lớp (4 lớp)</text>
              <line x1="524" y1="224" x2="800" y2="224" stroke="#5b8cc7" strokeWidth="1.6" />
              <text x="662" y="262" textAnchor="middle" fontSize="18.5" fill="#dfe9f6">Học ánh xạ phân phối xác suất</text>
              <SvgMath x={498} y={280} width={328} height={46} tex={String.raw`\mathbf{x} \mapsto p_\theta(y \mid \mathbf{x})`} fontSize={27} color="#ffffff" />
              <text x="662" y="356" textAnchor="middle" fontSize="16" fill="#c7dbf2">Tối ưu Cross-Entropy trên dữ liệu có nhãn</text>
            </g>

            <line x1="846" y1="212" x2="906" y2="212" stroke="#087869" strokeWidth="3.5" markerEnd="url(#v03FormArrTeal)" />

            {/* 3. Single Unified 4-Class Output Distribution */}
            <g className="stagger-3">
              <rect x="918" y="10" width="522" height="404" fill="#ffffff" stroke="#087869" strokeWidth="2.2" />
              <rect x="918" y="10" width="522" height="8" fill="#087869" />
              <text x="946" y="54" fontSize="17" fontWeight="780" fill="#087869" letterSpacing="1">3. ĐẦU RA: 1 PHÂN PHỐI</text>
              <SvgMath x={1208} y={26} width={174} height={40} tex={String.raw`\left(\sum_{c=0}^{3} p_c = 1\right)`} fontSize={18} color="#087869" align="left" />

              {[
                { code: "NO-SPAM", desc: "Nhận xét sản phẩm", barW: 248, y: 88, c: "#087869", bg: "#e5eeed" },
                { code: "SPAM-1", desc: "Quảng cáo / chép mô tả", barW: 24, y: 152, c: "#68538e", bg: "#eae5f1" },
                { code: "SPAM-2", desc: "Chỉ khen shop / giao", barW: 48, y: 216, c: "#b4512a", bg: "#f4e6dd" },
                { code: "SPAM-3", desc: "Không phải nhận xét", barW: 32, y: 280, c: "#8f351e", bg: "#f4e6dd" },
              ].map((row) => (
                <g key={row.code}>
                  <rect x="946" y={row.y} width="122" height="42" fill={row.bg} />
                  <text x="1007" y={row.y + 27} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16.5" fontWeight="780" fill={row.c}>{row.code}</text>
                  <text x="1084" y={row.y + 20} fontSize="19.5" fontWeight="700" fill="#172b38">{row.desc}</text>
                  <rect x="1084" y={row.y + 30} width="326" height="10" fill="#ecefe9" />
                  <rect x="1084" y={row.y + 30} width={row.barW} height="10" fill={row.c} />
                </g>
              ))}

              <line x1="946" y1="344" x2="1410" y2="344" stroke="#cdd7d7" />
              <SvgMath x={946} y={358} width={144} height={36} tex={String.raw`q = 1 - p_{\text{NO}}`} fontSize={21} color="#172b38" align="left" />
              <text x="1084" y="382" fontSize="15.5" fontWeight="650" fill="#54646c">xác suất spam (không thêm mô hình nhị phân)</text>
            </g>
          </svg>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 40, borderTop: "1px solid var(--line)", paddingTop: 18 }}>
          <div style={{ borderLeft: "5px solid var(--blue)", paddingLeft: 18 }}>
            <div className="eyebrow eyebrow--blue" style={{ fontSize: 16 }}>Trọng tâm nghiên cứu Học máy</div>
            <p style={{ fontSize: 21.5, color: "var(--ink)", marginTop: 5 }}>
              Phân loại 4 lớp có hiệu chỉnh xác suất và kiểm định thống kê trên sản phẩm mới.
            </p>
          </div>
          <div style={{ borderLeft: "5px solid var(--teal)", paddingLeft: 18 }}>
            <div className="eyebrow" style={{ fontSize: 16 }}>Tầng ứng dụng phía sau</div>
            <p style={{ fontSize: 21.5, color: "var(--ink)", marginTop: 5 }}>
              Định tuyến công khai, trích khía cạnh và tổng hợp báo cáo có trích dẫn gốc.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Step 1: High-Craft Asymmetric Editorial Research Question + Zero Pill-Badge Clutter / Zero Premature Jargon
  const supportingPillars = [
    { num: "01", title: "Hiệu năng & Lớp hiếm", desc: "So sánh mô hình ngôn ngữ tiếng Việt với cổ điển và kiểm tra hàm mất mát.", color: "var(--blue)" },
    { num: "02", title: "Độ tin cậy & Nhiễu thực tế", desc: "Hiệu chỉnh xác suất đầu ra và đo độ vững trước văn bản không dấu, teencode.", color: "var(--orange)" },
    { num: "03", title: "Giá trị trên báo cáo cuối", desc: "Đo mức giảm bằng chứng nhiễm spam và phân rã nút thắt lỗi toàn hệ thống.", color: "var(--teal)" },
  ];

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 28 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1.12fr 0.88fr", gap: 48, flex: 1, alignItems: "center" }}>
        {/* Left: Monumental Research Question */}
        <div style={{ borderLeft: "7px solid var(--blue)", paddingLeft: 32 }}>
          <div className="eyebrow eyebrow--blue" style={{ fontSize: 18, marginBottom: 16 }}>
            Câu hỏi nghiên cứu trung tâm (RQ1)
          </div>
          <h2 style={{ fontSize: 45, fontWeight: 780, letterSpacing: "-1.3px", lineHeight: 1.16, color: "var(--ink)" }}>
            Thêm mô tả và danh mục sản phẩm có giúp lọc spam tốt hơn trên sản phẩm chưa từng thấy?
          </h2>
          <p style={{ fontSize: 21, color: "var(--muted)", marginTop: 22, lineHeight: 1.46 }}>
            Giả thuyết tự nhiên: biết thông tin sản phẩm sẽ dễ phát hiện bình luận chép mô tả hoặc lạc đề. Nhóm thiết kế thực nghiệm kiểm chứng nghiêm ngặt hai hướng dưới đây.
          </p>
        </div>

        {/* Right: Clean Architectural Contrast (Direction A vs Direction B, zero UI pill overload) */}
        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div style={{ background: "var(--white)", border: "1.5px solid var(--blue-line)", borderTop: "5px solid var(--blue)", padding: "24px 28px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 10 }}>
              <span style={{ fontSize: 24, fontWeight: 780, color: "var(--blue)" }}>Hướng A: Chỉ đọc đánh giá</span>
              <span className="eyebrow eyebrow--blue" style={{ fontSize: 14 }}>Nhánh đối chuẩn</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 14, fontSize: 20, color: "var(--ink)" }}>
              <span style={{ background: "var(--blue-tint)", padding: "9px 16px", fontWeight: 720, color: "var(--blue)" }}>Văn bản đánh giá</span>
              <span style={{ color: "var(--muted)", fontWeight: 800 }}>→</span>
              <span style={{ fontWeight: 740 }}>Phân phối 4 lớp</span>
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1.5px solid var(--purple-line)", borderTop: "5px solid var(--purple)", padding: "24px 28px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 14, marginBottom: 10 }}>
              <span style={{ fontSize: 23.5, fontWeight: 780, color: "var(--purple)", whiteSpace: "nowrap" }}>Hướng B: Thêm ngữ cảnh</span>
              <span className="eyebrow eyebrow--purple" style={{ fontSize: 14.5, whiteSpace: "nowrap" }}>Giả thuyết kiểm chứng</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 19, color: "var(--ink)", flexWrap: "wrap" }}>
              <span style={{ background: "var(--blue-tint)", padding: "9px 14px", fontWeight: 720, color: "var(--blue)" }}>Đánh giá</span>
              <span style={{ color: "var(--muted)", fontWeight: 800 }}>+</span>
              <span style={{ background: "var(--purple-tint)", padding: "9px 14px", fontWeight: 720, color: "var(--purple)" }}>Mô tả &amp; danh mục SP</span>
              <span style={{ color: "var(--muted)", fontWeight: 800 }}>→</span>
              <span style={{ fontWeight: 740 }}>Phân phối 4 lớp</span>
            </div>
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 36, borderTop: "1px solid var(--line)", paddingTop: 22 }}>
        {supportingPillars.map((p, i) => (
          <div key={p.num} className={`stagger-${i + 1}`} style={{ borderLeft: i > 0 ? "1px solid var(--line)" : "none", paddingLeft: i > 0 ? 30 : 0 }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
              <span className="num-display" style={{ fontSize: 32, color: p.color }}>{p.num}</span>
              <span style={{ fontSize: 22, fontWeight: 760, color: "var(--ink)" }}>{p.title}</span>
            </div>
            <p style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 8, lineHeight: 1.42 }}>{p.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 04: TWO MAIN TRAINING CORPORA & TWO CORE CHALLENGES
   - Enlarged proportional corpus split bars + clear 49,8 : 1 imbalance hero.
   - Step 1 gives 99,3% overlap dominant visual weight + zero-void negation visual.
   ============================================================================ */
export function Slide04DatasetsAndChallenges({ step }: { step: number }) {
  const train = EV.datasets.vispamreviews.splits.train;
  const classBars = [
    { label: "NO-SPAM", desc: "Nhận xét SP", count: train["NO-SPAM"], pct: 73.56, color: "var(--teal)" },
    { label: "SPAM-3", desc: "Lạc đề", count: train["SPAM-3"], pct: 17.24, color: "var(--orange)" },
    { label: "SPAM-2", desc: "Chỉ dịch vụ", count: train["SPAM-2"], pct: 7.72, color: "#c9855a" },
    { label: "SPAM-1", desc: "Quảng cáo (hiếm)", count: train["SPAM-1"], pct: 1.48, color: "var(--purple)" },
  ];

  const mainCorpora = [
    {
      name: "ViSpamReviews",
      role: "Huấn luyện & kiểm thử bộ lọc spam 4 lớp (Shopee & Tiki)",
      total: "19.836",
      segs: [
        { lbl: "Train 14.284", short: "72%", pct: 72, color: "var(--blue)" },
        { lbl: "Dev 1.589", short: "8%", pct: 8, color: "var(--orange)" },
        { lbl: "Test 3.963", short: "20%", pct: 20, color: "var(--teal)" },
      ],
    },
    {
      name: "UIT-ViSD4SA",
      role: "Huấn luyện trích xuất 30 cặp khía cạnh × sắc thái (điện thoại)",
      total: "11.122",
      segs: [
        { lbl: "Train 7.785", short: "70%", pct: 70, color: "var(--blue)" },
        { lbl: "Dev 1.112", short: "10%", pct: 10, color: "var(--orange)" },
        { lbl: "Test 2.225", short: "20%", pct: 20, color: "var(--teal)" },
      ],
    },
  ];

  if (step === 0) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.02fr 0.98fr", gap: 48, flex: 1, alignItems: "stretch" }}>
        {/* Left: Focused 2 Main Training Corpora (Removed Competing Meta-Navigation Footer Prose) */}
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", paddingBottom: 10, borderBottom: "1px solid var(--line)" }}>
            <span className="eyebrow eyebrow--blue" style={{ fontSize: 17 }}>Hai bộ dữ liệu huấn luyện chính</span>
            <div style={{ display: "flex", gap: 16, fontSize: 18, fontWeight: 700, color: "var(--muted)" }}>
              <span><span style={{ color: "var(--blue)" }}>■</span> Train</span>
              <span><span style={{ color: "var(--orange)" }}>■</span> Dev</span>
              <span><span style={{ color: "var(--teal)" }}>■</span> Test</span>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 28, flex: 1, justifyContent: "space-evenly" }}>
            {mainCorpora.map((d, i) => (
              <div key={d.name} className={`stagger-${i + 1}`} style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--blue)", padding: "26px 26px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
                  <span style={{ fontSize: 32, fontWeight: 780, color: "var(--ink)" }}>{d.name}</span>
                  <span className="num-display" style={{ fontSize: 42, color: "var(--ink)" }}>{d.total}</span>
                </div>
                <div style={{ fontSize: 20.5, color: "var(--muted)", marginBottom: 18, lineHeight: 1.38 }}>{d.role}</div>
                <div style={{ display: "flex", height: 42, gap: 3 }}>
                  {d.segs.map((sg) => (
                    <div
                      key={sg.lbl}
                      className="vt-bar-grow"
                      style={{
                        width: `${sg.pct}%`,
                        background: sg.color,
                        color: "#ffffff",
                        fontSize: 17.5,
                        fontWeight: 780,
                        display: "grid",
                        placeItems: "center",
                      }}
                    >
                      {sg.short}
                    </div>
                  ))}
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", marginTop: 12, fontSize: 18.5, fontWeight: 720, gap: 8 }}>
                  <span style={{ color: d.segs[0].color }}>{d.segs[0].lbl}</span>
                  <span style={{ color: d.segs[1].color, whiteSpace: "nowrap" }}>{d.segs[1].lbl}</span>
                  <span style={{ color: d.segs[2].color, whiteSpace: "nowrap" }}>{d.segs[2].lbl}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Challenge #1: 49,8 : 1 Class Imbalance */}
        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div>
            <div className="eyebrow eyebrow--orange" style={{ fontSize: 17 }}>Thách thức 1 / Lệch lớp trên Train (n = 14.284)</div>
            <div style={{ display: "flex", alignItems: "baseline", gap: 18, marginTop: 8 }}>
              <span className="num-display" style={{ fontSize: 94, color: "var(--orange)" }}>49,8 : 1</span>
              <span style={{ fontSize: 22.5, fontWeight: 720, color: "var(--muted)" }}>NO-SPAM / SPAM-1</span>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {classBars.map((b) => (
              <div key={b.label}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 21, marginBottom: 7 }}>
                  <span>
                    <span className="mono" style={{ fontWeight: 780, color: "var(--ink)" }}>{b.label}</span>
                    <span style={{ fontSize: 18.5, color: "var(--muted)", marginLeft: 10 }}>{b.desc}</span>
                  </span>
                  <span className="num-tabular" style={{ fontWeight: 780, color: b.color }}>
                    {b.count.toLocaleString("vi-VN")} ({b.pct.toFixed(2).replace(".", ",")}%)
                  </span>
                </div>
                <div style={{ height: 26, background: "#e2e6e3" }}>
                  <div className="vt-bar-grow" style={{ width: `${b.pct}%`, height: "100%", background: b.color }} />
                </div>
              </div>
            ))}
          </div>

          <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", fontSize: 21, lineHeight: 1.44, padding: "18px 22px" }}>
            <strong style={{ color: "var(--orange)" }}>Tập Dev chỉ có 17 mẫu SPAM-1</strong> (17 / 1.589) → quá mỏng để chọn mô hình hay chỉnh tham số.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.18fr 0.82fr", gap: 48, flex: 1, alignItems: "stretch" }}>
      {/* Left: Dominant 99,3% Test-Train Product Overlap Visual */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
        <div>
          <div className="eyebrow eyebrow--orange">Thách thức 2 / Chồng lấn sản phẩm trên tập Test</div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 18, marginTop: 6 }}>
            <span className="num-display" style={{ fontSize: 72, color: "var(--orange)" }}>99,3%</span>
            <span style={{ fontSize: 21, fontWeight: 700, color: "var(--ink)" }}>
              3.935 / 3.963 dòng Test thuộc sản phẩm đã thấy trong Train
            </span>
          </div>
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "4px solid var(--orange)", padding: "20px 22px", display: "flex", flexDirection: "column", gap: 14 }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(25, 1fr)",
              gap: 8,
            }}
            aria-label="Ma trận 150 chấm: 149 chấm cam biểu thị 99,3% mẫu Test thuộc sản phẩm đã thấy trong Train, 1 chấm xanh lá biểu thị 0,7% sản phẩm mới"
          >
            {Array.from({ length: 150 }, (_, i) => {
              const isUnseen = i === 149;
              return (
                <div
                  key={i}
                  style={{
                    aspectRatio: "1 / 1",
                    borderRadius: "50%",
                    background: isUnseen ? "var(--teal)" : "#c56b46",
                    outline: isUnseen ? "4px solid #087869" : "none",
                    outlineOffset: isUnseen ? "2px" : "0",
                  }}
                />
              );
            })}
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingTop: 10, borderTop: "1px solid var(--line)", fontSize: 17.5, fontWeight: 680 }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9, color: "var(--orange)" }}>
              <span style={{ width: 15, height: 15, borderRadius: "50%", background: "#c56b46", display: "inline-block" }} />
              Sản phẩm đã thấy: 3.935 mẫu (99,3%)
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9, color: "var(--teal)" }}>
              <span style={{ width: 15, height: 15, borderRadius: "50%", background: "var(--teal)", display: "inline-block" }} />
              Sản phẩm mới: chỉ 28 mẫu (0,7%)
            </span>
          </div>
        </div>

        <div className="vt-panel--warm" style={{ borderLeft: "5px solid var(--orange)", fontSize: 19, color: "var(--ink)", padding: "14px 18px" }}>
          → Test gốc chỉ đo <strong>đánh giá mới của sản phẩm cũ</strong>, không đủ để đo tổng quát hóa sang sản phẩm mới.
        </div>
      </div>

      {/* Right: Zero-Void Stopword Negation Destruction Transformation */}
      <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
        <div>
          <div className="eyebrow eyebrow--blue">Tiền xử lý / Giữ nguyên văn bản gốc</div>
          <h2 style={{ fontSize: 30, fontWeight: 760, color: "var(--ink)", marginTop: 8, lineHeight: 1.2 }}>
            Xóa từ dừng làm rỗng 34 dòng gốc và đảo nghĩa câu
          </h2>
        </div>

        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderTop: "4px solid var(--orange)", padding: "22px 24px", display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 }}>
          <span className="vt-kind-tag" style={{ alignSelf: "flex-start" }}>Ví dụ minh họa lỗi xóa từ dừng</span>
          <div>
            <div style={{ fontSize: 18, fontWeight: 720, color: "var(--muted)", marginBottom: 10 }}>Câu gốc (tích cực):</div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "nowrap" }}>
              {["“Hàng", "dùng", "rất", "ổn,", "không", "bị", "lỗi”"].map((w) => {
                const erased = w === "rất" || w === "không" || w === "bị";
                return (
                  <span
                    key={w}
                    style={{
                      padding: "9px 10px",
                      fontSize: 19.5,
                      fontWeight: 720,
                      whiteSpace: "nowrap",
                      background: erased ? "var(--orange-tint)" : "var(--paper)",
                      color: erased ? "var(--orange)" : "var(--ink)",
                      textDecoration: erased ? "line-through" : "none",
                      border: `1.5px solid ${erased ? "var(--orange-line)" : "var(--line)"}`,
                    }}
                  >
                    {w}
                  </span>
                );
              })}
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: "var(--orange-tint)", padding: "14px 18px", borderLeft: "5px solid var(--orange)" }}>
            <span style={{ fontSize: 22.5, fontWeight: 780, color: "var(--orange)" }}>→ “Hàng dùng ổn, lỗi”</span>
            <span style={{ fontSize: 18, fontWeight: 780, color: "var(--orange)" }}>Đảo ngược nghĩa!</span>
          </div>
        </div>

        <div className="vt-panel--pale" style={{ borderLeft: "5px solid var(--teal)", fontSize: 19, fontWeight: 620, color: "var(--teal)", lineHeight: 1.44, padding: "16px 20px" }}>
          <strong>Giải pháp của VietTrust:</strong> chuẩn hóa Unicode nhẹ trên văn bản gốc, giữ trọn từ phủ định, dấu câu và biểu cảm.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
   SLIDE 05: METHODOLOGY (OBJECT-CONSTANCY ROW CV vs GROUP CV, MACRO-F1, SEALED)
   F16 fixed: Macro-F1 evaluates 4 classes equally (never claims imbalance handling).
   F24/F25/F32 locked.
   ============================================================================ */
export function Slide05Methodology({
  step,
  subStep = 2,
  onSubStepChange,
  showExploreControls = false,
  staticMode = false,
}: {
  step: number;
  subStep?: number;
  onSubStepChange?: (subStep: number) => void;
  showExploreControls?: boolean;
  staticMode?: boolean;
}) {
  const effectiveMode: "compare" | "row" | "group" = staticMode
    ? "compare"
    : subStep === 0
      ? "row"
      : subStep === 1
        ? "group"
        : "compare";

  if (step === 0) {
    const constancyCards = [
      { id: "#1", txt: "SP A1 (mô tả A)", fill: "#68538e", rowPos: { x: 46, y: 126 }, grpPos: { x: 846, y: 158 } },
      { id: "#2", txt: "SP A2 (chung mô tả A)", fill: "#68538e", rowPos: { x: 46, y: 180 }, grpPos: { x: 846, y: 212 } },
      { id: "#3", txt: "SP A1 (mô tả A)", fill: "#68538e", rowPos: { x: 846, y: 126 }, grpPos: { x: 846, y: 266 } },
      { id: "#4", txt: "SP B", fill: "#164f9f", rowPos: { x: 46, y: 234 }, grpPos: { x: 46, y: 158 } },
      { id: "#5", txt: "SP B", fill: "#164f9f", rowPos: { x: 846, y: 234 }, grpPos: { x: 46, y: 212 } },
      { id: "#6", txt: "SP C", fill: "#087869", rowPos: { x: 46, y: 288 }, grpPos: { x: 46, y: 288 } },
    ];

    const stageLabel =
      effectiveMode === "row"
        ? "1/3: Row CV (chia theo dòng)"
        : effectiveMode === "group"
          ? "2/3: Group CV (khóa trọn nhóm SP)"
          : "Tổng hợp: Row CV vs Group CV";

    return (
      <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
          <span className="vt-kind-tag" style={{ whiteSpace: "nowrap" }}>Ví dụ minh họa 1 fold (3-fold CV, #1–#6)</span>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <span style={{ fontSize: 17, fontWeight: 680, color: "var(--ink)", whiteSpace: "nowrap" }}>
              1.684 SP → <strong>1.637 nhóm độc lập</strong> (25 cụm chung mô tả)
            </span>
            {!staticMode && showExploreControls ? (
              <div className="vt-toggle-group" style={{ flexShrink: 0 }} data-explore-controls="s05a">
                <button type="button" className={`vt-toggle-btn${effectiveMode === "row" ? " is-active" : ""}`} style={{ whiteSpace: "nowrap", padding: "6px 12px" }} onClick={() => onSubStepChange?.(0)}>
                  Động: Row CV
                </button>
                <button type="button" className={`vt-toggle-btn${effectiveMode === "group" ? " is-active" : ""}`} style={{ whiteSpace: "nowrap", padding: "6px 12px" }} onClick={() => onSubStepChange?.(1)}>
                  Động: Group CV
                </button>
                <button type="button" className={`vt-toggle-btn${effectiveMode === "compare" ? " is-active" : ""}`} style={{ whiteSpace: "nowrap", padding: "6px 12px" }} onClick={() => onSubStepChange?.(2)}>
                  Song song
                </button>
              </div>
            ) : !staticMode ? (
              <span
                data-substep-indicator="s05a"
                style={{
                  fontSize: 14.5,
                  fontWeight: 740,
                  color: effectiveMode === "row" ? "var(--orange)" : "var(--teal)",
                  background: effectiveMode === "row" ? "var(--orange-tint)" : "var(--teal-tint)",
                  borderLeft: `3.5px solid ${effectiveMode === "row" ? "var(--orange)" : "var(--teal)"}`,
                  padding: "4px 11px",
                  whiteSpace: "nowrap",
                }}
              >
                {stageLabel}
              </span>
            ) : null}
          </div>
        </div>

        <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
          {effectiveMode === "compare" ? (
            <svg viewBox="0 0 1440 468" width="100%" role="img" aria-label="So sánh Row CV và Group CV trên cùng 6 đánh giá #1 đến #6: Row CV làm cùng sản phẩm và mô tả xuất hiện ở cả hai phía, còn Group CV khóa trọn cụm chung mô tả sang một phía">
              {/* LEFT PANEL: ROW CV */}
              <rect x="0" y="0" width="706" height="464" fill="#ffffff" stroke="#dfb5a1" strokeWidth="2.2" />
              <rect x="0" y="0" width="706" height="8" fill="#b4512a" />
              <text x="24" y="46" fontSize="24" fontWeight="780" fill="#b4512a">1. Row CV (Chia theo dòng)</text>
              <text x="24" y="76" fontSize="17.5" fill="#54646c">Cùng sản phẩm &amp; mô tả xuất hiện ở cả hai phía</text>

              <rect x="24" y="100" width="308" height="282" fill="#ebf1f9" stroke="#aec6e4" strokeWidth="1.5" />
              <text x="40" y="132" fontSize="16.5" fontWeight="760" fill="#164f9f" letterSpacing="0.5">HUẤN LUYỆN (2 FOLD)</text>
              {[
                { y: 152, id: "#1", txt: "SP A1 (mô tả A)", fill: "#68538e" },
                { y: 204, id: "#2", txt: "SP A2 (chung mô tả A)", fill: "#68538e" },
                { y: 256, id: "#4", txt: "SP B", fill: "#164f9f" },
                { y: 308, id: "#6", txt: "SP C", fill: "#087869" },
              ].map((b) => (
                <g key={b.id}>
                  <rect x="38" y={b.y} width="280" height="40" fill={b.fill} />
                  <rect x="44" y={b.y + 6} width="36" height="28" fill="rgba(255,255,255,0.22)" />
                  <text x="62" y={b.y + 25} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15" fontWeight="780" fill="#ffffff">{b.id}</text>
                  <text x="88" y={b.y + 26} fontSize="16" fontWeight="680" fill="#ffffff">{b.txt}</text>
                </g>
              ))}

              <rect x="468" y="100" width="214" height="282" fill="#f6ebe3" stroke="#dfb5a1" strokeWidth="1.5" />
              <text x="480" y="132" fontSize="16.5" fontWeight="760" fill="#b4512a" letterSpacing="0.5">KIỂM ĐỊNH (1 FOLD)</text>
              {[
                { y: 152, id: "#3", txt: "SP A1 (mô tả A)", fill: "#68538e" },
                { y: 256, id: "#5", txt: "SP B", fill: "#164f9f" },
              ].map((b) => (
                <g key={b.id}>
                  <rect x="480" y={b.y} width="190" height="40" fill={b.fill} />
                  <rect x="486" y={b.y + 6} width="34" height="28" fill="rgba(255,255,255,0.22)" />
                  <text x="503" y={b.y + 25} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15" fontWeight="780" fill="#ffffff">{b.id}</text>
                  <text x="528" y={b.y + 26} fontSize="15.5" fontWeight="680" fill="#ffffff">{b.txt}</text>
                </g>
              ))}

              <path d="M318 224 H336 V172 H480" fill="none" stroke="#b4512a" strokeWidth="2.8" strokeDasharray="6 4" />
              <rect x="338" y="130" width="124" height="30" fill="#f4e6dd" stroke="#b4512a" strokeWidth="1.5" />
              <text x="400" y="150" textAnchor="middle" fontSize="14.5" fontWeight="760" fill="#b4512a">Chung mô tả A</text>

              <path d="M318 276 H480" stroke="#b4512a" strokeWidth="2.8" strokeDasharray="6 4" />
              <rect x="338" y="234" width="124" height="30" fill="#f4e6dd" stroke="#b4512a" strokeWidth="1.5" />
              <text x="400" y="254" textAnchor="middle" fontSize="14.5" fontWeight="760" fill="#b4512a">Chồng lấn SP B</text>

              <text x="24" y="428" fontSize="16.5" fontWeight="740" fill="#b4512a">
                → Chồng lấn nhóm SP &amp; mô tả: rủi ro học tắt (chưa tự chứng minh rò rỉ nhãn).
              </text>

              {/* RIGHT PANEL: GROUP CV */}
              <rect x="734" y="0" width="706" height="464" fill="#ffffff" stroke="#087869" strokeWidth="2.2" />
              <rect x="734" y="0" width="706" height="8" fill="#087869" />
              <text x="758" y="46" fontSize="24" fontWeight="780" fill="#087869">2. Group CV (Chia nhóm sản phẩm)</text>
              <text x="758" y="76" fontSize="17.5" fill="#54646c">Cùng 6 đánh giá #1–#6, nhưng khóa trọn cụm chung mô tả vào 1 phía</text>

              <rect x="758" y="100" width="320" height="282" fill="#ebf1f9" stroke="#aec6e4" strokeWidth="1.5" />
              <text x="776" y="132" fontSize="16.5" fontWeight="760" fill="#164f9f" letterSpacing="0.5">HUẤN LUYỆN (2 FOLD)</text>

              <rect x="776" y="152" width="284" height="92" fill="#ffffff" stroke="#164f9f" strokeWidth="1.5" />
              <text x="790" y="177" fontSize="15" fontWeight="760" fill="#164f9f">NHÓM SP B (TRỌN VẸN)</text>
              {[{ x: 790, id: "#4" }, { x: 924, id: "#5" }].map((b) => (
                <g key={b.id}>
                  <rect x={b.x} y="192" width="122" height="38" fill="#164f9f" />
                  <text x={b.x + 61} y="216" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="760" fill="#ffffff">{b.id} (SP B)</text>
                </g>
              ))}

              <rect x="776" y="264" width="284" height="92" fill="#ffffff" stroke="#087869" strokeWidth="1.5" />
              <text x="790" y="289" fontSize="15" fontWeight="760" fill="#087869">NHÓM SP C (TRỌN VẸN)</text>
              <rect x="790" y="304" width="136" height="38" fill="#087869" />
              <text x="858" y="328" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="760" fill="#ffffff">#6 (SP C)</text>

              <line x1="1096" y1="100" x2="1096" y2="382" stroke="#087869" strokeWidth="4" />

              <rect x="1114" y="100" width="302" height="282" fill="#e5eeed" stroke="#087869" strokeWidth="1.8" />
              <text x="1132" y="132" fontSize="16.5" fontWeight="760" fill="#087869" letterSpacing="0.5">KIỂM ĐỊNH: 100% SP MỚI</text>

              <rect x="1132" y="152" width="266" height="204" fill="#ffffff" stroke="#68538e" strokeWidth="2.2" />
              <text x="1146" y="182" fontSize="15.5" fontWeight="780" fill="#68538e">CỤM SP A1 + A2 (TRỌN VẸN)</text>
              {[
                { y: 198, id: "#1", txt: "SP A1 (mô tả A)" },
                { y: 248, id: "#2", txt: "SP A2 (chung mô tả A)" },
                { y: 298, id: "#3", txt: "SP A1 (mô tả A)" },
              ].map((b) => (
                <g key={b.id}>
                  <rect x="1146" y={b.y} width="238" height="40" fill="#68538e" />
                  <rect x="1152" y={b.y + 6} width="36" height="28" fill="rgba(255,255,255,0.22)" />
                  <text x="1170" y={b.y + 25} textAnchor="middle" fontFamily="var(--font-mono)" fontSize="15" fontWeight="780" fill="#ffffff">{b.id}</text>
                  <text x="1198" y={b.y + 26} fontSize="15.5" fontWeight="680" fill="#ffffff">{b.txt}</text>
                </g>
              ))}

              <text x="758" y="428" fontSize="17" fontWeight="740" fill="#087869">
                → Tách trọn cụm chung mô tả, xoay 3 fold để chấm 100% trên nhóm SP mới.
              </text>
            </svg>
          ) : (
            <svg viewBox="0 0 1440 468" width="100%" role="img" aria-label="Chuyển đổi động giữ nguyên danh tính 6 đánh giá #1 đến #6 giữa Row CV và Group CV">
              <rect x="0" y="0" width="1440" height="464" fill="#ffffff" stroke={effectiveMode === "row" ? "#dfb5a1" : "#087869"} strokeWidth="2.2" />
              <rect x="0" y="0" width="1440" height="8" fill={effectiveMode === "row" ? "#b4512a" : "#087869"} />
              <text x="28" y="46" fontSize="23.5" fontWeight="780" fill={effectiveMode === "row" ? "#b4512a" : "#087869"}>
                {effectiveMode === "row"
                  ? "Row CV: Chồng lấn SP A1, SP B & mô tả chung A ở hai phía (rủi ro học tắt)"
                  : "Group CV: Khóa trọn cụm chung mô tả A1 + A2 sang Kiểm định; B và C ở Huấn luyện"}
              </text>

              <rect x="28" y="76" width="600" height="314" fill="#ebf1f9" stroke="#aec6e4" strokeWidth="1.6" />
              <text x="48" y="110" fontSize="17.5" fontWeight="760" fill="#164f9f">TẬP HUẤN LUYỆN (2 FOLD)</text>

              <rect x="820" y="76" width="592" height="314" fill={effectiveMode === "row" ? "#f6ebe3" : "#e5eeed"} stroke={effectiveMode === "row" ? "#dfb5a1" : "#087869"} strokeWidth="1.6" />
              <text x="842" y="110" fontSize="17.5" fontWeight="760" fill={effectiveMode === "row" ? "#b4512a" : "#087869"}>
                {effectiveMode === "row" ? "TẬP KIỂM ĐỊNH (1 FOLD - CHỒNG LẤN SP)" : "TẬP KIỂM ĐỊNH (1 FOLD - 100% NHÓM SP MỚI)"}
              </text>

              {effectiveMode === "row" ? (
                <g>
                  <path d="M580 148 H846 M580 256 H846" stroke="#b4512a" strokeWidth="3.2" strokeDasharray="7 5" className="vt-flow-active" />
                  <rect x="646" y="130" width="156" height="34" fill="#f4e6dd" stroke="#b4512a" strokeWidth="1.6" />
                  <text x="724" y="152" textAnchor="middle" fontSize="15" fontWeight="760" fill="#b4512a">Chung mô tả A</text>
                  <rect x="652" y="238" width="144" height="34" fill="#f4e6dd" stroke="#b4512a" strokeWidth="1.6" />
                  <text x="724" y="260" textAnchor="middle" fontSize="15" fontWeight="760" fill="#b4512a">Chồng lấn SP B</text>
                </g>
              ) : (
                <g>
                  <line x1="724" y1="76" x2="724" y2="390" stroke="#087869" strokeWidth="4" />
                  <rect x="640" y="210" width="168" height="38" fill="#e5eeed" stroke="#087869" strokeWidth="1.8" />
                  <text x="724" y="234" textAnchor="middle" fontSize="15.5" fontWeight="780" fill="#087869">Tách trọn nhóm SP</text>
                </g>
              )}

              {constancyCards.map((c) => {
                const pos = effectiveMode === "row" ? c.rowPos : c.grpPos;
                return (
                  <g key={c.id} className="vt-constancy-card" style={{ transform: `translate(${pos.x}px, ${pos.y}px)` }}>
                    <rect width="530" height="44" fill={c.fill} />
                    <rect x="8" y="8" width="44" height="28" fill="rgba(255,255,255,0.24)" />
                    <text x="30" y="28" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="16" fontWeight="780" fill="#ffffff">{c.id}</text>
                    <text x="68" y="28" fontSize="18" fontWeight="680" fill="#ffffff">{c.txt}</text>
                  </g>
                );
              })}

              <text x="28" y="432" fontSize="18.5" fontWeight="720" fill={effectiveMode === "row" ? "#b4512a" : "#087869"}>
                {effectiveMode === "row"
                  ? "Chồng lấn SP A1, SP B và mô tả chung A ở hai phía: rủi ro học tắt (chưa tự chứng minh rò rỉ nhãn)."
                  : "Cùng 6 đánh giá #1–#6 (không thêm bớt mẫu), xoay vòng đủ 3 fold để mọi nhóm đều được kiểm định như sản phẩm mới."}
              </text>
            </svg>
          )}
        </div>
      </div>
    );
  }

  if (step === 1) {
    return (
      <div className="reveal-block" style={{ display: "grid", gridTemplateColumns: "1.18fr 0.82fr", gap: 52, flex: 1, alignItems: "stretch" }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
          <div className="eyebrow eyebrow--orange">Vì sao Accuracy đơn lẻ chưa đủ (Test, n = 3.963): Luôn đoán NO-SPAM</div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
              <span style={{ fontSize: 24, fontWeight: 740, color: "var(--orange)" }}>Accuracy</span>
              <span className="num-display" style={{ fontSize: 68, color: "var(--orange)" }}>73,45%</span>
            </div>
            <div style={{ height: 30, background: "#e2e6e3" }}>
              <div className="vt-bar-grow" style={{ width: "73.45%", height: "100%", background: "var(--orange)" }} />
            </div>
            <div style={{ fontSize: 18.5, color: "var(--muted)", marginTop: 8 }}>
              Bỏ sót <strong>100% spam</strong> vẫn đạt 73,45% (2.911 / 3.963).
            </div>
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
              <span style={{ fontSize: 24, fontWeight: 740, color: "var(--blue)" }}>Macro-F1 (Thước đo chính)</span>
              <span className="num-display" style={{ fontSize: 68, color: "var(--blue)" }}>21,17%</span>
            </div>
            <div style={{ height: 30, background: "#e2e6e3" }}>
              <div className="vt-bar-grow" style={{ width: "21.17%", height: "100%", background: "var(--blue)" }} />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14 }}>
            {[
              { cls: "NO-SPAM", f1: "84,7%", ok: true },
              { cls: "SPAM-1", f1: "0,0%", ok: false },
              { cls: "SPAM-2", f1: "0,0%", ok: false },
              { cls: "SPAM-3", f1: "0,0%", ok: false },
            ].map((c) => (
              <div key={c.cls} style={{ padding: "14px 10px", background: c.ok ? "var(--teal-tint)" : "var(--orange-tint)", borderTop: `4px solid ${c.ok ? "var(--teal)" : "var(--orange)"}`, textAlign: "center" }}>
                <div className="mono" style={{ fontSize: 15, fontWeight: 740, color: c.ok ? "var(--teal)" : "var(--orange)" }}>{c.cls}</div>
                <div className="num-display" style={{ fontSize: 32, color: c.ok ? "var(--teal)" : "var(--orange)", marginTop: 4 }}>{c.f1}</div>
              </div>
            ))}
          </div>

          <div className="formula-box" style={{ fontSize: 24, padding: "14px 20px" }}>
            <MathTex display tex={String.raw`\operatorname{Macro-F1} = \frac{1}{4}\sum_{c \in \{\text{NO},\, \text{S1},\, \text{S2},\, \text{S3}\}} \operatorname{F1}_c`} />
          </div>
        </div>

        {/* Right: F16 Accurate Metric Contract with plain-language role for first-time audience */}
        <div className="vt-rule-v" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 22 }}>
          <div className="eyebrow" style={{ fontSize: 17 }}>Thước đo gắn với từng tầng</div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--blue)", padding: "20px 22px" }}>
            <div style={{ fontSize: 23, fontWeight: 760, color: "var(--blue)" }}>1. Lọc spam: Macro-F1</div>
            <div style={{ fontSize: 19, color: "var(--ink-800)", marginTop: 6, lineHeight: 1.42 }}>
              Đánh giá bình đẳng 1/4 trọng số cho từng lớp (không thay đổi phân bố khi huấn luyện).
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--purple)", padding: "20px 22px" }}>
            <div style={{ fontSize: 23, fontWeight: 760, color: "var(--purple)" }}>2. Trích khía cạnh: Pair Micro-F1</div>
            <div style={{ fontSize: 19, color: "var(--ink-800)", marginTop: 6, lineHeight: 1.42 }}>
              Trung bình điều hòa Precision/Recall gộp trên 30 cặp khía cạnh × sắc thái (phần ứng dụng).
            </div>
          </div>

          <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--teal)", padding: "20px 22px" }}>
            <div style={{ fontSize: 23, fontWeight: 760, color: "var(--teal)" }}>3. Báo cáo cuối: Nhiễm spam &amp; Claim F1</div>
            <div style={{ fontSize: 19, color: "var(--ink-800)", marginTop: 6, lineHeight: 1.42 }}>
              Đo tỷ lệ bằng chứng nhiễm spam và độ chính xác của nhận định tạo ra.
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="reveal-block" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1, gap: 20 }}>
      <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
        <svg viewBox="0 0 1440 388" width="100%" role="img" aria-label="Quy trình 3 giai đoạn niêm phong: Phát triển trên Train, Khóa thiết kế và hiệu chỉnh 1 lần trên Dev, Đánh giá 1 lần trên Test">
          <defs>
            <marker id="v03ProtArr" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
              <path d="M0 0 L9 4.5 L0 9 Z" fill="#164f9f" />
            </marker>
          </defs>

          <g className="stagger-1">
            <rect x="0" y="12" width="424" height="278" fill="#ffffff" stroke="#aec6e4" strokeWidth="2" />
            <rect x="0" y="12" width="424" height="9" fill="#164f9f" />
            <text x="26" y="60" fontFamily="var(--font-mono)" fontSize="17" fontWeight="760" fill="#164f9f">1. PHÁT TRIỂN</text>
            <text x="26" y="108" fontSize="34" fontWeight="780" fill="#172b38">Train (14.284)</text>
            <text x="26" y="156" fontSize="20.5" fill="#54646c">• Row CV &amp; Group CV (1.637 nhóm)</text>
            <text x="26" y="194" fontSize="20.5" fill="#54646c">• Chọn kiến trúc, hàm mất mát, epoch</text>
            <text x="26" y="256" fontSize="20" fontWeight="760" fill="#164f9f">Chưa mở Dev / Test</text>
          </g>

          <line x1="424" y1="150" x2="496" y2="150" stroke="#164f9f" strokeWidth="3.5" markerEnd="url(#v03ProtArr)" />
          <rect x="429" y="96" width="64" height="34" fill="#68538e" />
          <text x="461" y="119" textAnchor="middle" fontSize="14.5" fontWeight="800" fill="#ffffff">KHÓA</text>

          <g className="stagger-2">
            <rect x="508" y="12" width="424" height="278" fill="#ffffff" stroke="#dfb5a1" strokeWidth="2" />
            <rect x="508" y="12" width="424" height="9" fill="#b4512a" />
            <text x="534" y="60" fontFamily="var(--font-mono)" fontSize="17" fontWeight="760" fill="#b4512a">2. HIỆU CHỈNH 1 LẦN</text>
            <text x="534" y="108" fontSize="34" fontWeight="780" fill="#172b38">Dev (1.589)</text>
            <text x="534" y="156" fontSize="20.5" fill="#54646c">• Khóa cấu hình &amp; mã nguồn</text>
            <text x="534" y="194" fontSize="20.5" fill="#54646c">• Chỉ khớp 1 tham số nhiệt độ</text>
            <SvgMath x={822} y={172} width={36} height={30} tex="T" fontSize={22} color="#54646c" align="left" />
            <text x="534" y="256" fontSize="20" fontWeight="760" fill="#b4512a">Không chọn lại mô hình chính</text>
          </g>

          <line x1="932" y1="150" x2="1004" y2="150" stroke="#164f9f" strokeWidth="3.5" markerEnd="url(#v03ProtArr)" />

          <g className="stagger-3">
            <rect x="1016" y="12" width="424" height="278" fill="#e5eeed" stroke="#087869" strokeWidth="2.4" />
            <rect x="1016" y="12" width="424" height="9" fill="#087869" />
            <text x="1042" y="60" fontFamily="var(--font-mono)" fontSize="17" fontWeight="760" fill="#087869">3. CHẤM 1 LẦN DUY NHẤT</text>
            <text x="1042" y="108" fontSize="34" fontWeight="780" fill="#172b38">Test (3.963)</text>
            <text x="1042" y="156" fontSize="20.5" fill="#172b38">• Chấm đồng bộ các bộ lọc spam</text>
            <text x="1042" y="194" fontSize="20.5" fill="#172b38">• Kiểm tra độ vững nhiễu tiếng Việt</text>
            <text x="1042" y="256" fontSize="20" fontWeight="780" fill="#087869">Niêm phong sau khi chạy</text>
          </g>

          <path d="M1228 294 V354 H212 V294" fill="none" stroke="#b4512a" strokeWidth="2.8" strokeDasharray="7 5" />
          <rect x="444" y="332" width="552" height="40" fill="#f7f6f2" />
          <text x="720" y="359" textAnchor="middle" fontSize="21" fontWeight="780" fill="#b4512a">
            ✕ Không tinh chỉnh ngược từ Test vào mô hình
          </text>
        </svg>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 36, borderTop: "1px solid var(--line)", paddingTop: 18 }}>
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--blue)", padding: "18px 22px" }}>
          <div style={{ fontSize: 22, fontWeight: 760, color: "var(--ink)" }}>
            Bootstrap theo cụm sản phẩm (<MathTex tex={String.raw`B = 2{.}000`} />)
          </div>
          <div style={{ fontSize: 19, color: "var(--muted)", marginTop: 6, lineHeight: 1.44 }}>
            Lấy mẫu lại theo cụm SP để xử lý tương quan nội cụm; hiệu chỉnh đa kiểm định <strong>Holm–Bonferroni</strong> (<MathTex tex={String.raw`\alpha = 0{,}05`} />).
          </div>
        </div>
        <div style={{ background: "var(--white)", border: "1px solid var(--line)", borderLeft: "5px solid var(--purple)", padding: "18px 22px" }}>
          <div style={{ fontSize: 22, fontWeight: 760, color: "var(--ink)" }}>Tách bạch đánh giá đầu cuối &amp; Dev phụ trợ</div>
          <div style={{ fontSize: 19, color: "var(--muted)", marginTop: 6, lineHeight: 1.44 }}>
            Đánh giá đầu cuối 30 SP chạy trên tập VietTrust-Eval riêng (dự đoán ngoài fold tách nhóm SP), tách khỏi 3.963 dòng Test; tầng khía cạnh và khớp SP dùng Dev riêng.
          </div>
        </div>
      </div>
    </div>
  );
}
