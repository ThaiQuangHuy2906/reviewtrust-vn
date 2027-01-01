import {
  ADAPTIVE_DELIVERY_PATHS,
  APPENDICES,
  INTERNAL_STEP_SPECS,
  MAIN_SLIDES,
  PRESENTATION_TIMING,
  type AdaptiveDeliveryPath,
  type InternalStepSpec,
  type RouteStop,
  type SlideMeta,
  type StaticSubmissionPage,
} from "../data/slidesMeta.ts";
import {
  S10A_BOUNDARY_LOGITS,
  computeS06bAttention,
  fmtPct,
  routeReviewV1,
  softmaxWithTemp,
} from "./math.ts";

export type DeliveryRouteId = AdaptiveDeliveryPath["id"];

export interface DeckPosition {
  readonly id: string;
  readonly step: number;
  readonly subStep: number;
}

/**
 * Optional free-exploration states lifted out of local slide components so they can be
 * controlled cleanly from Presenter Console or the explicit opt-in stage bar (hotkey I)
 * without cluttering the Audience screen or interrupting sequential keyboard navigation.
 */
export interface ExploreState {
  readonly s06bQueryIdx: 0 | 1 | 2 | 3;
  readonly s06bCam: { readonly azim: number; readonly elev: number };
  readonly s10aTemp: number | null;
  readonly s08bNorm: boolean;
  readonly s10bDiagMode: "top" | "binary";
}

export const DEFAULT_EXPLORE_STATE: ExploreState = {
  s06bQueryIdx: 0,
  s06bCam: { azim: 42, elev: 24 },
  s10aTemp: null,
  s08bNorm: false,
  s10bDiagMode: "top",
};

const MAIN_IDS = MAIN_SLIDES.map((s) => s.id);
const APPENDIX_IDS = APPENDICES.map((a) => a.id);

export function getInternalStepSpec(id: string, step: number): InternalStepSpec | undefined {
  return INTERNAL_STEP_SPECS.find((sp) => sp.slideId === id && sp.step === step);
}

export function getSubStepCount(id: string, step: number): number {
  const spec = getInternalStepSpec(id, step);
  return spec ? spec.labels.length : 1;
}

export function getDefaultSummarySubStep(id: string, step: number): number {
  const spec = getInternalStepSpec(id, step);
  return spec ? spec.defaultSummarySubStep : 0;
}

export function hasExploreControls(id: string, step: number): boolean {
  return (
    (id === "s05" && step === 0)
    || (id === "s06" && (step === 0 || step === 1))
    || (id === "s08" && step === 1)
    || (id === "s10" && (step === 0 || step === 1))
  );
}

/** Flattened canonical full-deck sequence of all 3-level positions (18 slides -> 39 reveals -> 46 stops). */
export const CANONICAL_MAIN_STOPS: readonly DeckPosition[] = MAIN_SLIDES.flatMap((s) =>
  s.stepLabels.flatMap((_, step) => {
    const subCount = getSubStepCount(s.id, step);
    return Array.from({ length: subCount }, (__, subStep) => ({ id: s.id, step, subStep }));
  }),
);

export function getSlideStepCount(id: string): number {
  const m = MAIN_SLIDES.find((s) => s.id === id);
  return m ? m.stepLabels.length : 1;
}

export function getCanonicalOrderIndex(id: string, step: number, subStep = 0): number {
  return CANONICAL_MAIN_STOPS.findIndex(
    (p) => p.id === id && p.step === step && p.subStep === subStep,
  );
}

export function isValidRouteId(val: string | null | undefined): val is DeliveryRouteId {
  return ADAPTIVE_DELIVERY_PATHS.some((p) => p.id === val);
}

export function getRouteById(routeId: DeliveryRouteId): AdaptiveDeliveryPath {
  return ADAPTIVE_DELIVERY_PATHS.find((p) => p.id === routeId) ?? ADAPTIVE_DELIVERY_PATHS[2];
}

export function getStopSubStep(st: RouteStop): number {
  return st.subStep ?? 0;
}

export function getRouteStopIndex(
  id: string,
  step: number,
  subStep: number,
  routeId: DeliveryRouteId,
): number {
  const route = getRouteById(routeId);
  return route.stops.findIndex(
    (s) => s.slideId === id && s.step === step && getStopSubStep(s) === subStep,
  );
}

export function isStopInRoute(
  id: string,
  step: number,
  subStep: number,
  routeId: DeliveryRouteId,
): boolean {
  return getRouteStopIndex(id, step, subStep, routeId) >= 0;
}

export function isSlideInRoute(slideId: string, routeId: DeliveryRouteId): boolean {
  const route = getRouteById(routeId);
  return route.stops.some((s) => s.slideId === slideId);
}

export function isStepInRoute(slideId: string, step: number, routeId: DeliveryRouteId): boolean {
  const route = getRouteById(routeId);
  return route.stops.some((s) => s.slideId === slideId && s.step === step);
}

export function getFirstStopInRouteForSlide(
  slideId: string,
  routeId: DeliveryRouteId,
): DeckPosition {
  const route = getRouteById(routeId);
  const found = route.stops.find((s) => s.slideId === slideId);
  if (found) {
    return { id: found.slideId, step: found.step, subStep: getStopSubStep(found) };
  }
  return { id: slideId, step: 0, subStep: 0 };
}

export function getInitialSubStepForReveal(
  id: string,
  step: number,
  routeId: DeliveryRouteId,
): number {
  const route = getRouteById(routeId);
  const match = route.stops.find((s) => s.slideId === id && s.step === step);
  if (match) return getStopSubStep(match);
  return 0;
}

export function getFirstStepInRouteForSlide(slideId: string, routeId: DeliveryRouteId): number {
  return getFirstStopInRouteForSlide(slideId, routeId).step;
}

export function getRouteStop(
  id: string,
  step: number,
  subStep: number,
  routeId: DeliveryRouteId,
): RouteStop | undefined {
  const route = getRouteById(routeId);
  return route.stops.find(
    (s) => s.slideId === id && s.step === step && getStopSubStep(s) === subStep,
  );
}

/**
 * Unified 3-level route-aware Next target (logical slide -> reveal step -> internal subStep):
 * 1. In Appendix view (aA..aQ): advances linearly through appendices.
 * 2. When ON an active route stop:
 *    - Default (ArrowRight / Space / PageDown): advances to route.stops[idx + 1]
 *      (internal sub-step -> reveal step -> next logical slide).
 *    - With skipInnerSteps=true (Shift+ArrowRight): jumps to the first stop of the next
 *      distinct logical slide in route.stops.
 * 3. When OFF-ROUTE (manual jump to a skipped slide/subStep, e.g. S06 while on 5p):
 *    - Default: steps cleanly through remaining internal sub-steps and reveal steps on that
 *      slide, then rejoins the active route at the first route stop strictly after the current
 *      position in canonical 3-level order (preserving B02: e.g. S06 -> S08 on 5p).
 *    - With skipInnerSteps=true: jumps immediately to the first route stop strictly after
 *      this logical slide.
 */
export function getNextRouteStop(
  currentId: string,
  currentStep: number,
  currentSubStep: number,
  routeId: DeliveryRouteId,
  skipInnerSteps = false,
): DeckPosition | null {
  if (currentId.startsWith("a")) {
    const idx = APPENDIX_IDS.indexOf(currentId);
    if (idx >= 0 && idx < APPENDIX_IDS.length - 1) {
      return { id: APPENDIX_IDS[idx + 1], step: 0, subStep: 0 };
    }
    return null;
  }

  const route = getRouteById(routeId);
  const onRouteIdx = getRouteStopIndex(currentId, currentStep, currentSubStep, routeId);

  if (onRouteIdx >= 0) {
    if (skipInnerSteps) {
      for (let i = onRouteIdx + 1; i < route.stops.length; i++) {
        if (route.stops[i].slideId !== currentId) {
          return {
            id: route.stops[i].slideId,
            step: route.stops[i].step,
            subStep: getStopSubStep(route.stops[i]),
          };
        }
      }
      return null;
    }
    if (onRouteIdx < route.stops.length - 1) {
      const nxt = route.stops[onRouteIdx + 1];
      return { id: nxt.slideId, step: nxt.step, subStep: getStopSubStep(nxt) };
    }
    return null;
  }

  // Off-route manual detour:
  const maxStep = getSlideStepCount(currentId) - 1;
  const maxSub = getSubStepCount(currentId, currentStep) - 1;
  if (!skipInnerSteps) {
    if (currentSubStep < maxSub) {
      return { id: currentId, step: currentStep, subStep: currentSubStep + 1 };
    }
    if (currentStep < maxStep) {
      return { id: currentId, step: currentStep + 1, subStep: 0 };
    }
  }

  const lastSubOfMaxStep = getSubStepCount(currentId, maxStep) - 1;
  const curCanon = getCanonicalOrderIndex(
    currentId,
    skipInnerSteps ? maxStep : currentStep,
    skipInnerSteps ? lastSubOfMaxStep : currentSubStep,
  );
  for (const st of route.stops) {
    const stSub = getStopSubStep(st);
    const stCanon = getCanonicalOrderIndex(st.slideId, st.step, stSub);
    if (stCanon > curCanon && (!skipInnerSteps || st.slideId !== currentId)) {
      return { id: st.slideId, step: st.step, subStep: stSub };
    }
  }
  return null;
}

/**
 * Unified 3-level route-aware Previous target (symmetric inverse of getNextRouteStop).
 */
export function getPrevRouteStop(
  currentId: string,
  currentStep: number,
  currentSubStep: number,
  routeId: DeliveryRouteId,
  skipInnerSteps = false,
): DeckPosition | null {
  if (currentId.startsWith("a")) {
    const idx = APPENDIX_IDS.indexOf(currentId);
    if (idx > 0) {
      return { id: APPENDIX_IDS[idx - 1], step: 0, subStep: 0 };
    }
    return null;
  }

  const route = getRouteById(routeId);
  const onRouteIdx = getRouteStopIndex(currentId, currentStep, currentSubStep, routeId);

  if (onRouteIdx >= 0) {
    if (skipInnerSteps) {
      for (let i = onRouteIdx - 1; i >= 0; i--) {
        if (route.stops[i].slideId !== currentId) {
          const targetSlide = route.stops[i].slideId;
          const firstOfSlide = route.stops.find((s) => s.slideId === targetSlide)!;
          return {
            id: firstOfSlide.slideId,
            step: firstOfSlide.step,
            subStep: getStopSubStep(firstOfSlide),
          };
        }
      }
      return null;
    }
    if (onRouteIdx > 0) {
      const prv = route.stops[onRouteIdx - 1];
      return { id: prv.slideId, step: prv.step, subStep: getStopSubStep(prv) };
    }
    return null;
  }

  // Off-route manual detour:
  if (!skipInnerSteps) {
    if (currentSubStep > 0) {
      return { id: currentId, step: currentStep, subStep: currentSubStep - 1 };
    }
    if (currentStep > 0) {
      const prevStep = currentStep - 1;
      const prevLastSub = getSubStepCount(currentId, prevStep) - 1;
      return { id: currentId, step: prevStep, subStep: prevLastSub };
    }
  }

  const curCanon = getCanonicalOrderIndex(
    currentId,
    skipInnerSteps ? 0 : currentStep,
    skipInnerSteps ? 0 : currentSubStep,
  );
  for (let i = route.stops.length - 1; i >= 0; i--) {
    const st = route.stops[i];
    const stSub = getStopSubStep(st);
    const stCanon = getCanonicalOrderIndex(st.slideId, st.step, stSub);
    if (stCanon < curCanon && (!skipInnerSteps || st.slideId !== currentId)) {
      if (skipInnerSteps) {
        const firstOfSlide = route.stops.find((s) => s.slideId === st.slideId)!;
        return {
          id: firstOfSlide.slideId,
          step: firstOfSlide.step,
          subStep: getStopSubStep(firstOfSlide),
        };
      }
      return { id: st.slideId, step: st.step, subStep: stSub };
    }
  }
  return null;
}

/**
 * Computes planned cumulative elapsed seconds up to the current 3-level position in the active route.
 */
export function getRoutePlannedCumulativeSec(
  currentId: string,
  currentStep: number,
  currentSubStep: number,
  routeId: DeliveryRouteId,
): number {
  const route = getRouteById(routeId);
  if (currentId.startsWith("a")) {
    return route.plannedAcademicSec;
  }
  const onRouteIdx = getRouteStopIndex(currentId, currentStep, currentSubStep, routeId);
  if (onRouteIdx >= 0) {
    return route.stops.slice(0, onRouteIdx + 1).reduce((acc, s) => acc + s.durationSec, 0);
  }
  const curCanon = getCanonicalOrderIndex(currentId, currentStep, currentSubStep);
  let total = 0;
  for (const st of route.stops) {
    if (getCanonicalOrderIndex(st.slideId, st.step, getStopSubStep(st)) <= curCanon) {
      total += st.durationSec;
    }
  }
  return total;
}

export function getNearestReturnStop(
  currentId: string,
  currentStep: number,
  currentSubStep: number,
  routeId: DeliveryRouteId,
  lastOnRoute: DeckPosition | null,
): DeckPosition {
  if (
    lastOnRoute
    && isStopInRoute(lastOnRoute.id, lastOnRoute.step, lastOnRoute.subStep, routeId)
  ) {
    return lastOnRoute;
  }
  const route = getRouteById(routeId);
  const curCanon = getCanonicalOrderIndex(currentId, currentStep, currentSubStep);
  for (const st of route.stops) {
    const stSub = getStopSubStep(st);
    if (getCanonicalOrderIndex(st.slideId, st.step, stSub) >= curCanon) {
      return { id: st.slideId, step: st.step, subStep: stSub };
    }
  }
  const first = route.stops[0];
  return first
    ? { id: first.slideId, step: first.step, subStep: getStopSubStep(first) }
    : { id: MAIN_IDS[0], step: 0, subStep: 0 };
}

function fmtSignedVi(v: number, digits = 2): string {
  if (!Number.isFinite(v)) return "−∞";
  const sign = v < 0 ? "−" : "+";
  return `${sign}${Math.abs(v).toFixed(digits).replace(".", ",")}`;
}

export interface ResolvedSpokenCue {
  readonly text: string;
  readonly isLiveExplore: boolean;
  readonly liveBadge?: string;
}

/**
 * Removes inline `[Bước k]` structural markers for clean continuous reading (e.g. unified static PPTX notes).
 */
export function stripStepMarkers(script: string): string {
  return script.replace(/\[Bước\s+\d+\]\s*/g, "").replace(/\s{2,}/g, " ").trim();
}

/**
 * Extracts ONLY the spoken script segment matching `step` (0-indexed) from a logical slide's
 * canonical `deliveryScript` using its `[Bước 1..N]` markers (SSOT, zero duplicated scripts).
 * Preserves any opening lead-in sentence before `[Bước 1]` exclusively on `step === 0`.
 */
export function extractStepSpokenScript(slideMeta: SlideMeta, step: number): string {
  const raw = slideMeta.deliveryScript.trim();
  if (!raw || slideMeta.stepLabels.length <= 1) return raw;
  const re = /\[Bước\s+(\d+)\]\s*/g;
  const matches = Array.from(raw.matchAll(re));
  if (matches.length === 0) return raw;

  const targetNum = step + 1;
  const idx = matches.findIndex((m) => Number(m[1]) === targetNum);
  if (idx < 0) return stripStepMarkers(raw);

  const start = (matches[idx].index ?? 0) + matches[idx][0].length;
  const end = idx + 1 < matches.length ? (matches[idx + 1].index ?? raw.length) : raw.length;
  const body = raw.slice(start, end).trim();

  if (step === 0) {
    const leadIn = raw.slice(0, matches[0].index ?? 0).trim();
    if (leadIn) return `${leadIn} ${body}`;
  }
  return body;
}

/**
 * Single Source of Truth for Presenter spoken cues (PresenterConsole + SpeakerNotesDrawer).
 * Synchronizes live numerical cues on interactive simulations (S06b queries, S10a custom T)
 * directly from `math.ts` so the speaker never reads stale numbers that contradict Audience Stage,
 * and scopes multi-step slides strictly to the active reveal step (Layer A).
 */
export function resolvePresenterSpokenCue(opts: {
  id: string;
  step: number;
  subStep: number;
  routeId: DeliveryRouteId;
  exploreState: ExploreState;
  calT?: number;
}): ResolvedSpokenCue {
  const { id, step, subStep, routeId, exploreState, calT = 1.212031 } = opts;
  const routeStop = getRouteStop(id, step, subStep, routeId);
  const mainMeta = MAIN_SLIDES.find((s) => s.id === id);

  if (id === "s06" && step === 1) {
    const { preset, result } = computeS06bAttention(exploreState.s06bQueryIdx);
    const isCustomQuery = exploreState.s06bQueryIdx !== 0;
    const rStr = `[${preset.r.map((v) => fmtSignedVi(v, 1)).join("; ")}]`;
    const sStr = `[${result.scaledScores.map((v) => fmtSignedVi(v, 2)).join("; ")}]`;
    const aStr = `[${result.weights.map((v) => v.toFixed(2).replace(".", ",")).join("; ")}]`;
    const dStr = `[${result.weightedSum.map((v) => fmtSignedVi(v, 2)).join("; ")}]`;

    if (routeId === "10m" && subStep === 2 && !isCustomQuery && routeStop?.spokenCue) {
      return { text: routeStop.spokenCue, isLiveExplore: false };
    }
    if (routeId === "10m" && subStep === 2 && isCustomQuery) {
      return {
        text: `S06b (Truy vấn ${preset.label}): Nhánh đánh giá tạo truy vấn r = ${rStr}, đối chiếu các cửa sổ mô tả (chiếu huấn luyện từ cache 768d đóng băng) cho trọng số α = ${aStr} (đệm α_4 = 0,00) và vector tổng hợp d = ${dStr} thuộc mặt phẳng bao lồi trên 3 trục giả lập (M5 thật: 256 chiều ẩn; không phải giải thích nhân quả).`,
        isLiveExplore: true,
        liveBadge: `Truy vấn đang chiếu: ${preset.label}`,
      };
    }

    const stage = Math.max(0, Math.min(2, subStep));
    const liveBadge = isCustomQuery ? `Truy vấn đang chiếu: ${preset.label}` : undefined;
    if (stage === 0) {
      return {
        text: `S06b (1/3 - Điểm tương đồng s_k, truy vấn ${preset.label}): M5 tạo truy vấn r = ${rStr} đối chiếu 4 cửa sổ mô tả (chiếu huấn luyện từ cache 768d đóng băng) trên 3 trục giả lập (M5 thật: 256 chiều ẩn), tính tích vô hướng chia √3 ra s = ${sStr} và che cửa sổ đệm W4 bằng −∞.`,
        isLiveExplore: isCustomQuery,
        liveBadge,
      };
    }
    if (stage === 1) {
      return {
        text: `S06b (2/3 - Trọng số Softmax α_k, truy vấn ${preset.label}): Chuẩn hóa Softmax trên s = ${sStr} tạo phân phối trọng số không âm có tổng bằng 1 là α = ${aStr}, đồng thời khóa chặt trọng số cửa sổ đệm α_4 = 0,00.`,
        isLiveExplore: isCustomQuery,
        liveBadge,
      };
    }
    return {
      text: `S06b (3/3 - Tổng hợp vector d, truy vấn ${preset.label}): Nhân trọng số α = ${aStr} với từng cửa sổ tạo vector ngữ cảnh d = ${dStr} (từ r = ${rStr}) nằm ngay trên mặt phẳng tam giác bao lồi của 3 cửa sổ hợp lệ, khác hẳn chọn cứng một cửa sổ và không phải giải thích nhân quả.`,
      isLiveExplore: isCustomQuery,
      liveBadge,
    };
  }

  if (id === "s10" && step === 0 && exploreState.s10aTemp !== null) {
    const activeT = exploreState.s10aTemp;
    const tStr =
      Math.abs(activeT - calT) < 1e-6
        ? calT.toFixed(6).replace(".", ",")
        : activeT.toFixed(2).replace(".", ",");
    const res = softmaxWithTemp(S10A_BOUNDARY_LOGITS, activeT);
    const rt = routeReviewV1(res.probs);
    const pNoStr = fmtPct(res.probs[0], 2);
    const branchText = rt.bucket === "product" ? "Sản phẩm (p_NO ≥ 50%)" : "Chưa rõ ràng (p_NO < 50%)";
    return {
      text: `S10a (Khám phá T = ${tStr}): Trên logit giả lập z = [+1,30; +0,05; +0,15; +0,02], nhãn cao nhất giữ nguyên ${res.label} (bất biến argmax với mọi T > 0), còn xác suất p_NO ở mức ${pNoStr}, định tuyến sang nhánh ${branchText}.`,
      isLiveExplore: true,
      liveBadge: `Nhiệt độ đang chiếu: T = ${tStr}`,
    };
  }

  return {
    text: routeStop?.spokenCue ?? (mainMeta ? extractStepSpokenScript(mainMeta, step) : ""),
    isLiveExplore: false,
  };
}

function endSentence(s: string): string {
  const trimmed = s.trim();
  if (!trimmed) return "";
  return /[.!?]$/.test(trimmed) ? trimmed : `${trimmed}.`;
}

/**
 * Editorial natural spoken bridges for within-slide reveal transitions (zero slide numbers, zero route IDs).
 * Referenced strictly by canonical stop IDs so there is only ONE navigation system.
 */
const NATURAL_REVEAL_TRANSITIONS: Readonly<Record<string, string>> = {
  "s02:0->1": "Từ thực trạng bốn dạng bình luận này, nhóm xác lập ranh giới khoa học rõ ràng cho VietTrust.",
  "s03:0->1": "Trên phát biểu bài toán 4 lớp này, câu hỏi nghiên cứu trung tâm mà nhóm kiểm chứng là gì?",
  "s04:0->1": "Bên cạnh mất cân bằng lớp, dữ liệu còn có thách thức chồng lấn sản phẩm và tiền xử lý như thế nào?",
  "s05:0->1": "Khi đã tách nhóm sản phẩm để đánh giá công bằng, vì sao nhóm chọn Macro-F1 làm thước đo chính thay vì chỉ nhìn Accuracy?",
  "s05:1->2": "Cuối cùng, nhóm niêm phong quy trình Train, Dev, Test và kiểm định thống kê ra sao để tránh rò rỉ quyết định?",
  "s06:0->1": "Sau nhánh chỉ đọc đánh giá M4, mô hình M5 tích hợp mô tả sản phẩm bằng cơ chế Softmax Attention như thế nào?",
  "s06:1->2": "Từ vector ngữ cảnh sau Attention, M5 hợp nhất toàn bộ tín hiệu thành một biểu diễn phân loại như thế nào?",
  "s07:0->1": "Áp dụng chung quy trình dừng sớm nội bộ 10% này, PhoBERT-base đạt kết quả ra sao khi sàng lọc trực tiếp với các mô hình khác trên 3-fold CV?",
  "s07:0->2": "Sau khi xác định điểm dừng ở Epoch 2, câu hỏi tiếp theo là liệu có nên đổi sang hàm mất mát cân bằng lớp thay cho Cross-Entropy chuẩn hay không?",
  "s07:1->2": "Đã chọn được PhoBERT-base, câu hỏi tiếp theo là liệu có nên đổi sang hàm mất mát cân bằng lớp thay cho Cross-Entropy chuẩn hay không?",
  "s08:0->1": "Nhìn sâu hơn vào ma trận nhầm lẫn 4×4 của M4 trên tập Test, những nhóm lỗi nào vẫn còn là điểm nghẽn?",
  "s09:0->1": "Từ bức tranh bằng chứng trên Train Group CV này, nhóm đã chốt lựa chọn mô hình triển khai trước khi mở tập Test như thế nào?",
  "s10:0->1": "Áp dụng cùng tham số nhiệt độ đã khớp trên Dev sang tập Test độc lập, độ tin cậy xác suất của M4 cải thiện bao nhiêu?",
  "s11:0->1": "Ngoài nhiễu tổng hợp trên dữ liệu chuẩn, mô hình hành xử ra sao trên tập chẩn đoán đánh giá Tiki năm 2026?",
  "s12:0->1": "Với hai nhánh Sản phẩm và Dịch vụ được giữ lại sau định tuyến, hệ thống trích xuất khía cạnh và kiểm tra khớp sản phẩm ra sao?",
  "s12:1->2": "Sau khi có các cặp khía cạnh kèm trích dẫn gốc, hệ thống tổng hợp thành báo cáo cuối cùng theo quy tắc nào?",
  "s13:0->1": "Với kiến trúc đa nhãn 30 đầu ra Sigmoid này, ReviewInsight I2 đạt hiệu năng bao nhiêu và biến động ra sao khi chuyển sang đa sản phẩm?",
  "s13:1->2": "Bên cạnh trích xuất khía cạnh, khối kiểm tra khớp loại sản phẩm MatchGate hoạt động thế nào và vì sao chỉ dừng ở mức gắn cờ?",
  "s14:0->1": "Tiếp theo, khi đánh giá số 02 và số 03 cùng đi vào hệ thống, bộ đếm hỗ trợ thay đổi ra sao?",
  "s14:1->2": "Còn các đánh giá thuộc nhóm Dịch vụ, Cần thận trọng và trường hợp nhắc sai loại sản phẩm sẽ được xử lý thế nào?",
  "s15:0->1": "Để biết khâu nào cần ưu tiên cải tiến tiếp theo, nhóm phân rã toàn bộ 33 lỗi trên 30 sản phẩm theo nguyên nhân gốc.",
  "s16:0->1": "Bên cạnh các đóng góp đã kiểm chứng, nhóm nhìn nhận thẳng thắn ba giới hạn trọng tâm và hai ưu tiên cải tiến tiếp theo.",
};

/**
 * Editorial natural spoken bridges for non-consecutive route skips and speaker handoffs (zero operational syntax).
 */
const NATURAL_SKIP_TRANSITIONS: Readonly<Record<string, string>> = {
  "s03->s05": "Để kiểm chứng câu hỏi này một cách công bằng trên sản phẩm chưa từng thấy, nhóm thiết kế phương pháp tách nhóm sản phẩm như thế nào?",
  "s05->s08": "Với giao thức kiểm chứng tách nhóm sản phẩm đã khóa, hai hướng mô hình đạt kết quả thực tế ra sao trên tập Test độc lập?",
  "s06->s08": "Với kiến trúc M4 và M5 như vậy, hai mô hình đạt kết quả thực tế ra sao khi chấm một lần duy nhất trên tập Test độc lập?",
  "s09->s10": "Phần nghiên cứu và lựa chọn mô hình M4 đã khép lại; sau đây em xin nhường lời cho bạn Minh trình bày về hiệu chỉnh xác suất, đánh giá hệ thống và phần Demo trực tiếp.",
  "s09->s12": "Phần lựa chọn mô hình lọc spam M4 đã khép lại; sau đây em xin nhường lời cho bạn Minh trình bày cách hệ thống tổng hợp báo cáo có bằng chứng và kết quả đầu cuối.",
  "s10->s12": "Với xác suất đã được hiệu chỉnh tin cậy ở M4, toàn bộ hệ thống tổng hợp báo cáo có bằng chứng như thế nào?",
  "s12->s15": "Khi chạy toàn bộ quy trình này trên 30 sản phẩm thực tế, bộ lọc spam mang lại giá trị đo được như thế nào?",
  "s13->s15": "Khi ghép bộ lọc spam M4 cùng mô hình khía cạnh I2 trên 30 sản phẩm thực tế, hệ thống giảm được bao nhiêu bằng chứng nhiễm spam?",
};

export type TransitionCueKind =
  | "substep"
  | "reveal"
  | "next-slide"
  | "route-skip"
  | "handoff"
  | "demo"
  | "end"
  | "appendix-return";

export interface ResolvedTransitionCue {
  readonly kind: TransitionCueKind;
  readonly heading: string;
  /** Layer B: Pure natural Vietnamese spoken transition (null when redundant or operational-only). */
  readonly spokenTransition: string | null;
  /** Layer C: Explicit route-aware navigation cue (destination, handoff, skip, or Backspace return). */
  readonly navCue: string;
  /** Primary display summary (spokenTransition when present, otherwise navCue). */
  readonly text: string;
  readonly targetKey: string | null;
}

/**
 * Single Source of Truth for route-aware Presenter transition guidance.
 * Strictly separates Layer B (natural spoken transition ready to say aloud before examiners,
 * zero slide numbers or route IDs) from Layer C (operational navigation cue matching the exact
 * next destination across internal subSteps, reveals, logical slides, route skips, off-route
 * detours, speaker handoffs, and appendix returns).
 */
export function resolvePresenterTransitionCue(opts: {
  currentId: string;
  currentStep: number;
  currentSubStep: number;
  routeId: DeliveryRouteId;
  nextTarget: DeckPosition | null;
  isCurrentOnRoute?: boolean;
  appendixReturnTarget?: DeckPosition | null;
}): ResolvedTransitionCue {
  const {
    currentId,
    currentStep,
    routeId,
    nextTarget,
    isCurrentOnRoute = true,
    appendixReturnTarget = null,
  } = opts;
  const route = getRouteById(routeId);
  const targetKey = nextTarget ? `${nextTarget.id}:${nextTarget.step}:${nextTarget.subStep}` : null;

  if (currentId.startsWith("a")) {
    const nextApp = nextTarget ? APPENDICES.find((a) => a.id === nextTarget.id) : undefined;
    if (appendixReturnTarget) {
      const retSlide = MAIN_SLIDES.find((s) => s.id === appendixReturnTarget.id);
      const retSubSpec = getInternalStepSpec(appendixReturnTarget.id, appendixReturnTarget.step);
      const retDesc = retSlide
        ? retSubSpec
          ? `Slide ${retSlide.badge} (Bước ${appendixReturnTarget.step + 1}/${retSlide.stepLabels.length}, Ý ${appendixReturnTarget.subStep + 1}/${retSubSpec.labels.length})`
          : `Slide ${retSlide.badge} (Bước ${appendixReturnTarget.step + 1}/${retSlide.stepLabels.length})`
        : appendixReturnTarget.id.toUpperCase();
      const nextPart = nextApp
        ? `; hoặc nhấn → để xem tiếp Phụ lục ${nextApp.code}: ${endSentence(nextApp.title)}`
        : ".";
      const navCue = `Nhấn Backspace để trở về ${retDesc} trên cả 2 màn hình${nextPart}`;
      return {
        kind: "appendix-return",
        heading: "Quay lại bài chính (Backspace)",
        spokenTransition: null,
        navCue,
        text: navCue,
        targetKey,
      };
    }
    if (nextApp) {
      const navCue = `Phụ lục ${nextApp.code}: ${endSentence(nextApp.title)}`;
      return {
        kind: "next-slide",
        heading: `Phụ lục kế tiếp (→ Phụ lục ${nextApp.code})`,
        spokenTransition: null,
        navCue,
        text: navCue,
        targetKey,
      };
    }
    const navCue = "Đã ở Phụ lục cuối (Tài liệu tham khảo Q). Chọn số slide trên bảng điều hướng để trở về bài chính.";
    return {
      kind: "end",
      heading: "Phụ lục cuối (Q)",
      spokenTransition: null,
      navCue,
      text: navCue,
      targetKey: null,
    };
  }

  const curIdx = MAIN_SLIDES.findIndex((s) => s.id === currentId);
  const curSlide = curIdx >= 0 ? MAIN_SLIDES[curIdx] : undefined;
  if (!curSlide) {
    return { kind: "end", heading: "Điều hướng", spokenTransition: null, navCue: "", text: "", targetKey: null };
  }

  if (!nextTarget) {
    const navCue = "Đã ở slide cuối (Q&A). Dùng tab 31 Q&A hoặc 17 Phụ lục A–Q khi hội đồng đặt câu hỏi; nhấn Backspace để quay về.";
    return {
      kind: "end",
      heading: "Kết thúc lộ trình (Q&A)",
      spokenTransition: null,
      navCue,
      text: navCue,
      targetKey: null,
    };
  }

  // 1. Same logical slide, same reveal step -> next internal visualization subStep
  // Omit Layer B spoken transition to avoid redundant clutter; Layer A flows naturally into the next visual step.
  if (nextTarget.id === currentId && nextTarget.step === currentStep) {
    const subSpec = getInternalStepSpec(currentId, currentStep);
    const totalSubs = subSpec ? subSpec.labels.length : 1;
    const nextSubLabel = subSpec?.labels[nextTarget.subStep] ?? `Ý ${nextTarget.subStep + 1}`;
    const navCue = `Nhấn → trên Slide ${curSlide.badge} sang Ý ${nextTarget.subStep + 1}/${totalSubs}: ${endSentence(nextSubLabel)}`;
    return {
      kind: "substep",
      heading: `Bước trực quan tiếp theo trên Slide ${curSlide.badge} (→)`,
      spokenTransition: null,
      navCue,
      text: navCue,
      targetKey,
    };
  }

  // 2. Same logical slide, next reveal state (e.g. S06b -> S06c, S16a -> S16b)
  if (nextTarget.id === currentId && nextTarget.step !== currentStep) {
    const nextStepTitle =
      curSlide.stepTitles?.[nextTarget.step] ?? curSlide.stepLabels[nextTarget.step] ?? curSlide.title;
    const revealKey = `${currentId}:${currentStep}->${nextTarget.step}`;
    const spokenTransition =
      NATURAL_REVEAL_TRANSITIONS[revealKey]
      ?? `Tiếp theo trong phần này, chúng ta chuyển sang: ${endSentence(nextStepTitle)}`;
    const navCue = `Slide ${curSlide.badge} - Bước ${nextTarget.step + 1}/${curSlide.stepLabels.length}: ${endSentence(nextStepTitle)}`;
    return {
      kind: "reveal",
      heading: `Tiếp theo trên Slide ${curSlide.badge} (→ Bước ${nextTarget.step + 1}/${curSlide.stepLabels.length})`,
      spokenTransition,
      navCue,
      text: spokenTransition,
      targetKey,
    };
  }

  // 3. Different logical slide
  const nextIdx = MAIN_SLIDES.findIndex((s) => s.id === nextTarget.id);
  const nextSlide = nextIdx >= 0 ? MAIN_SLIDES[nextIdx] : undefined;
  if (!nextSlide) {
    return {
      kind: "next-slide",
      heading: "Đích kế tiếp (→)",
      spokenTransition: curSlide.transitionCue,
      navCue: curSlide.transitionCue,
      text: curSlide.transitionCue,
      targetKey,
    };
  }

  const isConsecutiveSlide = nextIdx === curIdx + 1;
  const isDemoStart = curSlide.id === PRESENTATION_TIMING.demoTransitionSlideId;
  const isSpeakerHandoff = curSlide.speaker !== nextSlide.speaker;
  const nextStepTitle =
    nextSlide.stepTitles?.[nextTarget.step] ?? nextSlide.stepLabels[nextTarget.step] ?? nextSlide.title;
  const fmtDest = (badge: string, stepTitle: string) =>
    stepTitle.includes(":") ? `Slide ${badge} - ${endSentence(stepTitle)}` : `Slide ${badge}: ${endSentence(stepTitle)}`;
  const pairKey = `${curSlide.id}->${nextSlide.id}`;

  if (isDemoStart) {
    // S17 Layer A already speaks the Live Demo opening aloud; keep Layer B empty to avoid double repetition.
    const navCue = "LIVE DEMO (Nguyễn Văn Minh): mở ứng dụng VietTrust; xong Demo quay lại nhấn → sang Slide 18 (Q&A).";
    return {
      kind: "demo",
      heading: "Bắt đầu Live Demo (Nguyễn Văn Minh)",
      spokenTransition: null,
      navCue,
      text: navCue,
      targetKey,
    };
  }

  if (isSpeakerHandoff) {
    const spokenTransition =
      NATURAL_SKIP_TRANSITIONS[pairKey]
      ?? `Phần trình bày trước đã hoàn tất; sau đây em xin nhường lời cho bạn ${nextSlide.speaker} tiếp nối nội dung tiếp theo.`;
    const navCue = isConsecutiveSlide
      ? `Chuyển giao ${curSlide.speaker} → ${nextSlide.speaker} tại ${fmtDest(nextSlide.badge, nextStepTitle)}`
      : `Chuyển giao ${curSlide.speaker} → ${nextSlide.speaker} (lộ trình ${route.shortLabel}) → ${fmtDest(nextSlide.badge, nextStepTitle)}`;
    return {
      kind: "handoff",
      heading: `Chuyển giao người nói (${curSlide.speaker} → ${nextSlide.speaker}, Slide ${nextSlide.badge})`,
      spokenTransition,
      navCue,
      text: spokenTransition,
      targetKey,
    };
  }

  if (isConsecutiveSlide) {
    // Tailor consecutive-slide spoken bridge when the active route skips a specific reveal step on nextSlide
    let spokenTransition = curSlide.transitionCue;
    if (curSlide.id === "s02" && nextSlide.id === "s03" && nextTarget.step === 1) {
      spokenTransition = "Trước bài toán lọc bốn dạng bình luận này, câu hỏi nghiên cứu trung tâm mà nhóm đặt ra là gì?";
    } else if (curSlide.id === "s06" && nextSlide.id === "s07" && !isStepInRoute("s07", 1, routeId)) {
      spokenTransition = "Sau khi có kiến trúc M4 và M5, quá trình huấn luyện diễn ra ra sao và vì sao nhóm dừng ở Epoch 2 cùng Cross-Entropy chuẩn?";
    } else if (curSlide.id === "s10" && nextSlide.id === "s11" && !isStepInRoute("s11", 1, routeId)) {
      spokenTransition = "Xác suất của M4 đã hiệu chỉnh tốt trên dữ liệu chuẩn, nhưng khi gặp các dạng nhiễu tiếng Việt đời thực thì mô hình chịu đựng ra sao?";
    } else if (curSlide.id === "s12" && nextSlide.id === "s13" && !isStepInRoute("s13", 2, routeId)) {
      spokenTransition = "Hãy xem kỹ hơn mô hình đa nhãn ReviewInsight I2 phía sau bộ lọc: nó khác M4 ở đâu và biến động ra sao khi chuyển sang đa sản phẩm?";
    } else if (curSlide.id === "s16" && nextSlide.id === "s17") {
      spokenTransition = "Phần trình bày nghiên cứu xin khép lại tại đây; tiếp theo chúng em mời thầy cô xem phần Demo trực tiếp.";
    }
    const navCue = fmtDest(nextSlide.badge, nextStepTitle);
    return {
      kind: "next-slide",
      heading: `Đích kế tiếp: Slide ${nextSlide.badge} (→)`,
      spokenTransition,
      navCue,
      text: spokenTransition,
      targetKey,
    };
  }

  // Route skip or off-route rejoin to non-consecutive logical slide
  const spokenTransition =
    NATURAL_SKIP_TRANSITIONS[pairKey]
    ?? `Tiếp nối mạch trình bày chính, chúng ta chuyển sang phần: ${endSentence(nextStepTitle)}`;
  const prefix = !isCurrentOnRoute
    ? `Nối lại lộ trình ${route.shortLabel} → `
    : `Theo lộ trình ${route.shortLabel} → `;
  const navCue = `${prefix}${fmtDest(nextSlide.badge, nextStepTitle)}`;
  return {
    kind: "route-skip",
    heading: !isCurrentOnRoute
      ? `Nối lại lộ trình ${route.shortLabel} → Slide ${nextSlide.badge} (→)`
      : `Lộ trình ${route.shortLabel} → Slide ${nextSlide.badge} (→)`,
    spokenTransition,
    navCue,
    text: spokenTransition,
    targetKey,
  };
}

export interface StaticPageTiming {
  readonly page15mSec: number;
  readonly pageFullSec: number;
  readonly slide15mTotalSec: number;
  readonly slideFullTotalSec: number;
  readonly isIn15m: boolean;
  readonly isPostDemoQa: boolean;
  readonly label: string;
}

/**
 * Single Source of Truth for additive per-page timing on the 34-page Static PPTX/PDF deck.
 * Derived strictly from `ADAPTIVE_DELIVERY_PATHS` ("15m" and "full") with zero invented estimates:
 * - Unified static pages (S02, S12, S14) sum all stops of their logical slide in each route.
 * - Per-step static pages (e.g. 06a, 06b, 06c) sum ONLY the stops matching `(slideId, step)`
 *   so summing across all 34 static pages equals EXACTLY 820s (15m: Huy 440s + Minh 380s)
 *   and 1.285s (Full: Huy 695s + Minh 590s) with zero double-counting.
 */
export function getStaticPageTiming(spec: StaticSubmissionPage): StaticPageTiming {
  const isPostDemoQa = spec.slideId === "s18";
  const r15 = getRouteById("15m");
  const rFull = getRouteById("full");
  const isUnified = spec.staticVariant === "unified";

  const matchesPage = (st: RouteStop) =>
    st.slideId === spec.slideId && (isUnified || st.step === spec.step);

  const page15mSec = r15.stops.filter(matchesPage).reduce((acc, st) => acc + st.durationSec, 0);
  const pageFullSec = rFull.stops.filter(matchesPage).reduce((acc, st) => acc + st.durationSec, 0);
  const slide15mTotalSec = r15.stops
    .filter((st) => st.slideId === spec.slideId)
    .reduce((acc, st) => acc + st.durationSec, 0);
  const slideFullTotalSec = rFull.stops
    .filter((st) => st.slideId === spec.slideId)
    .reduce((acc, st) => acc + st.durationSec, 0);
  const isIn15m = !isPostDemoQa && page15mSec > 0;

  let label: string;
  if (isPostDemoQa) {
    label = "Sau Live Demo (Q&A; 0s học thuật)";
  } else if (isIn15m) {
    label = `Trang này: ~${page15mSec}s (lộ trình 15p) / ~${pageFullSec}s (bản Full)`;
  } else {
    label = `Trang này: lướt ở lộ trình 15p (0s) / ~${pageFullSec}s (bản Full)`;
  }

  return {
    page15mSec,
    pageFullSec,
    slide15mTotalSec,
    slideFullTotalSec,
    isIn15m,
    isPostDemoQa,
    label,
  };
}
