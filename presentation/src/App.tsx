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
  DEFAULT_EXPLORE_STATE,
  getDefaultSummarySubStep,
  getFirstStopInRouteForSlide,
  getInitialSubStepForReveal,
  getInternalStepSpec,
  getNearestReturnStop,
  getNextRouteStop,
  getPrevRouteStop,
  getRouteById,
  getRouteStop,
  getSlideStepCount,
  getSubStepCount,
  hasExploreControls,
  isStopInRoute,
  isValidRouteId,
  resolvePresenterSpokenCue,
  resolvePresenterTransitionCue,
  type DeckPosition,
  type DeliveryRouteId,
  type ExploreState,
} from "./lib/routeNav";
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
  AppendixQ,
} from "./slides/AppendicesPart2";
import {
  Slide01Hero,
  Slide02Problem,
  Slide03FormulationAndRQ,
  Slide04DatasetsAndChallenges,
  Slide05Methodology,
} from "./slides/MainSlidesPart1";
import {
  Slide06NeuralArchitecture,
  Slide07TrainingAndScreening,
  Slide08GuardTestResults,
  Slide09ContextFinding,
} from "./slides/MainSlidesPart2";
import {
  Slide10CalibrationMechanism,
  Slide11RobustnessAndLive,
  Slide12ApplicationPipeline,
  Slide13InsightAndMatchGate,
  Slide14WorkedExampleE2E,
  Slide15EndToEndAndErrors,
  Slide16ConclusionAndLimits,
  Slide17DemoTransition,
  Slide18ThankYouQA,
} from "./slides/MainSlidesPart3";

const MAIN_IDS = MAIN_SLIDES.map((s) => s.id);
const APPENDIX_IDS = APPENDICES.map((a) => a.id);
const ALL_VALID_IDS = new Set([...MAIN_IDS, ...APPENDIX_IDS]);
const LAST_MAIN_ID = MAIN_IDS[MAIN_IDS.length - 1] ?? "s18";

function getStepCount(id: string): number {
  return getSlideStepCount(id);
}

function parseHashLocation(): {
  id: string;
  step: number;
  subStep: number;
  routeId: DeliveryRouteId;
} {
  const raw = window.location.hash.replace(/^#/, "");
  const params = new URLSearchParams(raw);
  const q = new URLSearchParams(window.location.search);
  const id = params.get("slide") ?? "s01";
  const safeId = ALL_VALID_IDS.has(id) ? id : "s01";
  const maxStep = getStepCount(safeId) - 1;
  const parsedStep = Number(params.get("step") ?? "0");
  const safeStep = Number.isFinite(parsedStep)
    ? Math.max(0, Math.min(maxStep, Math.floor(parsedStep)))
    : 0;
  const rawRoute = params.get("route") ?? q.get("route");
  const safeRoute: DeliveryRouteId = isValidRouteId(rawRoute) ? rawRoute : "15m";
  const maxSub = getSubStepCount(safeId, safeStep) - 1;
  const rawSub = params.get("sub");
  const safeSub =
    rawSub !== null && Number.isFinite(Number(rawSub))
      ? Math.max(0, Math.min(maxSub, Math.floor(Number(rawSub))))
      : getInitialSubStepForReveal(safeId, safeStep, safeRoute);
  return { id: safeId, step: safeStep, subStep: safeSub, routeId: safeRoute };
}

function getQueryFlags() {
  const q = new URLSearchParams(window.location.search);
  return {
    mode: q.get("mode"), // "presenter" | "single" | null
    print: q.get("print"), // "submission" | "main" | "appendix" | "steps" | "full" | null
    singleFallback: q.get("fallback") === "single" || q.get("mode") === "single",
  };
}

export function App() {
  const flags = useMemo(() => getQueryFlags(), []);
  const initial = useMemo(() => parseHashLocation(), []);

  const [currentId, setCurrentId] = useState<string>(initial.id);
  const [currentStep, setCurrentStep] = useState<number>(initial.step);
  const [currentSubStep, setCurrentSubStep] = useState<number>(initial.subStep);
  const [activeRouteId, setActiveRouteId] = useState<DeliveryRouteId>(initial.routeId);
  const [lastOnRouteStop, setLastOnRouteStop] = useState<DeckPosition | null>(() =>
    isStopInRoute(initial.id, initial.step, initial.subStep, initial.routeId)
      ? { id: initial.id, step: initial.step, subStep: initial.subStep }
      : null,
  );
  const [transitionDir, setTransitionDir] = useState<"forward" | "backward" | "step">("forward");
  const [returnStack, setReturnStack] = useState<DeckPosition[]>([]);
  const [replayKey, setReplayKey] = useState(0);
  const [exploreState, setExploreState] = useState<ExploreState>(DEFAULT_EXPLORE_STATE);
  // Optional on-stage exploration toolbar is hidden by default for a clean Audience screen (toggle with I or U dock).
  const [exploreBarOpen, setExploreBarOpen] = useState(false);

  const [modal, setModal] = useState<"none" | "overview" | "defense" | "demo" | "shortcuts" | "goto">("none");
  const [notesOpen, setNotesOpen] = useState(false);
  // Strict Audience Mode by default: L/V/N private presenter overlays are disabled unless explicitly switched to single-screen fallback (?fallback=single or Alt+Shift+P).
  const [singleScreenFallback, setSingleScreenFallback] = useState(flags.singleFallback);
  // Controls are strictly hidden by default on audience screen (never pointer-triggered); toggle explicitly with U.
  const [dockVisible, setDockVisible] = useState(false);

  const [scale, setScale] = useState(1);
  const bcRef = useRef<BroadcastChannel | null>(null);
  const presenterWinRef = useRef<Window | null>(null);
  const senderIdRef = useRef<string>(`vt-${Math.random().toString(36).slice(2, 10)}`);
  const lastAppliedSigRef = useRef<string>("");
  const latestRouteRef = useRef<DeliveryRouteId>(activeRouteId);
  const latestExploreRef = useRef<ExploreState>(exploreState);
  const latestReplayRef = useRef<number>(replayKey);
  latestRouteRef.current = activeRouteId;
  latestExploreRef.current = exploreState;
  latestReplayRef.current = replayKey;

  const handleExploreChange = useCallback((patch: Partial<ExploreState>) => {
    setExploreState((prev) => ({ ...prev, ...patch }));
  }, []);

  // Guaranteed invariant (B01 defense-in-depth): disabling singleScreenFallback immediately closes ALL private overlays.
  const toggleSingleScreenFallback = useCallback(() => {
    setSingleScreenFallback((prev) => {
      const next = !prev;
      if (!next) {
        setNotesOpen(false);
        setModal((m) => (m === "defense" || m === "demo" ? "none" : m));
        if (document.activeElement instanceof HTMLElement) {
          document.activeElement.blur();
        }
      }
      return next;
    });
  }, []);

  useEffect(() => {
    if (!singleScreenFallback) {
      setNotesOpen(false);
      setModal((m) => (m === "defense" || m === "demo" ? "none" : m));
    }
  }, [singleScreenFallback]);

  useEffect(() => {
    if (!hasExploreControls(currentId, currentStep)) {
      setExploreBarOpen(false);
    }
  }, [currentId, currentStep]);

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
      const sx = vw / 1600;
      const sy = vh / 900;
      setScale(Math.max(0.2, Math.min(sx, sy)));
    };
    recalc();
    window.addEventListener("resize", recalc);
    return () => window.removeEventListener("resize", recalc);
  }, [flags.mode, flags.print]);

  const serializeSyncSig = (
    id: string,
    step: number,
    subStep: number,
    routeId: DeliveryRouteId,
    explore: ExploreState,
    syncReplayKey: number,
  ) => JSON.stringify([id, step, subStep, routeId, explore, syncReplayKey]);

  const broadcastState = useCallback(
    (
      id: string,
      step: number,
      subStep: number,
      routeId: DeliveryRouteId,
      explore: ExploreState,
      syncReplayKey: number,
    ) => {
      const sig = serializeSyncSig(id, step, subStep, routeId, explore, syncReplayKey);
      if (sig === lastAppliedSigRef.current) {
        lastAppliedSigRef.current = "";
        return;
      }
      const payload: PresenterStatePayload = {
        senderId: senderIdRef.current,
        id,
        step,
        subStep,
        routeId,
        explore,
        replayKey: syncReplayKey,
        updatedAt: Date.now(),
      };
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
    },
    [],
  );

  useEffect(() => {
    if (flags.print) return;
    const applyRemote = (data: PresenterStatePayload | null | undefined) => {
      if (!data || !ALL_VALID_IDS.has(data.id)) return;
      if (data.senderId && data.senderId === senderIdRef.current) return;
      const safeStep = Math.max(0, Math.min(getStepCount(data.id) - 1, data.step));
      const maxSub = getSubStepCount(data.id, safeStep) - 1;
      const safeSub =
        typeof data.subStep === "number" && Number.isFinite(data.subStep)
          ? Math.max(0, Math.min(maxSub, Math.floor(data.subStep)))
          : 0;
      const nextRoute: DeliveryRouteId = isValidRouteId(data.routeId) ? data.routeId : latestRouteRef.current;
      const nextExplore: ExploreState = data.explore ?? latestExploreRef.current;
      const nextReplay =
        typeof data.replayKey === "number" && Number.isFinite(data.replayKey)
          ? data.replayKey
          : latestReplayRef.current;
      lastAppliedSigRef.current = serializeSyncSig(
        data.id,
        safeStep,
        safeSub,
        nextRoute,
        nextExplore,
        nextReplay,
      );
      setCurrentId(data.id);
      setCurrentStep(safeStep);
      setCurrentSubStep(safeSub);
      if (isValidRouteId(data.routeId)) {
        setActiveRouteId(data.routeId);
      }
      if (data.explore) {
        setExploreState(data.explore);
      }
      if (typeof data.replayKey === "number" && Number.isFinite(data.replayKey)) {
        setReplayKey(data.replayKey);
      }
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
    if (!currentId.startsWith("a") && isStopInRoute(currentId, currentStep, currentSubStep, activeRouteId)) {
      setLastOnRouteStop({ id: currentId, step: currentStep, subStep: currentSubStep });
    }
  }, [currentId, currentStep, currentSubStep, activeRouteId]);

  useEffect(() => {
    if (flags.print) return;
    const subSuffix =
      getSubStepCount(currentId, currentStep) > 1 || currentSubStep > 0
        ? `&sub=${currentSubStep}`
        : "";
    const routeSuffix = activeRouteId !== "15m" ? `&route=${activeRouteId}` : "";
    const targetHash = `#slide=${currentId}&step=${currentStep}${subSuffix}${routeSuffix}`;
    if (window.location.hash !== targetHash) {
      window.history.replaceState(null, "", targetHash);
    }
    const meta = MAIN_SLIDES.find((s) => s.id === currentId);
    const app = APPENDICES.find((a) => a.id === currentId);
    document.title = meta
      ? `VietTrust | ${meta.badge}/${MAIN_SLIDES.length}`
      : app
        ? `VietTrust | Phụ lục ${app.code}`
        : "VietTrust | Bảo vệ Đồ án Học máy";
    broadcastState(currentId, currentStep, currentSubStep, activeRouteId, exploreState, replayKey);
  }, [currentId, currentStep, currentSubStep, activeRouteId, exploreState, replayKey, flags.print, broadcastState]);

  useEffect(() => {
    if (flags.print) return;
    const onHash = () => {
      const loc = parseHashLocation();
      setCurrentId(loc.id);
      setCurrentStep(loc.step);
      setCurrentSubStep(loc.subStep);
      setActiveRouteId(loc.routeId);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [flags.print]);

  const navigateTo = useCallback(
    (targetId: string, targetStep = 0, targetSubStep?: number) => {
      if (!ALL_VALID_IDS.has(targetId)) return;
      const goingToAppendix = targetId.startsWith("a");
      const currentlyInMain = !currentId.startsWith("a");
      if (goingToAppendix && currentlyInMain) {
        setReturnStack((prev) => [...prev, { id: currentId, step: currentStep, subStep: currentSubStep }]);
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
      const maxSub = getSubStepCount(targetId, clampedStep) - 1;
      const resolvedSub =
        typeof targetSubStep === "number"
          ? Math.max(0, Math.min(maxSub, targetSubStep))
          : getInitialSubStepForReveal(targetId, clampedStep, activeRouteId);
      setCurrentId(targetId);
      setCurrentStep(clampedStep);
      setCurrentSubStep(resolvedSub);
      if (targetId === "s10" && clampedStep === 0) {
        setExploreState((prev) => (prev.s10aTemp === null ? prev : { ...prev, s10aTemp: null }));
      }
    },
    [currentId, currentStep, currentSubStep, activeRouteId],
  );

  const returnFromAppendix = useCallback(() => {
    setTransitionDir("backward");
    setReturnStack((prev) => {
      if (prev.length === 0) {
        setCurrentId(LAST_MAIN_ID);
        setCurrentStep(0);
        setCurrentSubStep(0);
        return prev;
      }
      const last = prev[prev.length - 1];
      setCurrentId(last.id);
      setCurrentStep(last.step);
      setCurrentSubStep(last.subStep);
      return prev.slice(0, -1);
    });
  }, []);

  const stepNext = useCallback(
    (skipInnerSteps = false) => {
      const nextPos = getNextRouteStop(currentId, currentStep, currentSubStep, activeRouteId, skipInnerSteps);
      if (!nextPos) return;
      if (nextPos.id === currentId) {
        setTransitionDir("step");
      } else {
        setTransitionDir("forward");
      }
      setCurrentId(nextPos.id);
      setCurrentStep(nextPos.step);
      setCurrentSubStep(nextPos.subStep);
      if (nextPos.id === "s10" && nextPos.step === 0) {
        setExploreState((prev) => (prev.s10aTemp === null ? prev : { ...prev, s10aTemp: null }));
      }
    },
    [currentId, currentStep, currentSubStep, activeRouteId],
  );

  const stepPrev = useCallback(
    (skipInnerSteps = false) => {
      const prevPos = getPrevRouteStop(currentId, currentStep, currentSubStep, activeRouteId, skipInnerSteps);
      if (!prevPos) return;
      if (prevPos.id === currentId) {
        setTransitionDir("step");
      } else {
        setTransitionDir("backward");
      }
      setCurrentId(prevPos.id);
      setCurrentStep(prevPos.step);
      setCurrentSubStep(prevPos.subStep);
      if (prevPos.id === "s10" && prevPos.step === 0) {
        setExploreState((prev) => (prev.s10aTemp === null ? prev : { ...prev, s10aTemp: null }));
      }
    },
    [currentId, currentStep, currentSubStep, activeRouteId],
  );

  const handleReplay = useCallback(() => {
    setReplayKey((k) => k + 1);
  }, []);

  const handleResetSlide = useCallback(() => {
    setTransitionDir("step");
    const firstPos = currentId.startsWith("a")
      ? { id: currentId, step: 0, subStep: 0 }
      : getFirstStopInRouteForSlide(currentId, activeRouteId);
    setCurrentStep(firstPos.step);
    setCurrentSubStep(firstPos.subStep);
    setExploreState(DEFAULT_EXPLORE_STATE);
    setExploreBarOpen(false);
    setReplayKey((k) => k + 1);
  }, [currentId, activeRouteId]);

  const handleSubStepSelect = useCallback((nextSub: number) => {
    const maxSub = getSubStepCount(currentId, currentStep) - 1;
    const clamped = Math.max(0, Math.min(maxSub, nextSub));
    setTransitionDir("step");
    setCurrentSubStep(clamped);
    if (currentId === "s10" && currentStep === 0) {
      setExploreState((prev) => (prev.s10aTemp === null ? prev : { ...prev, s10aTemp: null }));
    }
  }, [currentId, currentStep]);

  const returnToRoute = useCallback(() => {
    const target = getNearestReturnStop(currentId, currentStep, currentSubStep, activeRouteId, lastOnRouteStop);
    navigateTo(target.id, target.step, target.subStep);
  }, [currentId, currentStep, currentSubStep, activeRouteId, lastOnRouteStop, navigateTo]);

  const handleSelectRoute = useCallback((nextRouteId: DeliveryRouteId) => {
    // Switching route updates navigation behavior & metadata WITHOUT auto-jumping slides.
    setActiveRouteId(nextRouteId);
  }, []);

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
    const subSuffix =
      getSubStepCount(currentId, currentStep) > 1 || currentSubStep > 0
        ? `&sub=${currentSubStep}`
        : "";
    const routeSuffix = activeRouteId !== "15m" ? `&route=${activeRouteId}` : "";
    url.hash = `#slide=${currentId}&step=${currentStep}${subSuffix}${routeSuffix}`;
    presenterWinRef.current = window.open(url.toString(), "viettrust-presenter", "width=1360,height=820");
  }, [currentId, currentStep, currentSubStep, activeRouteId]);

  useEffect(() => {
    if (flags.print || flags.mode === "presenter") return;
    const onKey = (e: KeyboardEvent) => {
      // B01 FIX: Global presenter-isolation kill-switch MUST run BEFORE input-focus and modal guards.
      if ((e.key === "p" || e.key === "P" || e.code === "KeyP") && e.altKey && e.shiftKey && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        e.stopPropagation();
        toggleSingleScreenFallback();
        return;
      }

      if (e.key === "Escape") {
        if (modal !== "none") {
          setModal("none");
          return;
        }
        if (notesOpen) {
          setNotesOpen(false);
          return;
        }
        if (exploreBarOpen) {
          setExploreBarOpen(false);
          return;
        }
        if (dockVisible) {
          setDockVisible(false);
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
        navigateTo("s01", 0, 0);
      } else if (e.key === "End") {
        e.preventDefault();
        navigateTo(LAST_MAIN_ID, 0, 0);
      } else if (e.key === "Backspace" && currentId.startsWith("a")) {
        e.preventDefault();
        returnFromAppendix();
      } else if (e.key === "a" || e.key === "A") {
        e.preventDefault();
        const lastStep = getStepCount(currentId) - 1;
        const lastSub = getSubStepCount(currentId, lastStep) - 1;
        setTransitionDir("step");
        setCurrentStep(lastStep);
        setCurrentSubStep(lastSub);
        if (currentId === "s10") {
          setExploreState((prev) => ({ ...prev, s10aTemp: null }));
        }
      } else if (e.key === "r" || e.key === "R") {
        e.preventDefault();
        if (e.shiftKey) {
          handleResetSlide();
        } else {
          handleReplay();
        }
      } else if ((e.key === "i" || e.key === "I") && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        if (hasExploreControls(currentId, currentStep)) {
          setExploreBarOpen((v) => !v);
        }
      } else if (e.key === "o" || e.key === "O") {
        e.preventDefault();
        setModal("overview");
      } else if (e.key === "g" || e.key === "G") {
        e.preventDefault();
        setModal("goto");
      } else if (singleScreenFallback && (e.key === "v" || e.key === "V")) {
        e.preventDefault();
        setModal("defense");
      } else if (singleScreenFallback && (e.key === "l" || e.key === "L")) {
        e.preventDefault();
        setModal("demo");
      } else if (singleScreenFallback && (e.key === "n" || e.key === "N")) {
        e.preventDefault();
        setNotesOpen((v) => !v);
      } else if ((e.key === "p" || e.key === "P") && !e.altKey && !e.shiftKey && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        openPresenterWindow();
      } else if (e.key === "f" || e.key === "F") {
        e.preventDefault();
        toggleFullscreen();
      } else if (e.key === "u" || e.key === "U") {
        e.preventDefault();
        setDockVisible((v) => !v);
      } else if (e.key === "?") {
        e.preventDefault();
        setModal("shortcuts");
      } else if (/^[1-9]$/.test(e.key) && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        const targetSlideId = `s0${e.key}`;
        const stop = getFirstStopInRouteForSlide(targetSlideId, activeRouteId);
        navigateTo(stop.id, stop.step, stop.subStep);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [
    flags.mode,
    flags.print,
    modal,
    notesOpen,
    exploreBarOpen,
    dockVisible,
    singleScreenFallback,
    currentId,
    currentStep,
    activeRouteId,
    stepNext,
    stepPrev,
    navigateTo,
    returnFromAppendix,
    handleReplay,
    handleResetSlide,
    openPresenterWindow,
    toggleFullscreen,
    toggleSingleScreenFallback,
  ]);

  const renderSlideBody = useCallback(
    (
      id: string,
      step: number,
      subStep = 0,
      staticMode = false,
      allowStageControls = false,
    ): ReactNode => {
      const effectiveSub = staticMode ? getDefaultSummarySubStep(id, step) : subStep;
      const showControls = !staticMode && allowStageControls;
      switch (id) {
        case "s01": return <Slide01Hero />;
        case "s02": return <Slide02Problem step={step} staticMode={staticMode} />;
        case "s03": return <Slide03FormulationAndRQ step={step} />;
        case "s04": return <Slide04DatasetsAndChallenges step={step} />;
        case "s05":
          return (
            <Slide05Methodology
              step={step}
              subStep={effectiveSub}
              onSubStepChange={showControls ? handleSubStepSelect : undefined}
              showExploreControls={showControls}
              staticMode={staticMode}
            />
          );
        case "s06":
          return (
            <Slide06NeuralArchitecture
              step={step}
              subStep={effectiveSub}
              onSubStepChange={showControls ? handleSubStepSelect : undefined}
              exploreState={exploreState}
              onExploreChange={staticMode ? undefined : handleExploreChange}
              showExploreControls={showControls}
              staticMode={staticMode}
            />
          );
        case "s07": return <Slide07TrainingAndScreening step={step} />;
        case "s08":
          return (
            <Slide08GuardTestResults
              step={step}
              exploreState={exploreState}
              onExploreChange={showControls ? handleExploreChange : undefined}
              showExploreControls={showControls}
              staticMode={staticMode}
            />
          );
        case "s09": return <Slide09ContextFinding step={step} />;
        case "s10":
          return (
            <Slide10CalibrationMechanism
              step={step}
              subStep={effectiveSub}
              onSubStepChange={showControls ? handleSubStepSelect : undefined}
              exploreState={exploreState}
              onExploreChange={showControls ? handleExploreChange : undefined}
              showExploreControls={showControls}
              staticMode={staticMode}
            />
          );
        case "s11": return <Slide11RobustnessAndLive step={step} />;
        case "s12":
          return (
            <Slide12ApplicationPipeline
              step={step}
              staticMode={staticMode || ((activeRouteId === "5m" || activeRouteId === "10m") && step === 2)}
            />
          );
        case "s13": return <Slide13InsightAndMatchGate step={step} />;
        case "s14": return <Slide14WorkedExampleE2E step={step} staticMode={staticMode} />;
        case "s15": return <Slide15EndToEndAndErrors step={step} />;
        case "s16": return <Slide16ConclusionAndLimits step={step} />;
        case "s17": return <Slide17DemoTransition />;
        case "s18": return <Slide18ThankYouQA />;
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
        case "aQ": return <AppendixQ />;
        default: return <Slide01Hero />;
      }
    },
    [activeRouteId, exploreState, handleExploreChange, handleSubStepSelect],
  );

  const renderDeckItem = useCallback(
    (
      id: string,
      step: number,
      subStep = 0,
      staticOpts?: { pageLabel: string; pageIdx: number; totalPages: number; unified?: boolean },
      allowStageControls = false,
    ): ReactNode => {
      const mainIdx = MAIN_SLIDES.findIndex((s) => s.id === id);
      if (mainIdx >= 0) {
        const meta = MAIN_SLIDES[mainIdx];
        const totalSteps = meta.stepLabels.length;
        const isStatic = Boolean(staticOpts);
        const frameVariant =
          meta.variant === "hero" || meta.variant === "transition" || meta.variant === "close"
            ? meta.variant
            : "main";
        const partLabel =
          isStatic && staticOpts && !staticOpts.unified && totalSteps > 1
            ? `Phần ${step + 1}/${totalSteps}`
            : undefined;
        const effectiveTitle =
          !staticOpts?.unified && meta.stepTitles?.[step] ? meta.stepTitles[step] : meta.title;
        const effectiveSubtitle = staticOpts?.unified
          ? meta.subtitle
          : meta.stepSubtitles
            ? (meta.stepSubtitles[step] ?? "")
            : meta.subtitle;
        const effectiveFooter = staticOpts?.unified
          ? meta.footerSource
          : meta.stepFooters
            ? (meta.stepFooters[step] ?? "")
            : meta.footerSource;
        return (
          <SlideFrame
            pageNumber={staticOpts?.pageLabel ?? meta.badge}
            variant={frameVariant}
            title={effectiveTitle}
            subtitle={effectiveSubtitle || undefined}
            sectionLabel={meta.sectionLabel}
            footerLeft={effectiveFooter}
            staticPartLabel={partLabel}
          >
            {renderSlideBody(id, step, subStep, Boolean(staticOpts?.unified || isStatic), allowStageControls)}
          </SlideFrame>
        );
      }

      const appIdx = APPENDICES.findIndex((a) => a.id === id);
      const appMeta = APPENDICES[Math.max(0, appIdx)];
      return (
        <SlideFrame
          pageNumber={`Phụ lục ${appMeta.code}`}
          variant="appendix"
          title={appMeta.title}
          subtitle={appMeta.subtitle}
          sectionLabel={`Phụ lục ${appMeta.code} / ${appMeta.group}`}
          footerLeft={
            <span>
              <strong>Phản biện:</strong> {appMeta.defendsQuestion}{" "}
              <span className="mono">({appMeta.evidenceRef})</span>
            </span>
          }
        >
          {renderSlideBody(id, 0, 0, Boolean(staticOpts), false)}
        </SlideFrame>
      );
    },
    [renderSlideBody],
  );

  const nextPointer = useMemo(() => {
    const nxt = getNextRouteStop(currentId, currentStep, currentSubStep, activeRouteId, false);
    return nxt ? { id: nxt.id, step: nxt.step, subStep: nxt.subStep } : { id: null, step: 0, subStep: 0 };
  }, [currentId, currentStep, currentSubStep, activeRouteId]);

  const prevPointer = useMemo(() => {
    return getPrevRouteStop(currentId, currentStep, currentSubStep, activeRouteId, false);
  }, [currentId, currentStep, currentSubStep, activeRouteId]);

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
          <div
            key={p.key}
            className="print-page"
            data-slide-id={p.id}
            data-step={p.step}
            data-page-label={p.staticOpts?.pageLabel ?? p.id}
          >
            {renderDeckItem(p.id, p.step, getDefaultSummarySubStep(p.id, p.step), p.staticOpts, false)}
          </div>
        ))}
      </div>
    );
  }

  if (flags.mode === "presenter") {
    return (
      <PresenterConsole
        currentId={currentId}
        currentStep={currentStep}
        currentSubStep={currentSubStep}
        activeRouteId={activeRouteId}
        nextId={nextPointer.id}
        nextStep={nextPointer.step}
        nextSubStep={nextPointer.subStep}
        exploreState={exploreState}
        canPrev={Boolean(prevPointer)}
        canNext={Boolean(nextPointer.id)}
        isAppendix={currentId.startsWith("a")}
        hasReturnStack={returnStack.length > 0}
        appendixReturnTarget={returnStack[returnStack.length - 1] ?? null}
        returnToRouteTarget={getNearestReturnStop(
          currentId,
          currentStep,
          currentSubStep,
          activeRouteId,
          lastOnRouteStop,
        )}
        renderDeckItem={(id, st, sub = 0) => renderDeckItem(id, st, sub, undefined, false)}
        onNavigate={(id, st = 0, sub) => navigateTo(id, st, sub)}
        onSelectSubStep={handleSubStepSelect}
        onExploreChange={handleExploreChange}
        onReplay={handleReplay}
        onResetSlide={handleResetSlide}
        onSelectRoute={handleSelectRoute}
        onReturnToRoute={returnToRoute}
        onReturnFromAppendix={returnFromAppendix}
        onPrev={(skip = false) => stepPrev(skip)}
        onNext={(skip = false) => stepNext(skip)}
      />
    );
  }

  const isAppendix = currentId.startsWith("a");
  const canPrev = Boolean(prevPointer);
  const canNext = Boolean(nextPointer.id);
  const activeRouteMeta = getRouteById(activeRouteId);
  const activeRouteStop = getRouteStop(currentId, currentStep, currentSubStep, activeRouteId);
  const activeSubSpec = getInternalStepSpec(currentId, currentStep);
  const activeHasExplore = hasExploreControls(currentId, currentStep);
  const activeResolvedCue = resolvePresenterSpokenCue({
    id: currentId,
    step: currentStep,
    subStep: currentSubStep,
    routeId: activeRouteId,
    exploreState,
  });
  const activeIsOnRoute = !isAppendix && isStopInRoute(currentId, currentStep, currentSubStep, activeRouteId);
  const activeResolvedTransition = resolvePresenterTransitionCue({
    currentId,
    currentStep,
    currentSubStep,
    routeId: activeRouteId,
    nextTarget: nextPointer.id ? { id: nextPointer.id, step: nextPointer.step, subStep: nextPointer.subStep } : null,
    isCurrentOnRoute: activeIsOnRoute,
    appendixReturnTarget: returnStack[returnStack.length - 1] ?? null,
  });

  const activeMainMeta = MAIN_SLIDES.find((s) => s.id === currentId);
  const activeAppMeta = APPENDICES.find((a) => a.id === currentId);

  return (
    <main
      className="app-root"
      data-presenter-isolation={singleScreenFallback ? "single-window-fallback" : "audience-strict"}
      data-delivery-route={activeRouteMeta.id}
      aria-label="VietTrust, bài trình bày bảo vệ đồ án Học máy"
    >
      <div
        className="stage-viewport"
        style={{ transform: `scale(${scale})` }}
        data-slide-id={currentId}
        data-step={currentStep}
        data-sub-step={currentSubStep}
        data-sub-count={getSubStepCount(currentId, currentStep)}
        data-explore-open={exploreBarOpen ? "true" : "false"}
        data-delivery-route={activeRouteMeta.id}
        data-presenter-isolation={singleScreenFallback ? "single-window-fallback" : "audience-strict"}
      >
        <div key={`${currentId}-${replayKey}`} className={`slide-layer dir-${transitionDir}`}>
          {renderDeckItem(currentId, currentStep, currentSubStep, undefined, exploreBarOpen)}
        </div>
      </div>

      {singleScreenFallback && notesOpen && (
        <SpeakerNotesDrawer
          slideMeta={activeMainMeta}
          routeStopCue={activeResolvedCue.text || activeRouteStop?.spokenCue}
          spokenTransition={activeResolvedTransition.spokenTransition}
          navHeading={activeResolvedTransition.heading}
          navCue={activeResolvedTransition.navCue}
          routeStopDurationSec={activeRouteStop?.durationSec}
          routeLabel={activeRouteMeta.shortLabel}
          subStepLabel={activeSubSpec?.labels[currentSubStep]}
          appendixDefend={activeAppMeta}
          onClose={() => setNotesOpen(false)}
        />
      )}

      {dockVisible && (
        <ControlDock
          canPrev={canPrev}
          canNext={canNext}
          isAppendix={isAppendix}
          hasReturnStack={returnStack.length > 0}
          hasExplore={activeHasExplore}
          exploreBarOpen={exploreBarOpen}
          singleScreenFallback={singleScreenFallback}
          notesOpen={notesOpen}
          onPrev={() => stepPrev(false)}
          onNext={() => stepNext(false)}
          onReplayStep={handleReplay}
          onToggleExplore={() => { if (activeHasExplore) setExploreBarOpen((v) => !v); }}
          onReturnFromAppendix={returnFromAppendix}
          onOpenOverview={() => setModal("overview")}
          onOpenDefense={() => { if (singleScreenFallback) setModal("defense"); }}
          onOpenDemo={() => { if (singleScreenFallback) setModal("demo"); }}
          onToggleNotes={() => { if (singleScreenFallback) setNotesOpen((v) => !v); }}
          onToggleSingleFallback={toggleSingleScreenFallback}
          onOpenPresenter={openPresenterWindow}
          onToggleFullscreen={toggleFullscreen}
          onOpenShortcuts={() => setModal("shortcuts")}
          onHideDock={() => setDockVisible(false)}
        />
      )}

      {modal === "overview" && (
        <OverviewModal
          currentId={currentId}
          onSelect={(id) => {
            if (id.startsWith("a")) {
              navigateTo(id, 0, 0);
            } else {
              const first = getFirstStopInRouteForSlide(id, activeRouteId);
              navigateTo(first.id, first.step, first.subStep);
            }
          }}
          onClose={() => setModal("none")}
        />
      )}
      {singleScreenFallback && modal === "defense" && (
        <DefenseNavigatorModal
          onJump={(id, st) => navigateTo(id, st ?? 0)}
          onClose={() => setModal("none")}
        />
      )}
      {singleScreenFallback && modal === "demo" && <LiveDemoModal onClose={() => setModal("none")} />}
      {modal === "shortcuts" && (
        <ShortcutsModal singleScreenFallback={singleScreenFallback} onClose={() => setModal("none")} />
      )}
      {modal === "goto" && (
        <GoToSlideModal
          onJump={(id) => {
            if (id.startsWith("a")) {
              navigateTo(id, 0, 0);
            } else {
              const first = getFirstStopInRouteForSlide(id, activeRouteId);
              navigateTo(first.id, first.step, first.subStep);
            }
          }}
          onClose={() => setModal("none")}
        />
      )}
    </main>
  );
}

export default App;
