import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import {
  ADAPTIVE_DELIVERY_PATHS,
  INTERNAL_STEP_SPECS,
  MAIN_SLIDES,
  PRESENTATION_TIMING,
  STATIC_SUBMISSION_PAGES,
} from "../src/data/slidesMeta.ts";
import {
  CANONICAL_MAIN_STOPS,
  DEFAULT_EXPLORE_STATE,
  extractStepSpokenScript,
  getDefaultSummarySubStep,
  getNearestReturnStop,
  getNextRouteStop,
  getPrevRouteStop,
  getRouteById,
  getRoutePlannedCumulativeSec,
  getStaticPageTiming,
  getStopSubStep,
  getSubStepCount,
  isStopInRoute,
  resolvePresenterSpokenCue,
  resolvePresenterTransitionCue,
} from "../src/lib/routeNav.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const presRoot = path.resolve(__dirname, "..");

test("B03: All 5 adaptive routes form strictly increasing 3-level depth profiles ending with S17 -> S18", () => {
  const counts = ADAPTIVE_DELIVERY_PATHS.map((p) => ({
    id: p.id,
    stops: p.stops.length,
    academicStops: p.stops.filter((s) => s.slideId !== "s18").length,
    plannedSec: p.plannedAcademicSec,
  }));

  assert.deepEqual(
    counts.map((c) => c.id),
    ["5m", "10m", "15m", "20m", "full"],
  );
  for (let i = 1; i < counts.length; i++) {
    assert.ok(
      counts[i].stops > counts[i - 1].stops,
      `Expected ${counts[i].id} (${counts[i].stops}) > ${counts[i - 1].id} (${counts[i - 1].stops})`,
    );
  }
  assert.deepEqual(
    counts.map((c) => c.stops),
    [12, 20, 38, 43, 46],
    "Expected exact 3-level route stop staircase (12, 20, 38, 43, 46)",
  );
  assert.equal(counts[4].stops, CANONICAL_MAIN_STOPS.length, "Full route must visit all 46 canonical 3-level stops");

  for (const route of ADAPTIVE_DELIVERY_PATHS) {
    const first = route.stops[0];
    const beforeLast = route.stops[route.stops.length - 2];
    const last = route.stops[route.stops.length - 1];
    assert.equal(first.slideId, "s01", `${route.id} must start at S01`);
    assert.equal(beforeLast.slideId, "s17", `${route.id} must place S17 Demo Transition directly before S18`);
    assert.equal(last.slideId, "s18", `${route.id} must end with standalone S18 Q&A after Demo`);

    let prevCanon = -1;
    for (const st of route.stops) {
      const meta = MAIN_SLIDES.find((m) => m.id === st.slideId);
      assert.ok(meta, `Unknown slide ${st.slideId} in ${route.id}`);
      assert.ok(st.step >= 0 && st.step < meta.stepLabels.length, `Out-of-range step ${st.slideId}:${st.step}`);
      const sub = getStopSubStep(st);
      const maxSub = getSubStepCount(st.slideId, st.step);
      assert.ok(sub >= 0 && sub < maxSub, `Out-of-range subStep ${st.slideId}:${st.step}:${sub}`);
      const canonIdx = CANONICAL_MAIN_STOPS.findIndex(
        (c) => c.id === st.slideId && c.step === st.step && c.subStep === sub,
      );
      assert.ok(canonIdx > prevCanon, `Route ${route.id} stop ${st.slideId}:${st.step}:${sub} out of canonical order`);
      prevCanon = canonIdx;
    }

    // Concise routes (5m, 10m) must land directly on summary sub-steps for multi-step visualizations
    if (route.id === "5m" || route.id === "10m") {
      for (const st of route.stops) {
        if (st.slideId !== "s18") {
          assert.ok(st.spokenCue && st.spokenCue.length >= 40, `Missing tailored spokenCue for ${route.id} ${st.slideId}:${st.step}`);
        }
        if (getSubStepCount(st.slideId, st.step) > 1) {
          assert.equal(
            getStopSubStep(st),
            getDefaultSummarySubStep(st.slideId, st.step),
            `Concise route ${route.id} should render summary sub-step on ${st.slideId}:${st.step}`,
          );
        }
      }
    }
  }
});

test("Unified 3-level navigation: Default 15p ArrowRight steps cleanly through all 7 S06 states before S07", () => {
  assert.equal(INTERNAL_STEP_SPECS.length, 4);
  const visited = [];
  let cur = { id: "s06", step: 0, subStep: 0 };
  for (let i = 0; i < 8; i++) {
    visited.push(`${cur.id}:${cur.step}:${cur.subStep}`);
    cur = getNextRouteStop(cur.id, cur.step, cur.subStep, "15m", false);
    assert.ok(cur, `Unexpected null stop at step ${i}`);
  }
  assert.deepEqual(
    visited,
    [
      "s06:0:0", // S06a 1. Ma trận H
      "s06:0:1", // S06a 2. Áp mặt nạ m_i
      "s06:0:2", // S06a 3. Cộng & ÷ 3
      "s06:1:0", // S06b 1. Điểm s_k
      "s06:1:1", // S06b 2. Trọng số α_k
      "s06:1:2", // S06b 3. Tổng hợp d
      "s06:2:0", // S06c Hợp nhất 6 khối 1.057d
      "s07:0:0", // S07a Overfitting
    ],
    "ArrowRight on 15p MUST walk all S06 internal visualization steps -> reveals -> S07",
  );

  // Shift+ArrowRight skips remaining internal & reveal steps directly to next logical slide
  assert.deepEqual(getNextRouteStop("s06", 0, 0, "15m", true), { id: "s07", step: 0, subStep: 0 });
  assert.deepEqual(getPrevRouteStop("s06", 1, 2, "15m", true), { id: "s05", step: 0, subStep: 0 });

  // S05a and S10a also step cleanly through internal states on 15p
  assert.deepEqual(getNextRouteStop("s05", 0, 0, "15m", false), { id: "s05", step: 0, subStep: 1 });
  assert.deepEqual(getNextRouteStop("s05", 0, 1, "15m", false), { id: "s05", step: 1, subStep: 0 });
  assert.deepEqual(getNextRouteStop("s10", 0, 0, "15m", false), { id: "s10", step: 0, subStep: 1 });
  assert.deepEqual(getNextRouteStop("s10", 0, 1, "15m", false), { id: "s11", step: 0, subStep: 0 });
});

test("B02: Exact forward/backward 3-level traversal symmetry across all 5 routes", () => {
  for (const route of ADAPTIVE_DELIVERY_PATHS) {
    const visitedForward = [];
    let cur = {
      id: route.stops[0].slideId,
      step: route.stops[0].step,
      subStep: getStopSubStep(route.stops[0]),
    };
    while (cur) {
      visitedForward.push(`${cur.id}:${cur.step}:${cur.subStep}`);
      cur = getNextRouteStop(cur.id, cur.step, cur.subStep, route.id, false);
    }
    const expected = route.stops.map((s) => `${s.slideId}:${s.step}:${getStopSubStep(s)}`);
    assert.deepEqual(visitedForward, expected, `Forward traversal mismatch for route ${route.id}`);

    const lastStop = route.stops[route.stops.length - 1];
    const visitedBackward = [];
    let rev = {
      id: lastStop.slideId,
      step: lastStop.step,
      subStep: getStopSubStep(lastStop),
    };
    while (rev) {
      visitedBackward.push(`${rev.id}:${rev.step}:${rev.subStep}`);
      rev = getPrevRouteStop(rev.id, rev.step, rev.subStep, route.id, false);
    }
    assert.deepEqual(visitedBackward.reverse(), expected, `Reverse traversal mismatch for route ${route.id}`);
  }
});

test("B02 reproduction: On 5p, jumping manually to S06 walks all 7 S06 states, skips S07, and rejoins S08", () => {
  assert.equal(isStopInRoute("s06", 0, 0, "5m"), false, "S06 is off-route in 5p overview");
  assert.equal(isStopInRoute("s07", 0, 0, "5m"), false, "S07 is off-route in 5p overview");

  const trace = [];
  let cur = { id: "s06", step: 0, subStep: 0 };
  for (let i = 0; i < 8; i++) {
    trace.push(`${cur.id}:${cur.step}:${cur.subStep}`);
    cur = getNextRouteStop(cur.id, cur.step, cur.subStep, "5m", false);
    assert.ok(cur);
  }
  assert.deepEqual(trace, [
    "s06:0:0",
    "s06:0:1",
    "s06:0:2",
    "s06:1:0",
    "s06:1:1",
    "s06:1:2",
    "s06:2:0",
    "s08:0:0",
  ]);

  // Shift+ArrowRight from off-route S06 skips directly to S08:0:0
  assert.deepEqual(getNextRouteStop("s06", 0, 0, "5m", true), { id: "s08", step: 0, subStep: 0 });

  // Previous from off-route S06:0:0 rejoins prior 5p stop S05:0:2 (summary)
  assert.deepEqual(getPrevRouteStop("s06", 0, 0, "5m", false), { id: "s05", step: 0, subStep: 2 });

  // Return-to-route helper returns last visited on-route stop cleanly
  assert.deepEqual(
    getNearestReturnStop("s06", 1, 1, "5m", { id: "s05", step: 0, subStep: 2 }),
    { id: "s05", step: 0, subStep: 2 },
  );
  assert.ok(getRoutePlannedCumulativeSec("s09", 0, 0, "5m") > 120);
  assert.equal(getRouteById("5m").stops.length, 12);
});

test("B02: Appendix navigation stays independent of active main delivery route", () => {
  assert.deepEqual(getNextRouteStop("aA", 0, 0, "5m", false), { id: "aB", step: 0, subStep: 0 });
  assert.deepEqual(getPrevRouteStop("aB", 0, 0, "5m", false), { id: "aA", step: 0, subStep: 0 });
  assert.equal(getNextRouteStop("aQ", 0, 0, "5m", false), null);
});

test("F33: Static submission page mapping is exact (34 pages: S14 = p28, S15a = p29, S15b = p30, S18 = p34)", () => {
  assert.equal(STATIC_SUBMISSION_PAGES.length, 34);
  assert.equal(STATIC_SUBMISSION_PAGES[23].slideId, "s12", "p24 must be unified S12");
  assert.equal(STATIC_SUBMISSION_PAGES[27].slideId, "s14", "p28 must be unified S14");
  assert.equal(STATIC_SUBMISSION_PAGES[27].staticVariant, "unified");
  assert.equal(STATIC_SUBMISSION_PAGES[28].slideId, "s15", "p29 must be S15a");
  assert.equal(STATIC_SUBMISSION_PAGES[28].step, 0);
  assert.equal(STATIC_SUBMISSION_PAGES[29].slideId, "s15", "p30 must be S15b");
  assert.equal(STATIC_SUBMISSION_PAGES[29].step, 1);
  assert.equal(STATIC_SUBMISSION_PAGES[33].slideId, "s18", "p34 must be S18");
});

test("Static PPTX per-page timing SSOT: 34 pages partition 15p (820s) and Full (1285s) with zero double-counting", () => {
  const byId = new Map(MAIN_SLIDES.map((s) => [s.id, s]));
  let sum15m = 0;
  let huy15m = 0;
  let minh15m = 0;
  let sumFull = 0;
  let huyFull = 0;
  let minhFull = 0;
  const skippedIn15m = [];

  for (const spec of STATIC_SUBMISSION_PAGES) {
    const meta = byId.get(spec.slideId);
    assert.ok(meta);
    const t = getStaticPageTiming(spec);
    sum15m += t.page15mSec;
    sumFull += t.pageFullSec;
    if (meta.speaker === "Huy") {
      huy15m += t.page15mSec;
      huyFull += t.pageFullSec;
    } else {
      minh15m += t.page15mSec;
      minhFull += t.pageFullSec;
    }
    if (!t.isPostDemoQa && !t.isIn15m) {
      skippedIn15m.push(spec.pageLabel);
      assert.equal(t.label.includes("lướt ở lộ trình 15p (0s)"), true);
    }
    if (t.isPostDemoQa) {
      assert.equal(t.page15mSec, 0);
      assert.equal(t.pageFullSec, 0);
      assert.equal(t.label.includes("0s học thuật"), true);
    }
  }

  assert.equal(sum15m, 820, "Sum of per-page 15m durations across 34 static pages must equal exact 820s");
  assert.equal(huy15m, 440, "Huy 15m static-page subtotal must equal exact 440s");
  assert.equal(minh15m, 380, "Minh 15m static-page subtotal must equal exact 380s");
  assert.equal(sumFull, 1285, "Sum of per-page Full durations across 34 static pages must equal exact 1.285s");
  assert.equal(huyFull, 695, "Huy Full static-page subtotal must equal exact 695s");
  assert.equal(minhFull, 590, "Minh Full static-page subtotal must equal exact 590s");
  assert.deepEqual(skippedIn15m, ["05c", "07b", "08b", "10b", "11b", "13c"]);

  // Specific regression lock against S06 70+70+70 = 210s double-counting bug
  const s06Pages = STATIC_SUBMISSION_PAGES.filter((p) => p.slideId === "s06").map((p) => getStaticPageTiming(p));
  assert.deepEqual(s06Pages.map((t) => t.page15mSec), [35, 35, 25]);
  assert.deepEqual(s06Pages.map((t) => t.pageFullSec), [45, 45, 35]);
  assert.equal(s06Pages.reduce((a, t) => a + t.page15mSec, 0), 95);
  assert.equal(s06Pages.reduce((a, t) => a + t.pageFullSec, 0), 125);
});

test("B04: 5p overview establishes M4 (review-only) vs M5 (product context) prerequisites before S08a results", () => {
  const r5 = getRouteById("5m");
  const idxS03b = r5.stops.findIndex((st) => st.slideId === "s03" && st.step === 1);
  const idxS08a = r5.stops.findIndex((st) => st.slideId === "s08" && st.step === 0);
  assert.ok(idxS03b >= 0 && idxS08a > idxS03b, "S03b must precede S08a in 5p route");

  const s03bCue = r5.stops[idxS03b].spokenCue ?? "";
  assert.equal(s03bCue.includes("M4"), true, "B04: 5p S03b spokenCue must introduce M4 before S08a");
  assert.equal(s03bCue.includes("chỉ sử dụng nội dung đánh giá"), true, "B04: 5p S03b must define M4 as review-only");
  assert.equal(s03bCue.includes("M5"), true, "B04: 5p S03b spokenCue must introduce M5 before S08a");
  assert.equal(s03bCue.includes("ngữ cảnh mô tả cùng danh mục sản phẩm"), true, "B04: 5p S03b must define M5 context");
  assert.equal(s03bCue.includes("RQ1"), true, "B04: 5p S03b must connect M4 vs M5 to RQ1");

  const p2 = fs.readFileSync(path.join(presRoot, "src/slides/MainSlidesPart2.tsx"), "utf8");
  const s08 = p2.slice(
    p2.indexOf("export function Slide08GuardTestResults"),
    p2.indexOf("export function Slide09ContextFinding"),
  );
  assert.equal(s08.includes("M4 Chỉ đọc đánh giá"), true, "B04: S08a bar label must reinforce M4 review-only meaning");
  assert.equal(s08.includes("M5 + Ngữ cảnh SP"), true, "B04: S08a bar label must reinforce M5 context meaning");
});

test("B05: Per-stop durations sum strictly to plannedAcademicSec and exact Huy/Minh splits across all 5 routes", () => {
  const byId = new Map(MAIN_SLIDES.map((s) => [s.id, s]));
  const expectedTotals = {
    "5m": { total: 290, huySec: 165, minhSec: 125, huyStops: 6, minhAcadStops: 5 },
    "10m": { total: 560, huySec: 310, minhSec: 250, huyStops: 10, minhAcadStops: 9 },
    "15m": { total: 820, huySec: 440, minhSec: 380, huyStops: 21, minhAcadStops: 16 },
    "20m": { total: 1120, huySec: 610, minhSec: 510, huyStops: 24, minhAcadStops: 18 },
    full: { total: 1285, huySec: 695, minhSec: 590, huyStops: 26, minhAcadStops: 19 },
  };

  for (const route of ADAPTIVE_DELIVERY_PATHS) {
    const exp = expectedTotals[route.id];
    const sumStops = route.stops.reduce((acc, st) => acc + st.durationSec, 0);
    const huyStops = route.stops.filter((st) => byId.get(st.slideId)?.speaker === "Huy");
    const minhAcadStops = route.stops.filter(
      (st) => byId.get(st.slideId)?.speaker === "Minh" && st.slideId !== "s18",
    );
    const huySec = huyStops.reduce((acc, st) => acc + st.durationSec, 0);
    const minhSec = minhAcadStops.reduce((acc, st) => acc + st.durationSec, 0);

    assert.equal(sumStops, route.plannedAcademicSec, `B05: ${route.id} stop sum (${sumStops}) != plannedAcademicSec (${route.plannedAcademicSec})`);
    assert.equal(sumStops, exp.total, `B05: ${route.id} expected total ${exp.total}s, got ${sumStops}s`);
    assert.equal(huySec, exp.huySec, `B05: ${route.id} Huy subtotal mismatch (${huySec} vs ${exp.huySec})`);
    assert.equal(minhSec, exp.minhSec, `B05: ${route.id} Minh subtotal mismatch (${minhSec} vs ${exp.minhSec})`);
    assert.equal(huyStops.length, exp.huyStops, `B05: ${route.id} Huy stop count mismatch`);
    assert.equal(minhAcadStops.length, exp.minhAcadStops, `B05: ${route.id} Minh academic stop count mismatch`);
    assert.equal(route.speakerSplit.includes(`${exp.huySec}s`), true, `B05: ${route.id} speakerSplit must report Huy ${exp.huySec}s`);
    assert.equal(route.speakerSplit.includes(`${exp.minhSec}s`), true, `B05: ${route.id} speakerSplit must report Minh ${exp.minhSec}s`);
    if (route.budgetSec !== null) {
      assert.ok(sumStops <= route.budgetSec, `B05: ${route.id} planned stops (${sumStops}s) exceed reference budget (${route.budgetSec}s)`);
      assert.equal(route.reserveSec, route.budgetSec - sumStops, `B05: ${route.id} reserveSec must equal budgetSec - plannedAcademicSec`);
      assert.equal(
        route.speakerSplit.includes(`${route.reserveSec}s`),
        true,
        `B05: ${route.id} speakerSplit must separate reserveSec (${route.reserveSec}s) inside reference budget (${route.budgetSec}s)`,
      );
      assert.equal(
        route.skippedNote.includes(`${route.reserveSec}s`),
        true,
        `B05: ${route.id} skippedNote must state reserveSec (${route.reserveSec}s) inside reference budget`,
      );
    } else {
      assert.equal(route.reserveSec, null, `B05: ${route.id} reserveSec must be null when budgetSec is null`);
    }

    for (const badEq of [
      "290s = Huy 165s + Minh 125s + 10s",
      "560s: Huy 310s + Minh 250s + 40s",
      "560s = Huy 310s + Minh 250s + 40s",
      "820s khớp tuyệt đối tổng các chặng: Huy 440s + Minh 380s + 80s",
      "820s = Huy 440s + Minh 380s + 80s",
      "1.120s (Huy 610s + Minh 510s + 80s",
      "1.120s = Huy 610s + Minh 510s + 80s",
    ]) {
      assert.equal(route.skippedNote.includes(badEq), false, `B05: Conflated timing equation "${badEq}" in ${route.id} skippedNote`);
      assert.equal(route.speakerSplit.includes(badEq), false, `B05: Conflated timing equation "${badEq}" in ${route.id} speakerSplit`);
    }
  }

  const readmeSrc = fs.readFileSync(path.join(presRoot, "README.md"), "utf8");
  for (const badReadme of ["290s`: Huy `165s` + Minh `125s` + `10s`", "560s`: Huy `310s` + Minh `250s` + `40s`", "820s`: Huy `440s` + Minh `380s` + `80s`", "1.120s`: Huy `610s` + Minh `510s` + `80s`"]) {
    assert.equal(readmeSrc.includes(badReadme), false, `B05: Conflated timing equation in presentation/README.md: ${badReadme}`);
  }

  const r15 = getRouteById("15m");
  assert.equal(r15.plannedAcademicSec, PRESENTATION_TIMING.plannedSlidesSec, "B05: 15m route must match PRESENTATION_TIMING.plannedSlidesSec");
  assert.equal(r15.reserveSec, PRESENTATION_TIMING.reserveSec, "B05: 15m reserveSec must match PRESENTATION_TIMING.reserveSec");
});

test("Presenter spoken cue consistency: live S06b queries (all 4) & S10a custom T never contradict Audience Stage", () => {
  const expectedByQuery = [
    { idx: 0, label: "Nhắc Pin", r: "[+1,2; +0,3; +0,1]", s: "[+1,01; +0,39; +0,18; −∞]", a: "[0,51; 0,27; 0,22; 0,00]", d: "[+0,79; +0,53; +0,39]" },
    { idx: 1, label: "Nhắc Chống ồn", r: "[+0,3; +1,2; +0,1]", s: "[+0,39; +1,02; +0,23; −∞]", a: "[0,27; 0,50; 0,23; 0,00]", d: "[+0,50; +0,80; +0,43]" },
    { idx: 2, label: "Nhắc Bảo hành", r: "[+0,2; +0,3; +1,0]", s: "[+0,25; +0,38; +0,80; −∞]", a: "[0,26; 0,29; 0,45; 0,00]", d: "[+0,47; +0,55; +0,66]" },
    { idx: 3, label: "Pin + Chống ồn", r: "[+1,0; +1,0; +0,1]", s: "[+0,93; +0,94; +0,25; −∞]", a: "[0,40; 0,40; 0,20; 0,00]", d: "[+0,66; +0,68; +0,38]" },
  ];

  for (const q of expectedByQuery) {
    const explore = { ...DEFAULT_EXPLORE_STATE, s06bQueryIdx: q.idx };
    const cue0 = resolvePresenterSpokenCue({ id: "s06", step: 1, subStep: 0, routeId: "15m", exploreState: explore });
    const cue1 = resolvePresenterSpokenCue({ id: "s06", step: 1, subStep: 1, routeId: "15m", exploreState: explore });
    const cue2 = resolvePresenterSpokenCue({ id: "s06", step: 1, subStep: 2, routeId: "15m", exploreState: explore });

    // Step 1 (s_k): contains exact r & s, no premature alpha or d
    assert.equal(cue0.text.includes(q.label), true);
    assert.equal(cue0.text.includes(q.r), true);
    assert.equal(cue0.text.includes(q.s), true);
    assert.equal(cue0.text.includes(q.a), false);
    assert.equal(cue0.text.includes(q.d), false);

    // Step 2 (alpha_k): contains exact alpha, no premature d
    assert.equal(cue1.text.includes(q.label), true);
    assert.equal(cue1.text.includes(q.a), true);
    assert.equal(cue1.text.includes(q.d), false);

    // Step 3 (d): contains exact d & alpha & r
    assert.equal(cue2.text.includes(q.label), true);
    assert.equal(cue2.text.includes(q.d), true);
    assert.equal(cue2.text.includes(q.a), true);
    assert.equal(cue2.text.includes(q.r), true);

    if (q.idx !== 0) {
      assert.equal(cue2.isLiveExplore, true);
      assert.equal(cue2.text.includes("+0,79"), false, `Non-Pin query ${q.label} must NEVER leak Pin vector +0,79`);
      assert.equal(cue1.text.includes("0,51; 0,27"), false, `Non-Pin query ${q.label} must NEVER leak Pin weights`);
    } else {
      assert.equal(cue2.isLiveExplore, false);
    }

    // 10m summary route also updates cleanly on non-default query
    const cue10 = resolvePresenterSpokenCue({ id: "s06", step: 1, subStep: 2, routeId: "10m", exploreState: explore });
    if (q.idx !== 0) {
      assert.equal(cue10.text.includes(q.d), true);
      assert.equal(cue10.text.includes("+0,79"), false);
    }
  }

  // S10a custom temperature slider updates live spoken cue from softmaxWithTemp SSOT
  // For z = [1.30, 0.05, 0.15, 0.02], T = 2.00 gives exact p_NO = 38,09% (< 50% -> Chưa rõ ràng)
  const s10CustomHigh = resolvePresenterSpokenCue({
    id: "s10",
    step: 0,
    subStep: 1,
    routeId: "15m",
    exploreState: { ...DEFAULT_EXPLORE_STATE, s10aTemp: 2.0 },
  });
  assert.equal(s10CustomHigh.isLiveExplore, true);
  assert.equal(s10CustomHigh.text.includes("2,00"), true);
  assert.equal(s10CustomHigh.text.includes("38,09%"), true);
  assert.equal(s10CustomHigh.text.includes("Chưa rõ ràng"), true);
  assert.equal(s10CustomHigh.text.includes("47,81%"), false);

  // For T = 0.80, exact softmax([1.30, 0.05, 0.15, 0.02] / 0.80) gives p_NO = 60,64% (>= 50% -> Sản phẩm)
  const s10CustomLow = resolvePresenterSpokenCue({
    id: "s10",
    step: 0,
    subStep: 1,
    routeId: "15m",
    exploreState: { ...DEFAULT_EXPLORE_STATE, s10aTemp: 0.8 },
  });
  assert.equal(s10CustomLow.isLiveExplore, true);
  assert.equal(s10CustomLow.text.includes("0,80"), true);
  assert.equal(s10CustomLow.text.includes("60,64%"), true);
  assert.equal(s10CustomLow.text.includes("Sản phẩm"), true);
  assert.equal(s10CustomLow.text.includes("47,81%"), false);

  const s10Reset = resolvePresenterSpokenCue({
    id: "s10",
    step: 0,
    subStep: 1,
    routeId: "15m",
    exploreState: DEFAULT_EXPLORE_STATE,
  });
  assert.equal(s10Reset.isLiveExplore, false);
  assert.equal(s10Reset.text.includes("47,81%"), true);
});

test("Contextual 3-layer Presenter UX & natural spoken transitions across all 6 contexts and all 5 routes", () => {
  // 0. Layer A step-scoped spoken script extraction (zero full-slide [Bước 1..N] wall on S06c, S16a/b, S10b)
  const s06cSpoken = resolvePresenterSpokenCue({
    id: "s06",
    step: 2,
    subStep: 0,
    routeId: "15m",
    exploreState: DEFAULT_EXPLORE_STATE,
  });
  assert.equal(s06cSpoken.text.includes("[Bước"), false, "S06c Layer A must not dump raw [Bước] brackets");
  assert.equal(s06cSpoken.text.includes("1.057"), true, "S06c Layer A must focus on 1.057d context fusion");
  assert.equal(s06cSpoken.text.includes("135,67M"), true, "S06c Layer A must include M5 vs M4 parameter comparison");
  assert.ok(s06cSpoken.text.split(/\s+/).length >= 30, "S06c Layer A must be substantive enough for a 25s stop");
  assert.equal(s06cSpoken.text.includes("Masked Mean Pooling"), false, "S06c Layer A must NOT repeat earlier S06a script");

  const s16aCueScript = resolvePresenterSpokenCue({
    id: "s16",
    step: 0,
    subStep: 0,
    routeId: "15m",
    exploreState: DEFAULT_EXPLORE_STATE,
  });
  const s16bCueScript = resolvePresenterSpokenCue({
    id: "s16",
    step: 1,
    subStep: 0,
    routeId: "15m",
    exploreState: DEFAULT_EXPLORE_STATE,
  });
  assert.equal(s16aCueScript.text.includes("[Bước"), false);
  assert.equal(s16bCueScript.text.includes("[Bước"), false);
  assert.equal(s16aCueScript.text.includes("Ba kết quả chính"), true);
  assert.equal(s16aCueScript.text.includes("Hai ưu tiên cải tiến"), false, "S16a Layer A must not prematurely include S16b");
  assert.equal(s16bCueScript.text.includes("Ba kết quả chính"), false, "S16b Layer A must not repeat S16a");
  assert.equal(s16bCueScript.text.includes("giới hạn"), true);

  const s10Meta = MAIN_SLIDES.find((s) => s.id === "s10");
  assert.ok(s10Meta);
  assert.equal(extractStepSpokenScript(s10Meta, 0).includes("Cảm ơn Huy"), true, "S10 step 0 preserves opening lead-in");
  assert.equal(extractStepSpokenScript(s10Meta, 1).includes("Cảm ơn Huy"), false, "S10 step 1 omits step-0 lead-in");

  // 1. Internal subStep (e.g. S06b Ý 1/3 -> Ý 2/3): Layer B omitted (natural flow), Layer C points to Ý 2/3, never leaks S07
  const subCue = resolvePresenterTransitionCue({
    currentId: "s06",
    currentStep: 1,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s06", 1, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(subCue.kind, "substep");
  assert.equal(subCue.targetKey, "s06:1:1");
  assert.equal(subCue.spokenTransition, null, "Internal subSteps omit redundant Layer B spoken bridge");
  assert.equal(subCue.navCue.includes("Ý 2/3"), true);
  assert.equal(subCue.navCue.includes("huấn luyện"), false);

  // 2. Exact independent review bug: S06b Ý 3/3 -> S06c (Layer B natural bridge to fusion; Layer C points to Bước 3/3; NOT S07 training!)
  const s06bEndCue = resolvePresenterTransitionCue({
    currentId: "s06",
    currentStep: 1,
    currentSubStep: 2,
    routeId: "15m",
    nextTarget: getNextRouteStop("s06", 1, 2, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s06bEndCue.kind, "reveal");
  assert.equal(s06bEndCue.targetKey, "s06:2:0");
  assert.ok(s06bEndCue.spokenTransition && s06bEndCue.spokenTransition.includes("hợp nhất"));
  assert.equal(s06bEndCue.spokenTransition.includes("Bước 3/3"), false, "Layer B spoken transition must not contain operational Bước 3/3");
  assert.equal(s06bEndCue.spokenTransition.includes("huấn luyện"), false);
  assert.equal(s06bEndCue.navCue.includes("Bước 3/3"), true);
  assert.equal(s06bEndCue.navCue.includes("Hợp nhất 6 khối"), true);

  // S16a -> S16b must NOT prematurely announce end of academic presentation / Live Demo
  const s16aCue = resolvePresenterTransitionCue({
    currentId: "s16",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s16", 0, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s16aCue.kind, "reveal");
  assert.ok(s16aCue.spokenTransition && s16aCue.spokenTransition.includes("giới hạn"));
  assert.equal(s16aCue.spokenTransition.includes("kết thúc tại đây"), false);
  assert.equal(s16aCue.navCue.includes("Bước 2/2"), true);

  // 3. Consecutive logical slide (route-aware omission checks + chronology + S17 non-duplication)
  const s06cCue = resolvePresenterTransitionCue({
    currentId: "s06",
    currentStep: 2,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s06", 2, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s06cCue.kind, "next-slide");
  assert.ok(s06cCue.spokenTransition && s06cCue.spokenTransition.includes("huấn luyện"));
  assert.equal(s06cCue.spokenTransition.includes("chọn PhoBERT làm xương sống"), false, "15m skips s07:1 screening, so s06c bridge must not promise it");
  assert.equal(s06cCue.navCue.includes("Slide 07"), true);

  // Examiner chronology & route-aware consecutive bridges
  const s07FullBridge = resolvePresenterTransitionCue({
    currentId: "s07",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "full",
    nextTarget: { id: "s07", step: 1, subStep: 0 },
    isCurrentOnRoute: true,
  });
  assert.equal(s07FullBridge.spokenTransition?.includes("đã khóa là 2"), false, "s07:0->1 must NOT claim 39-fit screening ran at locked 2 epochs");
  assert.equal(s07FullBridge.spokenTransition?.includes("dừng sớm"), true);

  const s07RefSkipBridge = resolvePresenterTransitionCue({
    currentId: "s07",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s07", 0, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s07RefSkipBridge.kind, "reveal");
  assert.equal(s07RefSkipBridge.spokenTransition?.includes("Tiếp theo trong phần này"), false, "s07:0->2 must use tailored bridge, not generic fallback");

  const s10RefBridge = resolvePresenterTransitionCue({
    currentId: "s10",
    currentStep: 0,
    currentSubStep: 1,
    routeId: "15m",
    nextTarget: getNextRouteStop("s10", 0, 1, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s10RefBridge.spokenTransition?.includes("năm 2026"), false, "15m skips s11:1 Live 2026, so s10 bridge must not promise it");

  const s12RefBridge = resolvePresenterTransitionCue({
    currentId: "s12",
    currentStep: 2,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s12", 2, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s12RefBridge.spokenTransition?.includes("MatchGate"), false, "15m skips s13:2 MatchGate, so s12 bridge must not promise it");

  const s02FiveMinBridge = resolvePresenterTransitionCue({
    currentId: "s02",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "5m",
    nextTarget: getNextRouteStop("s02", 0, 0, "5m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s02FiveMinBridge.spokenTransition?.includes("câu hỏi nghiên cứu trung tâm"), true, "5m s02->s03:1 must bridge to RQ1, not skipped formulation");

  const s09bCue = resolvePresenterTransitionCue({
    currentId: "s09",
    currentStep: 1,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s09", 1, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s09bCue.kind, "handoff");
  assert.ok(s09bCue.spokenTransition && s09bCue.spokenTransition.includes("Minh"));
  assert.equal(s09bCue.spokenTransition.includes("[CHUYỂN GIAO"), false, "Layer B handoff must be natural speech, never [CHUYỂN GIAO]");
  assert.equal(s09bCue.spokenTransition.includes("Slide 10"), false, "Layer B handoff must not contain Slide 10");
  assert.equal(s09bCue.navCue.includes("Slide 10"), true);

  const s17Cue = resolvePresenterTransitionCue({
    currentId: "s17",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("s17", 0, 0, "15m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(s17Cue.kind, "demo");
  assert.equal(s17Cue.spokenTransition, null, "S17 Layer A already speaks Demo transition; omit duplicate Layer B");
  assert.equal(s17Cue.navCue.includes("LIVE DEMO"), true);

  // 4. Route skips on 5p & 10p: natural speech in Layer B (zero route/slide IDs), exact route destination in Layer C
  const r5Handoff = resolvePresenterTransitionCue({
    currentId: "s09",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "5m",
    nextTarget: getNextRouteStop("s09", 0, 0, "5m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(r5Handoff.kind, "handoff");
  assert.equal(r5Handoff.targetKey, "s12:2:0");
  assert.ok(r5Handoff.spokenTransition && r5Handoff.spokenTransition.includes("Minh"));
  assert.equal(r5Handoff.spokenTransition.includes("5p"), false, "Layer B must NOT contain route ID 5p");
  assert.equal(r5Handoff.spokenTransition.includes("Slide 12"), false, "Layer B must NOT contain Slide 12");
  assert.equal(r5Handoff.navCue.includes("Slide 12"), true);
  assert.equal(r5Handoff.navCue.includes("Slide 10"), false, "5p handoff S09->S12 must NOT reference skipped Slide 10");

  const r10S06bSkip = resolvePresenterTransitionCue({
    currentId: "s06",
    currentStep: 1,
    currentSubStep: 2,
    routeId: "10m",
    nextTarget: getNextRouteStop("s06", 1, 2, "10m", false),
    isCurrentOnRoute: true,
  });
  assert.equal(r10S06bSkip.kind, "route-skip");
  assert.equal(r10S06bSkip.targetKey, "s08:0:0");
  assert.ok(r10S06bSkip.spokenTransition && r10S06bSkip.spokenTransition.includes("Test"));
  assert.equal(r10S06bSkip.spokenTransition.includes("10p"), false);
  assert.equal(r10S06bSkip.spokenTransition.includes("huấn luyện"), false);
  assert.equal(r10S06bSkip.navCue.includes("Slide 08"), true);

  // 5. Off-route exploration (e.g. 5p jumping to S06 -> S06c rejoins S08, skipping S07)
  const offRouteRejoin = resolvePresenterTransitionCue({
    currentId: "s06",
    currentStep: 2,
    currentSubStep: 0,
    routeId: "5m",
    nextTarget: getNextRouteStop("s06", 2, 0, "5m", false),
    isCurrentOnRoute: false,
  });
  assert.equal(offRouteRejoin.kind, "route-skip");
  assert.equal(offRouteRejoin.targetKey, "s08:0:0");
  assert.ok(offRouteRejoin.spokenTransition && !offRouteRejoin.spokenTransition.includes("5p"));
  assert.equal(offRouteRejoin.navCue.includes("Nối lại lộ trình 5p"), true);
  assert.equal(offRouteRejoin.navCue.includes("Slide 08"), true);
  assert.equal(offRouteRejoin.navCue.includes("huấn luyện"), false);

  // 6. Appendix return guidance is strictly operational (Layer C only, null Layer B)
  const appReturn = resolvePresenterTransitionCue({
    currentId: "aF",
    currentStep: 0,
    currentSubStep: 0,
    routeId: "15m",
    nextTarget: getNextRouteStop("aF", 0, 0, "15m", false),
    isCurrentOnRoute: false,
    appendixReturnTarget: { id: "s08", step: 0, subStep: 0 },
  });
  assert.equal(appReturn.kind, "appendix-return");
  assert.equal(appReturn.spokenTransition, null);
  assert.equal(appReturn.navCue.includes("Backspace"), true);
  assert.equal(appReturn.navCue.includes("Slide 08"), true);
  assert.equal(appReturn.navCue.includes("Phụ lục G"), true);

  // Exhaustive sweep across ALL 159 stops of ALL 5 routes: zero operational jargon in Layer B, exact targetKey alignment
  const forbiddenSpokenTokens = [
    "Lộ trình 5p",
    "Lộ trình 10p",
    "Lộ trình 15p",
    "Lộ trình 20p",
    "[CHUYỂN GIAO",
    "[BẮT ĐẦU",
    "Slide 0",
    "Slide 1",
    "Bước 1/",
    "Bước 2/",
    "Bước 3/",
    "Ý 2/",
    "Ý 3/",
    "Backspace",
  ];
  let checkedStops = 0;
  for (const route of ADAPTIVE_DELIVERY_PATHS) {
    for (const st of route.stops) {
      const sub = getStopSubStep(st);
      const nxt = getNextRouteStop(st.slideId, st.step, sub, route.id, false);
      const tr = resolvePresenterTransitionCue({
        currentId: st.slideId,
        currentStep: st.step,
        currentSubStep: sub,
        routeId: route.id,
        nextTarget: nxt,
        isCurrentOnRoute: true,
      });
      assert.ok(tr.heading.length > 0 && tr.navCue.length > 10, `Empty Layer C navCue on ${route.id} ${st.slideId}:${st.step}:${sub}`);
      if (tr.spokenTransition !== null) {
        assert.ok(tr.spokenTransition.length > 15, `Too-short Layer B spokenTransition on ${route.id} ${st.slideId}:${st.step}:${sub}`);
        for (const tok of forbiddenSpokenTokens) {
          assert.equal(
            tr.spokenTransition.includes(tok),
            false,
            `Operational token "${tok}" leaked into Layer B spokenTransition on ${route.id} ${st.slideId}:${st.step}:${sub}: ${tr.spokenTransition}`,
          );
        }
      }
      const expectedKey = nxt ? `${nxt.id}:${nxt.step}:${nxt.subStep}` : null;
      assert.equal(tr.targetKey, expectedKey, `targetKey mismatch on ${route.id} ${st.slideId}:${st.step}:${sub}`);
      checkedStops += 1;
    }
  }
  assert.equal(checkedStops, 12 + 20 + 38 + 43 + 46);
});
