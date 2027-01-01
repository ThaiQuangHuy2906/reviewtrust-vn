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
  Sliders,
  X,
} from "lucide-react";
import { DEFENSE_QA, type DefenseQaItem } from "../data/defenseQa";
import { ADAPTIVE_DEMO_PATHS, LIVE_DEMO_5MIN_STEPS, RELEASE3_DEPLOYED as R3 } from "../data/release3";
import { APPENDICES, MAIN_SLIDES, type SlideMeta } from "../data/slidesMeta";
import { MathTex } from "./MathTex";

export interface ControlDockProps {
  canPrev: boolean;
  canNext: boolean;
  isAppendix: boolean;
  hasReturnStack: boolean;
  hasExplore: boolean;
  exploreBarOpen: boolean;
  singleScreenFallback: boolean;
  notesOpen: boolean;
  onPrev: () => void;
  onNext: () => void;
  onReplayStep: () => void;
  onToggleExplore: () => void;
  onReturnFromAppendix: () => void;
  onOpenOverview: () => void;
  onOpenDefense: () => void;
  onOpenDemo: () => void;
  onToggleNotes: () => void;
  onToggleSingleFallback: () => void;
  onOpenPresenter: () => void;
  onToggleFullscreen: () => void;
  onOpenShortcuts: () => void;
  onHideDock: () => void;
}

/**
 * Explicit-only control dock summoned exclusively by keyboard shortcut U (never pointer-triggered).
 * In default Audience Mode, ONLY audience-safe navigation controls are shown (zero Q&A, Demo, or Notes buttons).
 */
export function ControlDock(props: ControlDockProps) {
  return (
    <div className="control-dock" role="toolbar" aria-label="Điều khiển trình chiếu">
      <button type="button" className="dock-btn" onClick={props.onPrev} disabled={!props.canPrev} title="Lùi (←)">
        <ChevronLeft size={16} />
      </button>
      <button type="button" className="dock-btn" onClick={props.onNext} disabled={!props.canNext} title="Tiến (→ / Space)">
        <ChevronRight size={16} />
      </button>
      <button type="button" className="dock-btn" onClick={props.onReplayStep} title="Chạy lại hiệu ứng trạng thái hiện tại (R)">
        <RotateCcw size={14} />
      </button>
      {props.hasExplore && (
        <button
          type="button"
          className={`dock-btn${props.exploreBarOpen ? " is-active" : ""}`}
          onClick={props.onToggleExplore}
          title="Bật / ẩn thanh khám phá tương tác trên màn chiếu (I)"
        >
          <Sliders size={14} /> Tương tác (I)
        </button>
      )}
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
      {props.singleScreenFallback && (
        <>
          <button type="button" className="dock-btn" onClick={props.onOpenDefense} title="Cổng phản biện Q&A (V - chế độ dự phòng 1 màn hình)">
            <ShieldAlert size={15} /> Q&amp;A
          </button>
          <button type="button" className="dock-btn" onClick={props.onOpenDemo} title="Kịch bản Demo trực tiếp (L - chế độ dự phòng 1 màn hình)">
            <Play size={15} /> Demo
          </button>
          <button type="button" className={`dock-btn${props.notesOpen ? " is-active" : ""}`} onClick={props.onToggleNotes} title="Ghi chú thuyết trình (N - chế độ dự phòng 1 màn hình)">
            <MessageSquareText size={15} />
          </button>
          <button
            type="button"
            className="dock-btn is-active"
            onClick={props.onToggleSingleFallback}
            title="Tắt chế độ dự phòng 1 màn hình (Alt+Shift+P)"
            style={{ fontSize: 12 }}
          >
            1 màn hình
          </button>
        </>
      )}
      <span className="dock-sep" />
      <button type="button" className="dock-btn" onClick={props.onOpenPresenter} title="Mở Presenter Console cửa sổ riêng (P)">
        <Monitor size={15} /> Presenter
      </button>
      <button type="button" className="dock-btn" onClick={props.onToggleFullscreen} title="Toàn màn hình (F)">
        <Maximize2 size={15} />
      </button>
      <button type="button" className="dock-btn" onClick={props.onOpenShortcuts} title="Phím tắt (?)">
        <HelpCircle size={15} />
      </button>
      <button type="button" className="dock-btn" onClick={props.onHideDock} title="Ẩn thanh điều khiển (U / Esc)">
        <X size={15} />
      </button>
    </div>
  );
}

export function SpeakerNotesDrawer({
  slideMeta,
  routeStopCue,
  spokenTransition,
  navHeading,
  navCue,
  routeStopDurationSec,
  routeLabel,
  subStepLabel,
  appendixDefend,
  onClose,
}: {
  slideMeta?: SlideMeta;
  routeStopCue?: string;
  spokenTransition?: string | null;
  navHeading?: string;
  navCue?: string;
  routeStopDurationSec?: number;
  routeLabel?: string;
  subStepLabel?: string;
  appendixDefend?: { code: string; title: string; defendsQuestion: string; evidenceRef: string };
  onClose: () => void;
}) {
  const effectiveDuration = typeof routeStopDurationSec === "number" ? routeStopDurationSec : (slideMeta?.durationSec ?? 0);
  const effectiveScript = routeStopCue ?? slideMeta?.deliveryScript ?? "";
  return (
    <aside className="notes-drawer" role="region" aria-label="Ghi chú người trình bày">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span className="pill pill-emerald" style={{ fontSize: 12 }}>
            {slideMeta
              ? `SLIDE ${slideMeta.badge} (${slideMeta.speaker}${effectiveDuration > 0 ? `, ~${effectiveDuration}s` : ", Q&A"}${routeLabel ? ` / ${routeLabel}` : ""})`
              : `PHỤ LỤC ${appendixDefend?.code}`}
          </span>
          {subStepLabel && (
            <span className="mono" style={{ fontSize: 12.5, color: "#93d3c8", fontWeight: 700 }}>
              {subStepLabel}
            </span>
          )}
          <span style={{ fontSize: 13, color: "#b6c5c9" }}>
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
            <div style={{ fontSize: 11.5, fontWeight: 700, color: "#80d6c6", textTransform: "uppercase", marginBottom: 4 }}>
              Lớp A: Lời thoại bước hiện tại ({slideMeta.speaker}{routeLabel ? ` / ${routeLabel}` : ""})
            </div>
            <p style={{ margin: "0 0 6px", fontSize: 15, lineHeight: 1.52, color: "#f7f6f2" }}>{effectiveScript}</p>
            {spokenTransition && (
              <div style={{ fontSize: 13.5, color: "#a4dfd4", marginBottom: 4 }}>
                <strong>Lớp B (Câu nối tự nhiên):</strong> {spokenTransition}
              </div>
            )}
            {navCue && (
              <div style={{ fontSize: 12.5, color: "#b6c5c9" }}>
                <strong>{navHeading ?? "Điều hướng"}:</strong> {navCue}
              </div>
            )}
          </div>
          <div style={{ borderLeft: "1px solid #415863", paddingLeft: 14 }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: "#d4dede", textTransform: "uppercase", marginBottom: 4 }}>
              Lớp C: Tra cứu nhanh &amp; Rút gọn
            </div>
            <div style={{ fontSize: 12.8, lineHeight: 1.46, color: "#d4dede", whiteSpace: "pre-line", maxHeight: 120, overflowY: "auto" }}>
              {slideMeta.presenterReference}
            </div>
            <div style={{ fontSize: 12.5, color: "#f3c7a7", marginTop: 6 }}>
              <strong>Rút gọn:</strong> {slideMeta.shortPathCue}
            </div>
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <p style={{ margin: 0, fontSize: 15.5, lineHeight: 1.55, color: "#f7f6f2" }}>
            <strong>Phản biện trực tiếp câu hỏi:</strong> {appendixDefend?.defendsQuestion}
          </p>
          {navCue && (
            <div style={{ fontSize: 13, color: "#a4dfd4" }}>
              <strong>{navHeading ?? "Điều hướng"}:</strong> {navCue}
            </div>
          )}
        </div>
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
          <h2><Grid size={19} color="#087869" /> Tổng quan bài bảo vệ: {MAIN_SLIDES.length} Slide chính và {APPENDICES.length} Phụ lục kỹ thuật (A–Q)</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng (Esc)</button>
        </div>
        <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div>
            <div style={{ fontSize: 13, fontWeight: 700, color: "var(--blue)", textTransform: "uppercase", letterSpacing: "0.8px", marginBottom: 10 }}>
              {MAIN_SLIDES.length} Slide chính (hỗ trợ 5 lộ trình linh hoạt 5p / 10p / 15p / 20p / Full; Huy S01–S09, Minh S10–S17 + Live Demo, rồi S18 Q&amp;A)
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", gap: 10 }}>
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
                    border: s.id === currentId ? "2px solid var(--blue)" : "1px solid var(--line)",
                    background: s.id === currentId ? "var(--blue-tint)" : "var(--white)",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 5 }}>
                    <span className={`pill ${s.variant === "example" ? "pill-emerald" : s.variant === "transition" || s.variant === "close" ? "pill-amber" : "pill-blue"}`} style={{ fontSize: 11.5, padding: "2px 7px" }}>
                      {s.badge}{s.variant === "example" ? " (Minh họa)" : s.variant === "transition" ? " (Demo)" : s.variant === "close" ? " (Q&A)" : ""}
                    </span>
                    <span className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>
                      {s.speaker}{s.durationSec > 0 ? `, ${s.durationSec}s` : ""}
                    </span>
                  </div>
                  <div style={{ fontSize: 14.5, fontWeight: 720, color: "var(--ink)", lineHeight: 1.3 }}>{s.title}</div>
                  <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>
                    {s.stepLabels.length} trạng thái | {s.tier === "core" ? "Cốt lõi" : "Mở rộng"}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div>
            <div style={{ fontSize: 13, fontWeight: 700, color: "var(--purple)", textTransform: "uppercase", letterSpacing: "0.8px", marginBottom: 10 }}>
              {APPENDICES.length} Phụ lục kỹ thuật &amp; Tài liệu tham khảo (A–Q). Nhấn Backspace để quay về slide đang chiếu
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", gap: 10 }}>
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
                    border: a.id === currentId ? "2px solid var(--purple)" : "1px solid var(--line)",
                    background: a.id === currentId ? "var(--purple-tint)" : "var(--white)",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                    <span className="pill pill-violet" style={{ fontSize: 11.5, padding: "2px 7px" }}>Phụ lục {a.code}</span>
                    <span style={{ fontSize: 11.5, color: "var(--muted)", fontWeight: 600 }}>{a.group}</span>
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: "var(--ink)", lineHeight: 1.3 }}>{a.title}</div>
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
          <h2><ShieldAlert size={19} color="#b4512a" /> Defense Navigator: {DEFENSE_QA.length} câu hỏi phản biện trọng tâm</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng (Esc)</button>
        </div>
        <div className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <div style={{ position: "relative", flex: "1 1 320px" }}>
              <Search size={16} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--muted)" }} />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Tìm nhanh theo từ khóa: M5, D-116, ECE, 79.06, MatchGate, P_rand, Live..."
                autoFocus
                style={{ width: "100%", padding: "10px 14px 10px 36px", border: "1px solid var(--line)", background: "var(--white)", fontSize: 15 }}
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
                    <h3 style={{ margin: "4px 0 8px", fontSize: 17, fontWeight: 740, color: "var(--ink)" }}>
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
                <p style={{ margin: "0 0 8px", fontSize: 15, fontWeight: 700, color: "var(--blue)", lineHeight: 1.45 }}>
                  Trả lời nhanh: {item.shortAnswer}
                </p>
                <p style={{ margin: "0 0 8px", fontSize: 14.5, color: "var(--ink-800)", lineHeight: 1.5 }}>
                  {item.detailedAnswer}
                </p>
                {item.formula && (
                  <div className="formula-box" style={{ padding: "8px 14px", marginBottom: 8 }}>
                    <MathTex display tex={item.formula} />
                  </div>
                )}
                <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap", fontSize: 13, color: "var(--muted)", borderTop: "1px solid var(--line)", paddingTop: 8 }}>
                  <span><strong>Bằng chứng:</strong> <span className="mono">{item.evidence}</span></span>
                  <span style={{ color: "var(--orange)" }}><strong>Giới hạn:</strong> {item.limitation}</span>
                </div>
              </div>
            ))}
            {filtered.length === 0 && (
              <div className="card-subtle" style={{ padding: 24, textAlign: "center", color: "var(--muted)" }}>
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
      <div className="modal-panel" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Kịch bản Live Demo linh hoạt (Nguyễn Văn Minh)">
        <div className="modal-header">
          <h2><Play size={19} color="#087869" /> Kịch bản Live Demo linh hoạt (Tài liệu riêng cho Nguyễn Văn Minh)</h2>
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

          <div className="grid-3" style={{ gap: 10 }}>
            {ADAPTIVE_DEMO_PATHS.map((dp) => (
              <div key={dp.id} className="card-subtle" style={{ padding: "10px 12px" }}>
                <div style={{ fontSize: 13.5, fontWeight: 760, color: "var(--teal)" }}>{dp.label}</div>
                <div style={{ fontSize: 12.8, color: "var(--ink)", marginTop: 4, lineHeight: 1.42 }}>{dp.summary}</div>
              </div>
            ))}
          </div>

          <div className="card" style={{ padding: "14px 18px" }}>
            <div className="card-title" style={{ marginBottom: 8 }}>5 bước tham chiếu của Minh (dữ liệu mẫu đã xác minh trước trên M4 + I2)</div>
            <ol style={{ margin: 0, paddingLeft: 20, display: "flex", flexDirection: "column", gap: 7, fontSize: 14.5, color: "var(--ink)", lineHeight: 1.48 }}>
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
    setErr(`Nhập số slide từ 1 đến ${MAIN_SLIDES.length} hoặc mã phụ lục A đến Q.`);
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Nhảy nhanh tới slide">
        <div className="modal-header">
          <h2><Search size={18} color="#164f9f" /> Nhảy nhanh tới Slide / Phụ lục (G)</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng</button>
        </div>
        <form onSubmit={handleSubmit} className="modal-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <label style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink)" }}>
            Nhập số slide (1–{MAIN_SLIDES.length}) hoặc mã phụ lục (A–Q), sau đó nhấn Enter:
          </label>
          <input
            type="text"
            value={val}
            onChange={(e) => {
              setVal(e.target.value);
              setErr("");
            }}
            placeholder="Ví dụ: 06, 09, 15, 18, A, K, Q..."
            autoFocus
            style={{ width: "100%", padding: "11px 14px", border: "1.5px solid var(--blue)", background: "var(--white)", fontSize: 17, fontFamily: "var(--font-mono)" }}
          />
          {err && <div style={{ fontSize: 13.5, color: "var(--orange)", fontWeight: 700 }}>{err}</div>}
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <button type="button" className="btn-chip" onClick={onClose}>Hủy</button>
            <button type="submit" className="btn-chip is-active">Đi tới ngay →</button>
          </div>
        </form>
      </div>
    </div>
  );
}

export function ShortcutsModal({
  singleScreenFallback = false,
  onClose,
}: {
  singleScreenFallback?: boolean;
  onClose: () => void;
}) {
  const rows: [string, string][] = [
    ["→ / Space / PgDn", "Tiến bước giải thích bên trong slide, bước reveal tiếp theo hoặc sang slide kế tiếp theo lộ trình"],
    ["← / PgUp", "Lùi nhất quán theo cùng trình tự và khôi phục đúng trạng thái trực quan trước đó"],
    ["Shift + → / ←", "Bỏ qua các bước còn lại và chuyển thẳng sang slide sau / trước theo lộ trình"],
    ["R / Shift + R", "Chạy lại hoạt ảnh trạng thái hiện tại / đặt lại slide và trạng thái khám phá về ban đầu"],
    ["A", "Hiện trạng thái hoàn chỉnh (bước cuối) trên slide hiện tại"],
    ["I", "Bật / ẩn thanh khám phá tùy chọn ngay trên màn chiếu (mặc định ẩn để giữ màn chiếu sạch)"],
    ["1 … 9, Home, End", `Nhảy nhanh tới Slide 1–9, Slide đầu (01), Slide cuối (${MAIN_SLIDES.length})`],
    ["G", `Mở hộp thoại nhảy nhanh tới bất kỳ slide (1–${MAIN_SLIDES.length}) hoặc phụ lục (A–Q)`],
    ["O", `Mở Tổng quan (${MAIN_SLIDES.length} Slide chính + ${APPENDICES.length} Phụ lục A–Q)`],
    ["Backspace", "Quay về đúng slide, bước và ý trước khi mở Phụ lục"],
    ["P", "Mở Presenter Console cửa sổ riêng (đồng bộ bước nhỏ, điều khiển minh họa, Lộ trình, Kịch bản, Demo và 31 Q&A)"],
    ["U", "Bật / ẩn thanh điều hướng gọn (mặc định ẩn hoàn toàn trên màn chiếu)"],
    ["F", "Bật / tắt chế độ toàn màn hình (Fullscreen)"],
    ["? / Esc", "Mở bảng phím tắt / Đóng thanh khám phá hoặc hộp thoại"],
  ];
  if (singleScreenFallback) {
    rows.push(
      ["V / L / N", "Chế độ dự phòng 1 màn hình: Q&A (V), Live Demo (L), Ghi chú (N)"],
      ["Alt + Shift + P", "Tắt chế độ dự phòng 1 màn hình (quay về Audience Mode sạch)"],
    );
  } else {
    rows.push([
      "Alt + Shift + P",
      "Bật chủ động chế độ dự phòng 1 màn hình (hoặc mở ?fallback=single) khi không có màn hình phụ",
    ]);
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 780 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" aria-label="Phím tắt trình chiếu">
        <div className="modal-header">
          <h2><BookOpen size={19} color="#164f9f" /> Phím tắt điều khiển trình chiếu</h2>
          <button type="button" className="btn-chip" onClick={onClose}><X size={16} /> Đóng</button>
        </div>
        <div className="modal-body">
          <table className="vt-table" style={{ fontSize: 15 }}>
            <tbody>
              {rows.map(([k, desc]) => (
                <tr key={k}>
                  <td style={{ width: 220 }}><span className="pill pill-slate mono" style={{ fontSize: 13 }}>{k}</span></td>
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
