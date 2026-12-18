import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import {
  ControlDock,
  DefenseNavigatorModal,
  GoToSlideModal,
  LiveDemoModal,
  OverviewModal,
  ShortcutsModal,
  SpeakerNotesDrawer,
} from "./components/Overlays";
import {
  PresenterConsole,
  SYNC_CHANNEL,
  SYNC_STORAGE_KEY,
  type PresenterStatePayload,
} from "./components/PresenterConsole";
import { SlideFrame } from "./components/SlideFrame";
import { APPENDICES, MAIN_SLIDES, STATIC_SUBMISSION_PAGES } from "./data/slidesMeta";
import {
  AppendixA,
  AppendixB,
  AppendixC,
  AppendixD,
  AppendixE,
  AppendixF,
  AppendixG,
  AppendixH,
} from "./slides/AppendicesPart1";
import {
  AppendixI,
  AppendixJ,
  AppendixK,
  AppendixL,
  AppendixM,
  AppendixN,
  AppendixO,
  AppendixP,
} from "./slides/AppendicesPart2";
import {
  Slide01Hero,
  Slide02Problem,
  Slide03ResearchQuestions,
  Slide04SystemSolution,
  Slide05DatasetsAudit,
  Slide06MetricsAndProtocol,
} from "./slides/MainSlidesPart1";
import {
  Slide07ModelSelection,
  Slide08NeuralArchitecture,
  Slide09WorkedExampleGuard,
  Slide10GuardTestResults,
  Slide11ContextFinding,
} from "./slides/MainSlidesPart2";
import {
  Slide12ReliabilityAndLive,
  Slide13InsightAndMatchGate,
  Slide14WorkedExampleE2E,
  Slide15EndToEndAndErrors,
  Slide16SystemAndConclusion,
} from "./slides/MainSlidesPart3";

const MAIN_IDS = MAIN_SLIDES.map((s) => s.id);
const APPENDIX_IDS = APPENDICES.map((a) => a.id);
const ALL_VALID_IDS = new Set([...MAIN_IDS, ...APPENDIX_IDS]);
const LAST_MAIN_ID = MAIN_IDS[MAIN_IDS.length - 1] ?? "s16";

function getStepCount(id: string): number {
  const m = MAIN_SLIDES.find((s) => s.id === id);
  return m ? m.stepLabels.length : 1;
}

function parseHashLocation(): { id: string; step: number } {
  const raw = window.location.hash.replace(/^#/, "");
  const params = new URLSearchParams(raw);
  const id = params.get("slide") ?? "s01";
  const safeId = ALL_VALID_IDS.has(id) ? id : "s01";
  const maxStep = getStepCount(safeId) - 1;
  const parsed = Number(params.get("step") ?? "0");
  const safeStep = Number.isFinite(parsed) ? Math.max(0, Math.min(maxStep, Math.floor(parsed))) : 0;
  return { id: safeId, step: safeStep };
}

function getQueryFlags() {
  const q = new URLSearchParams(window.location.search);
  return {
    mode: q.get("mode"), // "presenter" | null
    print: q.get("print"), // "main" | "appendix" | "steps" | "full" | null
  };
}

export function App() {
  const flags = useMemo(() => getQueryFlags(), []);
  const initial = useMemo(() => parseHashLocation(), []);

  const [currentId, setCurrentId] = useState<string>(initial.id);
  const [currentStep, setCurrentStep] = useState<number>(initial.step);
  const [transitionDir, setTransitionDir] = useState<"forward" | "backward" | "step">("forward");
  const [returnStack, setReturnStack] = useState<Array<{ id: string; step: number }>>([]);
  const [replayKey, setReplayKey] = useState(0);

  const [modal, setModal] = useState<"none" | "overview" | "defense" | "demo" | "shortcuts" | "goto">("none");
  const [notesOpen, setNotesOpen] = useState(false);
  const [dockPinned, setDockPinned] = useState(false);

  const [scale, setScale] = useState(1);
  const bcRef = useRef<BroadcastChannel | null>(null);
  const presenterWinRef = useRef<Window | null>(null);
  const isRemoteUpdateRef = useRef(false);

  useEffect(() => {
    document.body.classList.remove("mode-stage", "mode-print", "mode-presenter");
    if (flags.print) {
      document.body.classList.add("mode-print");
    } else if (flags.mode === "presenter") {
      document.body.classList.add("mode-presenter");
    } else {
      document.body.classList.add("mode-stage");
    }
  }, [flags.mode, flags.print]);

  useEffect(() => {
    if (flags.print || flags.mode === "presenter") return;
    const recalc = () => {
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      const pad = vw >= 1920 && vh >= 1080 ? 0 : 12;
      const sx = (vw - pad * 2) / 1920;
      const sy = (vh - pad * 2) / 1080;
      setScale(Math.max(0.2, Math.min(sx, sy)));
    };
    recalc();
    window.addEventListener("resize", recalc);
    return () => window.removeEventListener("resize", recalc);
  }, [flags.mode, flags.print]);

  const broadcastState = useCallback((id: string, step: number) => {
    if (isRemoteUpdateRef.current) return;
    const payload: PresenterStatePayload = { id, step, updatedAt: Date.now() };
    try {
      bcRef.current?.postMessage(payload);
    } catch {
      // BroadcastChannel unavailable
    }
    try {
      window.localStorage.setItem(SYNC_STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Storage blocked on strict file:// origin
    }
    try {
      const msg = { type: SYNC_CHANNEL, ...payload };
      if (presenterWinRef.current && !presenterWinRef.current.closed) {
        presenterWinRef.current.postMessage(msg, "*");
      }
      if (window.opener && !window.opener.closed) {
        window.opener.postMessage(msg, "*");
      }
    } catch {
      // Cross-window postMessage unavailable
    }
  }, []);

  useEffect(() => {
    if (flags.print) return;
    const applyRemote = (data: PresenterStatePayload | null | undefined) => {
      if (!data || !ALL_VALID_IDS.has(data.id)) return;
      isRemoteUpdateRef.current = true;
      setCurrentId(data.id);
      setCurrentStep(Math.max(0, Math.min(getStepCount(data.id) - 1, data.step)));
      window.setTimeout(() => {
        isRemoteUpdateRef.current = false;
      }, 0);
    };
    try {
      const bc = new BroadcastChannel(SYNC_CHANNEL);
      bc.onmessage = (ev: MessageEvent<PresenterStatePayload>) => applyRemote(ev.data);
      bcRef.current = bc;
    } catch {
      bcRef.current = null;
    }

    const onStorage = (ev: StorageEvent) => {
      if (ev.key !== SYNC_STORAGE_KEY || !ev.newValue) return;
      try {
        applyRemote(JSON.parse(ev.newValue) as PresenterStatePayload);
      } catch {
        // Ignore malformed storage data
      }
    };
    const onMessage = (ev: MessageEvent) => {
      const d = ev.data as (PresenterStatePayload & { type?: string }) | null;
      if (!d || d.type !== SYNC_CHANNEL) return;
      if (ev.source !== window.opener && ev.source !== presenterWinRef.current) return;
      applyRemote(d);
    };
    window.addEventListener("storage", onStorage);
    window.addEventListener("message", onMessage);
    return () => {
      window.removeEventListener("storage", onStorage);
      window.removeEventListener("message", onMessage);
      bcRef.current?.close();
    };
  }, [flags.print]);

  useEffect(() => {
    if (flags.print) return;
    const targetHash = `#slide=${currentId}&step=${currentStep}`;
    if (window.location.hash !== targetHash) {
      window.history.replaceState(null, "", targetHash);
    }
    broadcastState(currentId, currentStep);
  }, [currentId, currentStep, flags.print, broadcastState]);

  useEffect(() => {
    if (flags.print) return;
    const onHash = () => {
      const loc = parseHashLocation();
      setCurrentId(loc.id);
      setCurrentStep(loc.step);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [flags.print]);

  const navigateTo = useCallback(
    (targetId: string, targetStep = 0) => {
      if (!ALL_VALID_IDS.has(targetId)) return;
      const goingToAppendix = targetId.startsWith("a");
      const currentlyInMain = !currentId.startsWith("a");
      if (goingToAppendix && currentlyInMain) {
        setReturnStack((prev) => [...prev, { id: currentId, step: currentStep }]);
      }
      if (targetId === currentId) {
        setTransitionDir("step");
      } else {
        const list = goingToAppendix ? APPENDIX_IDS : MAIN_IDS;
        const oldIdx = list.indexOf(currentId);
        const newIdx = list.indexOf(targetId);
        setTransitionDir(oldIdx >= 0 && newIdx >= 0 && newIdx < oldIdx ? "backward" : "forward");
      }
      const clampedStep = Math.max(0, Math.min(getStepCount(targetId) - 1, targetStep));
      setCurrentId(targetId);
      setCurrentStep(clampedStep);
    },
    [currentId, currentStep],
  );

  const returnFromAppendix = useCallback(() => {
    setTransitionDir("backward");
    setReturnStack((prev) => {
      if (prev.length === 0) {
        setCurrentId(LAST_MAIN_ID);
        setCurrentStep(0);
        return prev;
      }
      const last = prev[prev.length - 1];
      setCurrentId(last.id);
      setCurrentStep(last.step);
      return prev.slice(0, -1);
    });
  }, []);

  const stepNext = useCallback(
    (skipInnerSteps = false) => {
      const isApp = currentId.startsWith("a");
      const list = isApp ? APPENDIX_IDS : MAIN_IDS;
      const idx = list.indexOf(currentId);
      const maxStep = getStepCount(currentId) - 1;
      if (!skipInnerSteps && currentStep < maxStep) {
        setTransitionDir("step");
        setCurrentStep((s) => s + 1);
      } else if (idx >= 0 && idx < list.length - 1) {
        setTransitionDir("forward");
        setCurrentId(list[idx + 1]);
        setCurrentStep(0);
      }
    },
    [currentId, currentStep],
  );

  const stepPrev = useCallback(
    (skipInnerSteps = false) => {
      const isApp = currentId.startsWith("a");
      const list = isApp ? APPENDIX_IDS : MAIN_IDS;
      const idx = list.indexOf(currentId);
      if (!skipInnerSteps && currentStep > 0) {
        setTransitionDir("step");
        setCurrentStep((s) => s - 1);
      } else if (idx > 0) {
        setTransitionDir("backward");
        const prevId = list[idx - 1];
        setCurrentId(prevId);
        setCurrentStep(skipInnerSteps ? 0 : getStepCount(prevId) - 1);
      }
    },
    [currentId, currentStep],
  );

  const toggleFullscreen = useCallback(() => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }, []);

  const openPresenterWindow = useCallback(() => {
    const url = new URL(window.location.href);
    url.searchParams.set("mode", "presenter");
    url.hash = `#slide=${currentId}&step=${currentStep}`;
    presenterWinRef.current = window.open(url.toString(), "viettrust-presenter", "width=1360,height=820");
  }, [currentId, currentStep]);

  useEffect(() => {
    if (flags.print || flags.mode === "presenter") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (modal !== "none") {
          setModal("none");
          return;
        }
        if (notesOpen) {
          setNotesOpen(false);
          return;
        }
        if (e.target instanceof HTMLElement) e.target.blur();
        return;
      }
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLSelectElement) {
        return;
      }
      if (modal !== "none") return;

      if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") {
        e.preventDefault();
        stepNext(e.shiftKey);
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        stepPrev(e.shiftKey);
      } else if (e.key === "Home") {
        e.preventDefault();
        navigateTo("s01", 0);
      } else if (e.key === "End") {
        e.preventDefault();
        navigateTo(LAST_MAIN_ID, 0);
      } else if (e.key === "Backspace" && currentId.startsWith("a")) {
        e.preventDefault();
        returnFromAppendix();
      } else if (e.key === "o" || e.key === "O") {
        e.preventDefault();
        setModal("overview");
      } else if (e.key === "g" || e.key === "G") {
        e.preventDefault();
        setModal("goto");
      } else if (e.key === "v" || e.key === "V") {
        e.preventDefault();
        setModal("defense");
      } else if (e.key === "l" || e.key === "L") {
        e.preventDefault();
        setModal("demo");
      } else if (e.key === "n" || e.key === "N") {
        e.preventDefault();
        setNotesOpen((v) => !v);
      } else if (e.key === "p" || e.key === "P") {
        e.preventDefault();
        openPresenterWindow();
      } else if (e.key === "f" || e.key === "F") {
        e.preventDefault();
        toggleFullscreen();
      } else if (e.key === "u" || e.key === "U") {
        e.preventDefault();
        setDockPinned((v) => !v);
      } else if (e.key === "r" || e.key === "R") {
        e.preventDefault();
        setReplayKey((k) => k + 1);
      } else if (e.key === "?") {
        e.preventDefault();
        setModal("shortcuts");
      } else if (/^[1-9]$/.test(e.key) && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        navigateTo(`s0${e.key}`, 0);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [flags.mode, flags.print, modal, notesOpen, currentId, stepNext, stepPrev, navigateTo, returnFromAppendix, openPresenterWindow, toggleFullscreen]);

  const renderSlideBody = useCallback(
    (id: string, step: number, staticMode = false): ReactNode => {
      switch (id) {
        case "s01": return <Slide01Hero onJump={(t) => navigateTo(t, 0)} />;
        case "s02": return <Slide02Problem step={step} staticMode={staticMode} />;
        case "s03": return <Slide03ResearchQuestions step={step} staticMode={staticMode} />;
        case "s04": return <Slide04SystemSolution step={step} />;
        case "s05": return <Slide05DatasetsAudit step={step} />;
        case "s06": return <Slide06MetricsAndProtocol step={step} />;
        case "s07": return <Slide07ModelSelection step={step} />;
        case "s08": return <Slide08NeuralArchitecture step={step} />;
        case "s09": return <Slide09WorkedExampleGuard step={step} staticMode={staticMode} />;
        case "s10": return <Slide10GuardTestResults step={step} />;
        case "s11": return <Slide11ContextFinding step={step} />;
        case "s12": return <Slide12ReliabilityAndLive step={step} />;
        case "s13": return <Slide13InsightAndMatchGate step={step} />;
        case "s14": return <Slide14WorkedExampleE2E step={step} staticMode={staticMode} />;
        case "s15": return <Slide15EndToEndAndErrors step={step} />;
        case "s16": return <Slide16SystemAndConclusion step={step} onOpenDemo={() => setModal("demo")} onOpenDefense={() => setModal("defense")} />;
        case "aA": return <AppendixA />;
        case "aB": return <AppendixB />;
        case "aC": return <AppendixC />;
        case "aD": return <AppendixD />;
        case "aE": return <AppendixE />;
        case "aF": return <AppendixF />;
        case "aG": return <AppendixG />;
        case "aH": return <AppendixH />;
        case "aI": return <AppendixI />;
        case "aJ": return <AppendixJ />;
        case "aK": return <AppendixK />;
        case "aL": return <AppendixL />;
        case "aM": return <AppendixM />;
        case "aN": return <AppendixN />;
        case "aO": return <AppendixO />;
        case "aP": return <AppendixP />;
        default: return <Slide01Hero onJump={(t) => navigateTo(t, 0)} />;
      }
    },
    [navigateTo],
  );

  const renderDeckItem = useCallback(
    (
      id: string,
      step: number,
      allowStepClick = true,
      staticOpts?: { pageLabel: string; pageIdx: number; totalPages: number; unified?: boolean },
    ): ReactNode => {
      const mainIdx = MAIN_SLIDES.findIndex((s) => s.id === id);
      if (mainIdx >= 0) {
        const meta = MAIN_SLIDES[mainIdx];
        const totalSteps = meta.stepLabels.length;
        const isStatic = Boolean(staticOpts);
        const progress = isStatic && staticOpts
          ? ((staticOpts.pageIdx + 1) / staticOpts.totalPages) * 100
          : ((mainIdx + (step + 1) / totalSteps) / MAIN_SLIDES.length) * 100;
        const partLabel = isStatic && staticOpts && !staticOpts.unified && totalSteps > 1
          ? `Phần ${step + 1}/${totalSteps}: ${meta.stepLabels[step] ?? ""}`
          : undefined;
        return (
          <SlideFrame
            badge={staticOpts?.pageLabel ?? meta.badge}
            badgeVariant={meta.variant}
            title={meta.title}
            subtitle={meta.subtitle}
            eyebrow={meta.eyebrow}
            stepLabels={meta.stepLabels}
            activeStep={step}
            totalSteps={totalSteps}
            onSelectStep={(st) => {
              if (allowStepClick) {
                setTransitionDir("step");
                setCurrentStep(st);
              }
            }}
            counterLabel={
              isStatic && staticOpts
                ? `${String(staticOpts.pageIdx + 1).padStart(2, "0")} / ${String(staticOpts.totalPages).padStart(2, "0")}`
                : `${meta.badge} / ${String(MAIN_SLIDES.length).padStart(2, "0")}`
            }
            footerNote={<span>{meta.takeaway}</span>}
            progressPct={progress}
            isHero={meta.id === "s01"}
            isStaticExport={isStatic}
            staticPartLabel={partLabel}
          >
            {renderSlideBody(id, step, Boolean(staticOpts?.unified))}
          </SlideFrame>
        );
      }

      const appIdx = APPENDICES.findIndex((a) => a.id === id);
      const appMeta = APPENDICES[Math.max(0, appIdx)];
      return (
        <SlideFrame
          badge={`A-${appMeta.code}`}
          badgeVariant="appendix"
          title={appMeta.title}
          subtitle={appMeta.subtitle}
          eyebrow={`PHỤ LỤC KỸ THUẬT: ${appMeta.group.toUpperCase()}`}
          activeStep={0}
          totalSteps={1}
          onSelectStep={() => {}}
          counterLabel={`Phụ lục ${appMeta.code} (${appIdx + 1}/${APPENDICES.length})`}
          footerNote={
            <span>
              <strong>Phản biện:</strong> {appMeta.defendsQuestion}{" "}
              <span className="mono" style={{ color: "var(--ink-500)" }}>({appMeta.evidenceRef})</span>
            </span>
          }
          progressPct={((appIdx + 1) / APPENDICES.length) * 100}
          headerRightExtra={
            allowStepClick && returnStack.length > 0 ? (
              <button type="button" className="btn-chip btn-chip-violet" onClick={returnFromAppendix}>
                ← Về slide chính (Backspace)
              </button>
            ) : undefined
          }
        >
          {renderSlideBody(id, 0)}
        </SlideFrame>
      );
    },
    [renderSlideBody, returnFromAppendix, returnStack.length],
  );

  if (flags.print) {
    const pages: Array<{
      key: string;
      id: string;
      step: number;
      staticOpts?: { pageLabel: string; pageIdx: number; totalPages: number; unified?: boolean };
    }> = [];
    if (flags.print === "submission" || flags.print === "main" || flags.print === "full") {
      const totalSub = STATIC_SUBMISSION_PAGES.length;
      STATIC_SUBMISSION_PAGES.forEach((p, idx) => {
        pages.push({
          key: `sub-${p.pageLabel}`,
          id: p.slideId,
          step: p.step,
          staticOpts: {
            pageLabel: p.pageLabel,
            pageIdx: idx,
            totalPages: totalSub,
            unified: p.staticVariant === "unified",
          },
        });
      });
    }
    if (flags.print === "steps") {
      for (const s of MAIN_SLIDES) {
        for (let st = 0; st < s.stepLabels.length; st++) {
          pages.push({ key: `${s.id}-st${st}`, id: s.id, step: st });
        }
      }
    }
    if (flags.print === "appendix" || flags.print === "full") {
      for (const a of APPENDICES) {
        pages.push({ key: a.id, id: a.id, step: 0 });
      }
    }
    return (
      <div className="print-deck">
        {pages.map((p) => (
          <div key={p.key} className="print-page" data-slide-id={p.id} data-step={p.step} data-page-label={p.staticOpts?.pageLabel ?? p.id}>
            {renderDeckItem(p.id, p.step, false, p.staticOpts)}
          </div>
        ))}
      </div>
    );
  }

  const nextPointer = useMemo(() => {
    const isApp = currentId.startsWith("a");
    const list = isApp ? APPENDIX_IDS : MAIN_IDS;
    const idx = list.indexOf(currentId);
    const maxStep = getStepCount(currentId) - 1;
    if (currentStep < maxStep) return { id: currentId, step: currentStep + 1 };
    if (idx >= 0 && idx < list.length - 1) return { id: list[idx + 1], step: 0 };
    return { id: null, step: 0 };
  }, [currentId, currentStep]);

  if (flags.mode === "presenter") {
    return (
      <PresenterConsole
        currentId={currentId}
        currentStep={currentStep}
        nextId={nextPointer.id}
        nextStep={nextPointer.step}
        renderDeckItem={(id, st) => renderDeckItem(id, st, false)}
        onNavigate={navigateTo}
        onPrev={() => stepPrev(false)}
        onNext={() => stepNext(false)}
      />
    );
  }

  const isAppendix = currentId.startsWith("a");
  const list = isAppendix ? APPENDIX_IDS : MAIN_IDS;
  const idx = list.indexOf(currentId);
  const canPrev = currentStep > 0 || idx > 0;
  const canNext = currentStep < getStepCount(currentId) - 1 || (idx >= 0 && idx < list.length - 1);

  const activeMainMeta = MAIN_SLIDES.find((s) => s.id === currentId);
  const activeAppMeta = APPENDICES.find((a) => a.id === currentId);

  return (
    <main className="app-root">
      <div
        className="stage-viewport"
        style={{ transform: `scale(${scale})` }}
        data-slide-id={currentId}
        data-step={currentStep}
      >
        <div key={`${currentId}-${replayKey}`} className={`slide-layer dir-${transitionDir}`}>
          {renderDeckItem(currentId, currentStep, true)}
        </div>
      </div>

      {notesOpen && (
        <SpeakerNotesDrawer
          slideMeta={activeMainMeta}
          appendixDefend={activeAppMeta}
          onClose={() => setNotesOpen(false)}
        />
      )}

      <ControlDock
        pinned={dockPinned}
        canPrev={canPrev}
        canNext={canNext}
        isAppendix={isAppendix}
        hasReturnStack={returnStack.length > 0}
        notesOpen={notesOpen}
        onPrev={() => stepPrev(false)}
        onNext={() => stepNext(false)}
        onReplayStep={() => setReplayKey((k) => k + 1)}
        onReturnFromAppendix={returnFromAppendix}
        onOpenOverview={() => setModal("overview")}
        onOpenDefense={() => setModal("defense")}
        onOpenDemo={() => setModal("demo")}
        onToggleNotes={() => setNotesOpen((v) => !v)}
        onOpenPresenter={openPresenterWindow}
        onToggleFullscreen={toggleFullscreen}
        onOpenShortcuts={() => setModal("shortcuts")}
      />

      {modal === "overview" && (
        <OverviewModal currentId={currentId} onSelect={navigateTo} onClose={() => setModal("none")} />
      )}
      {modal === "defense" && (
        <DefenseNavigatorModal onJump={navigateTo} onClose={() => setModal("none")} />
      )}
      {modal === "demo" && <LiveDemoModal onClose={() => setModal("none")} />}
      {modal === "shortcuts" && <ShortcutsModal onClose={() => setModal("none")} />}
      {modal === "goto" && <GoToSlideModal onJump={navigateTo} onClose={() => setModal("none")} />}
    </main>
  );
}

export default App;
