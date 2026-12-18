import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Clock, Pause, Play, RotateCcw, Search, ShieldAlert } from "lucide-react";
import { DEFENSE_QA } from "../data/defenseQa";
import { APPENDICES, MAIN_SLIDES } from "../data/slidesMeta";

export interface PresenterStatePayload {
  id: string;
  step: number;
  updatedAt: number;
}

export const SYNC_CHANNEL = "viettrust-defense-sync-v1";
export const SYNC_STORAGE_KEY = "viettrust_defense_state_v1";

function formatClock(sec: number): string {
  const abs = Math.abs(sec);
  const m = Math.floor(abs / 60);
  const s = abs % 60;
  return `${sec < 0 ? "-" : ""}${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function ScaledPreview({ children }: { children: ReactNode }) {
  const boxRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.28);

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const update = () => {
      const rect = el.getBoundingClientRect();
      if (rect.width > 0) setScale(rect.width / 1920);
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  return (
    <div ref={boxRef} className="presenter-preview-box">
      <div className="presenter-preview-inner" style={{ transform: `scale(${scale})` }}>
        {children}
      </div>
    </div>
  );
}

export function PresenterConsole({
  currentId,
  currentStep,
  nextId,
  nextStep,
  renderDeckItem,
  onNavigate,
  onPrev,
  onNext,
}: {
  currentId: string;
  currentStep: number;
  nextId: string | null;
  nextStep: number;
  renderDeckItem: (id: string, step: number) => ReactNode;
  onNavigate: (id: string, step?: number) => void;
  onPrev: () => void;
  onNext: () => void;
}) {
  const [tab, setTab] = useState<"script" | "qa" | "appendices">("script");
  const [qaQuery, setQaQuery] = useState("");
  const [elapsedSec, setElapsedSec] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);

  const BUDGET_SEC = 15 * 60; // 15:00 official presentation budget

  useEffect(() => {
    if (!timerRunning) return;
    const h = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(h);
  }, [timerRunning]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") {
        e.preventDefault();
        onNext();
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        onPrev();
      } else if (e.key === "t" || e.key === "T") {
        e.preventDefault();
        if (e.shiftKey) {
          setElapsedSec(0);
          setTimerRunning(false);
        } else {
          setTimerRunning((v) => !v);
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onNext, onPrev]);

  const currentMain = MAIN_SLIDES.find((s) => s.id === currentId);
  const currentApp = APPENDICES.find((a) => a.id === currentId);

  const filteredQa = useMemo(() => {
    const q = qaQuery.trim().toLowerCase();
    if (!q) return DEFENSE_QA;
    return DEFENSE_QA.filter(
      (i) =>
        i.question.toLowerCase().includes(q) ||
        i.shortAnswer.toLowerCase().includes(q) ||
        i.keywords.some((k) => k.toLowerCase().includes(q)),
    );
  }, [qaQuery]);

  const remaining = BUDGET_SEC - elapsedSec;

  return (
    <div className="presenter-shell">
      <header className="presenter-topbar">
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span className="pill pill-blue" style={{ fontSize: 12.5 }}>VIETTRUST PRESENTER</span>
          <span style={{ fontSize: 14, color: "#cbd5e1", fontWeight: 600 }}>
            {currentMain
              ? `Slide ${currentMain.badge}/${MAIN_SLIDES.length}, Bước ${currentStep + 1}/${currentMain.stepLabels.length} (${currentMain.speaker})`
              : `Phụ lục ${currentApp?.code}: ${currentApp?.title}`}
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div
            className="mono"
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 12px",
              borderRadius: 10,
              background: remaining < 0 ? "#7f1d1d" : "#1e293b",
              color: remaining < 120 ? "#fca5a5" : "#f8fafc",
              fontSize: 15,
              fontWeight: 800,
            }}
          >
            <Clock size={15} />
            {formatClock(elapsedSec)} <span style={{ color: "#94a3b8", fontWeight: 500 }}>/ 15:00</span>
          </div>
          <button type="button" className="dock-btn" onClick={() => setTimerRunning((v) => !v)} title="Bắt đầu / Dừng (T)">
            {timerRunning ? <Pause size={15} /> : <Play size={15} />}
          </button>
          <button
            type="button"
            className="dock-btn"
            onClick={() => {
              setElapsedSec(0);
              setTimerRunning(false);
            }}
            title="Đặt lại đồng hồ (Shift+T)"
          >
            <RotateCcw size={15} />
          </button>
          <span className="dock-sep" />
          <button type="button" className="dock-btn" onClick={onPrev}><ChevronLeft size={16} /> Lùi</button>
          <button type="button" className="dock-btn is-active" onClick={onNext}>Tiến <ChevronRight size={16} /></button>
        </div>
      </header>

      <section className="presenter-left">
        <div>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#94a3b8", textTransform: "uppercase", marginBottom: 6 }}>
            Màn hình đang trình chiếu (Current Slide)
          </div>
          <ScaledPreview>{renderDeckItem(currentId, currentStep)}</ScaledPreview>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "0.72fr 1fr", gap: 12, alignItems: "start" }}>
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, color: "#94a3b8", textTransform: "uppercase", marginBottom: 6 }}>
              Bước / Slide kế tiếp
            </div>
            {nextId ? (
              <ScaledPreview>{renderDeckItem(nextId, nextStep)}</ScaledPreview>
            ) : (
              <div style={{ padding: 18, borderRadius: 12, background: "#1e293b", color: "#94a3b8", fontSize: 13.5 }}>
                Đã tới bước cuối cùng của bộ slide chính (sẵn sàng mở Q&amp;A / Phụ lục).
              </div>
            )}
          </div>
          <div style={{ background: "#111b2e", borderRadius: 12, padding: 12, border: "1px solid #24334d" }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: "#93c5fd", textTransform: "uppercase", marginBottom: 6 }}>
              Nhảy nhanh Slide 01–{MAIN_SLIDES.length}
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
              {MAIN_SLIDES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => onNavigate(s.id, 0)}
                  style={{
                    width: 34,
                    height: 30,
                    borderRadius: 7,
                    border: "1px solid #334155",
                    background: s.id === currentId ? "#2563eb" : "#1e293b",
                    color: "#f8fafc",
                    fontSize: 12,
                    fontWeight: 700,
                    cursor: "pointer",
                  }}
                >
                  {s.badge}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="presenter-right">
        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className={`dock-btn${tab === "script" ? " is-active" : ""}`} onClick={() => setTab("script")}>
            Kịch bản thuyết trình
          </button>
          <button type="button" className={`dock-btn${tab === "qa" ? " is-active" : ""}`} onClick={() => setTab("qa")}>
            <ShieldAlert size={14} /> 20 Câu hỏi phản biện
          </button>
          <button type="button" className={`dock-btn${tab === "appendices" ? " is-active" : ""}`} onClick={() => setTab("appendices")}>
            16 Phụ lục (A–P)
          </button>
        </div>

        <div style={{ flex: 1, overflowY: "auto", paddingRight: 4 }}>
          {tab === "script" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              {currentMain ? (
                <>
                  <div style={{ background: "#111b2e", padding: 16, borderRadius: 12, border: "1px solid #24334d" }}>
                    <div style={{ fontSize: 13, color: "#60a5fa", fontWeight: 800, marginBottom: 6 }}>
                      {currentMain.speaker} (~{currentMain.durationSec} giây): {currentMain.title}
                    </div>
                    <p style={{ margin: 0, fontSize: 18, lineHeight: 1.65, color: "#f8fafc" }}>
                      {currentMain.speakerNotes}
                    </p>
                  </div>
                  <div style={{ background: "#0f241c", padding: 14, borderRadius: 12, border: "1px solid #14532d" }}>
                    <div style={{ fontSize: 12, color: "#6ee7b7", fontWeight: 800, textTransform: "uppercase" }}>Key Takeaway</div>
                    <div style={{ fontSize: 15.5, color: "#ecfdf5", marginTop: 4 }}>{currentMain.takeaway}</div>
                  </div>
                  <div style={{ background: "#111b2e", padding: 12, borderRadius: 12, border: "1px solid #24334d", fontSize: 13.5, color: "#94a3b8" }}>
                    <strong>Mục tiêu truyền đạt:</strong> {currentMain.objective}
                    <br />
                    <strong>Nguồn bằng chứng:</strong> <span className="mono">{currentMain.evidenceRef}</span>
                  </div>
                </>
              ) : (
                <div style={{ background: "#111b2e", padding: 16, borderRadius: 12, border: "1px solid #24334d" }}>
                  <div style={{ fontSize: 14, color: "#c4b5fd", fontWeight: 800 }}>Phụ lục {currentApp?.code}: {currentApp?.title}</div>
                  <p style={{ fontSize: 16.5, lineHeight: 1.6, color: "#f8fafc" }}>
                    <strong>Câu hỏi được phản biện:</strong> {currentApp?.defendsQuestion}
                  </p>
                  <div className="mono" style={{ fontSize: 13, color: "#94a3b8" }}>{currentApp?.evidenceRef}</div>
                </div>
              )}
            </div>
          )}

          {tab === "qa" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ position: "relative" }}>
                <Search size={15} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "#94a3b8" }} />
                <input
                  type="search"
                  value={qaQuery}
                  onChange={(e) => setQaQuery(e.target.value)}
                  placeholder="Tìm nhanh câu hỏi phản biện..."
                  style={{ width: "100%", padding: "8px 10px 8px 34px", borderRadius: 8, border: "1px solid #334155", background: "#1e293b", color: "#f8fafc", fontSize: 14 }}
                />
              </div>
              {filteredQa.map((q) => (
                <div key={q.id} style={{ background: "#111b2e", padding: 12, borderRadius: 10, border: "1px solid #24334d" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "flex-start" }}>
                    <div style={{ fontSize: 14.5, fontWeight: 800, color: "#f8fafc" }}>{q.question}</div>
                    <button
                      type="button"
                      className="dock-btn is-active"
                      style={{ flexShrink: 0, fontSize: 12 }}
                      onClick={() => onNavigate(q.jumpId, q.jumpStep ?? 0)}
                    >
                      Chiếu {q.jumpId.toUpperCase()}
                    </button>
                  </div>
                  <div style={{ fontSize: 13.5, color: "#93c5fd", marginTop: 6, lineHeight: 1.45 }}>{q.shortAnswer}</div>
                  <div style={{ fontSize: 12.5, color: "#fca5a5", marginTop: 4 }}>Giới hạn: {q.limitation}</div>
                </div>
              ))}
            </div>
          )}

          {tab === "appendices" && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              {APPENDICES.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => onNavigate(a.id, 0)}
                  style={{
                    textAlign: "left",
                    padding: 10,
                    borderRadius: 10,
                    border: a.id === currentId ? "2px solid #8b5cf6" : "1px solid #334155",
                    background: a.id === currentId ? "#2e1065" : "#111b2e",
                    color: "#f8fafc",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 12, fontWeight: 800, color: "#c4b5fd" }}>Phụ lục {a.code} ({a.group})</div>
                  <div style={{ fontSize: 13.5, fontWeight: 700, marginTop: 2 }}>{a.title}</div>
                </button>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
