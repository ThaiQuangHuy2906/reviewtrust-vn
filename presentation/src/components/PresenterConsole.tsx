import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Clock, ExternalLink, Pause, Play, RotateCcw, Search, ShieldAlert, Sliders, Terminal, Zap } from "lucide-react";
import { DEFENSE_QA } from "../data/defenseQa";
import { VIETTRUST_EVIDENCE as EV } from "../data/evidence.generated";
import { ADAPTIVE_DEMO_PATHS, LIVE_DEMO_5MIN_STEPS, RELEASE3_DEPLOYED as R3 } from "../data/release3";
import {
  ADAPTIVE_DELIVERY_PATHS,
  APPENDICES,
  MAIN_SLIDES,
} from "../data/slidesMeta";
import {
  getFirstStopInRouteForSlide,
  getInternalStepSpec,
  getRouteById,
  getRoutePlannedCumulativeSec,
  getRouteStop,
  getRouteStopIndex,
  getSubStepCount,
  hasExploreControls,
  isSlideInRoute,
  resolvePresenterSpokenCue,
  resolvePresenterTransitionCue,
  type DeckPosition,
  type DeliveryRouteId,
  type ExploreState,
} from "../lib/routeNav";
import { S06B_QUERY_PRESETS } from "../lib/math";

export interface PresenterStatePayload {
  senderId?: string;
  id: string;
  step: number;
  subStep?: number;
  routeId?: DeliveryRouteId;
  explore?: ExploreState;
  replayKey?: number;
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
        style={{ background: "#233642", color: "#93d3c8", padding: "1px 5px", fontSize: "0.92em" }}
      >
        {part.slice(1, -1)}
      </code>
    ) : (
      part
    ),
  );
}

function ScaledPreview({ children, className = "" }: { children: ReactNode; className?: string }) {
  const boxRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.32);

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const update = () => {
      const rect = el.getBoundingClientRect();
      if (rect.width > 0) setScale(rect.width / 1600);
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  return (
    <div ref={boxRef} className={`presenter-preview-box ${className}`.trim()}>
      <div className="presenter-preview-inner" style={{ transform: `scale(${scale})` }}>
        {children}
      </div>
    </div>
  );
}

export function PresenterConsole({
  currentId,
  currentStep,
  currentSubStep,
  activeRouteId,
  nextId,
  nextStep,
  nextSubStep,
  exploreState,
  canPrev = true,
  canNext = true,
  isAppendix = false,
  hasReturnStack = false,
  appendixReturnTarget,
  returnToRouteTarget,
  renderDeckItem,
  onNavigate,
  onSelectSubStep,
  onExploreChange,
  onReplay,
  onResetSlide,
  onSelectRoute,
  onReturnToRoute,
  onReturnFromAppendix,
  onPrev,
  onNext,
}: {
  currentId: string;
  currentStep: number;
  currentSubStep: number;
  activeRouteId: DeliveryRouteId;
  nextId: string | null;
  nextStep: number;
  nextSubStep: number;
  exploreState: ExploreState;
  canPrev?: boolean;
  canNext?: boolean;
  isAppendix?: boolean;
  hasReturnStack?: boolean;
  appendixReturnTarget?: DeckPosition | null;
  returnToRouteTarget?: DeckPosition;
  renderDeckItem: (id: string, step: number, subStep?: number) => ReactNode;
  onNavigate: (id: string, step?: number, subStep?: number) => void;
  onSelectSubStep: (subStep: number) => void;
  onExploreChange: (patch: Partial<ExploreState>) => void;
  onReplay: () => void;
  onResetSlide: () => void;
  onSelectRoute: (routeId: DeliveryRouteId) => void;
  onReturnToRoute?: () => void;
  onReturnFromAppendix?: () => void;
  onPrev: (skipInnerSteps?: boolean) => void;
  onNext: (skipInnerSteps?: boolean) => void;
}) {
  const [tab, setTab] = useState<"script" | "demo" | "qa" | "appendices">("script");
  const [demoPathId, setDemoPathId] = useState<"quick" | "standard" | "extended">("standard");
  const [shortPathMode, setShortPathMode] = useState(false);
  const [qaQuery, setQaQuery] = useState("");
  const [elapsedSec, setElapsedSec] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);

  const calT = EV.reviewguard.calibration.devInSample.M4.temperature; // 1.212031
  const activePath = useMemo(() => getRouteById(activeRouteId), [activeRouteId]);
  const activeRouteStopIdx = useMemo(
    () => getRouteStopIndex(currentId, currentStep, currentSubStep, activeRouteId),
    [currentId, currentStep, currentSubStep, activeRouteId],
  );
  const isCurrentOnRoute = !isAppendix && activeRouteStopIdx >= 0;
  const activeRouteStop = useMemo(
    () => getRouteStop(currentId, currentStep, currentSubStep, activeRouteId),
    [currentId, currentStep, currentSubStep, activeRouteId],
  );
  const resolvedCue = useMemo(
    () =>
      resolvePresenterSpokenCue({
        id: currentId,
        step: currentStep,
        subStep: currentSubStep,
        routeId: activeRouteId,
        exploreState,
        calT,
      }),
    [currentId, currentStep, currentSubStep, activeRouteId, exploreState, calT],
  );
  const resolvedTransition = useMemo(
    () =>
      resolvePresenterTransitionCue({
        currentId,
        currentStep,
        currentSubStep,
        routeId: activeRouteId,
        nextTarget: nextId ? { id: nextId, step: nextStep, subStep: nextSubStep } : null,
        isCurrentOnRoute,
        appendixReturnTarget: hasReturnStack ? (appendixReturnTarget ?? null) : null,
      }),
    [
      currentId,
      currentStep,
      currentSubStep,
      activeRouteId,
      nextId,
      nextStep,
      nextSubStep,
      isCurrentOnRoute,
      hasReturnStack,
      appendixReturnTarget,
    ],
  );
  const activeSubSpec = useMemo(
    () => getInternalStepSpec(currentId, currentStep),
    [currentId, currentStep],
  );
  const activeSubCount = getSubStepCount(currentId, currentStep);
  const showInteractiveStrip = hasExploreControls(currentId, currentStep);
  const activeDemoPath = useMemo(
    () => ADAPTIVE_DEMO_PATHS.find((p) => p.id === demoPathId) ?? ADAPTIVE_DEMO_PATHS[1],
    [demoPathId],
  );
  const BUDGET_SEC = activePath.budgetSec; // Reference path budget (null = free stopwatch in Full mode)

  useEffect(() => {
    if (!timerRunning) return;
    const h = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(h);
  }, [timerRunning]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      // Allow Escape to escape any focused input/slider cleanly
      if (e.key === "Escape") {
        if (document.activeElement instanceof HTMLElement) {
          document.activeElement.blur();
        }
        return;
      }
      // Hardware clickers (PageDown / PageUp) MUST always navigate even if focus sits on a range slider or Q&A search input
      if (e.key === "PageDown") {
        e.preventDefault();
        if (document.activeElement instanceof HTMLInputElement || document.activeElement instanceof HTMLTextAreaElement) {
          document.activeElement.blur();
        }
        onNext(e.shiftKey);
        return;
      }
      if (e.key === "PageUp") {
        e.preventDefault();
        if (document.activeElement instanceof HTMLInputElement || document.activeElement instanceof HTMLTextAreaElement) {
          document.activeElement.blur();
        }
        onPrev(e.shiftKey);
        return;
      }
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === "ArrowRight" || e.key === " ") {
        e.preventDefault();
        onNext(e.shiftKey);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        onPrev(e.shiftKey);
      } else if (e.key === "r" || e.key === "R") {
        e.preventDefault();
        if (e.shiftKey) {
          onResetSlide();
        } else {
          onReplay();
        }
      } else if (e.key === "Backspace" && isAppendix && onReturnFromAppendix) {
        e.preventDefault();
        onReturnFromAppendix();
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
  }, [onNext, onPrev, onReplay, onResetSlide, isAppendix, onReturnFromAppendix]);

  const currentMainIdx = MAIN_SLIDES.findIndex((s) => s.id === currentId);
  const currentMain = currentMainIdx >= 0 ? MAIN_SLIDES[currentMainIdx] : undefined;
  const currentApp = APPENDICES.find((a) => a.id === currentId);

  const plannedCumulativeSec = useMemo(
    () => getRoutePlannedCumulativeSec(currentId, currentStep, currentSubStep, activeRouteId),
    [currentId, currentStep, currentSubStep, activeRouteId],
  );

  const nextMainMeta = nextId ? MAIN_SLIDES.find((s) => s.id === nextId) : undefined;
  const nextAppMeta = nextId ? APPENDICES.find((a) => a.id === nextId) : undefined;
  const nextSubSpec = nextId ? getInternalStepSpec(nextId, nextStep) : undefined;
  const nextLabel = nextMainMeta
    ? nextSubSpec
      ? `S${nextMainMeta.badge} (bước ${nextStep + 1}/${nextMainMeta.stepLabels.length}, ý ${nextSubStep + 1}/${nextSubSpec.labels.length})`
      : `S${nextMainMeta.badge} (bước ${nextStep + 1}/${nextMainMeta.stepLabels.length})`
    : nextAppMeta
      ? `Phụ lục ${nextAppMeta.code}`
      : "Hết lộ trình";

  const paceDeltaSec = elapsedSec - plannedCumulativeSec;
  const paceWarn =
    BUDGET_SEC !== null
    && timerRunning
    && currentMain
    && currentMain.phase !== "post-demo-qa"
    && paceDeltaSec > 45;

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

  const remaining = BUDGET_SEC !== null ? BUDGET_SEC - elapsedSec : null;
  const effectiveS10Temp = exploreState.s10aTemp ?? (currentSubStep === 0 ? 1.0 : calT);

  const miniBtnStyle = (active: boolean) => ({
    padding: "3px 8px",
    fontSize: 11.5,
    fontWeight: 700,
    border: active ? "1.5px solid #80d6c6" : "1px solid #3c5463",
    background: active ? "#087869" : "#22343f",
    color: "#f7f6f2",
    cursor: "pointer",
  });

  return (
    <div
      className="presenter-shell"
      data-active-route={activeRouteId}
      data-on-route={isCurrentOnRoute ? "true" : "false"}
      data-current-substep={currentSubStep}
    >
      <header className="presenter-topbar">
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <span className="pill" style={{ fontSize: 12, background: "#087869", color: "#fff", borderColor: "#087869" }}>
            VIETTRUST PRESENTER
          </span>
          {currentMain ? (
            <>
              <span
                className="pill"
                style={{
                  fontSize: 12.5,
                  background: currentMain.speaker === "Huy" ? "#164f9f" : "#087869",
                  color: "#ffffff",
                  borderColor: "transparent",
                }}
              >
                {currentMain.speaker} ({currentMain.speaker === "Huy" ? "S01–S09" : "S10–S17 + Demo"})
              </span>
              <span style={{ fontSize: 13.5, color: "#cdd7d7", fontWeight: 600 }}>
                Slide {currentMain.badge}/{MAIN_SLIDES.length} | Bước {currentStep + 1}/{currentMain.stepLabels.length}
                {activeSubCount > 1 ? ` | Ý ${currentSubStep + 1}/${activeSubCount}` : ""}
              </span>
              {isCurrentOnRoute ? (
                <span className="pill" style={{ fontSize: 12, background: "#173c37", color: "#93d3c8", borderColor: "#087869" }}>
                  Lộ trình {activePath.shortLabel}: Chặng {activeRouteStopIdx + 1}/{activePath.stops.length}
                </span>
              ) : (
                <span className="pill" data-off-route-banner="true" style={{ fontSize: 12, background: "#5c2b17", color: "#fde3d2", borderColor: "#b4512a" }}>
                  Ngoài lộ trình {activePath.shortLabel}
                </span>
              )}
            </>
          ) : (
            <span style={{ fontSize: 14, color: "#d5cae6", fontWeight: 700 }}>
              Phụ lục {currentApp?.code}: {currentApp?.title}
            </span>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {paceWarn && (
            <span className="pill" style={{ fontSize: 12, background: "#7c3217", color: "#fde3d2", borderColor: "#b4512a" }}>
              Chậm nhịp +{paceDeltaSec}s
            </span>
          )}
          <div
            className="mono"
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 11px",
              background: remaining !== null && remaining < 0 ? "#7c2617" : paceWarn ? "#7c3217" : "#22343f",
              color: remaining !== null && remaining < 120 ? "#f7c7b5" : "#f7f6f2",
              fontSize: 14.5,
              fontWeight: 700,
              border: "1px solid #3c5463",
            }}
            title={`${activePath.title} (kịch bản tham chiếu, chưa phải quy định môn học). ${activePath.speakerSplit}`}
          >
            <Clock size={14} />
            {formatClock(elapsedSec)}{" "}
            <span style={{ color: "#9eb1b8", fontWeight: 500 }}>
              {BUDGET_SEC !== null
                ? `/ ${formatClock(BUDGET_SEC)} (mốc ${formatClock(plannedCumulativeSec)})`
                : "(Tự do / Full)"}
            </span>
          </div>
          <button type="button" className="dock-btn" onClick={() => setTimerRunning((v) => !v)} title="Bắt đầu / Dừng đồng hồ (T)">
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
          <button type="button" className="dock-btn" onClick={onResetSlide} title="Đặt lại slide và trạng thái tương tác về đầu (Shift+R)" style={{ fontSize: 12 }}>
            Reset
          </button>
          {isAppendix && hasReturnStack && onReturnFromAppendix && (
            <button type="button" className="dock-btn is-active" onClick={onReturnFromAppendix} title="Quay về slide chính trên cả 2 màn hình (Backspace)">
              ← Về slide chính
            </button>
          )}
          {!isAppendix && !isCurrentOnRoute && onReturnToRoute && returnToRouteTarget && (
            <button
              type="button"
              className="dock-btn"
              data-return-route="true"
              style={{ borderColor: "#d9825b", color: "#fde3d2", background: "#5c2b17" }}
              onClick={onReturnToRoute}
              title={`Quay về điểm lộ trình ${activePath.shortLabel} (${returnToRouteTarget.id.toUpperCase()})`}
            >
              ← Về lộ trình ({returnToRouteTarget.id.toUpperCase()})
            </button>
          )}
          <button type="button" className="dock-btn" disabled={!canPrev} onClick={() => onPrev(false)}><ChevronLeft size={16} /> Lùi</button>
          <button type="button" className="dock-btn is-active" disabled={!canNext} onClick={() => onNext(false)}>Tiến <ChevronRight size={16} /></button>
        </div>
      </header>

      <section className={`presenter-left${showInteractiveStrip ? " has-explore" : ""}`}>
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "#9eb1b8", textTransform: "uppercase" }}>
              Màn chiếu chính (Audience Stage)
            </span>
            {activeSubSpec && (
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#93d3c8" }}>
                {activeSubSpec.labels[currentSubStep]}
              </span>
            )}
          </div>
          <ScaledPreview className="presenter-preview-main">{renderDeckItem(currentId, currentStep, currentSubStep)}</ScaledPreview>
        </div>

        {/* Private Presenter-Only Interactive Exploration Strip (synced live to Audience Stage) */}
        {showInteractiveStrip && (
          <div
            data-presenter-explore-strip="true"
            style={{
              background: "#162933",
              border: "1px solid #2d5563",
              borderLeft: "4px solid #80d6c6",
              padding: "8px 12px",
              display: "flex",
              flexDirection: "column",
              gap: 7,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#93d3c8", textTransform: "uppercase", display: "inline-flex", alignItems: "center", gap: 6 }}>
                <Sliders size={13} /> Điều khiển minh họa (đồng bộ trực tiếp màn chiếu)
              </span>
              <span style={{ fontSize: 11, color: "#8ea2a8" }}>
                Mũi tên → / ← tự tiến từng bước chính; nút dưới đây dùng để khám phá thêm
              </span>
            </div>

            {currentId === "s05" && currentStep === 0 && (
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {["1. Động: Row CV", "2. Động: Group CV", "3. Song song"].map((lbl, idx) => (
                  <button key={lbl} type="button" style={miniBtnStyle(currentSubStep === idx)} onClick={() => onSelectSubStep(idx)}>
                    {lbl}
                  </button>
                ))}
              </div>
            )}

            {currentId === "s06" && currentStep === 0 && (
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {["1. Ma trận H", "2. Áp mặt nạ m_i", "3. Cộng & ÷ 3"].map((lbl, idx) => (
                  <button key={lbl} type="button" style={miniBtnStyle(currentSubStep === idx)} onClick={() => onSelectSubStep(idx)}>
                    {lbl}
                  </button>
                ))}
              </div>
            )}

            {currentId === "s06" && currentStep === 1 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
                <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
                  <span style={{ fontSize: 11, color: "#9eb1b8", marginRight: 2 }}>Bước:</span>
                  {["1. s_k", "2. α_k", "3. Tổng hợp d"].map((lbl, idx) => (
                    <button key={lbl} type="button" style={miniBtnStyle(currentSubStep === idx)} onClick={() => onSelectSubStep(idx)}>
                      {lbl}
                    </button>
                  ))}
                </div>
                <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
                  <span style={{ fontSize: 11, color: "#9eb1b8", marginRight: 2 }}>Query:</span>
                  {S06B_QUERY_PRESETS.map((qp, idx) => (
                    <button
                      key={qp.label}
                      type="button"
                      style={miniBtnStyle(exploreState.s06bQueryIdx === idx)}
                      onClick={() => onExploreChange({ s06bQueryIdx: idx as 0 | 1 | 2 | 3 })}
                    >
                      {qp.label}
                    </button>
                  ))}
                </div>
                <div style={{ display: "flex", gap: 4, alignItems: "center" }}>
                  <span style={{ fontSize: 11, color: "#9eb1b8", marginRight: 2 }}>Góc 3D:</span>
                  <button
                    type="button"
                    style={miniBtnStyle(exploreState.s06bCam.azim === 42 && exploreState.s06bCam.elev === 24)}
                    onClick={() => onExploreChange({ s06bCam: { azim: 42, elev: 24 } })}
                  >
                    3D chuẩn
                  </button>
                  <button
                    type="button"
                    style={miniBtnStyle(exploreState.s06bCam.elev >= 40)}
                    onClick={() => onExploreChange({ s06bCam: { azim: 44, elev: 52 } })}
                  >
                    Nhìn đỉnh
                  </button>
                  <button
                    type="button"
                    style={miniBtnStyle(exploreState.s06bCam.azim <= 20)}
                    onClick={() => onExploreChange({ s06bCam: { azim: 16, elev: 16 } })}
                  >
                    Góc bên
                  </button>
                </div>
              </div>
            )}

            {currentId === "s08" && currentStep === 1 && (
              <div style={{ display: "flex", gap: 6 }}>
                <button type="button" style={miniBtnStyle(!exploreState.s08bNorm)} onClick={() => onExploreChange({ s08bNorm: false })}>
                  Số mẫu
                </button>
                <button type="button" style={miniBtnStyle(exploreState.s08bNorm)} onClick={() => onExploreChange({ s08bNorm: true })}>
                  Tỷ lệ (%)
                </button>
              </div>
            )}

            {currentId === "s10" && currentStep === 0 && (
              <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                <button
                  type="button"
                  style={miniBtnStyle(exploreState.s10aTemp === null && currentSubStep === 0)}
                  onClick={() => onSelectSubStep(0)}
                >
                  1. Trước (T = 1,000)
                </button>
                <button
                  type="button"
                  style={miniBtnStyle(exploreState.s10aTemp === null && currentSubStep === 1)}
                  onClick={() => onSelectSubStep(1)}
                >
                  2. Sau (T = 1,212031)
                </button>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, color: "#cdd7d7" }}>
                  Tự kéo T = <strong className="mono">{effectiveS10Temp.toFixed(3).replace(".", ",")}</strong>
                  <input
                    type="range"
                    min="0.70"
                    max="2.00"
                    step="0.01"
                    value={effectiveS10Temp}
                    onChange={(e) => onExploreChange({ s10aTemp: Number(e.target.value) })}
                    aria-label="Kéo nhiệt độ T đồng bộ màn chiếu"
                    style={{ width: 110 }}
                  />
                </label>
              </div>
            )}

            {currentId === "s10" && currentStep === 1 && (
              <div style={{ display: "flex", gap: 6 }}>
                <button type="button" style={miniBtnStyle(exploreState.s10bDiagMode === "top")} onClick={() => onExploreChange({ s10bDiagMode: "top" })}>
                  Lớp cao nhất
                </button>
                <button type="button" style={miniBtnStyle(exploreState.s10bDiagMode === "binary")} onClick={() => onExploreChange({ s10bDiagMode: "binary" })}>
                  P(spam)
                </button>
              </div>
            )}
          </div>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "0.72fr 1fr", gap: 12, alignItems: "start" }}>
          <div>
            <div
              style={{ fontSize: 12, fontWeight: 700, color: "#9eb1b8", textTransform: "uppercase", marginBottom: 6 }}
              data-next-target={nextId ? `${nextId}:${nextStep}:${nextSubStep}` : "end"}
            >
              Kế tiếp ({activePath.shortLabel}): <span style={{ color: "#93d3c8" }}>{nextLabel}</span>
            </div>
            {nextId ? (
              <ScaledPreview>{renderDeckItem(nextId, nextStep, nextSubStep)}</ScaledPreview>
            ) : (
              <div style={{ padding: 14, background: "#173c37", color: "#e5eeed", fontSize: 13.5, border: "1px solid #087869" }}>
                <strong>Slide cuối (Q&amp;A):</strong> Sẵn sàng phản biện, tra cứu 31 Q&amp;A và {APPENDICES.length} Phụ lục A–Q.
              </div>
            )}
          </div>
          <div style={{ background: "#1a2a34", padding: 12, border: "1px solid #304552", display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#a4dfd4", textTransform: "uppercase" }}>
                Lộ trình điều hướng ({activePath.stops.length} chặng)
              </span>
              <div style={{ display: "flex", gap: 4 }}>
                {ADAPTIVE_DELIVERY_PATHS.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    aria-pressed={activeRouteId === p.id}
                    onClick={() => onSelectRoute(p.id)}
                    title={`${p.title} (${p.depthProfile})`}
                    style={{
                      padding: "2px 7px",
                      fontSize: 11.5,
                      fontWeight: 700,
                      border: activeRouteId === p.id ? "1.5px solid #80d6c6" : "1px solid #3c5463",
                      background: activeRouteId === p.id ? "#087869" : "#22343f",
                      color: "#f7f6f2",
                      cursor: "pointer",
                    }}
                  >
                    {p.shortLabel}
                  </button>
                ))}
              </div>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
              {MAIN_SLIDES.map((s) => {
                const isHuy = s.speaker === "Huy";
                const isCur = s.id === currentId;
                const isSpecial = s.phase !== "academic";
                const inPath = isSlideInRoute(s.id, activeRouteId);
                const targetStop = getFirstStopInRouteForSlide(s.id, activeRouteId);
                return (
                  <button
                    key={s.id}
                    type="button"
                    data-slide-jump={s.id}
                    onClick={() => onNavigate(s.id, targetStop.step, targetStop.subStep)}
                    title={`Slide ${s.badge} (${s.speaker}${inPath ? `, thuộc lộ trình ${activePath.shortLabel}` : `, ngoài lộ trình ${activePath.shortLabel} - bấm để mở thêm`}): ${s.title}`}
                    style={{
                      width: 34,
                      height: 30,
                      border: isCur
                        ? "2px solid #ffffff"
                        : inPath
                          ? `1px solid ${isSpecial ? "#b4512a" : isHuy ? "#3b76c4" : "#0e9a87"}`
                          : "1px dashed #516875",
                      background: isCur ? "#164f9f" : isSpecial ? "#522819" : isHuy ? "#1c3352" : "#153d38",
                      opacity: isCur || inPath ? 1 : 0.42,
                      color: "#f7f6f2",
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
            <div style={{ fontSize: 11.5, color: "#9eb1b8", lineHeight: 1.38 }}>
              <strong style={{ color: "#cdd7d7" }}>{activePath.depthProfile}:</strong> {activePath.speakerSplit}
            </div>
          </div>
        </div>
      </section>

      <section className="presenter-right">
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <button type="button" className={`dock-btn${tab === "script" ? " is-active" : ""}`} onClick={() => setTab("script")}>
            Kịch bản &amp; Tra cứu
          </button>
          <button type="button" className={`dock-btn${tab === "demo" ? " is-active" : ""}`} onClick={() => setTab("demo")}>
            <Terminal size={14} /> Live Demo (Minh)
          </button>
          <button type="button" className={`dock-btn${tab === "qa" ? " is-active" : ""}`} onClick={() => setTab("qa")}>
            <ShieldAlert size={14} /> {DEFENSE_QA.length} Q&amp;A
          </button>
          <button type="button" className={`dock-btn${tab === "appendices" ? " is-active" : ""}`} onClick={() => setTab("appendices")}>
            {APPENDICES.length} Phụ lục (A–Q)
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
                  {!isCurrentOnRoute && (
                    <div style={{ background: "#492415", padding: "9px 14px", border: "1px solid #b4512a", fontSize: 13.5, color: "#fde8dc", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                      <span>
                        <strong>Ngoài lộ trình {activePath.shortLabel}:</strong> đang mở bổ sung S{currentMain.badge} (bước {currentStep + 1}/{currentMain.stepLabels.length}{activeSubCount > 1 ? `, ý ${currentSubStep + 1}/${activeSubCount}` : ""}). Khi bấm <strong>Tiến</strong> qua hết slide này sẽ tự nối lại vào <strong>{nextLabel}</strong>.
                      </span>
                      {onReturnToRoute && returnToRouteTarget && (
                        <button type="button" className="dock-btn" style={{ flexShrink: 0, borderColor: "#d9825b", color: "#fde8dc" }} onClick={onReturnToRoute}>
                          Về lộ trình
                        </button>
                      )}
                    </div>
                  )}

                  {/* LAYER A: Current Spoken Script (Strictly scoped to current meaningful navigation stop) */}
                  <div style={{ background: "#1a2a34", padding: 15, borderLeft: `4px solid ${resolvedCue.isLiveExplore ? "#d9825b" : "#087869"}`, border: "1px solid #304552" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8, flexWrap: "wrap" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <span style={{ fontSize: 12.5, color: "#80d6c6", fontWeight: 700, textTransform: "uppercase" }}>
                          {activeRouteStop
                            ? `Lớp A: Lời thoại bước hiện tại (${currentMain.speaker}, ~${activeRouteStop.durationSec}s)`
                            : `Lớp A: Lời thoại bước hiện tại (${currentMain.speaker})`}
                        </span>
                        {resolvedCue.liveBadge && (
                          <span
                            data-presenter-live-cue-badge="true"
                            style={{
                              fontSize: 11.5,
                              fontWeight: 700,
                              padding: "2px 8px",
                              background: "#5c2b17",
                              color: "#fde3d2",
                              border: "1px solid #d9825b",
                            }}
                          >
                            {resolvedCue.liveBadge}
                          </span>
                        )}
                      </div>
                      <span className="mono" style={{ fontSize: 12, color: "#9eb1b8" }}>
                        {activeSubSpec
                          ? `${currentMain.stepLabels[currentStep]} | ${activeSubSpec.labels[currentSubStep]}`
                          : (currentMain.stepLabels[currentStep] ?? "")}
                      </span>
                    </div>
                    <p
                      data-presenter-spoken-cue="true"
                      style={{ margin: 0, fontSize: 17.5, lineHeight: 1.62, color: "#f7f6f2" }}
                    >
                      {resolvedCue.text}
                    </p>
                  </div>

                  {/* LAYER B: Natural Spoken Transition (pure speakable Vietnamese; omitted when redundant on internal subSteps / Q&A) */}
                  {resolvedTransition.spokenTransition && (
                    <div
                      data-presenter-spoken-transition-box="true"
                      data-presenter-transition-kind={resolvedTransition.kind}
                      style={{
                        background:
                          resolvedTransition.kind === "handoff" || resolvedTransition.kind === "demo"
                            ? "#3b2342"
                            : "#15332f",
                        padding: "11px 14px",
                        border: `1px solid ${
                          resolvedTransition.kind === "handoff" || resolvedTransition.kind === "demo"
                            ? "#8b6fb0"
                            : "#087869"
                        }`,
                        borderLeft: `4px solid ${
                          resolvedTransition.kind === "handoff" || resolvedTransition.kind === "demo"
                            ? "#b497dc"
                            : "#29b69f"
                        }`,
                      }}
                    >
                      <div
                        style={{
                          fontSize: 11.5,
                          color:
                            resolvedTransition.kind === "handoff" || resolvedTransition.kind === "demo"
                              ? "#e1d4f2"
                              : "#80d6c6",
                          fontWeight: 700,
                          textTransform: "uppercase",
                        }}
                      >
                        Lớp B: Câu nối nói tự nhiên {resolvedTransition.kind === "handoff" ? "(chuyển giao người nói)" : resolvedTransition.kind === "demo" ? "(mở đầu Live Demo)" : ""}
                      </div>
                      <div data-presenter-transition-cue="true" style={{ fontSize: 15.5, color: "#f7f6f2", marginTop: 4, lineHeight: 1.52 }}>
                        {resolvedTransition.spokenTransition}
                      </div>
                    </div>
                  )}

                  {(shortPathMode || paceWarn) && (
                    <div style={{ background: "#492415", padding: "10px 14px", border: "1px solid #b4512a" }}>
                      <div style={{ fontSize: 11.5, color: "#f5c2a6", fontWeight: 700, textTransform: "uppercase" }}>
                        Mẹo rút gọn khi chậm nhịp (giữ nguyên rào khoa học)
                      </div>
                      <div style={{ fontSize: 14, color: "#fde8dc", marginTop: 3 }}>{currentMain.shortPathCue}</div>
                    </div>
                  )}

                  {/* LAYER C: Navigation Cue & Supporting Reference (Destination, Handoff/Skip, Full Slide Script Collapsible, Reference) */}
                  <div style={{ background: "#16232c", padding: 13, border: "1px solid #304552", display: "flex", flexDirection: "column", gap: 10 }}>
                    <div style={{ fontSize: 12, color: "#b7c9cf", fontWeight: 700, textTransform: "uppercase" }}>
                      Lớp C: Điều hướng &amp; Tài liệu tra cứu
                    </div>

                    <div
                      data-presenter-nav-box="true"
                      data-presenter-transition-kind={!resolvedTransition.spokenTransition ? resolvedTransition.kind : undefined}
                      data-presenter-nav-kind={resolvedTransition.kind}
                      style={{
                        background: resolvedTransition.kind === "route-skip" ? "#212b3f" : "#1c2d37",
                        padding: "8px 11px",
                        border: `1px solid ${resolvedTransition.kind === "route-skip" ? "#5f79ab" : "#324956"}`,
                      }}
                    >
                      <div data-presenter-transition-heading="true" style={{ fontSize: 11.2, color: "#93d3c8", fontWeight: 700, textTransform: "uppercase" }}>
                        {resolvedTransition.heading}
                      </div>
                      <div data-presenter-nav-cue="true" style={{ fontSize: 13.5, color: "#dce6e8", marginTop: 2, lineHeight: 1.44 }}>
                        {resolvedTransition.navCue}
                      </div>
                    </div>

                    {currentMain.stepLabels.length > 1 && (
                      <details style={{ background: "#121e26", border: "1px solid #293c48", padding: "7px 10px" }}>
                        <summary style={{ cursor: "pointer", fontSize: 12.2, fontWeight: 700, color: "#9eb1b8" }}>
                          Xem toàn bộ kịch bản Slide {currentMain.badge} ({currentMain.stepLabels.length} bước)
                        </summary>
                        <div style={{ fontSize: 13, lineHeight: 1.5, color: "#b9c8cd", marginTop: 6, whiteSpace: "pre-line" }}>
                          {currentMain.deliveryScript}
                        </div>
                      </details>
                    )}

                    <div style={{ fontSize: 13.5, lineHeight: 1.55, color: "#cdd7d7", whiteSpace: "pre-line" }}>
                      {renderInlineCode(currentMain.presenterReference)}
                    </div>
                    <div className="mono" style={{ fontSize: 12, color: "#8ea2a8", paddingTop: 8, borderTop: "1px solid #263945" }}>
                      Nguồn: {currentMain.evidenceRef}
                    </div>
                  </div>
                </>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  <div style={{ background: "#1a2a34", padding: 16, border: "1px solid #304552" }}>
                    <div style={{ fontSize: 14, color: "#d5cae6", fontWeight: 700 }}>Phụ lục {currentApp?.code}: {currentApp?.title}</div>
                    <p style={{ fontSize: 16, lineHeight: 1.6, color: "#f7f6f2", marginTop: 8 }}>
                      <strong>Câu hỏi được phản biện:</strong> {currentApp?.defendsQuestion}
                    </p>
                    <div className="mono" style={{ fontSize: 13, color: "#9eb1b8", marginTop: 8 }}>{currentApp?.evidenceRef}</div>
                  </div>
                  <div
                    data-presenter-transition-kind={resolvedTransition.kind}
                    data-presenter-nav-kind={resolvedTransition.kind}
                    style={{
                      background: resolvedTransition.kind === "appendix-return" ? "#15332f" : "#1a2a34",
                      padding: "10px 14px",
                      border: `1px solid ${resolvedTransition.kind === "appendix-return" ? "#087869" : "#304552"}`,
                    }}
                  >
                    <div data-presenter-transition-heading="true" style={{ fontSize: 11.5, color: "#80d6c6", fontWeight: 700, textTransform: "uppercase" }}>
                      Lớp C: {resolvedTransition.heading}
                    </div>
                    <div data-presenter-nav-cue="true" style={{ fontSize: 14.5, color: "#f7f6f2", marginTop: 3 }}>
                      {resolvedTransition.navCue}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {tab === "demo" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ background: "#15332f", padding: 14, border: "1px solid #087869" }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: "#80d6c6", textTransform: "uppercase" }}>
                  Điều hành Live Demo linh hoạt: Nguyễn Văn Minh (ẩn khỏi màn chiếu)
                </div>
                <div style={{ fontSize: 13.8, color: "#e5eeed", marginTop: 6, lineHeight: 1.5 }}>
                  Azure <strong>{R3.tag}</strong> (<code>{R3.bundleId}</code>, 2 vCPU / 4 GiB, HTTPS-only, <code>/readyz 200</code>). Dự phòng local: <code>OPEN-WEB-APP.cmd</code> (<code>127.0.0.1:8000</code>). Thời lượng Demo chưa cố định từ môn học; chọn kịch bản tham chiếu bên dưới. Xong Demo bấm <strong>Tiến</strong> sang Slide 18 (Q&amp;A).
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
                  {ADAPTIVE_DEMO_PATHS.map((dp) => (
                    <button
                      key={dp.id}
                      type="button"
                      className={`dock-btn${demoPathId === dp.id ? " is-active" : ""}`}
                      style={{ fontSize: 12.5, padding: "5px 10px" }}
                      onClick={() => setDemoPathId(dp.id)}
                    >
                      {dp.label}
                    </button>
                  ))}
                </div>
                <div style={{ fontSize: 13, color: "#a4dfd4", marginTop: 8, lineHeight: 1.44 }}>
                  <strong>{activeDemoPath.label}:</strong> {activeDemoPath.summary}
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
                  <a className="dock-btn is-active" href={`${R3.publicUrl}/`} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    <ExternalLink size={14} /> Mở Azure Demo ({R3.tag})
                  </a>
                  <a className="dock-btn" href={`${R3.publicUrl}/explore.html`} target="_blank" rel="noreferrer" style={{ textDecoration: "none", borderColor: "#4b6472" }}>
                    <ExternalLink size={14} /> Execution Trace
                  </a>
                  <a className="dock-btn" href="http://127.0.0.1:8000/" target="_blank" rel="noreferrer" style={{ textDecoration: "none", borderColor: "#4b6472" }}>
                    <ExternalLink size={14} /> Local (:8000)
                  </a>
                </div>
              </div>

              {LIVE_DEMO_5MIN_STEPS.map((st) => {
                const included = activeDemoPath.steps.includes(st.stepNumber);
                return (
                  <div
                    key={st.stepNumber}
                    style={{
                      background: "#1a2a34",
                      padding: 12,
                      border: included ? "1px solid #3c6b63" : "1px dashed #304552",
                      opacity: included ? 1 : 0.52,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <strong style={{ fontSize: 14.5, color: "#f7f6f2" }}>
                        B{st.stepNumber}. {st.shortTitle} {!included ? "(lướt ở lộ trình nhanh)" : ""}
                      </strong>
                      <span className="mono" style={{ fontSize: 12.5, color: "#80d6c6" }}>{st.window}</span>
                    </div>
                    <div style={{ fontSize: 13.5, color: "#cdd7d7", marginTop: 5, lineHeight: 1.48 }}>{st.modalDetail}</div>
                  </div>
                );
              })}
            </div>
          )}

          {tab === "qa" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ position: "relative" }}>
                <Search size={15} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "#9eb1b8" }} />
                <input
                  type="search"
                  value={qaQuery}
                  onChange={(e) => setQaQuery(e.target.value)}
                  placeholder="Tìm nhanh (TV / EN): M5, D-116, bootstrap, ECE, I2, MatchGate, C4..."
                  style={{ width: "100%", padding: "8px 10px 8px 34px", border: "1px solid #3c5463", background: "#1a2a34", color: "#f7f6f2", fontSize: 14 }}
                />
              </div>
              {filteredQa.map((q) => (
                <div key={q.id} style={{ background: "#1a2a34", padding: 12, border: "1px solid #304552" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "flex-start" }}>
                    <div style={{ fontSize: 14, fontWeight: 700, color: "#f7f6f2" }}>{q.question}</div>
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
                          style={{ fontSize: 11.5, padding: "4px 8px", borderColor: "#8b6fb0", color: "#d5cae6" }}
                          onClick={() => onNavigate(q.appendixId!, 0, 0)}
                        >
                          PL {q.appendixId.slice(1)}
                        </button>
                      )}
                    </div>
                  </div>
                  <div style={{ fontSize: 13.5, color: "#93d3c8", marginTop: 6, lineHeight: 1.45 }}>{q.shortAnswer}</div>
                  <div style={{ fontSize: 12, color: "#f5c2a6", marginTop: 4 }}>Giới hạn: {q.limitation}</div>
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
                  onClick={() => onNavigate(a.id, 0, 0)}
                  style={{
                    textAlign: "left",
                    padding: 10,
                    border: a.id === currentId ? "2px solid #8b6fb0" : "1px solid #304552",
                    background: a.id === currentId ? "#2e2340" : "#1a2a34",
                    color: "#f7f6f2",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 12, fontWeight: 700, color: "#d5cae6" }}>Phụ lục {a.code} ({a.group})</div>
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
