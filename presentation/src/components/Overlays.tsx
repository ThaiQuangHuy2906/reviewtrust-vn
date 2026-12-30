import { useMemo, useState } from "react";
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Grid,
  HelpCircle,
  Maximize2,
  MessageSquareText,
  Monitor,
  Play,
  RotateCcw,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { DEFENSE_QA, type DefenseQaItem } from "../data/defenseQa";
import { LIVE_DEMO_5MIN_STEPS, RELEASE3_DEPLOYED as R3 } from "../data/release3";
import { APPENDICES, MAIN_SLIDES, type SlideMeta } from "../data/slidesMeta";
import { MathTex } from "./MathTex";

export interface ControlDockProps {
  pinned: boolean;
  canPrev: boolean;
  canNext: boolean;
  isAppendix: boolean;
  hasReturnStack: boolean;
  notesOpen: boolean;
  onPrev: () => void;
  onNext: () => void;
  onReplayStep: () => void;
  onReturnFromAppendix: () => void;
  onOpenOverview: () => void;
  onOpenDefense: () => void;
  onOpenDemo: () => void;
  onToggleNotes: () => void;
  onOpenPresenter: () => void;
  onToggleFullscreen: () => void;
  onOpenShortcuts: () => void;
}

export function ControlDock(props: ControlDockProps) {
  return (
    <div className="dock-hotspot">
      <div className={`control-dock${props.pinned ? " is-pinned" : ""}`} role="toolbar" aria-label="Điều khiển trình chiếu">
        <button type="button" className="dock-btn" onClick={props.onPrev} disabled={!props.canPrev} title="Lùi (←)">
          <ChevronLeft size={16} />
        </button>
        <button type="button" className="dock-btn" onClick={props.onNext} disabled={!props.canNext} title="Tiến (→ / Space)">
          <ChevronRight size={16} />
        </button>
        <button type="button" className="dock-btn" onClick={props.onReplayStep} title="Chạy lại hiệu ứng bước hiện tại (R)">
          <RotateCcw size={14} />
        </button>
        {props.isAppendix && props.hasReturnStack && (
          <>
            <span className="dock-sep" />
            <button type="button" className="dock-btn is-active" onClick={props.onReturnFromAppendix} title="Quay về slide chính (Backspace)">
              ← Về slide chính
            </button>
          </>
        )}
        <span className="dock-sep" />
        <button type="button" className="dock-btn" onClick={props.onOpenOverview} title={`Tổng quan ${MAIN_SLIDES.length} slide & ${APPENDICES.length} phụ lục (O)`}>
          <Grid size={15} /> Tổng quan
        </button>
        <button type="button" className="dock-btn" onClick={props.onOpenDefense} title="Cổng phản biện Q&A (V)">
          <ShieldAlert size={15} /> Q&amp;A
        </button>
        <button type="button" className="dock-btn" onClick={props.onOpenDemo} title="Kịch bản Demo trực tiếp (L)">
          <Play size={15} /> Demo
        </button>
        <button type="button" className={`dock-btn${props.notesOpen ? " is-active" : ""}`} onClick={props.onToggleNotes} title="Ghi chú thuyết trình (N)">
          <MessageSquareText size={15} />
        </button>
        <span className="dock-sep" />
        <button type="button" className="dock-btn" onClick={props.onOpenPresenter} title="Mở Presenter Console (P)">
          <Monitor size={15} /> Presenter
        </button>
        <button type="button" className="dock-btn" onClick={props.onToggleFullscreen} title="Toàn màn hình (F)">
          <Maximize2 size={15} />
        </button>
        <button type="button" className="dock-btn" onClick={props.onOpenShortcuts} title="Phím tắt (?)">
          <HelpCircle size={15} />
        </button>
      </div>
    </div>
  );
}

export function SpeakerNotesDrawer({
  slideMeta,
  appendixDefend,
  onClose,
}: {
  slideMeta?: SlideMeta;
  appendixDefend?: { code: string; title: string; defendsQuestion: string; evidenceRef: string };
  onClose: () => void;
}) {
  return (
    <aside className="notes-drawer" role="region" aria-label="Ghi chú người trình bày">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span className="pill pill-blue" style={{ fontSize: 12 }}>
            {slideMeta ? `SLIDE ${slideMeta.badge} (${slideMeta.speaker}, ~${slideMeta.durationSec}s)` : `PHỤ LỤC ${appendixDefend?.code}`}
          </span>
          <span style={{ fontSize: 13.5, color: "#94a3b8" }}>
            {slideMeta ? slideMeta.evidenceRef : appendixDefend?.evidenceRef}
          </span>
        </div>
        <button type="button" className="dock-btn" onClick={onClose} aria-label="Đóng ghi chú">
          <X size={16} />
        </button>
      </div>
      {slideMeta ? (
        <div style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr", gap: 18, alignItems: "start" }}>
          <div>
            <div style={{ fontSize: 11.5, fontWeight: 800, color: "#60a5fa", textTransform: "uppercase", marginBottom: 4 }}>
              Lớp A: Kịch bản nói ({slideMeta.speaker}, ~{slideMeta.durationSec}s)
            </div>
            <p style={{ margin: "0 0 6px", fontSize: 15, lineHeight: 1.52, color: "#f8fafc" }}>{slideMeta.deliveryScript}</p>
            <div style={{ fontSize: 13, color: "#6ee7b7" }}>
              <strong>Chuyển tiếp:</strong> {slideMeta.transitionCue}
            </div>
          </div>
          <div style={{ borderLeft: "1px solid #334155", paddingLeft: 14 }}>
            <div style={{ fontSize: 11.5, fontWeight: 800, color: "#cbd5e1", textTransform: "uppercase", marginBottom: 4 }}>
              Lớp B: Tra cứu nhanh &amp; Rút gọn
            </div>
            <div style={{ fontSize: 12.8, lineHeight: 1.46, color: "#cbd5e1", whiteSpace: "pre-line", maxHeight: 118, overflowY: "auto" }}>
              {slideMeta.presenterReference}
            </div>
            <div style={{ fontSize: 12.5, color: "#fde68a", marginTop: 6 }}>
              <strong>Rút gọn:</strong> {slideMeta.shortPathCue}
            </div>
          </div>
        </div>
      ) : (
        <p style={{ margin: 0, fontSize: 15.5, lineHeight: 1.55, color: "#f8fafc" }}>
          <strong>Phản biện trực tiếp câu hỏi:</strong> {appendixDefend?.defendsQuestion}
        </p>
      )}
    </aside>
  );
}

export function OverviewModal({
  currentId,
  onSelect,
  onClose,
}: {
  currentId: string;
  onSelect: (id: string, step?: number) => void;
  onClose: () => void;
}) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Tổng quan bộ slide">
        <div className="modal-header">
          <h2><Grid size={20} color="#1a4cd8" /> Tổng quan bài bảo vệ: {MAIN_SLIDES.length} Slide chính và {APPENDICES.length} Phụ lục kỹ thuật (A–P)</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng (Esc)</button>
        </div>
        <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div>
            <div style={{ fontSize: 13, fontWeight: 800, color: "var(--blue-700)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 10 }}>
              {MAIN_SLIDES.length} Slide chính (kế hoạch 13 phút 25 giây + 1 phút 35 giây dự phòng; Huy S01–S08, Minh S09–S16 + Demo 5 phút)
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: 10 }}>
              {MAIN_SLIDES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => {
                    onSelect(s.id, 0);
                    onClose();
                  }}
                  style={{
                    textAlign: "left",
                    padding: "12px 14px",
                    borderRadius: 12,
                    border: s.id === currentId ? "2px solid var(--blue-600)" : "1.5px solid var(--slate-border)",
                    background: s.id === currentId ? "var(--blue-bg)" : "#fff",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                    <span className={`pill ${s.variant === "example" ? "pill-emerald" : "pill-blue"}`} style={{ fontSize: 11.5, padding: "2px 8px" }}>
                      {s.badge}{s.variant === "example" ? " (VÍ DỤ)" : ""}
                    </span>
                    <span className="mono" style={{ fontSize: 12, color: "var(--ink-500)" }}>{s.speaker}, {s.durationSec}s</span>
                  </div>
                  <div style={{ fontSize: 14.5, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.3 }}>{s.title}</div>
                  <div style={{ fontSize: 12.5, color: "var(--ink-600)", marginTop: 4 }}>{s.stepLabels.length} bước</div>
                </button>
              ))}
            </div>
          </div>

          <div>
            <div style={{ fontSize: 13, fontWeight: 800, color: "var(--violet-700)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 10 }}>
              16 Phụ lục kỹ thuật tương tác (A–P). Nhấn Backspace để quay về slide đang chiếu
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: 10 }}>
              {APPENDICES.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => {
                    onSelect(a.id, 0);
                    onClose();
                  }}
                  style={{
                    textAlign: "left",
                    padding: "10px 13px",
                    borderRadius: 12,
                    border: a.id === currentId ? "2px solid var(--violet-600)" : "1.5px solid var(--slate-border)",
                    background: a.id === currentId ? "var(--violet-bg)" : "#fff",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                    <span className="pill pill-violet" style={{ fontSize: 11.5, padding: "2px 8px" }}>Phụ lục {a.code}</span>
                    <span style={{ fontSize: 11.5, color: "var(--ink-500)", fontWeight: 700 }}>{a.group}</span>
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 800, color: "var(--ink-950)", lineHeight: 1.3 }}>{a.title}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function DefenseNavigatorModal({
  onJump,
  onClose,
}: {
  onJump: (id: string, step?: number) => void;
  onClose: () => void;
}) {
  const [query, setQuery] = useState("");
  const [cat, setCat] = useState<string>("ALL");

  const categories = useMemo(
    () => ["ALL", ...Array.from(new Set(DEFENSE_QA.map((q) => q.category)))],
    [],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEFENSE_QA.filter((item) => {
      if (cat !== "ALL" && item.category !== cat) return false;
      if (!q) return true;
      return (
        item.question.toLowerCase().includes(q) ||
        item.shortAnswer.toLowerCase().includes(q) ||
        item.detailedAnswer.toLowerCase().includes(q) ||
        item.evidence.toLowerCase().includes(q) ||
        item.keywords.some((k) => k.toLowerCase().includes(q))
      );
    });
  }, [query, cat]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Defense Navigator Q&A">
        <div className="modal-header">
          <h2><ShieldAlert size={20} color="#dc264f" /> Defense Navigator: {DEFENSE_QA.length} câu hỏi phản biện trọng tâm</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng (Esc)</button>
        </div>
        <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <div style={{ position: "relative", flex: "1 1 320px" }}>
              <Search size={16} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--ink-500)" }} />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Tìm nhanh theo từ khóa: M5, memorization, ECE, 79.06, MatchGate, P_rand, trust score, Live..."
                autoFocus
                style={{ width: "100%", padding: "10px 14px 10px 36px", borderRadius: 10, border: "1.5px solid var(--slate-border)", fontSize: 15 }}
              />
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {categories.map((c) => (
                <button
                  key={c}
                  type="button"
                  className={`btn-chip${cat === c ? " is-active" : ""}`}
                  style={{ fontSize: 13, padding: "6px 11px" }}
                  onClick={() => setCat(c)}
                >
                  {c === "ALL" ? `Tất cả (${DEFENSE_QA.length})` : c}
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {filtered.map((item: DefenseQaItem) => (
              <div key={item.id} className="card" style={{ padding: "16px 18px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
                  <div>
                    <span className="pill pill-violet" style={{ fontSize: 12, marginBottom: 6 }}>{item.category}</span>
                    <h3 style={{ margin: "4px 0 8px", fontSize: 17, fontWeight: 800, color: "var(--ink-950)" }}>
                      {item.question}
                    </h3>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexShrink: 0, flexWrap: "wrap", justifyContent: "flex-end" }}>
                    <button
                      type="button"
                      className="btn-chip btn-chip-violet"
                      onClick={() => {
                        onJump(item.jumpId, item.jumpStep ?? 0);
                        onClose();
                      }}
                    >
                      Mở {item.jumpId.startsWith("a") ? `Phụ lục ${item.jumpId.slice(1)}` : `Slide ${item.jumpId.slice(1)}`} →
                    </button>
                    {item.appendixId && item.appendixId !== item.jumpId && (
                      <button
                        type="button"
                        className="btn-chip"
                        onClick={() => {
                          onJump(item.appendixId!, 0);
                          onClose();
                        }}
                      >
                        Phụ lục {item.appendixId.slice(1)} →
                      </button>
                    )}
                  </div>
                </div>
                <p style={{ margin: "0 0 8px", fontSize: 15, fontWeight: 700, color: "var(--blue-700)", lineHeight: 1.45 }}>
                  Trả lời nhanh: {item.shortAnswer}
                </p>
                <p style={{ margin: "0 0 8px", fontSize: 14.5, color: "var(--ink-700)", lineHeight: 1.5 }}>
                  {item.detailedAnswer}
                </p>
                {item.formula && (
                  <div className="formula-box" style={{ padding: "8px 14px", marginBottom: 8 }}>
                    <MathTex display tex={item.formula} />
                  </div>
                )}
                <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap", fontSize: 13, color: "var(--ink-600)", borderTop: "1px solid var(--slate-soft)", paddingTop: 8 }}>
                  <span><strong>Bằng chứng:</strong> <span className="mono">{item.evidence}</span></span>
                  <span style={{ color: "var(--rose-700)" }}><strong>Giới hạn:</strong> {item.limitation}</span>
                </div>
              </div>
            ))}
            {filtered.length === 0 && (
              <div className="card-subtle" style={{ padding: 24, textAlign: "center", color: "var(--ink-600)" }}>
                Không có câu hỏi khớp từ khóa “{query}”. Hãy thử từ khóa ngắn hơn (ví dụ: M4, M5, ECE, I2, Live).
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export function LiveDemoModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Kịch bản Live Demo 5 phút (Nguyễn Văn Minh)">
        <div className="modal-header">
          <h2><Play size={20} color="#0d8a6a" /> Kịch bản Live Demo 5 phút (Phụ trách toàn bộ: Nguyễn Văn Minh)</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng (Esc)</button>
        </div>
        <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="grid-2" style={{ gap: 14 }}>
            <div className="card card-accent-emerald" style={{ padding: "14px 16px" }}>
              <div className="card-title">1. Luồng chính: Azure Container Apps ({R3.tag})</div>
              <p className="card-text" style={{ fontSize: 14, marginBottom: 10 }}>
                Chạy công khai gói <strong>M4 + I2</strong> (<code>{R3.bundleId}</code>, 2 vCPU / 4 GiB, HTTPS-only, tắt import Tiki). Mở làm ấm trước 30 giây nếu container ngủ (<code>minReplicas = 0</code>).
              </p>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <a className="btn-chip btn-chip-emerald" href={`${R3.publicUrl}/`} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                  <ExternalLink size={14} /> Mở Azure Demo ({R3.tag})
                </a>
                <a className="btn-chip" href={`${R3.publicUrl}/explore.html`} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                  <ExternalLink size={14} /> Execution Trace
                </a>
              </div>
            </div>
            <div className="card card-accent-blue" style={{ padding: "14px 16px" }}>
              <div className="card-title">2. Dự phòng (Fallback ghi rõ, không giả vờ là cloud live)</div>
              <p className="card-text" style={{ fontSize: 14, marginBottom: 10 }}>
                Nếu mạng phòng bảo vệ chập chờn: chuyển sang máy chủ cục bộ offline (<code>OPEN-WEB-APP.cmd</code>, <code>127.0.0.1:8000</code>) hoặc chế độ <strong>Bản ghi đã lưu</strong> trong <code>/explore.html</code> và công khai rõ với hội đồng.
              </p>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <a className="btn-chip" href="http://127.0.0.1:8000/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                  <ExternalLink size={14} /> Dự phòng Local (:8000)
                </a>
                <a className="btn-chip" href="http://127.0.0.1:8000/explore.html" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                  <ExternalLink size={14} /> Explore Local (:8000)
                </a>
              </div>
            </div>
          </div>

          <div className="card" style={{ padding: "14px 18px" }}>
            <div className="card-title" style={{ marginBottom: 8 }}>Lộ trình 5 phút chuẩn của Minh (dữ liệu mẫu đã xác minh trước trên M4 + I2)</div>
            <ol style={{ margin: 0, paddingLeft: 20, display: "flex", flexDirection: "column", gap: 7, fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.48 }}>
              {LIVE_DEMO_5MIN_STEPS.map((st) => (
                <li key={st.stepNumber}>
                  <strong>{st.window} ({st.shortTitle}):</strong> {st.modalDetail}
                </li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}

export function GoToSlideModal({
  onJump,
  onClose,
}: {
  onJump: (id: string, step?: number) => void;
  onClose: () => void;
}) {
  const [val, setVal] = useState("");
  const [err, setErr] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const raw = val.trim().toUpperCase();
    if (!raw) return;
    const num = Number(raw.replace(/^S/, ""));
    if (Number.isInteger(num) && num >= 1 && num <= MAIN_SLIDES.length) {
      onJump(`s${String(num).padStart(2, "0")}`, 0);
      onClose();
      return;
    }
    const appLetter = raw.replace(/^A-?/, "");
    const foundApp = APPENDICES.find((a) => a.code === appLetter);
    if (foundApp) {
      onJump(foundApp.id, 0);
      onClose();
      return;
    }
    setErr(`Nhập số slide từ 1 đến ${MAIN_SLIDES.length} hoặc mã phụ lục A đến P.`);
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Nhảy nhanh tới slide">
        <div className="modal-header">
          <h2><Search size={18} color="#2563eb" /> Nhảy nhanh tới Slide / Phụ lục (G)</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng</button>
        </div>
        <form onSubmit={handleSubmit} className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <label style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink-700)" }}>
            Nhập số slide (1–{MAIN_SLIDES.length}) hoặc mã phụ lục (A–P), sau đó nhấn Enter:
          </label>
          <input
            type="text"
            value={val}
            onChange={(e) => {
              setVal(e.target.value);
              setErr("");
            }}
            placeholder="Ví dụ: 10, 15, A, K, P..."
            autoFocus
            style={{ width: "100%", padding: "11px 14px", borderRadius: 10, border: "1.5px solid var(--blue-600)", fontSize: 17, fontFamily: "var(--font-mono)" }}
          />
          {err && <div style={{ fontSize: 13.5, color: "var(--rose-700)", fontWeight: 700 }}>{err}</div>}
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <button type="button" className="btn-chip" onClick={onClose}>Hủy</button>
            <button type="submit" className="btn-chip is-active">Đi tới ngay →</button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function ShortcutsModal({ onClose }: { onClose: () => void }) {
  const rows = [
    ["→ / Space / PgDn", "Tiến bước (progressive reveal) hoặc sang slide tiếp theo"],
    ["← / PgUp", "Lùi bước hoặc về slide trước"],
    ["Shift + → / ←", "Nhảy thẳng sang slide sau / trước (bỏ qua từng bước nhỏ)"],
    ["1 … 9, Home, End", `Nhảy nhanh tới Slide 1–9, Slide đầu (01), Slide cuối (${MAIN_SLIDES.length})`],
    ["G", `Mở hộp thoại nhảy nhanh tới bất kỳ slide (1–${MAIN_SLIDES.length}) hoặc phụ lục (A–P)`],
    ["O", `Mở Tổng quan (${MAIN_SLIDES.length} Slide chính + ${APPENDICES.length} Phụ lục A–P)`],
    ["V", `Mở Defense Navigator (tìm kiếm ${DEFENSE_QA.length} câu hỏi phản biện Q&A)`],
    ["L", "Mở hướng dẫn chuyển sang Live Demo 5 phút"],
    ["N", "Bật / tắt khung ghi chú thuyết trình ngay trên màn hình"],
    ["P", "Mở cửa sổ Presenter Console đồng bộ hai màn hình"],
    ["Backspace", "Quay về đúng slide & bước trước khi mở Phụ lục"],
    ["R", "Chạy lại hoạt ảnh của bước hiện tại"],
    ["U", "Ghim / ẩn thanh điều khiển nổi ở cạnh dưới"],
    ["F", "Bật / tắt chế độ toàn màn hình (Fullscreen)"],
    ["? / Esc", "Mở bảng phím tắt / Đóng mọi hộp thoại"],
  ];

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 760 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Phím tắt trình chiếu">
        <div className="modal-header">
          <h2><BookOpen size={20} color="#2563eb" /> Phím tắt điều khiển trình chiếu</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng</button>
        </div>
        <div className="modal-body">
          <table className="vt-table" style={{ fontSize: 15 }}>
            <tbody>
              {rows.map(([k, desc]) => (
                <tr key={k}>
                  <td style={{ width: 210 }}><span className="pill pill-slate mono" style={{ fontSize: 13 }}>{k}</span></td>
                  <td>{desc}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
