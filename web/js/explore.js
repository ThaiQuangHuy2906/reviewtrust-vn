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
import { createEl as el, createSvgEl as svgEl, triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);

function fmtVi(value, digits = 1) {
  return Number(value).toFixed(digits).replace(".", ",");
}

/* =========================================================================
   1. TAB NAVIGATION (WAI-ARIA Tabs + URL Hash Deep Links)
   ========================================================================= */
const TABS = ["journey", "arch", "trace", "playground", "explain"];

function selectTab(active, moveFocus = false, animate = true, updateHash = false) {
  const target = TABS.includes(active) ? active : "journey";
  for (const name of TABS) {
    const btn = byId(`tab-${name}`);
    const panel = byId(`panel-${name}`);
    const isSel = name === target;
    if (btn) {
      btn.setAttribute("aria-selected", String(isSel));
      btn.tabIndex = isSel ? 0 : -1;
      if (isSel && moveFocus) btn.focus();
    }
    if (panel) {
      panel.hidden = !isSel;
      if (isSel && animate) triggerReveal(panel);
    }
  }
  if (updateHash && globalThis.history?.replaceState) {
    const nextHash = `#${target}`;
    if (globalThis.location?.hash !== nextHash) {
      globalThis.history.replaceState(null, "", nextHash);
    }
  }
}

TABS.forEach((name, idx) => {
  const btn = byId(`tab-${name}`);
  if (!btn) return;
  btn.addEventListener("click", () => selectTab(name, false, true, true));
  btn.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowRight") {
      ev.preventDefault();
      selectTab(TABS[(idx + 1) % TABS.length], true, true, true);
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      selectTab(TABS[(idx - 1 + TABS.length) % TABS.length], true, true, true);
    } else if (ev.key === "Home") {
      ev.preventDefault();
      selectTab(TABS[0], true, true, true);
    } else if (ev.key === "End") {
      ev.preventDefault();
      selectTab(TABS[TABS.length - 1], true, true, true);
    }
  });
});

globalThis.window?.addEventListener("hashchange", () => {
  const hash = globalThis.location?.hash?.replace(/^#/, "") || "";
  if (TABS.includes(hash)) {
    selectTab(hash, false, true, false);
  }
});

/* =========================================================================
   2. TAB 1: GUIDED VISUAL JOURNEY (5-STEP CONTINUOUS WORKED EXAMPLE)
   ========================================================================= */
let journeyStep = 1;

const JOURNEY_STEPS = [
  {
    step: 1,
    title: "Tiếp nhận đánh giá & nhận diện mục tiêu",
    input: "Tên sản phẩm «Điện thoại SmartX Pro 5G» (danh mục Điện Thoại - Máy Tính) và bình luận thô dài 84 ký tự có chứa thực thể HTML «&amp;».",
    transform: "Kiểm tra mã hóa UTF-8, giới hạn tối đa 3.000 ký tự mỗi đánh giá và không ghi vào cơ sở dữ liệu. Đồng thời, MatchGate chạy một lần duy nhất trên tên sản phẩm để rút ra loại sản phẩm mục tiêu.",
    output: "Gói đầu vào hợp lệ gồm Đánh giá #1 cùng loại sản phẩm mục tiêu target_type = «điện thoại».",
    meaning: "Chặn sớm dữ liệu lỗi hoặc quá tải trước khi gọi mô hình nơ-ron, đồng thời xác định chuẩn đối chiếu sản phẩm một lần cho cả lượt phân tích.",
  },
  {
    step: 2,
    title: "Chuẩn hóa văn bản & tách từ tiếng Việt",
    input: "Chuỗi thô: «Pin trâu dùng cả ngày, màn hình sáng đẹp nhưng giao hàng hơi chậm &amp; hộp móp nhẹ.»",
    transform: "Chạy project_light_v2 (giải mã &amp; thành &, chuẩn hóa Unicode NFC, gom khoảng trắng thừa nhưng giữ dấu câu và cảm xúc), sau đó RDRSegmenter ghép từ ghép tiếng Việt (màn_hình, giao_hàng) và giới hạn tối đa 256 token theo nguyên tắc cắt trọn đơn vị từ.",
    output: "Chuỗi 18 đơn vị từ (21 token PhoBERT) đã tách từ sạch, không bị cắt ngắn. Lưu ý: bản triển khai M4 chỉ đọc nội dung đánh giá, không đọc mô tả sản phẩm.",
    meaning: "Đưa văn bản về đúng định dạng PhoBERT-base đã học mà vẫn bảo toàn dấu câu, liên từ «nhưng» và từ ghép tiếng Việt.",
  },
  {
    step: 3,
    title: "Phân loại 4 lớp & rẽ nhánh tất định",
    input: "Chuỗi 21 token PhoBERT của Đánh giá #1 sau khi chuẩn hóa và tách từ.",
    transform: "ReviewGuard (M4) tính một phân bố xác suất 4 lớp duy nhất đã hiệu chỉnh ở nhiệt độ T = 1,212. Tiếp đó, bộ quy tắc routing_v1 đưa đánh giá vào đúng 1 trong 4 nhánh rẽ.",
    output: "Ví dụ minh họa: Bình thường 91%, Giao hàng/Shop 5%, Rác 3%, Quảng cáo 1% -> trạng thái NO_SPAM_TOP -> đi vào nhánh «Sản phẩm».",
    meaning: "Tách sớm câu chỉ nói về giao hàng (SPAM-2) sang mục Dịch vụ và dừng sớm các câu rác (SPAM-1/SPAM-3) hoặc chưa rõ ràng (MIXED_EVIDENCE khi tổng spam > 50%).",
  },
  {
    step: 4,
    title: "Trích khía cạnh & gắn cờ MatchGate",
    input: "Đánh giá #1 thuộc nhánh Sản phẩm cùng loại sản phẩm mục tiêu «điện thoại».",
    transform: "ReviewInsight (I2) dự đoán 30 cặp khía cạnh x sắc thái (ngưỡng τ = 0,50) và chấm điểm từng mệnh đề để trích câu nguyên văn. MatchGate chạy ở chế độ display_only để đối chiếu loại sản phẩm.",
    output: "«Pin trâu dùng cả ngày,» -> Pin: Tích cực; «màn hình sáng đẹp» -> Màn hình: Tích cực; «nhưng giao hàng hơi chậm & hộp móp nhẹ.» -> Dịch vụ & phụ kiện: Tiêu cực (tách sang mục Dịch vụ). MatchGate trả trạng thái MATCH.",
    meaning: "Giữ lời phàn nàn về vận chuyển tách khỏi chất lượng máy. Kể cả khi MatchGate gặp MISMATCH, chế độ display_only chỉ gắn cờ cảnh báo tham khảo, không sửa nhãn spam và không xóa đánh giá.",
  },
  {
    step: 5,
    title: "Tổng hợp báo cáo theo ngưỡng m_min = 2",
    input: "Các cặp khía cạnh đã trích từ Đánh giá #1, so sánh khi đứng một mình và khi có thêm Đánh giá #2 («Pin khỏe thật sự, sạc nhanh rất tiện.»).",
    transform: "Bộ tổng hợp tất định aggregate_v1 kiểm tra điều kiện tối thiểu 2 đánh giá khác nhau cùng nêu một chiều nhận xét mới được lập Điểm mạnh hoặc Điểm yếu bằng mẫu câu cố định.",
    output: "Chỉ có Đánh giá #1: không tạo Điểm mạnh nào. Khi thêm Đánh giá #2: «Pin» đạt 2/2 tích cực -> thành Điểm mạnh (kèm 2 trích dẫn gốc và cảnh báo Ít dữ liệu vì < 5); «Màn hình» mới có 1 đánh giá nên chỉ nằm trong bảng khía cạnh.",
    meaning: "Ngăn một bình luận đơn lẻ chi phối kết luận. Hệ thống không chấm điểm tin cậy, không tính số sao và không dùng LLM viết tóm tắt tự do.",
  },
];

function appendSvgArrowDefs(svg, prefix) {
  const defs = svgEl("defs");
  const colors = [
    { id: `${prefix}-arr-muted`, fill: "#9E9789" },
    { id: `${prefix}-arr-brand`, fill: "#0E5A4C" },
    { id: `${prefix}-arr-service`, fill: "#2B5075" },
    { id: `${prefix}-arr-warn`, fill: "#C2651C" },
    { id: `${prefix}-arr-flag`, fill: "#B83A4B" },
    { id: `${prefix}-arr-plum`, fill: "#5B3D8A" },
  ];
  for (const item of colors) {
    const mk = svgEl("marker", {
      id: item.id,
      viewBox: "0 0 10 10",
      refX: 8,
      refY: 5,
      markerWidth: 6.5,
      markerHeight: 6.5,
      orient: "auto",
    });
    mk.append(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: item.fill }));
    defs.append(mk);
  }
  svg.append(defs);
}

function addSvgCard(parent, x, y, w, h, opts = {}) {
  parent.append(svgEl("rect", {
    x,
    y,
    width: w,
    height: h,
    rx: opts.rx ?? 11,
    fill: opts.fill ?? "#FFFFFF",
    stroke: opts.stroke ?? "#D6CFC1",
    "stroke-width": opts.strokeWidth ?? 1.3,
    "stroke-dasharray": opts.dash,
  }));
  if (opts.accent) {
    parent.append(svgEl("rect", {
      x: x + 1,
      y: y + 1,
      width: w - 2,
      height: 3.5,
      rx: 2,
      fill: opts.accent,
    }));
  }
}

function addSvgText(parent, x, y, text, opts = {}) {
  parent.append(svgEl("text", {
    x,
    y,
    "text-anchor": opts.anchor,
    "font-family": opts.mono
      ? "JetBrains Mono, monospace"
      : opts.display
        ? "Plus Jakarta Sans, Inter, sans-serif"
        : "Inter, sans-serif",
    "font-size": opts.size ?? 12.5,
    "font-weight": opts.weight ?? 500,
    fill: opts.fill ?? "#181B1A",
    "letter-spacing": opts.spacing,
  }, text));
}

function buildJourneySvg(step) {
  const svg = svgEl("svg", {
    viewBox: "0 0 760 400",
    role: "img",
    "aria-label": `Minh họa trực quan bước ${step} trên 5: ${JOURNEY_STEPS[step - 1].title}`,
  });
  appendSvgArrowDefs(svg, "jn");

  if (step === 1) {
    // Left: Incoming payload card
    addSvgCard(svg, 16, 22, 232, 356, { accent: "#2B5075" });
    addSvgText(svg, 30, 48, "ĐẦU VÀO TỪ NGƯỜI DÙNG", { display: true, size: 11, weight: 700, fill: "#2B5075", spacing: "0.05em" });
    addSvgCard(svg, 30, 62, 204, 72, { rx: 8, fill: "#FBF9F5", stroke: "#E2DCD0" });
    addSvgText(svg, 42, 82, "Sản phẩm", { size: 11, weight: 700, fill: "#56605D" });
    addSvgText(svg, 42, 102, "Điện thoại SmartX Pro 5G", { display: true, size: 13, weight: 700, fill: "#181B1A" });
    addSvgText(svg, 42, 122, "Danh mục: Điện Thoại - Máy Tính", { size: 11.2, fill: "#56605D" });

    addSvgCard(svg, 30, 148, 204, 152, { rx: 8, fill: "#FBF9F5", stroke: "#E2DCD0" });
    addSvgText(svg, 42, 168, "Đánh giá #1 (chưa chuẩn hóa)", { size: 11, weight: 700, fill: "#56605D" });
    addSvgText(svg, 42, 192, "«Pin trâu dùng cả ngày,", { size: 12.2, fill: "#181B1A" });
    addSvgText(svg, 42, 212, "màn hình sáng đẹp nhưng", { size: 12.2, fill: "#181B1A" });
    addSvgText(svg, 42, 232, "giao hàng hơi chậm &amp;", { size: 12.2, fill: "#944610", weight: 600 });
    addSvgText(svg, 42, 252, "hộp móp nhẹ.»", { size: 12.2, fill: "#181B1A" });
    addSvgText(svg, 42, 284, "84 ký tự Unicode (UTF-8)", { mono: true, size: 11, fill: "#56605D" });

    addSvgCard(svg, 30, 314, 204, 46, { rx: 8, fill: "#EBF2F8", stroke: "#BDD2E5" });
    addSvgText(svg, 132, 335, "Xử lý trong bộ nhớ (Stateless)", { display: true, size: 11.5, weight: 700, fill: "#2B5075", anchor: "middle" });
    addSvgText(svg, 132, 351, "Không lưu DB, không ghi log văn bản", { size: 10.8, fill: "#2B5075", anchor: "middle" });

    // Center: 3 validation gates
    const checks = [
      { y: 42, title: "1. Kiểm tra định dạng & độ dài", detail: "UTF-8 hợp lệ, 84 <= 3.000 ký tự", badge: "ĐẠT", fill: "#E6F3EF", stroke: "#B0D6C9", tone: "#0E5A4C" },
      { y: 154, title: "2. Chính sách quyền riêng tư", detail: "Từ chối trường lạ, không lưu văn bản", badge: "AN TOÀN", fill: "#E6F3EF", stroke: "#B0D6C9", tone: "#0E5A4C" },
      { y: 266, title: "3. Nhận diện loại SP mục tiêu", detail: "MatchGate chạy 1 lần từ tên sản phẩm", badge: "điện thoại", fill: "#F3EFFA", stroke: "#CFC2E8", tone: "#5B3D8A" },
    ];
    for (const c of checks) {
      svg.append(svgEl("path", {
        d: `M 248 ${c.y + 44} L 284 ${c.y + 44}`,
        fill: "none",
        stroke: "#0E5A4C",
        "stroke-width": 1.8,
        "marker-end": "url(#jn-arr-brand)",
      }));
      addSvgCard(svg, 290, c.y, 224, 88, { rx: 10, fill: "#FFFFFF", stroke: c.stroke, strokeWidth: 1.5 });
      addSvgText(svg, 304, c.y + 26, c.title, { display: true, size: 12.2, weight: 700, fill: "#181B1A" });
      addSvgText(svg, 304, c.y + 47, c.detail, { size: 11.2, fill: "#56605D" });
      svg.append(svgEl("rect", { x: 304, y: c.y + 57, width: 98, height: 22, rx: 11, fill: c.fill, stroke: c.stroke }));
      addSvgText(svg, 353, c.y + 72, c.badge, { display: true, size: 11, weight: 700, fill: c.tone, anchor: "middle" });

      svg.append(svgEl("path", {
        d: `M 514 ${c.y + 44} C 534 ${c.y + 44}, 534 200, 550 200`,
        fill: "none",
        stroke: "#0E5A4C",
        "stroke-width": 1.7,
        "marker-end": "url(#jn-arr-brand)",
      }));
    }

    // Right: Validated package
    addSvgCard(svg, 556, 86, 188, 228, { fill: "#E6F3EF", stroke: "#0E5A4C", strokeWidth: 2 });
    addSvgText(svg, 650, 114, "SẴN SÀNG XỬ LÝ", { display: true, size: 11, weight: 700, fill: "#0E5A4C", anchor: "middle", spacing: "0.05em" });
    addSvgCard(svg, 570, 128, 160, 68, { rx: 8, fill: "#FFFFFF", stroke: "#B0D6C9" });
    addSvgText(svg, 650, 150, "Đánh giá #1", { display: true, size: 13, weight: 700, fill: "#181B1A", anchor: "middle" });
    addSvgText(svg, 650, 170, "Hợp lệ, chuyển sang", { size: 11.5, fill: "#363E3C", anchor: "middle" });
    addSvgText(svg, 650, 186, "Bước 2 (Chuẩn hóa)", { size: 11.5, weight: 600, fill: "#0E5A4C", anchor: "middle" });

    addSvgCard(svg, 570, 210, 160, 84, { rx: 8, fill: "#FFFFFF", stroke: "#CFC2E8" });
    addSvgText(svg, 650, 232, "Mục tiêu MatchGate", { size: 11, weight: 700, fill: "#5B3D8A", anchor: "middle" });
    addSvgText(svg, 650, 257, "điện thoại", { display: true, size: 15, weight: 700, fill: "#181B1A", anchor: "middle" });
    addSvgText(svg, 650, 279, "Lưu dùng ở Bước 4", { size: 11, fill: "#56605D", anchor: "middle" });

    return svg;
  }

  if (step === 2) {
    // Band 1: Raw input
    addSvgCard(svg, 18, 16, 724, 78, { fill: "#FFFFFF", stroke: "#D6CFC1" });
    addSvgText(svg, 34, 38, "1. VĂN BẢN THÔ (CHỨA THỰC THỂ HTML)", { display: true, size: 11, weight: 700, fill: "#56605D", spacing: "0.05em" });
    addSvgText(svg, 34, 68, "Pin trâu dùng cả ngày, màn hình sáng đẹp nhưng giao hàng hơi chậm ", { size: 13, fill: "#181B1A" });
    svg.append(svgEl("rect", { x: 472, y: 49, width: 58, height: 26, rx: 6, fill: "#FDF3E6", stroke: "#C2651C", "stroke-width": 1.4 }));
    addSvgText(svg, 501, 67, "&amp;", { mono: true, size: 12.5, weight: 700, fill: "#944610", anchor: "middle" });
    addSvgText(svg, 538, 68, "hộp móp nhẹ.", { size: 13, fill: "#181B1A" });

    // Arrow down 1
    svg.append(svgEl("line", {
      x1: 210, y1: 94, x2: 210, y2: 124, stroke: "#0E5A4C", "stroke-width": 2, "marker-end": "url(#jn-arr-brand)",
    }));
    addSvgText(svg, 224, 114, "project_light_v2: giải mã HTML5, chuẩn hóa NFC, gom khoảng trắng, giữ dấu câu", { size: 11.4, weight: 600, fill: "#0E5A4C" });

    // Band 2: Normalized
    addSvgCard(svg, 18, 130, 724, 74, { fill: "#FBF9F5", stroke: "#B0D6C9", strokeWidth: 1.5 });
    addSvgText(svg, 34, 152, "2. SAU CHUẨN HÓA (SẠCH KÝ TỰ, GIỮ NGUYÊN DẤU CÂU & CẢM XÚC)", { display: true, size: 11, weight: 700, fill: "#0E5A4C", spacing: "0.05em" });
    addSvgText(svg, 34, 182, "Pin trâu dùng cả ngày, màn hình sáng đẹp nhưng giao hàng hơi chậm ", { size: 13, fill: "#181B1A" });
    svg.append(svgEl("rect", { x: 472, y: 163, width: 26, height: 26, rx: 6, fill: "#E6F3EF", stroke: "#0E5A4C", "stroke-width": 1.4 }));
    addSvgText(svg, 485, 181, "&", { mono: true, size: 13, weight: 700, fill: "#0E5A4C", anchor: "middle" });
    addSvgText(svg, 506, 182, "hộp móp nhẹ.", { size: 13, fill: "#181B1A" });

    // Arrow down 2
    svg.append(svgEl("line", {
      x1: 210, y1: 204, x2: 210, y2: 234, stroke: "#0E5A4C", "stroke-width": 2, "marker-end": "url(#jn-arr-brand)",
    }));
    addSvgText(svg, 224, 224, "RDRSegmenter (ghép từ ghép tiếng Việt) + cắt trọn đơn vị từ <= 256 token", { size: 11.4, weight: 600, fill: "#0E5A4C" });

    // Band 3: Segmented tokens
    addSvgCard(svg, 18, 240, 724, 108, { fill: "#FFFFFF", stroke: "#D6CFC1" });
    addSvgText(svg, 34, 262, "3. CÁC ĐƠN VỊ TỪ SAU RDRSEGMENTER", { display: true, size: 11, weight: 700, fill: "#2B5075", spacing: "0.05em" });
    svg.append(svgEl("rect", { x: 546, y: 248, width: 182, height: 22, rx: 11, fill: "#E6F3EF", stroke: "#B0D6C9" }));
    addSvgText(svg, 637, 263, "21 / 256 token (chưa bị cắt)", { mono: true, size: 11, weight: 700, fill: "#0E5A4C", anchor: "middle" });

    const row1 = [
      { t: "Pin", w: 44 }, { t: "trâu", w: 50 }, { t: "dùng", w: 54 }, { t: "cả", w: 40 },
      { t: "ngày", w: 54 }, { t: ",", w: 26 }, { t: "màn_hình", w: 94, hi: true },
      { t: "sáng", w: 54 }, { t: "đẹp", w: 48 }, { t: "nhưng", w: 66 },
    ];
    const row2 = [
      { t: "giao_hàng", w: 98, hi: true }, { t: "hơi", w: 46 }, { t: "chậm", w: 58 },
      { t: "&", w: 32 }, { t: "hộp", w: 48 }, { t: "móp", w: 52 }, { t: "nhẹ", w: 48 }, { t: ".", w: 26 },
    ];
    let curX = 34;
    for (const tok of row1) {
      svg.append(svgEl("rect", {
        x: curX, y: 276, width: tok.w, height: 26, rx: 6,
        fill: tok.hi ? "#E6F3EF" : "#FBF9F5",
        stroke: tok.hi ? "#0E5A4C" : "#D6CFC1",
        "stroke-width": tok.hi ? 1.5 : 1,
      }));
      addSvgText(svg, curX + tok.w / 2, 293, tok.t, {
        mono: tok.hi, size: 12, weight: tok.hi ? 700 : 500, fill: tok.hi ? "#0E5A4C" : "#181B1A", anchor: "middle",
      });
      curX += tok.w + 8;
    }
    curX = 34;
    for (const tok of row2) {
      svg.append(svgEl("rect", {
        x: curX, y: 310, width: tok.w, height: 26, rx: 6,
        fill: tok.hi ? "#E6F3EF" : "#FBF9F5",
        stroke: tok.hi ? "#0E5A4C" : "#D6CFC1",
        "stroke-width": tok.hi ? 1.5 : 1,
      }));
      addSvgText(svg, curX + tok.w / 2, 327, tok.t, {
        mono: tok.hi, size: 12, weight: tok.hi ? 700 : 500, fill: tok.hi ? "#0E5A4C" : "#181B1A", anchor: "middle",
      });
      curX += tok.w + 8;
    }
    addSvgText(svg, 514, 327, "Từ ghép nối bằng dấu gạch dưới", { size: 11.2, fill: "#0E5A4C", weight: 600 });

    // Footer scope callout
    addSvgCard(svg, 18, 358, 724, 30, { rx: 8, fill: "#EBF2F8", stroke: "#BDD2E5" });
    addSvgText(svg, 380, 377, "Phạm vi triển khai: mô hình lọc spam M4 chỉ đọc nội dung đánh giá, không đọc mô tả sản phẩm.", {
      display: true, size: 11.8, weight: 600, fill: "#2B5075", anchor: "middle",
    });
    return svg;
  }

  if (step === 3) {
    // Left: 4-class calibrated probabilities
    addSvgCard(svg, 16, 22, 276, 356, { accent: "#0E5A4C" });
    addSvgText(svg, 32, 48, "REVIEWGUARD (M4)", { display: true, size: 11, weight: 700, fill: "#0E5A4C", spacing: "0.05em" });
    addSvgText(svg, 32, 68, "1 phân bố 4 lớp (T = 1,212)", { display: true, size: 14, weight: 700, fill: "#181B1A" });
    addSvgText(svg, 32, 86, "Số liệu minh họa cho Đánh giá #1", { size: 11.2, fill: "#56605D" });

    const dist = [
      { name: "Bình thường (NO-SPAM)", pct: 91, p: 0.91, color: "#0E5A4C" },
      { name: "Giao hàng / Shop (SPAM-2)", pct: 5, p: 0.05, color: "#2B5075" },
      { name: "Rác (SPAM-3)", pct: 3, p: 0.03, color: "#B83A4B" },
      { name: "Quảng cáo (SPAM-1)", pct: 1, p: 0.01, color: "#5B3D8A" },
    ];
    const barW = 242;
    dist.forEach((d, idx) => {
      const y = 108 + idx * 52;
      addSvgText(svg, 32, y + 12, d.name, { size: 12, weight: idx === 0 ? 700 : 500, fill: idx === 0 ? "#181B1A" : "#363E3C" });
      addSvgText(svg, 274, y + 12, `${d.pct}%`, { mono: true, size: 12.2, weight: 700, fill: d.color, anchor: "end" });
      svg.append(svgEl("rect", { x: 32, y: y + 20, width: barW, height: 11, rx: 5.5, fill: "#EFEBE1" }));
      if (d.p > 0) {
        svg.append(svgEl("rect", { x: 32, y: y + 20, width: barW * d.p, height: 11, rx: 5.5, fill: d.color }));
      }
    });

    addSvgCard(svg, 32, 318, 242, 44, { rx: 8, fill: "#E6F3EF", stroke: "#0E5A4C", strokeWidth: 1.4 });
    addSvgText(svg, 153, 338, "Trạng thái: NO_SPAM_TOP", { display: true, size: 12, weight: 700, fill: "#0E5A4C", anchor: "middle" });
    addSvgText(svg, 153, 354, "P(Bình thường) = 91% >= 50%", { mono: true, size: 11, fill: "#0E5A4C", anchor: "middle" });

    // Center: deterministic routing switch
    svg.append(svgEl("line", {
      x1: 292, y1: 196, x2: 322, y2: 196, stroke: "#0E5A4C", "stroke-width": 2.2, "marker-end": "url(#jn-arr-brand)",
    }));
    addSvgCard(svg, 328, 152, 114, 88, { fill: "#FBF9F5", stroke: "#0E5A4C", strokeWidth: 1.8 });
    addSvgText(svg, 385, 184, "routing_v1", { mono: true, size: 13, weight: 700, fill: "#0E5A4C", anchor: "middle" });
    addSvgText(svg, 385, 204, "Phân nhánh", { display: true, size: 12, weight: 600, fill: "#181B1A", anchor: "middle" });
    addSvgText(svg, 385, 222, "tất định", { size: 11.5, fill: "#56605D", anchor: "middle" });

    // Right: 4 branching lanes
    const lanes = [
      {
        y: 22, h: 82, active: true,
        title: "1. Sản phẩm (Đang đi qua)",
        sub: "Đi tiếp sang ReviewInsight I2 & MatchGate",
        badge: "Đánh giá #1",
        fill: "#E6F3EF", stroke: "#0E5A4C", tone: "#0E5A4C",
      },
      {
        y: 118, h: 74, active: false,
        title: "2. Dịch vụ & người bán (SPAM-2)",
        sub: "Tách riêng sang mục Dịch vụ",
        fill: "#F7F9FB", stroke: "#BDD2E5", tone: "#2B5075",
      },
      {
        y: 206, h: 74, active: false, dash: "5 3",
        title: "3. Cần thận trọng (SPAM-1 / SPAM-3)",
        sub: "Dừng sớm, không trích khía cạnh sản phẩm",
        fill: "#FCF7F8", stroke: "#E4B7BF", tone: "#9B2C3B",
      },
      {
        y: 294, h: 84, active: false, dash: "5 3",
        title: "4. Chưa rõ ràng (MIXED_EVIDENCE)",
        sub: "NO-SPAM cao nhất nhưng tổng spam > 50%",
        sub2: "Dừng sớm, tách riêng để người xem cân nhắc",
        fill: "#FDF9F3", stroke: "#E8C59B", tone: "#944610",
      },
    ];
    for (const lane of lanes) {
      const targetY = lane.y + lane.h / 2;
      svg.append(svgEl("path", {
        d: `M 442 196 C 466 196, 456 ${targetY}, 478 ${targetY}`,
        fill: "none",
        stroke: lane.active ? "#0E5A4C" : "#C9C0B0",
        "stroke-width": lane.active ? 2.6 : 1.4,
        "stroke-dasharray": lane.active ? undefined : "4 3",
        class: lane.active ? "flow-animated" : undefined,
        "marker-end": lane.active ? "url(#jn-arr-brand)" : "url(#jn-arr-muted)",
      }));
      addSvgCard(svg, 484, lane.y, 260, lane.h, {
        fill: lane.fill,
        stroke: lane.stroke,
        strokeWidth: lane.active ? 2.2 : 1.2,
        dash: lane.dash,
      });
      addSvgText(svg, 498, lane.y + 25, lane.title, {
        display: true, size: 12.1, weight: 700, fill: lane.active ? "#0E5A4C" : lane.tone,
      });
      addSvgText(svg, 498, lane.y + 46, lane.sub, { size: 10.9, fill: lane.active ? "#181B1A" : "#56605D" });
      if (lane.sub2) {
        addSvgText(svg, 498, lane.y + 64, lane.sub2, { size: 10.6, fill: "#6B310A" });
      }
      if (lane.badge) {
        svg.append(svgEl("rect", { x: 498, y: lane.y + 57, width: 92, height: 19, rx: 9.5, fill: "#0E5A4C" }));
        addSvgText(svg, 544, lane.y + 70, lane.badge, { display: true, size: 10.5, weight: 700, fill: "#FFFFFF", anchor: "middle" });
      }
    }
    return svg;
  }

  if (step === 4) {
    // Top: Sentence segmented into 3 color-coded verbatim clauses
    addSvgCard(svg, 16, 16, 728, 92, { fill: "#FFFFFF", stroke: "#D6CFC1" });
    addSvgText(svg, 32, 38, "TÁCH MỆNH ĐỀ NGUYÊN VĂN TỪ ĐÁNH GIÁ #1", { display: true, size: 11, weight: 700, fill: "#56605D", spacing: "0.05em" });

    svg.append(svgEl("rect", { x: 30, y: 50, width: 194, height: 42, rx: 8, fill: "#E6F3EF", stroke: "#0E5A4C", "stroke-width": 1.4 }));
    addSvgText(svg, 127, 75, "«Pin trâu dùng cả ngày,»", { size: 12.2, weight: 700, fill: "#0E5A4C", anchor: "middle" });

    svg.append(svgEl("rect", { x: 234, y: 50, width: 170, height: 42, rx: 8, fill: "#E6F3EF", stroke: "#0E5A4C", "stroke-width": 1.4 }));
    addSvgText(svg, 319, 75, "«màn hình sáng đẹp»", { size: 12.2, weight: 700, fill: "#0E5A4C", anchor: "middle" });

    svg.append(svgEl("rect", { x: 414, y: 50, width: 314, height: 42, rx: 8, fill: "#EBF2F8", stroke: "#2B5075", "stroke-width": 1.4 }));
    addSvgText(svg, 571, 75, "«nhưng giao hàng hơi chậm & hộp móp nhẹ.»", { size: 12.2, weight: 700, fill: "#2B5075", anchor: "middle" });

    // Connector arrows down
    svg.append(svgEl("line", { x1: 210, y1: 108, x2: 210, y2: 138, stroke: "#0E5A4C", "stroke-width": 1.9, "marker-end": "url(#jn-arr-brand)" }));
    svg.append(svgEl("line", { x1: 604, y1: 108, x2: 604, y2: 138, stroke: "#5B3D8A", "stroke-width": 1.9, "marker-end": "url(#jn-arr-plum)" }));

    // Left lower: ReviewInsight I2
    addSvgCard(svg, 16, 144, 444, 240, { accent: "#0E5A4C" });
    addSvgText(svg, 32, 170, "REVIEWINSIGHT (I2) - 30 CẶP KHÍA CẠNH (τ = 0,50)", { display: true, size: 11, weight: 700, fill: "#0E5A4C", spacing: "0.04em" });

    const pairs = [
      { y: 188, quote: "Pin trâu dùng cả ngày,", pill: "Pin: Tích cực", branch: "Nhánh Sản phẩm", bg: "#E6F3EF", br: "#B0D6C9", tx: "#0E5A4C" },
      { y: 250, quote: "màn hình sáng đẹp", pill: "Màn hình: Tích cực", branch: "Nhánh Sản phẩm", bg: "#E6F3EF", br: "#B0D6C9", tx: "#0E5A4C" },
      { y: 312, quote: "giao hàng hơi chậm & hộp móp nhẹ.", pill: "Dịch vụ & PK: Tiêu cực", branch: "Tách sang Dịch vụ", bg: "#EBF2F8", br: "#BDD2E5", tx: "#2B5075" },
    ];
    for (const item of pairs) {
      addSvgCard(svg, 32, item.y, 412, 52, { rx: 8, fill: "#FBF9F5", stroke: "#E2DCD0" });
      addSvgText(svg, 44, item.y + 22, item.quote, { size: 11.8, weight: 600, fill: "#181B1A" });
      addSvgText(svg, 44, item.y + 40, item.branch, { size: 10.8, fill: "#56605D" });
      svg.append(svgEl("rect", { x: 274, y: item.y + 12, width: 158, height: 28, rx: 14, fill: item.bg, stroke: item.br }));
      addSvgText(svg, 353, item.y + 30, item.pill, { display: true, size: 11.2, weight: 700, fill: item.tx, anchor: "middle" });
    }

    // Right lower: MatchGate display_only
    addSvgCard(svg, 478, 144, 266, 240, { accent: "#5B3D8A" });
    addSvgText(svg, 494, 170, "MATCHGATE (DISPLAY_ONLY)", { display: true, size: 11, weight: 700, fill: "#5B3D8A", spacing: "0.04em" });
    addSvgText(svg, 494, 194, "Đối chiếu mục tiêu: điện thoại", { display: true, size: 12.6, weight: 700, fill: "#181B1A" });
    addSvgText(svg, 494, 214, "Tín hiệu gặp trong câu: pin, màn hình", { size: 11.5, fill: "#363E3C" });

    svg.append(svgEl("rect", { x: 494, y: 228, width: 234, height: 42, rx: 9, fill: "#E6F3EF", stroke: "#0E5A4C", "stroke-width": 1.5 }));
    addSvgText(svg, 611, 253, "MATCH - Khớp loại sản phẩm", { display: true, size: 12.5, weight: 700, fill: "#0E5A4C", anchor: "middle" });

    addSvgCard(svg, 494, 284, 234, 84, { rx: 8, fill: "#FDF3E6", stroke: "#E8C59B" });
    addSvgText(svg, 506, 304, "Lưu ý chế độ display_only:", { display: true, size: 11.2, weight: 700, fill: "#944610" });
    addSvgText(svg, 506, 323, "Kể cả khi MISMATCH, chỉ gắn cờ cảnh", { size: 11, fill: "#6B310A" });
    addSvgText(svg, 506, 339, "báo tham khảo; không đổi nhãn spam", { size: 11, fill: "#6B310A" });
    addSvgText(svg, 506, 355, "và không tự xóa đánh giá.", { size: 11, fill: "#6B310A" });
    return svg;
  }

  // Step 5: Aggregation threshold m_min = 2 (Proving 1 vs 2 reviews!)
  const plotLeft = 112;
  const plotWidth = 230;
  const maxN = 3;
  const xPos = (n) => plotLeft + (n / maxN) * plotWidth;
  const thrX = xPos(2);

  // Case A: Single review only
  addSvgCard(svg, 16, 12, 728, 138, { fill: "#FFFFFF", stroke: "#D6CFC1" });
  addSvgText(svg, 32, 33, "TRƯỜNG HỢP A: CHỈ CÓ ĐÁNH GIÁ #1 (1 ĐÁNH GIÁ ĐƠN LẺ)", { display: true, size: 11, weight: 700, fill: "#944610", spacing: "0.04em" });

  // Vertical m_min = 2 line (Case A)
  svg.append(svgEl("line", { x1: thrX, y1: 56, x2: thrX, y2: 136, stroke: "#C2651C", "stroke-width": 1.8, "stroke-dasharray": "4 3" }));
  addSvgText(svg, thrX, 51, "m_min = 2", { mono: true, size: 10.2, weight: 700, fill: "#944610", anchor: "middle" });

  const caseARows = [
    { label: "Pin", count: 1, y: 64 },
    { label: "Màn hình", count: 1, y: 102 },
  ];
  for (const r of caseARows) {
    addSvgText(svg, 100, r.y + 15, r.label, { display: true, size: 12, weight: 700, fill: "#363E3C", anchor: "end" });
    svg.append(svgEl("rect", { x: plotLeft, y: r.y, width: plotWidth, height: 22, rx: 5, fill: "#EFEBE1" }));
    svg.append(svgEl("rect", { x: plotLeft, y: r.y, width: xPos(r.count) - plotLeft, height: 22, rx: 5, fill: "#A8A194" }));
    addSvgText(svg, plotLeft + plotWidth + 10, r.y + 15, `${r.count}/2`, { mono: true, size: 11.5, weight: 700, fill: "#56605D" });
  }

  addSvgCard(svg, 410, 48, 318, 84, { rx: 9, fill: "#FDF3E6", stroke: "#E8C59B" });
  addSvgText(svg, 426, 72, "Chưa đủ ngưỡng tối thiểu 2 đánh giá", { display: true, size: 12.6, weight: 700, fill: "#944610" });
  addSvgText(svg, 426, 94, "Không thể tạo nhận định Điểm mạnh hay", { size: 11.5, fill: "#6B310A" });
  addSvgText(svg, 426, 112, "Điểm yếu sản phẩm từ 1 bình luận đơn lẻ.", { size: 11.5, fill: "#6B310A" });

  // Case B: Combined with Review #2
  addSvgCard(svg, 16, 160, 728, 188, { fill: "#FFFFFF", stroke: "#0E5A4C", strokeWidth: 1.6 });
  addSvgText(svg, 32, 181, "TRƯỜNG HỢP B: KẾT HỢP THÊM ĐÁNH GIÁ #2 («Pin khỏe thật sự, sạc nhanh rất tiện.»)", { display: true, size: 11, weight: 700, fill: "#0E5A4C", spacing: "0.03em" });

  // Vertical m_min = 2 line (Case B)
  svg.append(svgEl("line", { x1: thrX, y1: 208, x2: thrX, y2: 332, stroke: "#C2651C", "stroke-width": 1.8, "stroke-dasharray": "4 3" }));
  addSvgText(svg, thrX, 203, "m_min = 2", { mono: true, size: 10.2, weight: 700, fill: "#944610", anchor: "middle" });

  const caseBRows = [
    { label: "Pin", count: 2, reached: true, y: 222 },
    { label: "Màn hình", count: 1, reached: false, y: 276 },
  ];
  for (const r of caseBRows) {
    addSvgText(svg, 100, r.y + 16, r.label, { display: true, size: 12.2, weight: 700, fill: r.reached ? "#0E5A4C" : "#56605D", anchor: "end" });
    svg.append(svgEl("rect", { x: plotLeft, y: r.y, width: plotWidth, height: 24, rx: 5, fill: "#EFEBE1" }));
    svg.append(svgEl("rect", { x: plotLeft, y: r.y, width: xPos(r.count) - plotLeft, height: 24, rx: 5, fill: r.reached ? "#0E5A4C" : "#A8A194" }));
    addSvgText(svg, plotLeft + plotWidth + 10, r.y + 16, `${r.count}/2`, { mono: true, size: 11.8, weight: 700, fill: r.reached ? "#0E5A4C" : "#56605D" });
  }

  // Verified strength card
  addSvgCard(svg, 410, 202, 318, 84, { rx: 9, fill: "#E6F3EF", stroke: "#0E5A4C", strokeWidth: 1.5 });
  addSvgText(svg, 424, 224, "Điểm mạnh: Pin (2/2 tích cực)", { display: true, size: 12.8, weight: 700, fill: "#0E5A4C" });
  svg.append(svgEl("rect", { x: 632, y: 210, width: 84, height: 20, rx: 10, fill: "#EBF2F8", stroke: "#BDD2E5" }));
  addSvgText(svg, 674, 224, "Ít dữ liệu", { display: true, size: 10.4, weight: 700, fill: "#2B5075", anchor: "middle" });
  addSvgText(svg, 424, 246, "#1 «Pin trâu dùng cả ngày,»", { size: 11.3, fill: "#181B1A" });
  addSvgText(svg, 424, 265, "#2 «Pin khỏe thật sự, sạc nhanh rất tiện.»", { size: 11.3, fill: "#181B1A" });

  // Screen stays in table only
  addSvgCard(svg, 410, 294, 318, 42, { rx: 8, fill: "#FBF9F5", stroke: "#D6CFC1" });
  addSvgText(svg, 424, 319, "Màn hình (1 câu): chỉ ở bảng khía cạnh, chưa đủ >= 2.", { size: 11, fill: "#56605D" });

  // Bottom discipline ribbon
  addSvgCard(svg, 16, 358, 728, 30, { rx: 8, fill: "#EFEBE1", stroke: "#D6CFC1" });
  addSvgText(svg, 380, 377, "Không điểm tin cậy số - Không tính số sao - Không dùng LLM tự viết tóm tắt (mẫu câu cố định).", {
    display: true, size: 11.6, weight: 600, fill: "#363E3C", anchor: "middle",
  });
  return svg;
}

function renderJourney() {
  const data = JOURNEY_STEPS[journeyStep - 1];
  for (const btn of document.querySelectorAll("[data-journey-step]")) {
    const num = Number(btn.dataset.journeyStep);
    btn.setAttribute("aria-pressed", String(num === journeyStep));
    btn.setAttribute("data-state", num < journeyStep ? "done" : num === journeyStep ? "active" : "upcoming");
  }

  const svgHost = byId("journey-svg-host");
  if (svgHost) {
    svgHost.replaceChildren(buildJourneySvg(journeyStep));
  }

  const body = byId("journey-explain-body");
  if (body && data) {
    body.replaceChildren();
    body.append(
      el("p", "eyebrow", `Bước ${data.step} / 5`),
      el("h2", "journey-step-heading", data.title),
    );
    const dl = el("dl", "journey-slots");
    for (const [label, value] of [
      ["Đầu vào", data.input],
      ["Phép biến đổi", data.transform],
      ["Kết quả trung gian", data.output],
      ["Ý nghĩa của bước này", data.meaning],
    ]) {
      dl.append(el("dt", "", label), el("dd", "", value));
    }
    body.append(dl);
    triggerReveal(body);
  }

  const prevBtn = byId("journey-prev");
  const nextBtn = byId("journey-next");
  const endLinks = byId("journey-end-links");
  if (prevBtn) prevBtn.disabled = journeyStep <= 1;
  if (nextBtn) nextBtn.hidden = journeyStep >= JOURNEY_STEPS.length;
  if (endLinks) endLinks.hidden = journeyStep < JOURNEY_STEPS.length;
}

for (const btn of document.querySelectorAll("[data-journey-step]")) {
  btn.addEventListener("click", () => {
    journeyStep = Number(btn.dataset.journeyStep);
    renderJourney();
  });
}

byId("journey-prev")?.addEventListener("click", () => {
  if (journeyStep > 1) {
    journeyStep -= 1;
    renderJourney();
  }
});

byId("journey-next")?.addEventListener("click", () => {
  if (journeyStep < JOURNEY_STEPS.length) {
    journeyStep += 1;
    renderJourney();
  }
});

byId("journey-goto-trace")?.addEventListener("click", () => {
  selectTab("trace", false, true, true);
  renderTraceView();
});

byId("journey-goto-arch")?.addEventListener("click", () => {
  selectTab("arch", false, true, true);
  renderArchLens();
});

/* =========================================================================
   3. TAB 2: OVERVIEW-FIRST DRILL-DOWN ARCHITECTURE EXPLORER (5 LENSES)
   ========================================================================= */
const ARCH_LENSES = {
  flow: {
    title: "Luồng dữ liệu đầu cuối (7 thành phần)",
    lead: "Mỗi yêu cầu đi từ giao diện web qua cổng API, chuẩn hóa tiếng Việt, lọc spam 4 lớp, phân nhánh tất định, trích khía cạnh rồi kiểm tra khớp sản phẩm và tổng hợp.",
    hint: "Góc nhìn 1 / 5: tổng quan luồng dữ liệu và các nhánh dừng sớm",
    viewBox: "0 0 960 330",
    defaultNode: "guard",
    bands: [
      { label: "1. Tiếp nhận và tiền xử lý", x: 24, y: 24 },
      { label: "2. Phân loại, phân nhánh và tổng hợp bằng chứng", x: 24, y: 158 },
    ],
    nodes: [
      {
        id: "ui", label: "Giao diện Web", sub: "Trình duyệt người dùng", x: 24, y: 38, w: 268, h: 78, accent: "#2B5075",
        traceStage: "validation",
        module: "web/index.html, web/review.html, web/batch.html, web/explore.html",
        role: "Tiếp nhận bình luận hoặc tệp CSV và hiển thị báo cáo điểm mạnh, điểm yếu gắn nguyên văn câu trích. Không nạp CDN ngoài và không lưu lịch sử vào bộ nhớ trình duyệt.",
        io: "Đầu vào: Văn bản nhận xét hoặc tệp CSV. Đầu ra: Báo cáo phân nhóm, phân bố xác suất 4 lớp và độ nhạy từng từ.",
        limits: "Khi mất kết nối hoặc quá thời gian, giao diện thông báo rõ ràng và giữ nguyên nội dung người dùng đang nhập.",
      },
      {
        id: "api", label: "Cổng API & An toàn", sub: "Kiểm tra & giới hạn tải", x: 346, y: 38, w: 268, h: 78, accent: "#0E5A4C",
        traceStage: "validation",
        module: "src/reviewtrust/serving/app.py, src/reviewtrust/serving/schemas.py",
        role: "Kiểm tra chặt cấu trúc yêu cầu (từ chối trường lạ), áp dụng giới hạn kích thước và tần suất, điều phối suy luận và không ghi nội dung nhận xét vào nhật ký máy chủ.",
        io: "Đầu vào: JSON từ các trang sản phẩm, 1 câu, giải thích từ và phân tích lô CSV. Đầu ra: JSON chuẩn hóa kèm trace tùy chọn.",
        limits: "Dữ liệu sai định dạng trả mã 422; vượt tần suất trả mã 429; quá thời gian xử lý trả mã 504 để thử lại.",
      },
      {
        id: "pre", label: "Chuẩn hóa & Tách từ", sub: "project_light_v2 + RDRSegmenter", x: 668, y: 38, w: 268, h: 78, accent: "#2B5075",
        traceStage: "preprocessing",
        module: "src/reviewtrust/text/normalize.py, src/reviewtrust/text/segment.py",
        role: "Giải mã thực thể HTML5, chuẩn hóa Unicode NFC, gom khoảng trắng thừa mà vẫn giữ dấu câu và emoji có nghĩa, sau đó ghép từ ghép tiếng Việt bằng RDRSegmenter.",
        io: "Đầu vào: Chuỗi UTF-8 tối đa 3.000 ký tự. Đầu ra: Chuỗi đã tách từ, giới hạn 256 token theo nguyên tắc cắt trọn đơn vị từ.",
        limits: "Đánh giá rỗng sau chuẩn hóa bị loại với thông báo rõ; câu vượt 256 token bị cắt phần cuối và gắn cảnh báo cắt độ dài.",
      },
      {
        id: "guard", label: "Bộ lọc spam M4", sub: "PhoBERT-base (4 lớp, T = 1,212)", x: 24, y: 186, w: 196, h: 82, accent: "#0E5A4C",
        traceStage: "guard_inference",
        module: "src/reviewtrust/serving/neural.py (ReviewGuard M4, seed 42)",
        role: "Tính một phân bố xác suất 4 lớp duy nhất (Bình thường, Quảng cáo, Giao hàng/Shop, Rác) rồi hiệu chỉnh bằng nhiệt độ T = 1,212 để giảm 68,7% sai số độ tin cậy (ECE).",
        io: "Đầu vào: Chuỗi đánh giá đã tách từ (chế độ chỉ dùng nội dung đánh giá). Đầu ra: 4 xác suất đã hiệu chỉnh và trạng thái rõ ràng hoặc chưa rõ.",
        limits: "M4 không đọc mô tả sản phẩm. Nếu mã băm SHA-256 của gói trọng số bị lệch lúc khởi động, cổng /readyz trả 503 để chặn chạy sai.",
      },
      {
        id: "route", label: "Định tuyến routing_v1", sub: "Quy tắc rẽ nhánh tất định", x: 256, y: 186, w: 198, h: 82, accent: "#C2651C",
        traceStage: "routing",
        module: "src/reviewtrust/aggregation/routing.py (routing_v1)",
        role: "Đưa mỗi đánh giá vào đúng một nhóm trên xác suất chưa làm tròn: Sản phẩm, Dịch vụ/Shop (SPAM-2), Cần thận trọng (SPAM-1/SPAM-3) hoặc Chưa rõ ràng (MIXED_EVIDENCE).",
        io: "Nhánh Sản phẩm và Dịch vụ đi tiếp sang I2; nhánh Cần thận trọng và Chưa rõ ràng dừng sớm.",
        limits: "Quy tắc định tuyến bảo đảm các câu bị ReviewGuard gắn nhãn SPAM-1, SPAM-3 hoặc Chưa rõ ràng không đi vào nhánh sản phẩm; tuy nhiên nếu mô hình nhận nhầm spam thành bình thường, câu đó vẫn có thể đi tiếp (đánh giá báo cáo đầu cuối trên 30 sản phẩm VietTrust-Eval ghi nhận còn 4,59% bằng chứng nhiễm spam).",
      },
      {
        id: "insight", label: "Trích khía cạnh I2", sub: "30 cặp + chấm điểm mệnh đề", x: 492, y: 168, w: 204, h: 78, accent: "#5B3D8A",
        traceStage: "insight",
        module: "src/reviewtrust/serving/neural.py (ReviewInsight I2, τ = 0,50)",
        role: "Dự đoán 30 cặp khía cạnh x sắc thái (10 khía cạnh x 3 sắc thái) ở ngưỡng 0,50, rồi chấm điểm từng mệnh đề theo điểm thô để gợi ý đoạn trích nguyên văn (tỷ lệ khớp mệnh đề đạt 90,43%, tức 312/345 cặp trên tập đánh giá sàn thương mại điện tử VietTrust-Eval, không phải đúng tuyệt đối trong mọi trường hợp).",
        io: "Chạy trên nhánh Sản phẩm và nhánh Dịch vụ (nhánh Dịch vụ chỉ giữ cặp Dịch vụ & phụ kiện).",
        limits: "I2 mới được kiểm định định lượng trên danh mục Điện Thoại - Máy Tính (UIT-ViSD4SA và VietTrust-Eval); với các danh mục khác, hệ thống vẫn chạy nhưng gắn cảnh báo chưa kiểm định vì không có cơ sở mặc định độ chính xác giữ ổn định ngoài miền đã thử.",
      },
      {
        id: "mg", label: "MatchGate & Tổng hợp", sub: "display_only + m_min = 2", x: 734, y: 186, w: 202, h: 82, accent: "#0E5A4C",
        traceStage: "matchgate",
        module: "src/reviewtrust/aggregation/relevance.py, src/reviewtrust/aggregation/aggregate.py",
        role: "MatchGate (display_only) gắn cờ tham khảo nếu đánh giá nhánh Sản phẩm có dấu hiệu nói về sản phẩm khác, không đổi nhãn spam và không xóa câu. Bộ tổng hợp chỉ lập Điểm mạnh hoặc Điểm yếu khi có ít nhất 2 đánh giá đồng thuận.",
        io: "Đầu vào: Các cặp khía cạnh đã tách nhánh Sản phẩm và Dịch vụ. Đầu ra: Báo cáo có trích dẫn gốc, bảng khía cạnh và mục Dịch vụ tách riêng.",
        limits: "Khi không có khía cạnh nào đạt tối thiểu 2 người đồng thuận, báo cáo nêu rõ thay vì sinh tóm tắt tự do hay điểm số tin cậy.",
      },
    ],
    edges: [
      { from: "ui", to: "api", type: "straight" },
      { from: "api", to: "pre", type: "straight" },
      { from: "pre", to: "guard", type: "return" },
      { from: "guard", to: "route", type: "straight" },
      { from: "route", to: "insight", type: "curve-up", label: "Sản phẩm & Dịch vụ" },
      { from: "insight", to: "mg", type: "curve-down" },
      { from: "route", to: "mg", type: "under-arc", dash: "5 3", label: "SPAM-1/3 & Chưa rõ ràng: dừng sớm (bỏ qua I2 & MatchGate)" },
    ],
  },
  models: {
    title: "Kiến trúc mô hình: M4 + I2 đang chạy và M5 đối chứng",
    lead: "Hệ thống triển khai hai mô hình gọn nhẹ trên nền PhoBERT-base. Khối nét đứt màu tím thể hiện mô hình nghiên cứu M5 đọc kèm mô tả, không dùng khi chạy sản phẩm.",
    hint: "Góc nhìn 2 / 5: tách biệt mô hình đang triển khai với mô hình đối chứng nghiên cứu",
    viewBox: "0 0 960 350",
    defaultNode: "m4_head",
    groups: [
      { x: 18, y: 14, w: 924, h: 176, label: "ĐANG TRIỂN KHAI TRONG GÓI RELEASE-2 (M4 + I2)", fill: "#F6FAF8", stroke: "#B0D6C9", tone: "#0E5A4C" },
      { x: 18, y: 206, w: 924, h: 128, label: "ĐỐI CHỨNG NGHIÊN CỨU M5 (KHÔNG TRIỂN KHAI SẢN PHẨM)", fill: "#F7F4FB", stroke: "#CFC2E8", dash: "6 4", tone: "#5B3D8A" },
    ],
    nodes: [
      {
        id: "m4_backbone", label: "PhoBERT-base (M4)", sub: "[B, <= 256] -> Vector 768", x: 36, y: 48, w: 206, h: 64, accent: "#0E5A4C",
        traceStage: "guard_inference",
        module: "vinai/phobert-base (MIT, slow tokenizer + RDRSegmenter)",
        role: "Mã hóa chuỗi đánh giá tiếng Việt tối đa 256 token thành biểu diễn ngữ cảnh 768 chiều để phát hiện các mẫu spam và nội dung không liên quan.",
        io: "Đầu vào: Chuỗi đánh giá đã tách từ (chế độ review_only). Đầu ra: Vector biểu diễn 768 chiều.",
        limits: "Giới hạn 256 token theo nguyên tắc cắt trọn đơn vị từ; các câu quá dài chỉ đọc phần đầu và gắn cảnh báo.",
      },
      {
        id: "m4_head", label: "MLP 768->256->4 & T", sub: "Softmax(z / 1,212) -> 4 lớp", x: 274, y: 48, w: 214, h: 64, accent: "#0E5A4C",
        traceStage: "calibration",
        module: "ReviewGuard M4 (seed 42, T = 1,212031, safetensors)",
        role: "Đầu phân loại 2 tầng chuyển vector 768 chiều thành 4 điểm thô rồi chia cho nhiệt độ T = 1,212 để hiệu chỉnh xác suất mà giữ nguyên nhãn đứng đầu.",
        io: "Đầu vào: Vector 768 chiều. Đầu ra: 4 xác suất đã hiệu chỉnh (NO-SPAM, SPAM-1, SPAM-2, SPAM-3) và spam_probability = 1 - p_NO.",
        limits: "Không dùng mô hình nhị phân riêng. Xác suất đã hiệu chỉnh phản ánh phân bố dữ liệu học, không phải chứng nhận người mua thật.",
      },
      {
        id: "i2_model", label: "ReviewInsight (I2)", sub: "30 đầu Sigmoid (τ = 0,50)", x: 522, y: 48, w: 204, h: 64, accent: "#2B5075",
        traceStage: "insight",
        module: "ReviewInsight I2 (vinai/phobert-base, seed 42, 30 đầu nhị phân)",
        role: "Dự đoán độc lập 30 nhãn nhị phân (10 khía cạnh x 3 sắc thái tích cực, trung tính, tiêu cực) với ngưỡng quyết định 0,50 trên từng câu đánh giá.",
        io: "Đầu vào: Các đánh giá đã vào nhánh Sản phẩm hoặc Dịch vụ. Đầu ra: Danh sách cặp khía cạnh và sắc thái vượt ngưỡng 0,50.",
        limits: "I2 mới được kiểm định định lượng trên danh mục Điện Thoại - Máy Tính (UIT-ViSD4SA và VietTrust-Eval); với các danh mục khác, hệ thống vẫn chạy nhưng gắn cảnh báo chưa kiểm định vì không có cơ sở mặc định độ chính xác giữ ổn định ngoài miền đã thử.",
      },
      {
        id: "i2_clause", label: "Chấm điểm mệnh đề", sub: "Gợi ý trích dẫn gốc (90,43%)", x: 756, y: 48, w: 170, h: 64, accent: "#2B5075",
        traceStage: "insight",
        module: "src/reviewtrust/serving/neural.py (clause scorer trên điểm thô)",
        role: "Tách câu tại dấu câu và liên từ đối lập, chấm điểm từng mệnh đề theo điểm thô của cặp khía cạnh để gợi ý đoạn trích nguyên văn cho báo cáo.",
        io: "Đầu vào: Văn bản đánh giá và cặp khía cạnh I2 dự đoán. Đầu ra: Mệnh đề nguyên văn được gắn kèm nhận định.",
        limits: "Tỷ lệ khớp mệnh đề đạt 90,43% (312/345 cặp trên tập đánh giá sàn thương mại điện tử VietTrust-Eval), không phải đúng tuyệt đối trong mọi trường hợp.",
      },
      {
        id: "m4_note", label: "Trọng số & xác minh", sub: "Safetensors + kiểm SHA-256", x: 274, y: 126, w: 452, h: 48, accent: "#0E5A4C",
        traceStage: "guard_inference",
        module: "Azure công khai: gói release-2 (bundle 2377ef1b19bb); bản chạy thử cục bộ: models/bundles/release-2-final-20261211 (bundle 0063c4380092)",
        role: "Cả M4 và I2 được đóng gói dưới định dạng safetensors an toàn, kiểm tra mã băm SHA-256 lúc khởi động trước khi cho phép phục vụ yêu cầu.",
        io: "Nạp trực tiếp từ ổ đĩa nội bộ của container, không tải trọng số từ Internet khi khởi chạy.",
        limits: "Sai lệch dù chỉ 1 byte mã băm khiến /readyz trả về mã 503 để tránh vận hành với tệp bị hỏng.",
      },
      {
        id: "m5_desc", label: "Mã hóa mô tả đóng băng", sub: "L = 254, K = 4 cửa sổ (lưu đệm)", x: 36, y: 242, w: 266, h: 72, accent: "#5B3D8A",
        module: "Thí nghiệm M5 (không triển khai trong gói release-2)",
        role: "Mã hóa mô tả sản phẩm bằng bộ mã hóa đóng băng trên tối đa K = 4 cửa sổ chọn theo công thức làm tròn nửa lên và lưu đệm vector đặc trưng.",
        io: "Đầu vào: Mô tả sản phẩm nhiều đoạn. Đầu ra: Vector ngữ cảnh mô tả sản phẩm cho M5.",
        limits: "Chỉ dùng trong nghiên cứu đối chứng để kiểm tra giả thuyết ngữ cảnh; không chạy trên hệ thống công khai.",
      },
      {
        id: "m5_copy", label: "Tín hiệu 5-gram & Danh mục", sub: "copyContainment5Gram + Category", x: 344, y: 242, w: 266, h: 72, accent: "#5B3D8A",
        module: "src/reviewtrust/text/copy_signal.py (M5 nghiên cứu)",
        role: "Đo độ trùng lặp 5-gram ký tự Unicode giữa bình luận và mô tả sản phẩm kết hợp vector danh mục để phát hiện bình luận sao chép quảng cáo.",
        io: "Đầu vào: Đánh giá + mô tả sản phẩm + danh mục. Đầu ra: Đặc trưng ghép vào tầng phân loại M5.",
        limits: "Bạn có thể thử trực tiếp phép tính 5-gram và chọn cửa sổ K = 4 ở tab Phòng thử thuật toán (bài 6 và bài 7).",
      },
      {
        id: "m5_verdict", label: "Lý do chưa triển khai M5", sub: "+0,30 điểm % (p = 0,673)", x: 652, y: 242, w: 274, h: 72, accent: "#5B3D8A",
        module: "Đối chứng gcv3_product & shuffled control (ML_SPEC)",
        role: "Trên nhóm sản phẩm chưa từng thấy (gcv3_product), M5 chỉ nhỉnh hơn M4 khoảng +0,30 điểm phần trăm với khoảng tin cậy 95% chứa 0 (p = 0,673).",
        io: "Kết luận lựa chọn mô hình: chưa đủ bằng chứng thống kê cho thấy đọc kèm mô tả cải thiện tổng quát hóa ngoài sản phẩm đã học.",
        limits: "Giữ M4 gọn nhẹ hơn, ít phụ thuộc dữ liệu mô tả sản phẩm và dễ bảo toàn tính ổn định khi triển khai.",
      },
    ],
    edges: [
      { from: "m4_backbone", to: "m4_head", type: "straight" },
      { from: "i2_model", to: "i2_clause", type: "straight" },
      { from: "m5_desc", to: "m5_copy", type: "straight", dash: "4 3" },
      { from: "m5_copy", to: "m5_verdict", type: "straight", dash: "4 3" },
    ],
  },
  rules: {
    title: "Ba lớp quy tắc tất định (0 tham số học)",
    lead: "Toàn bộ việc phân nhánh, gắn cờ cảnh báo khớp sản phẩm và lập câu nhận định đều là mã nguồn tất định, tái lập hoàn toàn và không phụ thuộc lời gọi LLM.",
    hint: "Góc nhìn 3 / 5: kiểm soát đầu ra bằng quy tắc minh bạch thay vì hộp đen",
    viewBox: "0 0 960 300",
    defaultNode: "rule_routing",
    nodes: [
      {
        id: "rule_routing", label: "1. Định tuyến routing_v1", sub: "5 nhóm tất định trên xác suất gốc", x: 24, y: 56, w: 280, h: 176, accent: "#C2651C",
        traceStage: "routing",
        bullets: [
          "product: NO_SPAM_TOP (P_NO >= 50%)",
          "service: SPAM-2 (chỉ nói giao hàng/shop)",
          "flagged: SPAM-1 / SPAM-3 (dừng sớm)",
          "uncertain: MIXED_EVIDENCE (dừng sớm)",
          "context_mismatch: chỉ ở chế độ active",
        ],
        module: "src/reviewtrust/aggregation/routing.py (routing_v1)",
        role: "Phân loại mỗi bình luận vào đúng 1 trong 5 nhóm trên xác suất chưa làm tròn. Nhánh Sản phẩm và Dịch vụ đi tiếp sang I2; nhánh Cần thận trọng và Chưa rõ ràng dừng sớm.",
        io: "Đầu vào: 4 xác suất đã hiệu chỉnh từ ReviewGuard M4. Đầu ra: Trạng thái quyết định và nhóm đích.",
        limits: "Quy tắc định tuyến bảo đảm các câu bị ReviewGuard gắn nhãn SPAM-1, SPAM-3 hoặc Chưa rõ ràng không đi vào nhánh sản phẩm; tuy nhiên nếu mô hình nhận nhầm spam thành bình thường, câu đó vẫn có thể đi tiếp (đánh giá báo cáo đầu cuối trên 30 sản phẩm VietTrust-Eval ghi nhận còn 4,59% bằng chứng nhiễm spam).",
      },
      {
        id: "rule_matchgate", label: "2. MatchGate relevance_v1", sub: "Cảnh báo tham khảo (display_only)", x: 340, y: 56, w: 280, h: 176, accent: "#5B3D8A",
        traceStage: "matchgate",
        bullets: [
          "Nhận diện loại SP 1 lần từ tên sản phẩm",
          "So khớp đánh giá nhánh product",
          "Trả MATCH, MISMATCH hoặc UNCERTAIN",
          "display_only: chỉ gắn cờ cảnh báo",
          "Không đổi nhãn spam, không xóa câu",
        ],
        module: "src/reviewtrust/aggregation/relevance.py, configs/relevance/product_types_v1.yaml",
        role: "Đối chiếu dấu hiệu sản phẩm trong bình luận với loại sản phẩm mục tiêu bằng tập từ điển đóng băng. Trong triển khai thực tế, chế độ display_only chỉ gắn cờ cảnh báo tham khảo để người đọc tự kiểm chứng.",
        io: "Đầu vào: Loại sản phẩm mục tiêu và đánh giá nhánh product. Đầu ra: Trạng thái khớp (MATCH/MISMATCH/UNCERTAIN) và lý do đối chiếu.",
        limits: "MatchGate không bao giờ thay đổi nhãn spam của ReviewGuard và không tự động xóa bình luận ở chế độ triển khai display_only.",
      },
      {
        id: "rule_aggregate", label: "3. Tổng hợp aggregate_v1", sub: "Ngưỡng m_min = 2 & mẫu câu cố định", x: 656, y: 56, w: 280, h: 176, accent: "#0E5A4C",
        traceStage: "aggregation",
        bullets: [
          "Điểm mạnh / yếu cần >= 2 đánh giá",
          "Cả khen & chê >= 2 -> Ý kiến trái chiều",
          "Tổng 1..4 câu -> lưu ý Ít dữ liệu",
          "Nhận định dùng mẫu câu cố định",
          "Không điểm tin cậy, không LLM tóm tắt",
        ],
        module: "src/reviewtrust/aggregation/aggregate.py (aggregate_v1)",
        role: "Tổng hợp các cặp khía cạnh đã trích từ nhánh Sản phẩm và tách riêng nhánh Dịch vụ thành Điểm mạnh, Điểm yếu gắn trích dẫn nguyên văn theo mẫu câu cố định.",
        io: "Đầu vào: Danh sách cặp khía cạnh và mệnh đề nguyên văn. Đầu ra: Báo cáo sản phẩm có cấu trúc kèm cảnh báo hỗ trợ thấp.",
        limits: "Ngưỡng m_min = 2 cấm tạo nhận định từ một đánh giá đơn lẻ. Không sinh điểm tin cậy số hay xếp hạng sao tổng hợp.",
      },
    ],
    edges: [
      { from: "rule_routing", to: "rule_matchgate", type: "straight" },
      { from: "rule_matchgate", to: "rule_aggregate", type: "straight" },
    ],
  },
  runtime: {
    title: "Hạ tầng chạy không trạng thái (Stateless CPU)",
    lead: "Toàn bộ ngăn xếp chạy gọn trong một container không lưu cơ sở dữ liệu, không dùng tài nguyên CDN ngoài và xác minh toàn vẹn gói mô hình trước khi mở cổng.",
    hint: "Góc nhìn 4 / 5: các thành phần tiến trình bên trong máy chủ ứng dụng",
    viewBox: "0 0 960 326",
    defaultNode: "rt_api",
    groups: [
      { x: 248, y: 16, w: 694, h: 294, label: "CONTAINER ỨNG DỤNG CPU KHÔNG TRẠNG THÁI (NON-ROOT)", fill: "#F6F3EC", stroke: "#C9C0B0", dash: "6 4", tone: "#56605D" },
    ],
    nodes: [
      {
        id: "rt_web", label: "Tài sản tĩnh Web", sub: "CSP chặt, không CDN ngoài", x: 18, y: 118, w: 196, h: 92, accent: "#2B5075",
        traceStage: "validation",
        module: "web/* (default-src 'self', phông chữ tự lưu trữ)",
        role: "Phục vụ trực tiếp HTML, CSS, JavaScript dạng ES module và phông chữ tiếng Việt từ cùng nguồn máy chủ. Cấm chèn mã HTML thô, cấm kiểu nội tuyến và không lưu dữ liệu cục bộ trên trình duyệt.",
        io: "Giao tiếp JSON cùng nguồn (same-origin) với API FastAPI.",
        limits: "Không gọi API phân tích bên ngoài hay thư viện CDN ngoài để bảo đảm quyền riêng tư và độ ổn định khi trình diễn.",
      },
      {
        id: "rt_api", label: "FastAPI + Uvicorn", sub: "API xác thực & điều phối", x: 274, y: 118, w: 196, h: 92, accent: "#0E5A4C",
        traceStage: "validation",
        module: "src/reviewtrust/serving/app.py (Pydantic extra='forbid')",
        role: "Tiếp nhận yêu cầu HTTP, kiểm tra định dạng chặt, giới hạn tần suất và thời gian chờ, đồng thời tách nhật ký hệ thống khỏi nội dung văn bản người dùng.",
        io: "Điều phối tiền xử lý, suy luận M4/I2 và tổng hợp kết quả trả về JSON.",
        limits: "Không ghi văn bản nhận xét vào log; xuất CSV luôn chặn ký tự đầu dòng dạng công thức bảng tính.",
      },
      {
        id: "rt_pytorch", label: "PyTorch CPU (fp32)", sub: "Chạy suy luận M4 + I2", x: 508, y: 52, w: 198, h: 78, accent: "#0E5A4C",
        traceStage: "guard_inference",
        module: "PyTorch CPU fp32 (ReviewGuard M4 + ReviewInsight I2)",
        role: "Thực thi hai mô hình PhoBERT-base trực tiếp trên CPU với độ chính xác dấu phẩy động 32-bit, không yêu cầu GPU chuyên dụng khi phục vụ demo.",
        io: "Đầu vào: Tensor mã hóa tối đa 256 token. Đầu ra: Điểm thô 4 lớp (M4) và 30 cặp khía cạnh (I2).",
        limits: "Độ trễ phụ thuộc số lượng đánh giá trong yêu cầu và giới hạn vCPU của container.",
      },
      {
        id: "rt_java", label: "OpenJDK 17", sub: "Tách từ RDRSegmenter", x: 508, y: 192, w: 198, h: 78, accent: "#2B5075",
        traceStage: "preprocessing",
        module: "OpenJDK 17 + VnCoreNLP RDRSegmenter (phiên bản cố định)",
        role: "Chạy bộ tách từ ghép tiếng Việt đúng phiên bản đã dùng khi huấn luyện PhoBERT-base để giữ đồng nhất giữa huấn luyện và suy luận.",
        io: "Đầu vào: Chuỗi đã qua project_light_v2. Đầu ra: Chuỗi có ghép từ tiếng Việt bằng dấu gạch dưới.",
        limits: "Khởi tạo máy ảo JVM một lần khi bật container nên góp phần vào thời gian khởi động nguội.",
      },
      {
        id: "rt_bundle", label: "Gói safetensors", sub: "Kiểm SHA-256 fail-closed", x: 734, y: 52, w: 188, h: 78, accent: "#0E5A4C",
        traceStage: "guard_inference",
        module: "Azure công khai: gói release-2 (bundle 2377ef1b19bb); bản chạy thử cục bộ: models/bundles/release-2-final-20261211 (bundle 0063c4380092)",
        role: "Lưu trữ trọng số M4, I2 ở định dạng safetensors an toàn cùng tệp cấu hình MatchGate. Hệ thống kiểm tra toàn bộ mã băm SHA-256 trước khi cổng /readyz trả mã 200.",
        io: "Đọc cục bộ từ hệ thống tệp container lúc khởi động.",
        limits: "Cơ chế fail-closed từ chối phục vụ ngay nếu phát hiện tệp thiếu hoặc sai mã băm.",
      },
      {
        id: "rt_nodb", label: "Không có DB", sub: "0 PostgreSQL, 0 Redis", x: 734, y: 192, w: 188, h: 78, accent: "#5B3D8A",
        traceStage: "validation",
        module: "Thiết kế Stateless (không lưu trữ bền vững)",
        role: "Loại bỏ hoàn toàn cơ sở dữ liệu và bộ nhớ đệm ngoài để đơn giản hóa vận hành và bảo đảm không tồn lưu nội dung bình luận của người dùng.",
        io: "Dữ liệu đánh giá chỉ tồn tại trong bộ nhớ trong thời gian xử lý từng yêu cầu.",
        limits: "Mỗi lượt phân tích là độc lập; muốn lưu báo cáo, người dùng chủ động xuất tệp JSON hoặc CSV về máy.",
      },
    ],
    edges: [
      { from: "rt_web", to: "rt_api", type: "straight" },
      { from: "rt_api", to: "rt_pytorch", type: "curve-up" },
      { from: "rt_api", to: "rt_java", type: "curve-down" },
      { from: "rt_pytorch", to: "rt_bundle", type: "straight" },
      { from: "rt_java", to: "rt_nodb", type: "straight", dash: "4 3" },
    ],
  },
  deploy: {
    title: "Kiến trúc triển khai & tách biệt trạng thái môi trường",
    lead: "Phân định rõ mã nguồn giao diện đang phát triển cục bộ, dịch vụ Azure công khai đang chạy release-2 và các mốc kiểm tải lịch sử đã đo.",
    hint: "Góc nhìn 5 / 5: trung thực về bản chạy hiện tại và giới hạn hiệu năng",
    viewBox: "0 0 960 314",
    defaultNode: "dep_azure",
    nodes: [
      {
        id: "dep_local", label: "1. Phát triển cục bộ", sub: "Nhánh feature/presentation-and-web-v2", x: 24, y: 54, w: 280, h: 196, accent: "#2B5075",
        bullets: [
          "Chạy trực tiếp trên máy phát triển",
          "Kiểm thử giao diện web v2 mới nhất",
          "Chạy bộ test thiết kế & toán học chung",
          "Chưa triển khai đè lên bản Azure công khai",
        ],
        module: "Nhánh Git: feature/presentation-and-web-v2 (môi trường cục bộ)",
        role: "Dùng để xây dựng, tinh chỉnh và kiểm thử các trang giao diện v2 cùng bài thuyết trình bảo vệ đồ án trên máy cục bộ.",
        io: "Kết nối tới máy chủ FastAPI nội bộ hoặc dùng dữ liệu bản ghi sẵn khi chạy không kèm mô hình.",
        limits: "Các thay đổi giao diện trên nhánh này chưa tự động cập nhật lên bản triển khai công khai cho tới khi hợp nhất và phát hành.",
      },
      {
        id: "dep_azure", label: "2. Azure công khai", sub: "release-2 (bundle 2377ef1b19bb)", x: 340, y: 54, w: 280, h: 196, accent: "#0E5A4C",
        bullets: [
          "Azure Container Apps (2 vCPU, 4 GiB RAM)",
          "Đang chạy release-2 (2377ef1b19bb)",
          "VIETTRUST_ENABLE_PRODUCT_IMPORT = 0",
          "Tự ngủ khi rỗi (minReplicas = 0)",
        ],
        module: "Azure Container Apps, gói release-2 (bundle 2377ef1b19bb)",
        role: "Môi trường công khai hiện đang phục vụ gói mô hình release-2 (M4 + I2) trong một container CPU duy nhất, tắt cổng nhập đường dẫn ngoài mặc định để loại bỏ rủi ro SSRF.",
        io: "Phục vụ giao diện HTTPS cùng nguồn và các cổng API phân tích thời gian thực.",
        limits: "Cấu hình minReplicas = 0 giúp tiết kiệm chi phí nhưng khiến yêu cầu đầu tiên sau lúc nghỉ cần khoảng 26 đến 28 giây để khởi động container và nạp mô hình.",
      },
      {
        id: "dep_load", label: "3. Số đo kiểm tải", sub: "release-1 lịch sử & tái kiểm release-2", x: 656, y: 54, w: 280, h: 196, accent: "#C2651C",
        bullets: [
          "release-1 (5 phút, 2 người đồng thời):",
          "Khởi động nguội 26,4 s | RAM đỉnh 2,70 GiB",
          "Báo cáo 50 câu: p95 đạt 6,7 s (0 lỗi 5xx)",
          "release-2: tái kiểm tải riêng trước khi mở",
        ],
        module: "Hồ sơ kiểm tải 5 phút (release-1 lịch sử và tái kiểm release-2)",
        role: "Ghi nhận minh bạch số đo lịch sử 5 phút trên bản release-1 (2 vCPU, 4 GiB RAM: 102 HTTP 200, 23 HTTP 429 do giới hạn tần suất, 0 lỗi 5xx hoặc timeout) và tách biệt với đợt tái kiểm tải riêng của release-2 trước khi mở công khai.",
        io: "Cung cấp cơ sở thực tế về giới hạn CPU, bộ nhớ và thời gian phản hồi khi vận hành công khai.",
        limits: "Không gộp hay thay thế số đo của release-1 thành số đo mới khi chưa chạy lại bài đo tương đương trên bản dựng mới.",
      },
    ],
    edges: [
      { from: "dep_local", to: "dep_azure", type: "straight", dash: "5 3", label: "Phát hành có kiểm duyệt" },
      { from: "dep_azure", to: "dep_load", type: "straight" },
    ],
  },
};

let activeArchLens = "flow";
let selectedArchNode = "guard";

function buildArchEdgePath(u, v, type) {
  if (type === "return") {
    const startX = u.x + u.w / 2;
    const startY = u.y + u.h;
    const endX = v.x + v.w / 2;
    const endY = v.y;
    const midY = 136;
    const r = 10;
    return `M ${startX} ${startY} L ${startX} ${midY - r} Q ${startX} ${midY} ${startX - r} ${midY} L ${endX + r} ${midY} Q ${endX} ${midY} ${endX} ${midY + r} L ${endX} ${endY - 5}`;
  }
  if (type === "under-arc") {
    const x1 = u.x + u.w / 2;
    const y1 = u.y + u.h;
    const x2 = v.x + v.w / 2;
    const y2 = v.y + v.h + 4;
    return `M ${x1} ${y1} C ${x1 + 30} ${y1 + 42}, ${x2 - 30} ${y2 + 38}, ${x2} ${y2}`;
  }
  const x1 = u.x + u.w;
  const y1 = u.y + u.h / 2;
  const x2 = v.x - 5;
  const y2 = v.y + v.h / 2;
  if (Math.abs(y1 - y2) < 4) {
    return `M ${x1} ${y1} L ${x2} ${y2}`;
  }
  const midX = (x1 + x2) / 2;
  return `M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`;
}

function renderArchLens(opts = {}) {
  const lens = ARCH_LENSES[activeArchLens] || ARCH_LENSES.flow;
  if (!lens.nodes.some((n) => n.id === selectedArchNode)) {
    selectedArchNode = lens.defaultNode || lens.nodes[0].id;
  }

  for (const btn of document.querySelectorAll("[data-arch-lens]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.archLens === activeArchLens));
  }
  const titleEl = byId("arch-lens-title");
  const leadEl = byId("arch-lens-lead");
  const hintEl = byId("arch-lens-hint");
  if (titleEl) titleEl.textContent = lens.title;
  if (leadEl) leadEl.textContent = lens.lead;
  if (hintEl) hintEl.textContent = lens.hint;

  const svgHost = byId("arch-svg-host");
  const detailHost = byId("arch-detail-host");
  if (!svgHost || !detailHost) return;

  const connected = new Set([selectedArchNode]);
  for (const edge of lens.edges || []) {
    if (edge.from === selectedArchNode) connected.add(edge.to);
    if (edge.to === selectedArchNode) connected.add(edge.from);
  }

  const svg = svgEl("svg", {
    viewBox: lens.viewBox,
    role: "group",
    "aria-label": lens.title,
  });
  appendSvgArrowDefs(svg, "ar");

  if (lens.bands) {
    for (const band of lens.bands) {
      addSvgText(svg, band.x, band.y, band.label.toUpperCase(), {
        display: true, size: 11, weight: 700, fill: "#646E6B", spacing: "0.05em",
      });
    }
  }

  if (lens.groups) {
    for (const grp of lens.groups) {
      addSvgCard(svg, grp.x, grp.y, grp.w, grp.h, {
        rx: 14, fill: grp.fill, stroke: grp.stroke, strokeWidth: 1.4, dash: grp.dash,
      });
      addSvgText(svg, grp.x + 16, grp.y + 22, grp.label, {
        display: true, size: 11, weight: 700, fill: grp.tone, spacing: "0.04em",
      });
    }
  }

  const nodeMap = new Map(lens.nodes.map((n) => [n.id, n]));
  for (const edge of lens.edges || []) {
    const u = nodeMap.get(edge.from);
    const v = nodeMap.get(edge.to);
    if (!u || !v) continue;
    const isHi = edge.from === selectedArchNode || edge.to === selectedArchNode;
    svg.append(svgEl("path", {
      d: buildArchEdgePath(u, v, edge.type),
      fill: "none",
      stroke: isHi ? "#0E5A4C" : "#ABA395",
      "stroke-width": isHi ? 2.2 : 1.5,
      "stroke-dasharray": edge.dash,
      class: isHi && !edge.dash ? "flow-animated" : undefined,
      "marker-end": isHi ? "url(#ar-arr-brand)" : "url(#ar-arr-muted)",
      opacity: isHi ? 1 : 0.78,
    }));
    if (edge.label) {
      if (edge.type === "under-arc") {
        addSvgText(svg, (u.x + u.w / 2 + v.x + v.w / 2) / 2, u.y + u.h + 44, edge.label, {
          size: 11.2, weight: 600, fill: "#944610", anchor: "middle",
        });
      } else if (edge.type === "curve-up") {
        addSvgText(svg, v.x + v.w / 2, v.y - 10, edge.label, {
          size: 10.8, weight: 600, fill: "#0E5A4C", anchor: "middle",
        });
      } else {
        addSvgText(svg, (u.x + u.w + v.x) / 2, Math.min(u.y, v.y) - 14, edge.label, {
          size: 11, weight: 600, fill: "#56605D", anchor: "middle",
        });
      }
    }
  }

  for (const n of lens.nodes) {
    const isSel = n.id === selectedArchNode;
    const g = svgEl("g", {
      class: `arch-node${isSel ? " is-selected" : connected.has(n.id) ? "" : " is-dimmed"}`,
      tabindex: "0",
      role: "button",
      "data-arch-node": n.id,
      "aria-pressed": String(isSel),
      "aria-label": `${n.label}: ${n.sub}`,
    });
    const pick = () => {
      selectedArchNode = n.id;
      renderArchLens({ focusSelected: true });
    };
    g.addEventListener("click", pick);
    g.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        pick();
      }
    });

    g.append(svgEl("rect", {
      class: "arch-node-box",
      x: n.x,
      y: n.y,
      width: n.w,
      height: n.h,
      rx: 11,
      fill: isSel ? "#E6F3EF" : "#FFFFFF",
      stroke: isSel ? "#0E5A4C" : "#D6CFC1",
      "stroke-width": isSel ? 2.3 : 1.3,
    }));
    g.append(svgEl("rect", {
      x: n.x + 1,
      y: n.y + 1,
      width: n.w - 2,
      height: 3.5,
      rx: 2,
      fill: isSel ? "#0E5A4C" : n.accent,
    }));

    if (Array.isArray(n.bullets) && n.bullets.length > 0) {
      addSvgText(g, n.x + 16, n.y + 29, n.label, { display: true, size: 13.8, weight: 700, fill: "#181B1A" });
      addSvgText(g, n.x + 16, n.y + 49, n.sub, { size: 11.4, weight: 600, fill: isSel ? "#0E5A4C" : n.accent });
      g.append(svgEl("line", { x1: n.x + 16, y1: n.y + 60, x2: n.x + n.w - 16, y2: n.y + 60, stroke: "#ECE7DC", "stroke-width": 1 }));
      n.bullets.forEach((line, i) => {
        addSvgText(g, n.x + 16, n.y + 82 + i * 22, `- ${line}`, { size: 11.3, fill: "#363E3C" });
      });
    } else {
      addSvgText(g, n.x + n.w / 2, n.y + Math.round(n.h * 0.44), n.label, {
        display: true, size: 13.5, weight: 700, fill: "#181B1A", anchor: "middle",
      });
      addSvgText(g, n.x + n.w / 2, n.y + Math.round(n.h * 0.74), n.sub, {
        size: 11.6, weight: 500, fill: "#56605D", anchor: "middle",
      });
    }
    svg.append(g);
  }
  svgHost.replaceChildren(svg);
  if (opts.focusSelected) {
    svgHost.querySelector(`[data-arch-node="${selectedArchNode}"]`)?.focus();
  }

  // Horizontal Component Detail Strip below the full-width SVG
  const cur = nodeMap.get(selectedArchNode);
  detailHost.replaceChildren();
  if (!cur) return;

  const headRow = el("div", "arch-detail-head");
  const titleWrap = el("div");
  titleWrap.append(
    el("p", "eyebrow", "Thành phần đang chọn"),
    el("h3", "arch-detail-title", cur.label),
    el("p", "arch-detail-sub", cur.sub),
  );
  headRow.append(titleWrap);

  if (cur.traceStage) {
    const jumpBtn = el("button", "primary", "Mở bước này trong Luồng xử lý thật →");
    jumpBtn.type = "button";
    jumpBtn.addEventListener("click", () => {
      const stages = activeTrace?.stages || [];
      const foundIdx = stages.findIndex((s) => s.id === cur.traceStage);
      activeStageIdx = foundIdx >= 0 ? foundIdx : 0;
      selectTab("trace", false, true, true);
      renderTraceView();
    });
    headRow.append(jumpBtn);
  }

  const cols = el("div", "arch-detail-cols");
  for (const [heading, text] of [
    ["Vai trò", cur.role],
    ["Đầu vào & Đầu ra", cur.io],
    ["Giới hạn thực tế", cur.limits],
  ]) {
    const cell = el("div", "arch-detail-cell");
    cell.append(el("h4", "arch-detail-label", heading), el("p", "", text));
    cols.append(cell);
  }

  const tech = el("details", "explore-tech-details");
  tech.append(
    el("summary", "", "Chi tiết kỹ thuật (mô-đun & đường dẫn)"),
    el("p", "hint mono", cur.module),
  );

  detailHost.append(headRow, cols, tech);
}

for (const btn of document.querySelectorAll("[data-arch-lens]")) {
  btn.addEventListener("click", () => {
    activeArchLens = btn.dataset.archLens;
    selectedArchNode = ARCH_LENSES[activeArchLens]?.defaultNode || "";
    renderArchLens();
  });
}

/* =========================================================================
   4. TAB 3: EXECUTION TRACE VIEWER (VT-06 TRUTHFUL, UNIFIED STRIP + SPOTLIGHT)
   ========================================================================= */
let activeTrace = RECORDED_DEMO.recordedProductReport.trace;
let activeTraceTitle = `Bản ghi sẵn: ${RECORDED_DEMO.demoProductPayload.product.name}`;
let activeTraceMode = "recorded-prod";
let activeStageIdx = 0;
let playTimer = null;

function stopPlayback() {
  if (playTimer !== null) {
    window.clearInterval(playTimer);
    playTimer = null;
  }
  const playBtn = byId("trace-play");
  if (playBtn) playBtn.textContent = "▶ Phát lại";
}

function syncTraceSourceButtons() {
  const buttons = [
    ["recorded-prod", byId("trace-load-recorded-prod")],
    ["recorded-single", byId("trace-load-recorded-single")],
  ];
  for (const [mode, btn] of buttons) {
    if (!btn) continue;
    const isAct = activeTraceMode === mode;
    btn.classList.toggle("is-source-active", isAct);
    btn.setAttribute("aria-pressed", String(isAct));
  }
}

function isFusedStage(st) {
  return (
    st.status !== "skipped"
    && (st.duration_ms === null || st.duration_ms === undefined || st.timing_scope === "fused_unmeasured")
  );
}

function shortStageTitle(stage) {
  const map = {
    validation: "Kiểm tra đầu vào",
    target_detection: "Nhận diện loại SP",
    preprocessing: "Chuẩn hóa văn bản",
    guard_inference: "Lọc spam M4",
    guard: "Lọc spam M4",
    calibration: "Hiệu chỉnh T",
    routing: "Định tuyến nhánh",
    insight: "Trích khía cạnh I2",
    matchgate: "Khớp SP MatchGate",
    aggregation: "Tổng hợp báo cáo",
  };
  return (stage?.id && map[stage.id]) || stage?.label || "Giai đoạn";
}

function stageStateBadge(st) {
  if (st.status === "skipped") return { text: "Bỏ qua", cls: "badge badge-skipped", kind: "skipped" };
  if (isFusedStage(st)) return { text: "Tích hợp", cls: "badge badge-sim", kind: "fused" };
  return { text: "Hoàn thành", cls: "badge badge-actual", kind: "done" };
}

function formatStageDurationCompact(st) {
  if (st.status === "skipped") return "0 ms";
  if (isFusedStage(st)) return "Không đo riêng";
  const dur = Number(st.duration_ms) || 0;
  return `${fmtVi(dur, dur >= 10 ? 1 : 2)} ms`;
}

function formatStageDurationFull(st, totalMeasured) {
  if (st.status === "skipped") return "Bỏ qua (0 ms)";
  if (isFusedStage(st)) return "Tích hợp trong suy luận (không đo riêng)";
  const dur = Number(st.duration_ms) || 0;
  const pct = totalMeasured > 0 ? Math.round((dur / totalMeasured) * 100) : 0;
  if (st.timing_scope === "aggregated_per_review") {
    return `${fmtVi(dur, dur >= 10 ? 1 : 2)} ms (cộng dồn, ${pct}% tổng đo)`;
  }
  return `${fmtVi(dur, dur >= 10 ? 1 : 2)} ms (${pct}% tổng đo)`;
}

function timingScopeExplanation(st) {
  if (st.status === "skipped") {
    if (st.details?.reason === "single_review_endpoint_guard_only") {
      return "Bước này bị bỏ qua (0 ms) vì cổng /api/v1/analyze chỉ chạy bộ lọc spam ReviewGuard cho 1 bình luận đơn lẻ.";
    }
    return "Bước này bị bỏ qua theo nhánh rẽ nên thời gian đo bằng 0 ms.";
  }
  if (isFusedStage(st)) {
    if (st.id === "calibration") {
      return "Phép chia nhiệt độ T được tính gộp trực tiếp bên trong bước suy luận ReviewGuard nên không có đồng hồ đo riêng.";
    }
    return "Bước này được thực thi gộp trực tiếp bên trong một giai đoạn lớn hơn của máy chủ nên không có đồng hồ đo riêng.";
  }
  if (st.timing_scope === "aggregated_per_review") {
    return "Pipeline xử lý vòng lặp từng bình luận một; số đo trên là tổng thời gian cộng dồn của công việc này qua mọi bình luận, không phải một lượt chạy lô tuần tự.";
  }
  return "Bước này chạy và được đo đúng một lần cho toàn bộ yêu cầu.";
}

function formatHumanStageMetrics(stage) {
  const d = stage?.details || {};
  const rows = [];
  const push = (label, value) => {
    if (value !== undefined && value !== null && value !== "") {
      rows.push([label, String(value)]);
    }
  };

  if (typeof d.submitted === "number") push("Số đánh giá gửi vào", `${d.submitted} câu`);
  if (typeof d.valid === "number") push("Số đánh giá hợp lệ", `${d.valid} câu`);
  if (typeof d.invalid === "number") push("Số đánh giá lỗi", `${d.invalid} câu`);
  if (typeof d.category === "string") push("Danh mục sản phẩm", d.category);
  if (typeof d.target_type === "string") push("Loại sản phẩm mục tiêu", d.target_type);
  if (typeof d.reviews_checked === "number") push("Số câu đã kiểm tra", `${d.reviews_checked} câu`);
  if (typeof d.valid_reviews === "number") push("Đạt sau chuẩn hóa", `${d.valid_reviews} câu`);
  if (typeof d.rejected_after_normalization === "number") push("Bị loại sau chuẩn hóa", `${d.rejected_after_normalization} câu`);
  if (typeof d.model_id === "string") push("Mô hình thực thi", d.model_id);
  if (typeof d.inference_mode === "string") push("Chế độ đầu vào", d.inference_mode === "review_only" ? "Chỉ đọc nội dung đánh giá" : d.inference_mode);
  if (typeof d.reviews_scored === "number") push("Số câu đã chấm điểm", `${d.reviews_scored} câu`);
  if (typeof d.truncated_reviews === "number") push("Số câu bị cắt (> 256 token)", `${d.truncated_reviews} câu`);
  if (d.guard_classes && typeof d.guard_classes === "object") {
    const summary = Object.entries(d.guard_classes)
      .map(([k, v]) => `${k}: ${v}`)
      .join(", ");
    push("Phân bố 4 lớp spam", summary);
  }
  if (d.initial_buckets && typeof d.initial_buckets === "object") {
    const b = d.initial_buckets;
    push("Phân nhánh ban đầu", `Sản phẩm: ${b.product ?? 0}, Dịch vụ: ${b.service ?? 0}, Thận trọng: ${b.flagged ?? 0}, Chưa rõ: ${b.uncertain ?? 0}`);
  }
  if (typeof d.reviews_executed === "number") push("Số câu chạy trích khía cạnh", `${d.reviews_executed} câu`);
  if (typeof d.reviews_skipped === "number") push("Số câu bỏ qua theo nhánh", `${d.reviews_skipped} câu`);
  if (typeof d.pairs_extracted_raw === "number") push("Cặp khía cạnh trích được", `${d.pairs_extracted_raw} cặp`);
  if (typeof d.pairs_retained === "number") push("Cặp giữ lại sau lọc nhánh", `${d.pairs_retained} cặp`);
  if (typeof d.mode === "string") push("Chế độ MatchGate", d.mode === "display_only" ? "display_only (chỉ gắn cờ tham khảo)" : d.mode);
  if (d.status_counts && typeof d.status_counts === "object") {
    const s = d.status_counts;
    push("Kết quả đối chiếu", `Khớp: ${s.MATCH ?? 0}, Nghi sai SP: ${s.MISMATCH ?? 0}, Chưa rõ: ${s.UNCERTAIN ?? 0}`);
  }
  if (typeof d.reassigned_to_context_mismatch === "number") push("Số câu tách riêng do sai SP", `${d.reassigned_to_context_mismatch} câu`);
  if (typeof d.m_min === "number") push("Ngưỡng đồng thuận m_min", `${d.m_min} đánh giá`);
  if (typeof d.strengths === "number") push("Điểm mạnh sản phẩm", `${d.strengths} mục`);
  if (typeof d.weaknesses === "number") push("Điểm yếu sản phẩm", `${d.weaknesses} mục`);
  if (typeof d.service_strengths === "number" || typeof d.service_weaknesses === "number") {
    push("Nhận định dịch vụ tách riêng", `${d.service_strengths ?? 0} tích cực, ${d.service_weaknesses ?? 0} tiêu cực`);
  }
  if (typeof d.review_codepoints === "number") push("Độ dài câu nhập", `${d.review_codepoints} ký tự Unicode`);
  if (typeof d.review_tokens === "number") push("Số token sau mã hóa", `${d.review_tokens} token`);
  if (typeof d.review_truncated === "boolean") push("Cắt độ dài (> 256 token)", d.review_truncated ? "Có" : "Không");
  if (typeof d.temperature === "number") push("Nhiệt độ hiệu chỉnh T", fmtVi(d.temperature, 3));
  if (typeof d.label === "string") push("Nhãn dự đoán", d.label);
  if (typeof d.decision_state === "string") push("Trạng thái quyết định", d.decision_state);
  if (typeof d.spam_probability === "number") push("Tổng xác suất spam", `${fmtVi(d.spam_probability * 100)}%`);
  if (typeof d.bucket === "string") push("Nhóm định tuyến", d.bucket);
  if (d.reason === "single_review_endpoint_guard_only") {
    push("Lý do bỏ qua", "Cổng phân tích 1 câu chỉ chạy bộ lọc spam ReviewGuard");
  }

  return rows;
}

function buildStageTile(st, idx, totalMeasured) {
  const isAct = idx === activeStageIdx;
  const badge = stageStateBadge(st);
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = `trace-stage-node${isAct ? " is-active" : ""}`;
  btn.dataset.kind = badge.kind;
  btn.dataset.stageIdx = String(idx);
  btn.setAttribute("aria-pressed", String(isAct));
  btn.addEventListener("click", () => {
    stopPlayback();
    activeStageIdx = idx;
    renderTraceView({ focusActiveTile: true });
  });

  const head = el("span", "trace-node-head");
  head.append(
    el("span", "trace-node-num mono", String(idx + 1).padStart(2, "0")),
    el("span", `trace-node-pill trace-node-pill--${badge.kind}`, badge.text),
  );

  const title = el("span", "trace-node-title", shortStageTitle(st));
  const dur = el("span", "trace-node-dur mono", formatStageDurationCompact(st));

  // Strictly proportional duration meter via <progress> (ZERO artificial bar floor!)
  const prog = document.createElement("progress");
  prog.className = "trace-node-meter";
  prog.max = 1;
  const rawDur = typeof st.duration_ms === "number" ? st.duration_ms : 0;
  prog.value = st.status === "skipped" || isFusedStage(st) || totalMeasured <= 0 ? 0 : Math.min(1, rawDur / totalMeasured);
  prog.setAttribute("aria-label", `Tỷ trọng thời gian của bước ${idx + 1}`);

  btn.append(head, title, dur, prog);
  return btn;
}

function renderTraceView(opts = {}) {
  const badgeHost = byId("trace-source-badge");
  const timingNoteHost = byId("trace-timing-note");
  const stripHost = byId("trace-stage-strip");
  const spotlightHost = byId("trace-spotlight");
  const stepInd = byId("trace-step-indicator");
  if (!badgeHost || !stripHost || !spotlightHost || !activeTrace) return;

  syncTraceSourceButtons();

  const isActual = activeTrace.source === "ACTUAL_EXECUTION";
  const isAggregated = activeTrace.execution_model === "per_review_aggregated";
  const stages = activeTrace.stages || [];
  const totalMeasured = stages.reduce((acc, s) => acc + (typeof s.duration_ms === "number" ? s.duration_ms : 0), 0);
  activeStageIdx = Math.max(0, Math.min(Math.max(0, stages.length - 1), activeStageIdx));

  // Provenance badges (ZERO Middle Dot U+00B7!)
  badgeHost.replaceChildren(
    el(
      "span",
      isActual ? "badge badge-actual mono" : "badge badge-recorded mono",
      isActual ? "THỰC THI TRỰC TIẾP - ACTUAL_EXECUTION" : "BẢN GHI SẴN - RECORDED_EXECUTION",
    ),
    el("span", "badge badge-skipped mono", `Tổng: ${fmtVi(activeTrace.total_ms, 2)} ms`),
    el("span", "badge badge-skipped", isAggregated ? "Cộng dồn từng đánh giá" : "Tuần tự 1 câu"),
  );

  if (stepInd) {
    stepInd.textContent = `Bước ${activeStageIdx + 1}/${stages.length}`;
  }

  if (timingNoteHost) {
    timingNoteHost.textContent = isAggregated
      ? "Minh bạch đo lường: Các bước trong khung nét đứt là thời gian cộng dồn theo loại việc qua vòng lặp từng đánh giá (không phải chạy lô tuần tự). Bước tích hợp không có đồng hồ riêng, bước bỏ qua là 0 ms, và nút Phát lại phát lại nhật ký đã ghi (không phát trực tiếp từ máy chủ)."
      : "Minh bạch đo lường: Mỗi bước đo đúng một lần theo thứ tự cho 1 đánh giá. Bước hiệu chỉnh nhiệt độ tích hợp trong M4 nên không đo riêng, các bước bỏ qua là 0 ms, và nút Phát lại phát lại nhật ký đã ghi.";
  }

  // Unified Interactive Stage Strip (NO redundant vertical list!)
  stripHost.replaceChildren();
  const aggIndices = [];
  stages.forEach((st, idx) => {
    if (st.timing_scope === "aggregated_per_review") aggIndices.push(idx);
  });
  const hasLoopFrame = isAggregated && aggIndices.length > 0;
  const firstLoop = hasLoopFrame ? aggIndices[0] : -1;
  const lastLoop = hasLoopFrame ? aggIndices[aggIndices.length - 1] : -1;

  if (!hasLoopFrame) {
    const flatRow = el("div", "trace-strip-row trace-strip-row--flat");
    stages.forEach((st, idx) => {
      flatRow.append(buildStageTile(st, idx, totalMeasured));
    });
    stripHost.append(flatRow);
  } else {
    const preGroup = el("div", "trace-strip-segment");
    const loopBox = el("div", "trace-loop-group");
    loopBox.append(el("span", "trace-loop-legend", "Vòng lặp từng đánh giá (thời gian cộng dồn)"));
    const loopRow = el("div", "trace-loop-nodes");
    const postGroup = el("div", "trace-strip-segment");

    stages.forEach((st, idx) => {
      const tile = buildStageTile(st, idx, totalMeasured);
      if (idx < firstLoop) preGroup.append(tile);
      else if (idx <= lastLoop) loopRow.append(tile);
      else postGroup.append(tile);
    });

    loopBox.append(loopRow);
    const composed = el("div", "trace-strip-composed");
    if (preGroup.childNodes.length) composed.append(preGroup);
    composed.append(loopBox);
    if (postGroup.childNodes.length) composed.append(postGroup);
    stripHost.append(composed);
  }
  if (opts.focusActiveTile) {
    stripHost.querySelector(`[data-stage-idx="${activeStageIdx}"]`)?.focus();
  }

  // Zone 3: Active Stage Focus Spotlight
  const cur = stages[activeStageIdx];
  spotlightHost.replaceChildren();
  if (!cur) return;

  const badge = stageStateBadge(cur);
  const grid = el("div", "trace-spotlight-grid");

  // Left/Main column
  const mainCol = el("div", "trace-spotlight-main");
  const topBadges = el("div", "trace-spotlight-badges");
  topBadges.append(
    el("span", "trace-step-kicker mono", `BƯỚC ${activeStageIdx + 1} / ${stages.length}`),
    el("span", badge.cls, badge.text),
    el("span", "badge badge-skipped", cur.timing_scope === "aggregated_per_review"
      ? "Cộng dồn theo vòng lặp"
      : cur.timing_scope === "fused_unmeasured"
        ? "Tích hợp không đo riêng"
        : cur.timing_scope === "skipped"
          ? "Bỏ qua theo nhánh"
          : "Đo 1 lần"),
  );
  mainCol.append(
    topBadges,
    el("h2", "trace-spotlight-title", cur.label),
    el("p", "trace-spotlight-context", `${activeTraceTitle} (${activeTrace.endpoint})`),
    el("p", "trace-spotlight-summary", cur.summary),
  );

  const metrics = formatHumanStageMetrics(cur);
  if (metrics.length > 0) {
    const metricsBlock = el("div", "trace-human-metrics");
    metricsBlock.append(el("h3", "trace-metrics-heading", "Kết quả ghi nhận ở bước này"));
    const metricsGrid = el("dl", "trace-metrics-grid");
    for (const [label, value] of metrics) {
      const cell = el("div", "trace-metric-cell");
      cell.append(el("dt", "", label), el("dd", "", value));
      metricsGrid.append(cell);
    }
    metricsBlock.append(metricsGrid);
    mainCol.append(metricsBlock);
  }

  // Right/Secondary column: duration highlight + timing honesty + provenance
  const sideCol = el("div", "trace-spotlight-side");
  const durCard = el("div", "trace-dur-card");
  durCard.append(
    el("span", "trace-dur-label", "Thời lượng ghi nhận"),
    el("strong", "trace-dur-value num-display", formatStageDurationCompact(cur)),
    el("p", "trace-dur-sub", formatStageDurationFull(cur, totalMeasured)),
    el("p", "trace-dur-note", timingScopeExplanation(cur)),
  );
  sideCol.append(durCard);

  const provBox = el("p", isActual ? "callout-verified trace-provenance" : "callout-quiet trace-provenance");
  provBox.textContent = isActual
    ? "Nguồn ACTUAL_EXECUTION: đo trực tiếp từ lượt gọi API vừa chạy. Máy chủ không lưu nội dung bình luận."
    : `Nguồn RECORDED_EXECUTION: bản chạy ghi sẵn (${RECORDED_DEMO.capturedFrom}). Nhấn «Chạy trực tiếp (12 câu)» ở trên để đo ngay trên API đang hoạt động.`;
  sideCol.append(provBox);

  grid.append(mainCol, sideCol);

  // Collapsed technical details preserving 100% raw component & details JSON
  const techDetails = el("details", "explore-tech-details");
  techDetails.append(
    el("summary", "", "Chi tiết kỹ thuật (mô-đun & thông số JSON)"),
    el("p", "hint mono", `Mô-đun thực thi: ${cur.component}`),
  );
  const dl = el("dl", "trace-kv-list mono");
  for (const [k, v] of Object.entries(cur.details || {})) {
    dl.append(
      el("dt", "", k),
      el("dd", "", typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)),
    );
  }
  techDetails.append(dl);

  spotlightHost.append(grid, techDetails);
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
  if (btn) btn.textContent = "⏸ Dừng";
  if (activeStageIdx >= (activeTrace.stages?.length || 1) - 1) activeStageIdx = 0;
  renderTraceView();
  playTimer = window.setInterval(() => {
    if (activeStageIdx < (activeTrace.stages?.length || 1) - 1) {
      activeStageIdx += 1;
      renderTraceView();
    } else {
      stopPlayback();
    }
  }, 1150);
});

byId("trace-load-recorded-prod")?.addEventListener("click", () => {
  stopPlayback();
  activeTrace = RECORDED_DEMO.recordedProductReport.trace;
  activeTraceTitle = `Bản ghi sẵn: ${RECORDED_DEMO.demoProductPayload.product.name}`;
  activeTraceMode = "recorded-prod";
  activeStageIdx = 0;
  const statusEl = byId("trace-status");
  if (statusEl) statusEl.textContent = "Đang xem bản ghi sẵn cho báo cáo 12 đánh giá (M4 + I2).";
  renderTraceView();
});

byId("trace-load-recorded-single")?.addEventListener("click", () => {
  stopPlayback();
  activeTrace = RECORDED_DEMO.recordedSingleReview.trace;
  activeTraceTitle = "Bản ghi sẵn: Kiểm tra 1 câu giao hàng (SPAM-2)";
  activeTraceMode = "recorded-single";
  activeStageIdx = 0;
  const statusEl = byId("trace-status");
  if (statusEl) statusEl.textContent = "Đang xem bản ghi sẵn cho 1 câu đơn lẻ (ReviewInsight và MatchGate ở trạng thái bỏ qua).";
  renderTraceView();
});

byId("trace-run-live")?.addEventListener("click", async () => {
  const btn = byId("trace-run-live");
  const statusEl = byId("trace-status");
  stopPlayback();
  btn.disabled = true;
  if (statusEl) statusEl.textContent = "Đang gọi API trực tiếp trên 12 đánh giá mẫu...";
  try {
    const res = await requestJson("/api/v1/product/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(RECORDED_DEMO.demoProductPayload),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Thực thi trực tiếp: ${RECORDED_DEMO.demoProductPayload.product.name}`;
      activeTraceMode = "live-prod";
      activeStageIdx = 0;
      if (statusEl) {
        statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms (mô hình ${res.versions.guard_model_id} + ${res.versions.insight_model_id}).`;
      }
      renderTraceView();
    } else if (statusEl) {
      statusEl.textContent = "API trả về thành công nhưng không kèm dữ liệu trace.";
    }
  } catch (error) {
    if (statusEl) {
      statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản ghi sẵn.`;
    }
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
    if (statusEl) statusEl.textContent = "Hãy nhập nội dung một câu đánh giá trước khi đo.";
    inputEl?.focus();
    return;
  }
  stopPlayback();
  if (btn) btn.disabled = true;
  if (statusEl) statusEl.textContent = "Đang gọi API trực tiếp cho câu đánh giá vừa nhập...";
  try {
    const res = await requestJson("/api/v1/analyze?include_trace=1", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ review_text: text }),
    });
    if (res?.trace && Array.isArray(res.trace.stages)) {
      activeTrace = res.trace;
      activeTraceTitle = `Thực thi trực tiếp 1 câu (${res.prediction.label})`;
      activeTraceMode = "live-single";
      activeStageIdx = 0;
      if (statusEl) {
        statusEl.textContent = `Hoàn tất chạy trực tiếp trong ${res.trace.total_ms} ms, nhãn ${res.prediction.label} (P(spam) = ${fmtVi(res.prediction.spam_probability * 100)}%).`;
      }
      renderTraceView();
    } else if (statusEl) {
      statusEl.textContent = "API trả về thành công nhưng không kèm dữ liệu trace.";
    }
  } catch (error) {
    if (statusEl) {
      statusEl.textContent = `Không thể chạy API trực tiếp (${errorMessage(error)}). Bạn vẫn có thể xem bản ghi sẵn.`;
    }
  } finally {
    if (btn) btn.disabled = false;
  }
});

// Preserve exact window.opener postMessage protocol
const openerWin = globalThis.window?.opener;
if (openerWin) {
  function receiveTrace(event) {
    if (
      event.origin !== location.origin
      || event.source !== openerWin
      || event.data?.type !== "viettrust-actual-trace"
    ) {
      return;
    }
    window.removeEventListener("message", receiveTrace);
    if (event.data.trace && Array.isArray(event.data.trace.stages)) {
      activeTrace = event.data.trace;
      activeTraceTitle = `Thực thi trực tiếp từ trang trước: ${event.data.title || "VietTrust"}`;
      activeTraceMode = "postmessage";
      activeStageIdx = 0;
      const statusEl = byId("trace-status");
      if (statusEl) statusEl.textContent = "Đã nhận nhật ký thực thi trực tiếp từ lượt phân tích bạn vừa chạy.";
      selectTab("trace", false, true, false);
      renderTraceView();
    }
  }
  window.addEventListener("message", receiveTrace);
  openerWin.postMessage({ type: "viettrust-explore-ready" }, location.origin);
}

/* =========================================================================
   5. TAB 4: ALGORITHM PLAYGROUND (7 INDEPENDENT LABS USING sim-math.mjs)
   ========================================================================= */
function selectLab(labId, animate = true) {
  for (const btn of document.querySelectorAll("[data-lab]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.lab === labId));
  }
  for (const panel of document.querySelectorAll("[data-lab-panel]")) {
    const isMatch = panel.dataset.labPanel === labId;
    panel.hidden = !isMatch;
    if (isMatch && animate) triggerReveal(panel);
  }
}

for (const btn of document.querySelectorAll("[data-lab]")) {
  btn.addEventListener("click", () => selectLab(btn.dataset.lab));
}

// --- LAB 1: Text Normalization (projectLightV2) ---
const NORM_PRESETS = {
  html: "Pin trâu &amp; sạc nhanh &quot;cực đã&quot;, giao th&ecirc;m quà &#33;",
  ws: "   Hàng   rất   tốt!!!\t\nGiao   nhanh   👍👍   ",
  ctrl: "Màn hình\u0007 sáng\u001fđẹp\u0085pin ổn\u0000lắm!",
};

function renderVisibleControlChars(raw) {
  let out = "";
  for (const ch of raw) {
    const code = ch.codePointAt(0);
    if (ch === "\t") out += "[TAB]";
    else if (ch === "\n") out += "[NL]";
    else if (ch === "\r") out += "[CR]";
    else if (code < 32 || (code >= 127 && code <= 159)) {
      out += `[U+${code.toString(16).toUpperCase().padStart(4, "0")}]`;
    } else {
      out += ch;
    }
  }
  return out;
}

function updateNormLab() {
  const input = byId("lab-norm-input");
  const rawLenEl = byId("lab-norm-raw-len");
  const outLenEl = byId("lab-norm-out-len");
  const rawView = byId("lab-norm-raw-view");
  const outView = byId("lab-norm-out-view");
  const flagsEl = byId("lab-norm-flags");
  const takeawayEl = byId("lab-norm-takeaway");
  if (!input || !rawView || !outView) return;

  const raw = input.value;
  const norm = projectLightV2(raw);
  const rawCount = Array.from(raw).length;
  const normCount = Array.from(norm).length;

  if (rawLenEl) rawLenEl.textContent = `${rawCount} ký tự Unicode`;
  if (outLenEl) outLenEl.textContent = `${normCount} ký tự Unicode`;
  rawView.textContent = renderVisibleControlChars(raw) || "(trống)";
  outView.textContent = norm || "(trống sau chuẩn hóa)";

  if (flagsEl) {
    flagsEl.replaceChildren();
    const hadHtml = /&(?:#\d+|#x[0-9a-f]+|[a-z]+);?/i.test(raw);
    const hadCtrl = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F]/.test(raw);
    const hadWsRun = /^\s|\s$|\s{2,}|[\t\n\r\u0085\u00A0]/.test(raw);
    flagsEl.append(
      el("span", hadHtml ? "badge badge-actual" : "badge badge-skipped", hadHtml ? "Đã giải mã thực thể HTML" : "Không có thực thể HTML"),
      el("span", hadWsRun ? "badge badge-actual" : "badge badge-skipped", hadWsRun ? "Đã gom khoảng trắng thừa" : "Khoảng trắng đã gọn"),
      el("span", hadCtrl ? "badge badge-sim" : "badge badge-skipped", hadCtrl ? "Đã loại ký tự điều khiển" : "Không có ký tự điều khiển"),
      el("span", "badge badge-recorded", "Giữ dấu câu, chữ hoa & emoji"),
    );
  }
  if (takeawayEl) {
    const diff = rawCount - normCount;
    takeawayEl.textContent = diff > 0
      ? `Kết luận: project_light_v2 rút gọn ${diff} ký tự nhiễu định dạng mà vẫn giữ nguyên dấu câu và emoji có nghĩa để phục vụ bộ lọc spam.`
      : "Kết luận: Chuỗi đã ở dạng sạch theo chuẩn project_light_v2, sẵn sàng chuyển sang RDRSegmenter tách từ tiếng Việt.";
  }
}

for (const btn of document.querySelectorAll("[data-norm-preset]")) {
  btn.addEventListener("click", () => {
    const key = btn.dataset.normPreset;
    const input = byId("lab-norm-input");
    if (input && Object.hasOwn(NORM_PRESETS, key)) {
      input.value = NORM_PRESETS[key];
      for (const b of document.querySelectorAll("[data-norm-preset]")) {
        b.classList.toggle("is-preset-active", b === btn);
      }
      updateNormLab();
    }
  });
}
byId("lab-norm-input")?.addEventListener("input", updateNormLab);

// --- LAB 2: Temperature Scaling (softmaxWithTemp) ---
let labTempLogits = [1.6, 0.25, 0.55, 0.35];

const LABEL_SHORT_VI = {
  "NO-SPAM": "Bình thường",
  "SPAM-1": "Quảng cáo",
  "SPAM-2": "Giao hàng",
  "SPAM-3": "Rác",
};

const STATE_VI = {
  NO_SPAM_TOP: "Bình thường rõ (NO_SPAM_TOP)",
  MIXED_EVIDENCE: "Chưa rõ ràng (MIXED_EVIDENCE)",
  SPAM_TOP: "Nghiêng về spam (SPAM_TOP)",
};

function renderTempCurveSvg(currentT, currentPno, currentState) {
  const host = byId("lab-temp-curve-host");
  if (!host) return;

  const W = 440;
  const H = 186;
  const padL = 44;
  const padR = 16;
  const padT = 28;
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
    "aria-label": "Đồ thị xác suất Bình thường theo nhiệt độ T và vùng Chưa rõ ràng dưới 50%",
  });

  // Uncertainty zone [0.25, 0.50]
  svg.append(svgEl("rect", {
    x: padL, y: yOf(0.5), width: plotW, height: yOf(0.25) - yOf(0.5), fill: "#FDF3E6",
  }));

  for (const pGrid of [0.25, 0.75, 1.0]) {
    svg.append(svgEl("line", {
      x1: padL, y1: yOf(pGrid), x2: padL + plotW, y2: yOf(pGrid), stroke: "#ECE7DC", "stroke-width": 1,
    }));
  }

  svg.append(svgEl("line", { x1: padL, y1: padT, x2: padL, y2: padT + plotH, stroke: "#B5AD9E", "stroke-width": 1.2 }));
  svg.append(svgEl("line", { x1: padL, y1: padT + plotH, x2: padL + plotW, y2: padT + plotH, stroke: "#B5AD9E", "stroke-width": 1.2 }));

  // Reference lines: T = 1.0 and T = 1.212
  svg.append(svgEl("line", {
    x1: xOf(1.0), y1: padT, x2: xOf(1.0), y2: padT + plotH, stroke: "#D2CBBF", "stroke-width": 1.1, "stroke-dasharray": "3 3",
  }));
  svg.append(svgEl("line", {
    x1: xOf(1.212), y1: padT, x2: xOf(1.212), y2: padT + plotH, stroke: "#0E5A4C", "stroke-width": 1.2, "stroke-dasharray": "2 2",
  }));
  addSvgText(svg, xOf(1.212) + 4, padT + 12, "M4 (1,212)", { mono: true, size: 9.8, weight: 700, fill: "#0E5A4C" });

  // 50% boundary
  svg.append(svgEl("line", {
    x1: padL, y1: yOf(0.5), x2: padL + plotW, y2: yOf(0.5), stroke: "#C2651C", "stroke-width": 1.7, "stroke-dasharray": "5 3",
  }));
  addSvgText(svg, padL + plotW - 4, yOf(0.5) - 6, "Ranh giới Chưa rõ ràng: P(Bình thường) < 50%", {
    display: true, size: 10.5, weight: 700, fill: "#944610", anchor: "end",
  });

  // Curve
  const pts = [];
  for (let i = 0; i <= 54; i += 1) {
    const t = tMin + (i / 54) * (tMax - tMin);
    const pNo = softmaxWithTemp(labTempLogits, t).probs[0];
    pts.push(`${i === 0 ? "M" : "L"} ${xOf(t).toFixed(1)} ${yOf(pNo).toFixed(1)}`);
  }
  svg.append(svgEl("path", {
    d: pts.join(" "), fill: "none", stroke: "#0E5A4C", "stroke-width": 2.4, "stroke-linecap": "round",
  }));

  const cx = xOf(currentT);
  const cy = yOf(currentPno);
  const dotColor = currentState === "MIXED_EVIDENCE" ? "#C2651C" : currentState === "NO_SPAM_TOP" ? "#0E5A4C" : "#B83A4B";
  svg.append(svgEl("line", {
    x1: cx, y1: cy, x2: cx, y2: padT + plotH, stroke: dotColor, "stroke-width": 1.3, "stroke-dasharray": "2 2",
  }));
  svg.append(svgEl("circle", { cx, cy, r: 5.5, fill: dotColor, stroke: "#FFFFFF", "stroke-width": 2 }));

  for (const pTick of [0, 0.5, 1]) {
    addSvgText(svg, padL - 7, yOf(pTick) + 3.5, `${Math.round(pTick * 100)}%`, {
      mono: true, size: 10.5, fill: "#56605D", anchor: "end",
    });
  }
  for (const tTick of [0.5, 1.0, 1.5, 2.0, 2.5]) {
    addSvgText(svg, xOf(tTick), padT + plotH + 17, `T=${fmtVi(tTick, 1)}`, {
      mono: true, size: 10.5, fill: "#56605D", anchor: "middle",
    });
  }

  addSvgText(svg, padL, 15, `Tại T = ${fmtVi(currentT, 3)}: P(Bình thường) = ${fmtVi(currentPno * 100)}%`, {
    display: true, size: 11.8, weight: 700, fill: dotColor,
  });

  host.replaceChildren(svg);
}

function updateTempLab() {
  const slider = byId("lab-temp-range");
  const valEl = byId("lab-temp-val");
  const barsHost = byId("lab-temp-bars");
  const outEl = byId("lab-temp-output");
  if (!slider || !barsHost) return;

  const T = Number(slider.value);
  if (valEl) valEl.textContent = fmtVi(T, 3);
  const raw = softmaxWithTemp(labTempLogits, 1.0);
  const cal = softmaxWithTemp(labTempLogits, T);

  barsHost.replaceChildren();
  LABELS.forEach((lbl, i) => {
    const row = el("div", "sim-bar-row");
    const name = el("span", "sim-bar-label", LABEL_SHORT_VI[lbl] || lbl);
    const prog = document.createElement("progress");
    prog.max = 1;
    prog.value = cal.probs[i];
    prog.dataset.label = lbl;
    prog.setAttribute("aria-label", `${LABEL_SHORT_VI[lbl] || lbl}: ${fmtVi(cal.probs[i] * 100)}%`);
    const pct = el("strong", "num-display sim-bar-pct", `${fmtVi(cal.probs[i] * 100)}%`);
    row.append(name, prog, pct);
    barsHost.append(row);
  });

  renderTempCurveSvg(T, cal.probs[0], cal.decisionState);

  if (outEl) {
    const switched = raw.decisionState !== cal.decisionState;
    outEl.textContent = `Nhãn cao nhất (argmax): ${raw.label} → ${cal.label} (bất biến). `
      + `Tổng P(spam): ${fmtVi(raw.q * 100)}% → ${fmtVi(cal.q * 100)}%. `
      + `Trạng thái: ${STATE_VI[cal.decisionState]}${switched ? " (đã vượt qua biên 50% so với T = 1,000)." : "."}`;
  }
}

function setTempPreset(activeId) {
  for (const id of ["lab-t-borderline", "lab-t-confident"]) {
    byId(id)?.classList.toggle("is-preset-active", id === activeId);
  }
}

byId("lab-temp-range")?.addEventListener("input", updateTempLab);
byId("lab-t-borderline")?.addEventListener("click", () => {
  labTempLogits = [1.6, 0.25, 0.55, 0.35];
  setTempPreset("lab-t-borderline");
  updateTempLab();
});
byId("lab-t-confident")?.addEventListener("click", () => {
  labTempLogits = [3.2, -0.8, -0.4, -1.1];
  setTempPreset("lab-t-confident");
  updateTempLab();
});
byId("lab-t-reset")?.addEventListener("click", () => {
  const s = byId("lab-temp-range");
  if (s) s.value = "1.212";
  updateTempLab();
});

// --- LAB 3: Probability Routing (routeReviewV1 in display_only) ---
const ROUTE_SCENARIOS = {
  product: { pNo: 0.89, spamWeights: [0.03, 0.05, 0.03] },
  mixed: { pNo: 0.46, spamWeights: [0.14, 0.24, 0.16] },
  service: { pNo: 0.12, spamWeights: [0.04, 0.79, 0.05] },
  flagged: { pNo: 0.05, spamWeights: [0.06, 0.03, 0.86] },
};
let activeRouteSpamWeights = ROUTE_SCENARIOS.product.spamWeights;

function computeRouteProbs(pNo) {
  const clamped = Math.max(0.05, Math.min(0.95, Number(pNo) || 0.5));
  const rem = 1 - clamped;
  const sumW = activeRouteSpamWeights.reduce((a, b) => a + b, 0) || 1;
  return [
    clamped,
    rem * (activeRouteSpamWeights[0] / sumW),
    rem * (activeRouteSpamWeights[1] / sumW),
    rem * (activeRouteSpamWeights[2] / sumW),
  ];
}

function updateRouteLab() {
  const slider = byId("lab-route-pno");
  const valEl = byId("lab-route-pno-val");
  const svgHost = byId("lab-route-svg-host");
  const outEl = byId("lab-route-output");
  if (!slider || !svgHost) return;

  const pNo = Number(slider.value);
  if (valEl) valEl.textContent = `${fmtVi(pNo * 100)}%`;
  const probs = computeRouteProbs(pNo);
  const res = routeReviewV1(probs, "MATCH", "display_only");

  const svg = svgEl("svg", {
    viewBox: "0 0 680 250",
    role: "img",
    "aria-label": `Định tuyến routing_v1 đưa đánh giá vào nhánh ${res.bucket}`,
  });
  appendSvgArrowDefs(svg, "rt");

  // Left: live 4-class distribution
  addSvgCard(svg, 12, 16, 224, 218, { accent: "#0E5A4C" });
  addSvgText(svg, 26, 40, "XÁC SUẤT 4 LỚP ĐẦU VÀO", { display: true, size: 10.5, weight: 700, fill: "#56605D", spacing: "0.04em" });
  const barColors = ["#0E5A4C", "#5B3D8A", "#2B5075", "#B83A4B"];
  LABELS.forEach((lbl, idx) => {
    const y = 58 + idx * 42;
    const p = probs[idx];
    addSvgText(svg, 26, y + 10, LABEL_SHORT_VI[lbl], { size: 11.5, weight: res.label === lbl ? 700 : 500, fill: "#181B1A" });
    addSvgText(svg, 222, y + 10, `${fmtVi(p * 100)}%`, { mono: true, size: 11.5, weight: 700, fill: barColors[idx], anchor: "end" });
    svg.append(svgEl("rect", { x: 26, y: y + 16, width: 196, height: 9, rx: 4.5, fill: "#EFEBE1" }));
    if (p > 0) {
      svg.append(svgEl("rect", { x: 26, y: y + 16, width: 196 * p, height: 9, rx: 4.5, fill: barColors[idx] }));
    }
  });

  // Center gate
  svg.append(svgEl("line", { x1: 236, y1: 125, x2: 266, y2: 125, stroke: "#0E5A4C", "stroke-width": 2, "marker-end": "url(#rt-arr-brand)" }));
  addSvgCard(svg, 272, 86, 118, 78, { fill: "#FBF9F5", stroke: "#0E5A4C", strokeWidth: 1.7 });
  addSvgText(svg, 331, 114, "routing_v1", { mono: true, size: 12.5, weight: 700, fill: "#0E5A4C", anchor: "middle" });
  addSvgText(svg, 331, 134, `q = ${fmtVi(res.q * 100)}%`, { mono: true, size: 11.5, fill: "#363E3C", anchor: "middle" });
  addSvgText(svg, 331, 152, res.decisionState, { mono: true, size: 9.8, weight: 700, fill: "#56605D", anchor: "middle" });

  // Right 4 lanes
  const lanes = [
    { id: "product", y: 14, label: "Sản phẩm (product)", desc: "Đi tiếp sang I2 & MatchGate", stroke: "#0E5A4C", fill: "#E6F3EF", text: "#0E5A4C", arr: "brand" },
    { id: "uncertain", y: 72, label: "Chưa rõ ràng (uncertain)", desc: "NO-SPAM đầu, tổng spam > 50%", stroke: "#C2651C", fill: "#FDF3E6", text: "#944610", arr: "warn" },
    { id: "service", y: 130, label: "Dịch vụ & người bán (service)", desc: "Tách riêng mục Dịch vụ (SPAM-2)", stroke: "#2B5075", fill: "#EBF2F8", text: "#2B5075", arr: "service" },
    { id: "flagged", y: 188, label: "Cần thận trọng (flagged)", desc: "Dừng sớm (SPAM-1 / SPAM-3)", stroke: "#B83A4B", fill: "#FBECEF", text: "#9B2C3B", arr: "flag" },
  ];
  for (const lane of lanes) {
    const active = res.bucket === lane.id;
    const midY = lane.y + 24;
    svg.append(svgEl("path", {
      d: `M 390 125 C 412 125, 408 ${midY}, 426 ${midY}`,
      fill: "none",
      stroke: active ? lane.stroke : "#CFC8BA",
      "stroke-width": active ? 2.5 : 1.3,
      "stroke-dasharray": active ? undefined : "4 3",
      class: active ? "flow-animated" : undefined,
      "marker-end": active ? `url(#rt-arr-${lane.arr})` : "url(#rt-arr-muted)",
    }));
    addSvgCard(svg, 432, lane.y, 236, 48, {
      rx: 9,
      fill: active ? lane.fill : "#FFFFFF",
      stroke: active ? lane.stroke : "#E2DCD0",
      strokeWidth: active ? 2.1 : 1.1,
    });
    addSvgText(svg, 444, lane.y + 21, lane.label, { display: true, size: 12, weight: 700, fill: active ? lane.text : "#56605D" });
    addSvgText(svg, 444, lane.y + 39, lane.desc, { size: 10.6, fill: active ? "#181B1A" : "#646E6B" });
  }

  svgHost.replaceChildren(svg);

  if (outEl) {
    const explain = res.bucket === "product"
      ? "Đi tiếp sang trích khía cạnh I2 và gắn cờ MatchGate cho báo cáo sản phẩm."
      : res.bucket === "uncertain"
        ? "Dừng sớm ở nhóm Chưa rõ ràng vì tổng xác suất 3 lớp spam lớn hơn 50%."
        : res.bucket === "service"
          ? "Tách riêng sang mục Dịch vụ và người bán, không trộn vào điểm mạnh sản phẩm."
          : "Dừng sớm ở nhóm Cần thận trọng, không chạy trích khía cạnh sản phẩm.";
    outEl.textContent = `Nhãn đứng đầu: ${res.label} (${STATE_VI[res.decisionState]}). Tổng P(spam) = ${fmtVi(res.q * 100)}%. Nhánh đích: ${res.bucket}. ${explain}`;
  }
}

for (const btn of document.querySelectorAll("[data-route-preset]")) {
  btn.addEventListener("click", () => {
    const sc = ROUTE_SCENARIOS[btn.dataset.routePreset];
    if (!sc) return;
    activeRouteSpamWeights = sc.spamWeights;
    const slider = byId("lab-route-pno");
    if (slider) slider.value = String(sc.pNo);
    for (const b of document.querySelectorAll("[data-route-preset]")) {
      b.classList.toggle("is-preset-active", b === btn);
    }
    updateRouteLab();
  });
}
byId("lab-route-pno")?.addEventListener("input", updateRouteLab);

// --- LAB 4: MatchGate (routeReviewV1 comparing display_only vs active) ---
let labMgStatus = "MISMATCH";
let labMgMode = "display_only";

function updateMatchGateLab() {
  const svgHost = byId("lab-mg-svg-host");
  const outEl = byId("lab-mg-output");
  if (!svgHost) return;

  for (const btn of document.querySelectorAll("[data-mg-status]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.mgStatus === labMgStatus));
  }
  for (const btn of document.querySelectorAll("[data-mg-mode]")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.mgMode === labMgMode));
  }

  // Review #10 real probabilities from M4: NO-SPAM = 97.7%
  const probs = [0.977, 0.008, 0.009, 0.006];
  const res = routeReviewV1(probs, labMgStatus, labMgMode);
  const isolated = res.bucket === "context_mismatch";

  const svg = svgEl("svg", {
    viewBox: "0 0 680 218",
    role: "img",
    "aria-label": `Kết quả MatchGate trạng thái ${labMgStatus} ở chế độ ${labMgMode}`,
  });
  appendSvgArrowDefs(svg, "mg");

  // Left: ReviewGuard locked label
  addSvgCard(svg, 14, 24, 194, 168, { accent: "#0E5A4C" });
  addSvgText(svg, 28, 50, "1. BỘ LỌC SPAM (M4)", { display: true, size: 10.5, weight: 700, fill: "#0E5A4C", spacing: "0.04em" });
  addSvgText(svg, 28, 76, "Nhãn dự đoán:", { size: 11.5, fill: "#56605D" });
  svg.append(svgEl("rect", { x: 28, y: 86, width: 132, height: 28, rx: 14, fill: "#E6F3EF", stroke: "#0E5A4C" }));
  addSvgText(svg, 94, 105, `${res.label} (97,7%)`, { display: true, size: 12, weight: 700, fill: "#0E5A4C", anchor: "middle" });
  addSvgText(svg, 28, 138, "Bất biến: MatchGate", { size: 11.5, weight: 700, fill: "#181B1A" });
  addSvgText(svg, 28, 156, "không bao giờ đổi nhãn", { size: 11.5, fill: "#363E3C" });
  addSvgText(svg, 28, 174, "spam thành SPAM-1/2/3.", { size: 11.5, fill: "#363E3C" });

  // Center: MatchGate evaluation
  svg.append(svgEl("line", { x1: 208, y1: 108, x2: 236, y2: 108, stroke: "#5B3D8A", "stroke-width": 2, "marker-end": "url(#mg-arr-plum)" }));
  addSvgCard(svg, 242, 24, 198, 168, { accent: "#5B3D8A", fill: "#FAF8FD", stroke: "#CFC2E8" });
  addSvgText(svg, 256, 50, "2. MATCHGATE", { display: true, size: 10.5, weight: 700, fill: "#5B3D8A", spacing: "0.04em" });
  addSvgText(svg, 256, 74, "Mục tiêu: điện thoại", { size: 11.8, weight: 600, fill: "#181B1A" });
  addSvgText(svg, 256, 94, "Trạng thái đối chiếu:", { size: 11.2, fill: "#56605D" });

  const stTone = labMgStatus === "MISMATCH"
    ? { bg: "#FDF3E6", br: "#C2651C", tx: "#944610" }
    : labMgStatus === "MATCH"
      ? { bg: "#E6F3EF", br: "#0E5A4C", tx: "#0E5A4C" }
      : { bg: "#EFEBE1", br: "#9E9789", tx: "#56605D" };
  svg.append(svgEl("rect", { x: 256, y: 102, width: 168, height: 28, rx: 8, fill: stTone.bg, stroke: stTone.br }));
  addSvgText(svg, 340, 121, labMgStatus, { mono: true, size: 12.2, weight: 700, fill: stTone.tx, anchor: "middle" });
  addSvgText(svg, 256, 154, "Chế độ áp dụng:", { size: 11.2, fill: "#56605D" });
  addSvgText(svg, 256, 174, labMgMode === "display_only" ? "display_only (triển khai)" : "active (thử nghiệm)", {
    mono: true, size: 11.5, weight: 700, fill: "#5B3D8A",
  });

  // Right: Final bucket
  svg.append(svgEl("line", {
    x1: 440, y1: 108, x2: 468, y2: 108,
    stroke: isolated ? "#5B3D8A" : "#0E5A4C",
    "stroke-width": 2.2,
    "marker-end": isolated ? "url(#mg-arr-plum)" : "url(#mg-arr-brand)",
  }));
  addSvgCard(svg, 474, 24, 192, 168, {
    fill: isolated ? "#F3EFFA" : "#E6F3EF",
    stroke: isolated ? "#5B3D8A" : "#0E5A4C",
    strokeWidth: 2,
  });
  addSvgText(svg, 488, 50, "3. NHÓM ĐÍCH CUỐI", { display: true, size: 10.5, weight: 700, fill: isolated ? "#5B3D8A" : "#0E5A4C", spacing: "0.04em" });
  addSvgText(svg, 488, 80, isolated ? "context_mismatch" : "product (Sản phẩm)", {
    display: true, size: 14, weight: 700, fill: "#181B1A",
  });
  if (isolated) {
    addSvgText(svg, 488, 108, "Tách khỏi bằng chứng SP", { size: 11.5, weight: 600, fill: "#5B3D8A" });
    addSvgText(svg, 488, 128, "sang nhóm Nghi sai SP", { size: 11.5, fill: "#363E3C" });
    addSvgText(svg, 488, 148, "(chỉ bật ở chế độ active).", { size: 11.2, fill: "#56605D" });
  } else if (labMgStatus === "MISMATCH") {
    addSvgText(svg, 488, 108, "Giữ ở nhánh Sản phẩm", { size: 11.5, weight: 600, fill: "#0E5A4C" });
    svg.append(svgEl("rect", { x: 488, y: 120, width: 162, height: 24, rx: 12, fill: "#FDF3E6", stroke: "#C2651C" }));
    addSvgText(svg, 569, 136, "Gắn cờ: Nghi sai SP", { display: true, size: 11, weight: 700, fill: "#944610", anchor: "middle" });
    addSvgText(svg, 488, 166, "Không xóa bình luận.", { size: 11.2, fill: "#363E3C" });
  } else {
    addSvgText(svg, 488, 108, "Giữ ở nhánh Sản phẩm", { size: 11.5, weight: 600, fill: "#0E5A4C" });
    addSvgText(svg, 488, 128, labMgStatus === "MATCH" ? "Khớp loại SP mục tiêu" : "Chưa đủ tín hiệu loại SP", { size: 11.5, fill: "#363E3C" });
    addSvgText(svg, 488, 148, "Không phát sinh cờ sai SP.", { size: 11.2, fill: "#56605D" });
  }

  svgHost.replaceChildren(svg);

  if (outEl) {
    outEl.textContent = isolated
      ? `Nhãn spam giữ nguyên: ${res.label}. Ở chế độ thử nghiệm active kết hợp trạng thái MISMATCH, câu đánh giá chuyển sang nhóm context_mismatch thay vì tổng hợp vào điểm mạnh sản phẩm.`
      : labMgStatus === "MISMATCH"
        ? `Nhãn spam giữ nguyên: ${res.label}. Ở chế độ triển khai display_only, câu đánh giá vẫn ở nhóm product và chỉ gắn cờ cảnh báo tham khảo «Nghi sai sản phẩm».`
        : `Nhãn spam giữ nguyên: ${res.label}. Trạng thái ${labMgStatus} giữ đánh giá ở nhóm product bình thường trong cả hai chế độ.`;
  }
}

for (const btn of document.querySelectorAll("[data-mg-status]")) {
  btn.addEventListener("click", () => {
    labMgStatus = btn.dataset.mgStatus;
    updateMatchGateLab();
  });
}
for (const btn of document.querySelectorAll("[data-mg-mode]")) {
  btn.addEventListener("click", () => {
    labMgMode = btn.dataset.mgMode;
    updateMatchGateLab();
  });
}

// --- LAB 5: Consensus Threshold (m_min = 2, evaluateClaimSupport) ---
function updateConsensusLab() {
  const posEl = byId("lab-pos-count");
  const negEl = byId("lab-neg-count");
  const posVal = byId("lab-pos-val");
  const negVal = byId("lab-neg-val");
  const svgHost = byId("lab-agg-svg-host");
  const badgesEl = byId("lab-agg-badges");
  const tplEl = byId("lab-agg-template");
  if (!posEl || !negEl || !svgHost) return;

  const pos = Number(posEl.value);
  const neg = Number(negEl.value);
  if (posVal) posVal.textContent = String(pos);
  if (negVal) negVal.textContent = String(neg);

  const mMin = 2;
  const agg = evaluateClaimSupport(pos, neg, mMin);

  const W = 560;
  const H = 148;
  const padL = 78;
  const padR = 64;
  const padT = 30;
  const plotW = W - padL - padR;
  const maxVal = 10;
  const xOf = (v) => padL + (Math.max(0, Math.min(maxVal, v)) / maxVal) * plotW;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": `Biểu đồ ngưỡng đồng thuận m_min bằng 2 với ${pos} lượt khen và ${neg} lượt chê`,
  });

  // Below-threshold shaded area
  svg.append(svgEl("rect", {
    x: xOf(0), y: padT, width: xOf(mMin) - xOf(0), height: 82, fill: "#EFEBE1", opacity: 0.78,
  }));

  for (const tick of [0, 2, 4, 6, 8, 10]) {
    const tx = xOf(tick);
    svg.append(svgEl("line", {
      x1: tx, y1: padT, x2: tx, y2: padT + 82,
      stroke: tick === mMin ? "#C2651C" : "#E2DCD0",
      "stroke-width": tick === mMin ? 2 : 1,
      "stroke-dasharray": tick === mMin ? "4 3" : undefined,
    }));
    addSvgText(svg, tx, padT + 98, String(tick), {
      mono: true, size: 11, weight: tick === mMin ? 700 : 500, fill: tick === mMin ? "#944610" : "#56605D", anchor: "middle",
    });
  }
  addSvgText(svg, xOf(mMin) + 6, 19, "Ngưỡng đồng thuận tối thiểu m_min = 2", {
    display: true, size: 11.5, weight: 700, fill: "#944610",
  });

  const rows = [
    { label: "Khen Pin", val: pos, y: padT + 14, color: "#0E5A4C" },
    { label: "Chê Pin", val: neg, y: padT + 50, color: "#B83A4B" },
  ];
  for (const r of rows) {
    const ok = r.val >= mMin;
    const fillW = xOf(r.val) - xOf(0);
    addSvgText(svg, padL - 10, r.y + 15, r.label, {
      display: true, size: 12, weight: 700, fill: ok ? r.color : "#56605D", anchor: "end",
    });
    svg.append(svgEl("rect", { x: xOf(0), y: r.y, width: plotW, height: 22, rx: 5, fill: "#FBF9F5", stroke: "#E2DCD0" }));
    // Strictly proportional width, ZERO artificial minimum floor!
    if (fillW > 0) {
      svg.append(svgEl("rect", { x: xOf(0), y: r.y, width: fillW, height: 22, rx: 5, fill: ok ? r.color : "#A8A194" }));
    }
    addSvgText(svg, xOf(maxVal) + 10, r.y + 15, `${r.val}/${mMin}`, {
      mono: true, size: 11.8, weight: 700, fill: ok ? r.color : "#56605D",
    });
  }
  svgHost.replaceChildren(svg);

  if (badgesEl) {
    badgesEl.replaceChildren(
      el("span", agg.strengths ? "badge badge-actual" : "badge badge-skipped", agg.strengths ? "Điểm mạnh: Đạt" : "Điểm mạnh: Chưa đủ (< 2)"),
      el("span", agg.weaknesses ? "badge badge-warn" : "badge badge-skipped", agg.weaknesses ? "Điểm yếu: Đạt" : "Điểm yếu: Chưa đủ (< 2)"),
    );
    if (agg.mixed) badgesEl.append(el("span", "badge badge-sim", "Ý kiến trái chiều"));
    if (agg.lowSupport) badgesEl.append(el("span", "badge badge-recorded", "Ít dữ liệu (< 5 đánh giá)"));
  }

  if (tplEl) {
    const claims = [];
    if (agg.strengths) claims.push(`Điểm mạnh: «Pin: ${pos}/${agg.total} đánh giá có nhận xét tích cực»`);
    if (agg.weaknesses) claims.push(`Điểm yếu: «Pin: ${neg}/${agg.total} đánh giá có nhận xét tiêu cực»`);
    tplEl.textContent = claims.length > 0
      ? claims.join(" | ")
      : "Chưa đủ ngưỡng tối thiểu 2 đánh giá đồng thuận để tạo Điểm mạnh hoặc Điểm yếu (khía cạnh chỉ hiển thị số liệu trong bảng tổng quan).";
  }
}

for (const id of ["lab-pos-count", "lab-neg-count"]) {
  byId(id)?.addEventListener("input", updateConsensusLab);
}

// --- LAB 6: 5-gram Copy Containment (M5 Research Only, copyContainment5Gram) ---
const NGRAM_PRESETS = {
  copy: {
    review: "Điện thoại màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP.",
    desc: "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS.",
  },
  organic: {
    review: "Pin trâu dùng cả ngày không hết, cầm đầm tay và màn hình ngoài nắng vẫn rất dễ nhìn.",
    desc: "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS.",
  },
  emoji: {
    review: "😀😀😀😀",
    desc: "😀😀😀😀",
  },
};

function updateNgramLab() {
  const revEl = byId("lab-ngram-review");
  const descEl = byId("lab-ngram-desc");
  const pctEl = byId("lab-ngram-pct");
  const barEl = byId("lab-ngram-bar");
  const svgHost = byId("lab-ngram-svg-host");
  const outEl = byId("lab-ngram-output");
  if (!revEl || !descEl || !svgHost) return;

  const score = copyContainment5Gram(revEl.value, descEl.value, 5);
  const normRev = projectLightV2(revEl.value);
  const codePointLen = Array.from(normRev).length;

  if (pctEl) pctEl.textContent = `${fmtVi(score * 100)}%`;
  if (barEl) barEl.value = score;

  // Comparison bar SVG against ViSpamReviews reference means (NO-SPAM 9.2%, SPAM-1 24.8%)
  const W = 560;
  const H = 122;
  const padL = 134;
  const padR = 54;
  const padT = 18;
  const plotW = W - padL - padR;
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": `Độ trùng lặp 5-gram hiện tại ${fmtVi(score * 100)}% so với mức trung bình NO-SPAM 9,2% và SPAM-1 24,8%`,
  });

  const rows = [
    { label: "Câu bạn đang thử", val: score, y: padT, color: "#C2651C", bold: true },
    { label: "TB SPAM-1 (dữ liệu)", val: 0.248, y: padT + 34, color: "#5B3D8A", bold: false },
    { label: "TB NO-SPAM (dữ liệu)", val: 0.092, y: padT + 68, color: "#0E5A4C", bold: false },
  ];
  for (const r of rows) {
    addSvgText(svg, padL - 10, r.y + 15, r.label, {
      display: r.bold, size: 11.5, weight: r.bold ? 700 : 500, fill: r.bold ? "#181B1A" : "#56605D", anchor: "end",
    });
    svg.append(svgEl("rect", { x: padL, y: r.y, width: plotW, height: 20, rx: 5, fill: "#EFEBE1" }));
    if (r.val > 0) {
      svg.append(svgEl("rect", { x: padL, y: r.y, width: plotW * Math.min(1, r.val), height: 20, rx: 5, fill: r.color }));
    }
    addSvgText(svg, padL + plotW + 8, r.y + 15, `${fmtVi(r.val * 100)}%`, {
      mono: true, size: 11.2, weight: 700, fill: r.color,
    });
  }
  svgHost.replaceChildren(svg);

  if (outEl) {
    outEl.textContent = codePointLen < 5
      ? `Đánh giá sau chuẩn hóa chỉ có ${codePointLen} ký tự Unicode (< 5 ký tự nên không tạo được 5-gram nào, tỷ lệ bằng 0,0%). Thử thêm 1 emoji nữa để đạt 5 ký tự Unicode.`
      : `Đánh giá có ${codePointLen} ký tự Unicode sau chuẩn hóa; độ phủ 5-gram trùng với mô tả sản phẩm đạt ${fmtVi(score * 100)}%.`;
  }
}

for (const btn of document.querySelectorAll("[data-ngram-preset]")) {
  btn.addEventListener("click", () => {
    const p = NGRAM_PRESETS[btn.dataset.ngramPreset];
    if (!p) return;
    const revEl = byId("lab-ngram-review");
    const descEl = byId("lab-ngram-desc");
    if (revEl) revEl.value = p.review;
    if (descEl) descEl.value = p.desc;
    for (const b of document.querySelectorAll("[data-ngram-preset]")) {
      b.classList.toggle("is-preset-active", b === btn);
    }
    updateNgramLab();
  });
}
byId("lab-ngram-review")?.addEventListener("input", updateNgramLab);
byId("lab-ngram-desc")?.addEventListener("input", updateNgramLab);

// --- LAB 7: Description Window Selection K=4 (M5 Research Only, selectDescriptionWindows) ---
function updateWindowsLab() {
  const jEl = byId("lab-win-j");
  const jVal = byId("lab-win-j-val");
  const svgHost = byId("lab-win-svg-host");
  const outEl = byId("lab-win-output");
  if (!jEl || !svgHost) return;

  const J = Number(jEl.value);
  if (jVal) jVal.textContent = String(J);
  const selected = selectDescriptionWindows(J, 4);
  const selSet = new Set(selected);
  const coverage = Math.min(J, 4) / J;

  const W = 600;
  const H = 116;
  const pad = 12;
  const gap = 6;
  const boxW = (W - pad * 2 - (J - 1) * gap) / J;
  const svg = svgEl("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    "aria-label": `Chọn ${selected.length} trên ${J} cửa sổ mô tả: [${selected.join(", ")}]`,
  });

  for (let i = 0; i < J; i += 1) {
    const x = pad + i * (boxW + gap);
    const isSel = selSet.has(i);
    svg.append(svgEl("rect", {
      x, y: 14, width: boxW, height: 48, rx: 8,
      fill: isSel ? "#5B3D8A" : "#EFEBE1",
      stroke: isSel ? "#442B6B" : "#C9C0B0",
      "stroke-width": isSel ? 1.6 : 1,
      "stroke-dasharray": isSel ? undefined : "3 2",
    }));
    addSvgText(svg, x + boxW / 2, 43, `W${i}`, {
      mono: true, size: J > 9 ? 11 : 12.5, weight: 700, fill: isSel ? "#FFFFFF" : "#56605D", anchor: "middle",
    });
    if (isSel) {
      addSvgText(svg, x + boxW / 2, 77, "Chọn", {
        display: true, size: 10.5, weight: 700, fill: "#5B3D8A", anchor: "middle",
      });
    }
  }

  // Coverage bar (strictly proportional, zero artificial floor)
  const covTrackW = W - pad * 2;
  svg.append(svgEl("rect", { x: pad, y: 92, width: covTrackW, height: 10, rx: 5, fill: "#EFEBE1" }));
  svg.append(svgEl("rect", { x: pad, y: 92, width: covTrackW * coverage, height: 10, rx: 5, fill: "#5B3D8A" }));

  svgHost.replaceChildren(svg);

  if (outEl) {
    outEl.textContent = `Tổng số đoạn J = ${J} (tối đa K = 4): các chỉ số được chọn là [${selected.join(", ")}], bao phủ ${fmtVi(coverage * 100)}% tổng số đoạn mô tả.`;
  }
}

byId("lab-win-j")?.addEventListener("input", updateWindowsLab);

/* =========================================================================
   6. TAB 5: TWO TYPES OF EXPLANATIONS (INTERACTIVE WORD OCCLUSION DEMO)
   ========================================================================= */
const EXPLAIN_TOKENS = [
  { id: "screen", text: "Màn hình", maskedP: 0.896, delta: 0.028, note: "Che cụm «Màn hình» làm xác suất Bình thường giảm nhẹ vì mất tín hiệu nhắc tới bộ phận sản phẩm." },
  { id: "bright", text: "sáng đẹp", maskedP: 0.888, delta: 0.036, note: "Che cụm «sáng đẹp» làm xác suất Bình thường giảm vì mất nhận xét trải nghiệm chất lượng hiển thị." },
  { id: "battery", text: "pin", maskedP: 0.881, delta: 0.043, note: "Che từ «pin» làm giảm mạnh nhất xác suất Bình thường trong câu minh họa này." },
  { id: "allday", text: "dùng cả ngày", maskedP: 0.886, delta: 0.038, note: "Che cụm «dùng cả ngày» làm mất mô tả thời lượng sử dụng thực tế của người mua." },
  { id: "shop", text: "shop", maskedP: 0.946, delta: -0.022, note: "Che từ «shop» làm xác suất Bình thường tăng nhẹ vì giảm tín hiệu nghiêng về nhánh giao hàng/người bán (SPAM-2)." },
  { id: "delivery", text: "giao hàng", maskedP: 0.956, delta: -0.032, note: "Che cụm «giao hàng» làm xác suất Bình thường tăng mạnh nhất vì bớt đi cụm từ đặc trưng của lớp SPAM-2." },
  { id: "slow", text: "hơi chậm", maskedP: 0.935, delta: -0.011, note: "Che cụm «hơi chậm» làm xác suất Bình thường tăng rất nhẹ do cụm này thường đi cùng nhận xét vận chuyển." },
];
const EXPLAIN_BASE_P = 0.924;
let selectedExplainWordId = "delivery";

function renderExplainDemo(opts = {}) {
  const pillsHost = byId("explain-word-pills");
  const maskedEl = byId("explain-masked-sentence");
  const readoutHost = byId("explain-delta-readout");
  if (!pillsHost || !maskedEl || !readoutHost) return;

  pillsHost.replaceChildren();
  for (const tok of EXPLAIN_TOKENS) {
    const isSel = tok.id === selectedExplainWordId;
    const btn = el("button", `explain-word-pill${isSel ? " is-masked" : ""}`, tok.text);
    btn.type = "button";
    btn.dataset.explainWord = tok.id;
    btn.setAttribute("aria-pressed", String(isSel));
    btn.addEventListener("click", () => {
      selectedExplainWordId = tok.id;
      renderExplainDemo({ focusSelected: true });
    });
    pillsHost.append(btn);
  }
  if (opts.focusSelected) {
    pillsHost.querySelector(`[data-explain-word="${selectedExplainWordId}"]`)?.focus();
  }

  const cur = EXPLAIN_TOKENS.find((t) => t.id === selectedExplainWordId) || EXPLAIN_TOKENS[0];

  // Rebuild masked sentence safely via DOM nodes and textContent
  maskedEl.replaceChildren();
  const segments = [
    { id: "screen", t: "Màn hình", after: " " },
    { id: "bright", t: "sáng đẹp", after: ", " },
    { id: "battery", t: "pin", after: " " },
    { id: "allday", t: "dùng cả ngày", after: ", nhưng " },
    { id: "shop", t: "shop", after: " " },
    { id: "delivery", t: "giao hàng", after: " " },
    { id: "slow", t: "hơi chậm", after: "." },
  ];
  maskedEl.append("«");
  for (const seg of segments) {
    if (seg.id === cur.id) {
      maskedEl.append(el("span", "explain-mask-chip mono", "<mask>"));
    } else {
      maskedEl.append(seg.t);
    }
    maskedEl.append(seg.after);
  }
  maskedEl.append("»");

  const deltaSign = cur.delta >= 0 ? "+" : "-";
  const deltaPp = `${deltaSign}${fmtVi(Math.abs(cur.delta) * 100)} điểm %`;
  const deltaTone = cur.delta >= 0 ? "explain-delta-val--pos" : "explain-delta-val--neg";

  readoutHost.replaceChildren();
  const cells = [
    { label: "P(NO-SPAM) câu gốc (T = 1,212)", value: `${fmtVi(EXPLAIN_BASE_P * 100)}%`, cls: "" },
    { label: `P(NO-SPAM) khi che «${cur.text}»`, value: `${fmtVi(cur.maskedP * 100)}%`, cls: "" },
    { label: "Độ nhạy cục bộ Δp = P_gốc - P_che", value: deltaPp, cls: deltaTone },
  ];
  for (const c of cells) {
    const box = el("div", "explain-delta-cell");
    box.append(
      el("span", "explain-delta-label", c.label),
      el("strong", `explain-delta-val num-display ${c.cls}`.trim(), c.value),
    );
    readoutHost.append(box);
  }
  readoutHost.append(el("p", "explain-delta-note", cur.note));
}

/* =========================================================================
   7. INITIAL BOOTSTRAP
   ========================================================================= */
const initialHash = globalThis.location?.hash?.replace(/^#/, "") || "";
selectTab(TABS.includes(initialHash) ? initialHash : "journey", false, false, false);

renderJourney();
renderArchLens();
renderTraceView();
selectLab("norm", false);
updateNormLab();
updateTempLab();
updateRouteLab();
updateMatchGateLab();
updateConsensusLab();
updateNgramLab();
updateWindowsLab();
renderExplainDemo();
