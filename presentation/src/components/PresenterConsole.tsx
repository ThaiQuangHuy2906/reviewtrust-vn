import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Clock, Pause, Play, RotateCcw, Search, ShieldAlert, Zap } from "lucide-react";
import { DEFENSE_QA } from "../data/defenseQa";
import { APPENDICES, MAIN_SLIDES, PRESENTATION_TIMING } from "../data/slidesMeta";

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

function renderInlineCode(text: string): ReactNode {
  const parts = text.split(/(`[^`]+`)/g);
  return parts.map((part, idx) =>
    part.startsWith("`") && part.endsWith("`") && part.length > 2 ? (
      <code
        key={idx}
        className="mono"
        style={{ background: "#1e293b", color: "#93c5fd", padding: "1px 5px", borderRadius: 4, fontSize: "0.92em" }}
      >
        {part.slice(1, -1)}
      </code>
    ) : (
      part
    ),
  );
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
  const [shortPathMode, setShortPathMode] = useState(false);
  const [qaQuery, setQaQuery] = useState("");
  const [elapsedSec, setElapsedSec] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);

  const BUDGET_SEC = PRESENTATION_TIMING.totalBudgetSec; // 15:00 official presentation budget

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

  const currentMainIdx = MAIN_SLIDES.findIndex((s) => s.id === currentId);
  const currentMain = currentMainIdx >= 0 ? MAIN_SLIDES[currentMainIdx] : undefined;
  const currentApp = APPENDICES.find((a) => a.id === currentId);

  const plannedCumulativeSec = useMemo(() => {
    if (currentMainIdx < 0) return PRESENTATION_TIMING.plannedSlidesSec;
    return MAIN_SLIDES.slice(0, currentMainIdx + 1).reduce((acc, s) => acc + s.durationSec, 0);
  }, [currentMainIdx]);

  const paceDeltaSec = elapsedSec - plannedCumulativeSec;
  const paceWarn = timerRunning && currentMain && paceDeltaSec > 45;

  const filteredQa = useMemo(() => {
    const q = qaQuery.trim().toLowerCase();
    if (!q) return DEFENSE_QA;
    return DEFENSE_QA.filter(
      (i) =>
        i.question.toLowerCase().includes(q) ||
        i.shortAnswer.toLowerCase().includes(q) ||
        i.detailedAnswer.toLowerCase().includes(q) ||
        i.evidence.toLowerCase().includes(q) ||
        i.keywords.some((k) => k.toLowerCase().includes(q)),
    );
  }, [qaQuery]);

  const remaining = BUDGET_SEC - elapsedSec;

  return (
    <div className="presenter-shell">
      <header className="presenter-topbar">
        <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <span className="pill pill-blue" style={{ fontSize: 12.5 }}>VIETTRUST PRESENTER</span>
          {currentMain ? (
            <>
              <span
                className="pill"
                style={{
                  fontSize: 12.5,
                  background: currentMain.speaker === "Huy" ? "#1e3a8a" : "#065f46",
                  color: "#ffffff",
                }}
              >
                Người nói: {currentMain.speaker} ({currentMain.speaker === "Huy" ? "S01–S08" : "S09–S16 + Demo"})
              </span>
              <span style={{ fontSize: 13.5, color: "#cbd5e1", fontWeight: 600 }}>
                Slide {currentMain.badge}/{MAIN_SLIDES.length} | Bước {currentStep + 1}/{currentMain.stepLabels.length} | {currentMain.section}
              </span>
            </>
          ) : (
            <span style={{ fontSize: 14, color: "#c4b5fd", fontWeight: 700 }}>
              Phụ lục {currentApp?.code}: {currentApp?.title}
            </span>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          {paceWarn && (
            <span className="pill pill-amber" style={{ fontSize: 12, background: "#78350f", color: "#fde68a" }}>
              Chậm nhịp +{paceDeltaSec}s (cân nhắc rút gọn)
            </span>
          )}
          <div
            className="mono"
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 12px",
              borderRadius: 10,
              background: remaining < 0 ? "#7f1d1d" : paceWarn ? "#78350f" : "#1e293b",
              color: remaining < 120 ? "#fca5a5" : "#f8fafc",
              fontSize: 15,
              fontWeight: 800,
            }}
            title={`Kế hoạch tích lũy tới slide này: ${formatClock(plannedCumulativeSec)} / Tổng ${formatClock(PRESENTATION_TIMING.plannedSlidesSec)} (+${formatClock(PRESENTATION_TIMING.reserveSec)} dự phòng)`}
          >
            <Clock size={15} />
            {formatClock(elapsedSec)}{" "}
            <span style={{ color: "#94a3b8", fontWeight: 500 }}>
              / 15:00 (mốc {formatClock(plannedCumulativeSec)})
            </span>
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
              <div style={{ padding: 16, borderRadius: 12, background: "#064e3b", color: "#ecfdf5", fontSize: 13.5, border: "1px solid #047857" }}>
                <strong>Hết bộ slide 15 phút:</strong> Minh chuyển sang Tab Live Demo 5 phút (phím L), sau đó mở Q&amp;A (phím V).
              </div>
            )}
          </div>
          <div style={{ background: "#111b2e", borderRadius: 12, padding: 12, border: "1px solid #24334d" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#93c5fd", textTransform: "uppercase" }}>
                Huy (01–08) | Minh (09–16)
              </span>
              <span className="mono" style={{ fontSize: 11.5, color: "#94a3b8" }}>
                {`${Math.floor(PRESENTATION_TIMING.plannedSlidesSec / 60)}m${String(PRESENTATION_TIMING.plannedSlidesSec % 60).padStart(2, "0")}s + ${Math.floor(PRESENTATION_TIMING.reserveSec / 60)}m${String(PRESENTATION_TIMING.reserveSec % 60).padStart(2, "0")}s`}
              </span>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
              {MAIN_SLIDES.map((s) => {
                const isHuy = s.speaker === "Huy";
                const isCur = s.id === currentId;
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => onNavigate(s.id, 0)}
                    title={`Slide ${s.badge} (${s.speaker}, ${s.durationSec}s): ${s.title}`}
                    style={{
                      width: 34,
                      height: 30,
                      borderRadius: 7,
                      border: isCur ? "2px solid #ffffff" : `1px solid ${isHuy ? "#3b82f6" : "#10b981"}`,
                      background: isCur ? "#2563eb" : isHuy ? "#172554" : "#064e3b",
                      color: "#f8fafc",
                      fontSize: 12,
                      fontWeight: 700,
                      cursor: "pointer",
                    }}
                  >
                    {s.badge}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      <section className="presenter-right">
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <button type="button" className={`dock-btn${tab === "script" ? " is-active" : ""}`} onClick={() => setTab("script")}>
            Kịch bản &amp; Tra cứu
          </button>
          <button type="button" className={`dock-btn${tab === "qa" ? " is-active" : ""}`} onClick={() => setTab("qa")}>
            <ShieldAlert size={14} /> {DEFENSE_QA.length} Q&amp;A phản biện
          </button>
          <button type="button" className={`dock-btn${tab === "appendices" ? " is-active" : ""}`} onClick={() => setTab("appendices")}>
            16 Phụ lục (A–P)
          </button>
          {tab === "script" && currentMain && (
            <button
              type="button"
              className={`dock-btn${shortPathMode ? " is-active" : ""}`}
              style={{ marginLeft: "auto", fontSize: 12 }}
              onClick={() => setShortPathMode((v) => !v)}
              title="Hiện mẹo rút gọn khi chậm nhịp"
            >
              <Zap size={13} /> Rút gọn
            </button>
          )}
        </div>

        <div style={{ flex: 1, overflowY: "auto", paddingRight: 4 }}>
          {tab === "script" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {currentMain ? (
                <>
                  {/* Layer A: Delivery Script (Spoken aloud) */}
                  <div style={{ background: "#111b2e", padding: 15, borderRadius: 12, border: "1.5px solid #3b82f6" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8 }}>
                      <span style={{ fontSize: 12.5, color: "#60a5fa", fontWeight: 800, textTransform: "uppercase" }}>
                        Lớp A: Kịch bản nói ({currentMain.speaker}, ~{currentMain.durationSec}s)
                      </span>
                      <span className="mono" style={{ fontSize: 12, color: "#94a3b8" }}>
                        Bước: {currentMain.stepLabels[currentStep] ?? ""}
                      </span>
                    </div>
                    <p style={{ margin: 0, fontSize: 17.5, lineHeight: 1.62, color: "#f8fafc" }}>
                      {currentMain.deliveryScript}
                    </p>
                  </div>

                  {/* Transition / Handoff Cue */}
                  <div
                    style={{
                      background: currentMain.id === "s08" || currentMain.id === "s16" ? "#3b0764" : "#0f241c",
                      padding: "10px 14px",
                      borderRadius: 11,
                      border: `1px solid ${currentMain.id === "s08" || currentMain.id === "s16" ? "#a855f7" : "#15803d"}`,
                    }}
                  >
                    <div style={{ fontSize: 11.5, color: currentMain.id === "s08" || currentMain.id === "s16" ? "#e9d5ff" : "#6ee7b7", fontWeight: 800, textTransform: "uppercase" }}>
                      {currentMain.id === "s08" ? "Chuyển giao người nói (Huy → Minh)" : currentMain.id === "s16" ? "Chuyển sang Live Demo (Minh)" : "Câu nối sang slide tiếp theo"}
                    </div>
                    <div style={{ fontSize: 14.5, color: "#f8fafc", marginTop: 3 }}>{currentMain.transitionCue}</div>
                  </div>

                  {/* Short-Path Cue (highlighted when slow or toggled) */}
                  {(shortPathMode || paceWarn) && (
                    <div style={{ background: "#451a03", padding: "10px 14px", borderRadius: 11, border: "1px solid #d97706" }}>
                      <div style={{ fontSize: 11.5, color: "#fde68a", fontWeight: 800, textTransform: "uppercase" }}>
                        Mẹo rút gọn khi chậm nhịp (giữ nguyên rào khoa học)
                      </div>
                      <div style={{ fontSize: 14, color: "#fef3c7", marginTop: 3 }}>{currentMain.shortPathCue}</div>
                    </div>
                  )}

                  {/* Layer B: Presenter Reference (Silent lookup for formulas, caveats, Q&A) */}
                  <div style={{ background: "#0f172a", padding: 13, borderRadius: 12, border: "1px solid #334155" }}>
                    <div style={{ fontSize: 12, color: "#cbd5e1", fontWeight: 800, textTransform: "uppercase", marginBottom: 6 }}>
                      Lớp B: Tài liệu tra cứu nhanh (không cần đọc hết)
                    </div>
                    <div style={{ fontSize: 13.5, lineHeight: 1.55, color: "#cbd5e1", whiteSpace: "pre-line" }}>
                      {renderInlineCode(currentMain.presenterReference)}
                    </div>
                    <div className="mono" style={{ fontSize: 12, color: "#94a3b8", marginTop: 8, paddingTop: 8, borderTop: "1px solid #1e293b" }}>
                      Nguồn: {currentMain.evidenceRef}
                    </div>
                  </div>
                </>
              ) : (
                <div style={{ background: "#111b2e", padding: 16, borderRadius: 12, border: "1px solid #24334d" }}>
                  <div style={{ fontSize: 14, color: "#c4b5fd", fontWeight: 800 }}>Phụ lục {currentApp?.code}: {currentApp?.title}</div>
                  <p style={{ fontSize: 16, lineHeight: 1.6, color: "#f8fafc" }}>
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
                  placeholder="Tìm nhanh (TV / EN): M5, D-116, bootstrap, ECE, I2, MatchGate, C4..."
                  style={{ width: "100%", padding: "8px 10px 8px 34px", borderRadius: 8, border: "1px solid #334155", background: "#1e293b", color: "#f8fafc", fontSize: 14 }}
                />
              </div>
              {filteredQa.map((q) => (
                <div key={q.id} style={{ background: "#111b2e", padding: 12, borderRadius: 10, border: "1px solid #24334d" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "flex-start" }}>
                    <div style={{ fontSize: 14, fontWeight: 800, color: "#f8fafc" }}>{q.question}</div>
                    <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                      <button
                        type="button"
                        className="dock-btn is-active"
                        style={{ fontSize: 11.5, padding: "4px 8px" }}
                        onClick={() => onNavigate(q.jumpId, q.jumpStep ?? 0)}
                      >
                        {q.jumpId.toUpperCase()}
                      </button>
                      {q.appendixId && q.appendixId !== q.jumpId && (
                        <button
                          type="button"
                          className="dock-btn"
                          style={{ fontSize: 11.5, padding: "4px 8px", borderColor: "#7c3aed", color: "#c4b5fd" }}
                          onClick={() => onNavigate(q.appendixId!, 0)}
                        >
                          PL {q.appendixId.slice(1)}
                        </button>
                      )}
                    </div>
                  </div>
                  <div style={{ fontSize: 13.5, color: "#93c5fd", marginTop: 6, lineHeight: 1.45 }}>{q.shortAnswer}</div>
                  <div style={{ fontSize: 12, color: "#fca5a5", marginTop: 4 }}>Giới hạn: {q.limitation}</div>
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
