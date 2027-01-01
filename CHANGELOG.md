# Changelog

## Unreleased

- Updated local Windows Web App launcher (`OPEN-WEB-APP.cmd`) and local deployment documentation (`README.md`, `docs/WEB_DEPLOYMENT_VI.md`, `models/README.md`) from `models/bundles/release-2-final-20261211/` to `models/bundles/release-3/` (with optional `VIETTRUST_BUNDLE` env override; zero modifications to `src/reviewtrust/`, `web/`, `Dockerfile`, lockfiles, `presentation/`, frozen `67/67` hashes, or preserved `models/bundles/release-2-final-20261211/`):
  - Built local `models/bundles/release-3/` cleanly from annotated tag `release-3` (`ebc7b5979eafa77324a8608d9baf5c323a80b736`) with `scripts/build_bundle.py` and `vncorenlp-serving-v1` (`stage = release_bundle_verified_g4`, `bundle_id = 45c77a5d681d`, `38` payloads, `181/181` `source_sha256` matching the current checkout; `37/38` payloads byte-identical to Azure `release-3` `0f54d7e49fa0`, differing only in checkout CRLF/LF on `card.json` `source_sha256` entries untouched since before `.gitattributes` `e31a0ef`).

- Completed Final Accessibility & Evidence Integrity Closure on top of `VietTrust-Final-Projection-Motion-Editorial-Review.zip` (`presentation/src/components/MathTex.tsx`, `presentation/src/styles/theme.css`, `presentation/tests/scientific-regression.test.mjs`, `presentation/deliverables/VietTrust-Presentation-Offline.html`; zero redesign, zero new dependencies, zero changes to Static PDFs/PPTX visual layout, Art Direction v0.2, `18` slides / `39` reveals / `46` stops, `5` adaptive routes, Contextual 3-layer Presenter UX, PPTX SSOT timing `820s`/`1,285s`, `F01–F33`, `B01–B05`, frozen research/weights/manifests, `release-3`, or all `7` prior review ZIPs):
  - **Mathematical Accessibility (`A01`, `MathTex.tsx`, `theme.css`, `scientific-regression.test.mjs`):** Restored KaTeX `output: "htmlAndMathml"` (removing the raw-LaTeX `role="math"` / `aria-label={tex}` workaround) paired with `.katex .katex-mathml { contain: strict; }` and `.katex .katex-mathml math { font-family: "KaTeX_Main", "KaTeX_AMS", "Inter", sans-serif; }` to avoid cold Windows system math-font lookup stalls while keeping `100%` native structured `<math>` DOM and Chromium `Accessibility.getFullAXTree` `MathML*` semantics (`S06a`: `29` `<math>` / `279` `MathML*` AX nodes; `S06b`: `39` `<math>` / `396` `MathML*` AX nodes; `S06c`: `17` `<math>` / `144` `MathML*` AX nodes; `S10a`: `11` / `133`; `S13a`: `10` / `142`; `0` `.katex-error`); controlled same-browser benchmark (`Chromium 159.0.8154.113`, `1280x720`, `N = 5` each, `s06:0:0 -> 2:0`) confirms retaining `~50%` cold-mount improvement over `BEFORE` (Cold-Realistic `rafMax` median `100.0 -> 50.0 ms`, worst `145.0 -> 110.1 ms` outlier preserved, Total Long Tasks `5 -> 1` [`50 ms`], Runs with Long Tasks `5/5 -> 1/5`; Cold-Immediate `rafMax` median `100.0 -> 50.0 ms`, worst `104.9 -> 60.1 ms`, Total Long Tasks `6 -> 1` [`53 ms`], Runs with Long Tasks `5/5 -> 1/5`; Warm `rafMax` median `15.0 -> 10.0 ms`, worst `20.0 -> 19.9 ms`, `0` frames `> 25 ms`, `0/5` Long Tasks; CDP cold `S06a -> S06b` `wallMs` `136.71 -> 73.74 ms`, `LayoutDuration` `84.03 -> 43.04 ms`), honestly trading `+15–20 ms` cold layout vs `html-only` for structured MathML (`S06b` input-to-paint median remained `< 4.0 ms` and did not decrease on every mode; real NVDA/JAWS/VoiceOver audio verification remains `PARTIAL / NOT VERIFIED`).
  - **I2 Digest & Benchmark Evidence Integrity:** Identified root cause of stale `"i2BundleDigestsVerified": 0` in prior `evidence/pptx-timing-audit.json` (`verify-all-final.py` queried `manifest.get("files", [])` on a flat key-value JSON dict) and re-verified `4/4` frozen private `I2` weight SHA-256 occurrences in `reproducibility/freeze.md` (`L19` & `L54` seed `42` `90e26e5e...` across `release-2-final-20261211/insight/model.safetensors`, `release-3-candidate/insight/model.safetensors`, and `artifacts/i2_screen_v1/jobs/i2-phobert-2-s42/checkpoints/best.safetensors`; `L55` seed `13` `5faa34a4...`; `L56` seed `2026` `570d0265...`; all `540,109,464` bytes), `9/9` tracked/G4 non-weight `I2` paths (`L31`, `L39`, `L49`, `L210–215`), `140/140` frozen file hashes, `38/38` `release-2-final-20261211/manifest.json` hashes, and `7/7` preserved review ZIPs; corrected conflated `"6/5"` Long Tasks wording below to separate Total Long Tasks (`6`) from Runs with Long Tasks (`5/5`).

- Completed Final Projection Readability (`720p`), Motion Performance, Editorial Hierarchy & Static PPTX Timing Consistency pass on top of `VietTrust-Final-Editorial-Readability-Presenter-Mastery-Review.zip` (`presentation/`; zero redesign, zero changes to Art Direction v0.2, Warm Light, Inter, KaTeX, `proj3d.ts`, `18` logical slides / `39` reveal states / `46` full navigation stops, `5` adaptive routes, Contextual 3-layer Presenter UX, `F01–F33`, `B01–B05`, frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or all 6 prior review ZIPs):
  - **Static PPTX SSOT per-page timing (`src/lib/routeNav.ts`, `tools/export-pptx.mjs`, `tests/route-nav.test.mjs`):** Added `getStaticPageTiming(spec)` derived strictly from `ADAPTIVE_DELIVERY_PATHS` (`15m` and `full`) so `VietTrust-Submission-Static.pptx` (`34` slides) no longer stamps logical-slide `durationSec` repeatedly onto split pages (eliminating the `S06a/b/c` `70+70+70 = 210s` and `1,710s` deck double-counting bug); verified directly from all `34` binary `ppt/notesSlides/notesSlide*.xml` entries that per-page budgets sum strictly to `820s` (`Huy 440s + Minh 380s`, `0s` marked skipped on `05c/07b/08b/10b/11b/13c`) for `15p` and `1,285s` (`Huy 695s + Minh 590s`) for `Full` (`S06a = 35s/45s`, `S06b = 35s/45s`, `S06c = 25s/35s`).
  - **Controlled `S06` cold-mount motion optimization (`src/components/MathTex.tsx`, `src/slides/MainSlidesPart2.tsx`):** Profiled cold `S06a -> S06b` mount via CDP (`136.71 ms` wall, `84.03 ms` Blink layout across `2,252` DOM nodes and `2` layouts, `23.92 ms` JS) and applied bounded, zero-dependency fixes (`React.memo` on `MathTex`/`SvgMath`, KaTeX `output: "html"` with `role="math"` + `aria-label={tex}` [superseded in closure pass above by `output: "htmlAndMathml"` + CSS containment/font isolation], once-per-session `document.fonts.load` for 7 core KaTeX faces, and idle-chunked prewarming `<= 6` formulas/slice of 24 `S06b`/`S06c` expressions triggered only on live `S06a`); controlled same-browser (`Chromium 159.0.8154.113`, `1280x720`, `N = 5` runs each) benchmark verified Cold-Realistic `rafMax` median `100.0 -> 35.0 ms` (worst `145.0 -> 105.0 ms` outlier preserved; Total Long Tasks `5 -> 0`, Runs with Long Tasks `5/5 -> 0/5`), Cold-Immediate `rafMax` median `100.0 -> 30.0 ms` (Total Long Tasks `6 -> 0`, Runs with Long Tasks `5/5 -> 0/5`), Warm `rafMax` median `15.0 -> 5.6 ms` (`0` frames `> 25 ms`, `0/5` Long Tasks), and CDP cold `S06a -> S06b` `wallMs` `136.71 -> 47.32 ms` (`LayoutDuration` `84.03 -> 21.71 ms`, `NodesDelta` `2,252 -> 1,576`).
  - **Classroom `1280x720` projection readability & editorial curation (`src/components/Charts.tsx`, `src/slides/MainSlidesPart{1,2,3}.tsx`, `src/slides/AppendicesPart2.tsx`, `src/styles/theme.css`):** Eliminated all `207` non-subscript labels `< 13.0 px` physical at `1280x720` across the 11 priority states (`S02a/b`, `S04a/b`, `S06a/b/c`, `S09a/b`, `S13a`, `S15a`; `207 -> 0`, `minPx >= 13.16 px`, `0` overflow, `0` SVG clipping); de-duplicated the repeated 4-class breakdown bar on `S02a` into an example-first left column paired with `93,3%` + `26,4%` signal/noise proof; removed the competing bottom-left meta-navigation note on `S04a` to enlarge both corpus cards and `49,8 : 1` bars; reorganized `S06b` top ribbon and table to enlarge the Attention formula (`20.5 px` CSS), numeric weights, and 3D SVG labels; de-duplicated the not-to-scale notice on `S06c`; upgraded shared `ForestPlot` typography across `S09a`, `S15a`, and `Appendix I`; restructured `S15a` into a clean 3-tier left stack (Hero -> 85-claim Spam Table -> subordinated 91-claim Match strip) paired with the enlarged ForestPlot without dropping any comparator, CI, or limitation; re-exported all 5 deliverables, passed `typecheck`, `44/44` presentation tests, `QA_ALL=1` (`0` issues), isolated `%TEMP%` `file:///` offline check (`8/8` forward/reverse `S06`), `ruff`, `mypy` (`129` files), `pytest`, `validate_docs.py` (`1,319/1,319`), `tests/web/*.test.mjs` (`48/48`), `140/140` frozen hashes + `38/38` bundle manifest hashes (`4/4` `I2`/lexicon digests), and packaged `output/VietTrust-Final-Projection-Motion-Editorial-Review.zip`.

- Completed Final Editorial Art Direction, Projection Readability (`720p`), Contextual 3-Layer Presenter UX, Natural Spoken Transitions & Motion Mastery pass on top of `VietTrust-Final-Transition-Consistency-Review.zip` (`presentation/`; zero redesign, zero changes to Art Direction v0.2, Warm Light, Inter, KaTeX, `proj3d.ts`, `18` logical slides / `39` reveal states / `46` full navigation stops, `5` adaptive routes, `F01–F33`, `B01–B05`, frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or all 5 prior review ZIPs):
  - **Contextual 3-layer Presenter UX, natural spoken transitions & clicker safety (`src/lib/routeNav.ts`, `src/components/{PresenterConsole,Overlays}.tsx`, `src/App.tsx`, `src/styles/theme.css`, `src/data/slidesMeta.ts`, `tools/export-pptx.mjs`, `tests/route-nav.test.mjs`):** Added `extractStepSpokenScript(...)` & `stripStepMarkers(...)` so Layer A (`Lời thoại bước hiện tại`) displays strictly the active reveal step's script without raw `[Bước 1..N]` multi-step walls (`S06c`: `161 -> 41` words covering all 6 fusion blocks + `1.057d` + `135,67M vs 135,20M`; `S16a`: `109 -> 65` words; `S16b`: `109 -> 40` words), while preserving live SSOT numerical updates on `S06b`/`S10a`; separated Layer B (`Câu nối nói tự nhiên`, pure speakable Vietnamese with zero route IDs, slide numbers, `[CHUYỂN GIAO]`, or skipped-step promises across all `159` route stops, omitting redundant Layer B bridges on internal `subStep`s, `S17` Demo launch, `S18` Q&A, and Appendix returns) from Layer C (`Điều hướng & Tài liệu tra cứu`, exact route destination, handoff/rejoin/Backspace cues, collapsible full-slide script accordion, and technical reference); updated `VietTrust-Submission-Static.pptx` (`34` slides) to emit per-page Layer A/B/C notes with unified titles for `S12`/`S14`; fixed `.presenter-left` bottom clipping (`leftColumnOverflowPx: 0` even with the 3-row interactive explore strip open) and Presenter Console hardware-clicker `PageDown`/`PageUp`/`Escape` focus handling; rendered unified 6-stage `S12` when `5p`/`10p` visit `s12:2` as a single summary stop.
  - **`720p` projection readability (`18/46 -> 0/46` small labels), editorial curation & motion smoothness (`src/components/{MathTex,Charts}.tsx`, `src/slides/MainSlidesPart{1,2,3}.tsx`, `src/styles/theme.css`):** Raised global `.vt-table th`, `ForestPlot`, `ConfusionHeatmap`, `LearningCurveChart`, `S03b`, `S05a` (with widened clean center gutter), `S06a/b/c`, `S09b`, `S12a/b/c`, `S13a/c`, and `S15a` (`leftPad=304`, fixed double negative `"Giảm 9,15 pp"`) typography so `0/46` states render any non-subscript label below `11.2 px` physical at `1280x720`; curated `S11a` by removing the redundant chart-repeating middle card, widening the `−32,31 pp` chart, explicitly naming `F1 SPAM-1` / `F1 SPAM-2` (`3.963 mẫu Test & Đối chiếu`), and separating measured evidence from the untested RDRSegmenter/BPE hypothesis; hid `"Kéo xoay 3D"` readout on `S06b` unless exploration controls (`I`) are open; added GPU-composited column-wise pooling flow (`↓ cột d₁/d₂/d₃`) on `S06a`, solid training vs dashed deterministic `s_c` bus with explicit `r`/`d` bypass paths on `S06c`, and dual-path teal/orange bypass SVG on `S12b`; added bounded `KATEX_HTML_CACHE` (`trust: false`) in `MathTex.tsx` reducing `S06a -> S06b -> S06c` cold-mount `maxFrameMs` from `75.0 ms` to `48.6 ms` (`-35.2%`) while all 6 other measured sequences run at `max <= 14.0 ms`, `0` frames `> 25 ms`, `0` Long Tasks, `CLS = 0`.
  - **Dual context-isolated independent challenge, verification & delivery (`presentation/deliverables/*`, `presentation/README.md`, `output/VietTrust-Final-Editorial-Readability-Presenter-Mastery-Review.zip`):** Executed two context-isolated AI-proxy reviews (`Art Director/UX/Clicker` + `FIT-HCMUS ML Examiner/Reliability`) and closed all genuine findings (including `s07:0->1` screening chronology, `S11a` `F1` labels, route-aware consecutive bridges, `S06c` script depth, Presenter left-column overflow, clicker focus trap, `S12b` bypass connector, and `endtoend.py:228-231, 244-248` citation); verified `typecheck`, `43/43` presentation tests, full `QA_ALL=1` (`46` main states + `17` appendices + `5` viewports + `5/5` routes + offline `file:///` `0` external requests, `0` issues), `ruff`, `mypy` (`129` files), `pytest` (`1,083` passed), `validate_docs.py` (`1,319` passed), `tests/web/*.test.mjs` (`48/48` passed), `140/140` frozen hashes + `4/4` `I2` digests + `0`-byte protected diff, rebuilt all 5 deliverables, and packaged `output/VietTrust-Final-Editorial-Readability-Presenter-Mastery-Review.zip`.

- Completed Final Presentation Interaction Consistency pass on top of `VietTrust-Seamless-Control-Visual-Precision-Review.zip` (`presentation/`; zero changes to Art Direction v0.2, Warm Light, Inter, KaTeX, `proj3d.ts`, `46` full navigation stops, `5` routes, `F01–F33`, `B01–B05`, frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or prior review ZIPs):
  - **Live Presenter spoken cue consistency from one math SSOT (`src/lib/math.ts`, `src/lib/routeNav.ts`, `src/components/PresenterConsole.tsx`, `src/App.tsx`, `tests/{math,route-nav}.test.mjs`):** Consolidated `S06B_WINDOW_KEYS`, `S06B_QUERY_PRESETS`, `computeS06bAttention`, and `S10A_BOUNDARY_LOGITS` into `math.ts` and added `resolvePresenterSpokenCue(...)` in `routeNav.ts` shared by `PresenterConsole` and `SpeakerNotesDrawer`. Switching `S06b` queries (e.g., to `Nhắc Bảo hành`) or dragging the custom `T` slider on `S10a` dynamically updates Layer A spoken cues with exact live `r`, `s_k`, `α_k`, `d`, or `p_NO` values (eliminating stale Pin numbers `[+0,79; +0,53; +0,39]` when Audience displays `[+0,47; +0,55; +0,66]`), verified across all 4 queries, 3 sub-steps, reverse navigation, route switching, `R` replay, `Shift+R` reset, and dual-window sync.
  - **Route-aware Presenter transition cue consistency (`src/lib/routeNav.ts`, `src/components/PresenterConsole.tsx`, `src/components/Overlays.tsx`, `src/App.tsx`, `tools/{export-pptx,qa-presentation}.mjs`, `tests/route-nav.test.mjs`):** Added single pure helper `resolvePresenterTransitionCue(...)` in `routeNav.ts` (zero duplicate lookup tables) synchronizing the transition prompt in `PresenterConsole`, single-screen `SpeakerNotesDrawer`, and multi-part `VietTrust-Submission-Static.pptx` notes across all 6 navigation contexts (internal `subStep`, reveal `step` such as `S06b Ý 3/3 -> S06c` and `S16a -> S16b`, consecutive logical slide, route skips & handoffs on `5p`/`10p` such as `5p S09 -> S12` and `10p S06b -> S08`, off-route rejoins, and Appendix `Backspace` return). Rebuilt only the two affected deliverables (`VietTrust-Presentation-Offline.html` and `VietTrust-Submission-Static.pptx`; all 3 PDFs remain byte-identical) and verified `typecheck`, `43/43` presentation tests (including exhaustive 159-stop sweep across all 5 routes), `npm run qa` (`presenterTransitionCueConsistency: true`, `0` issues), real-browser 8-case transition audit + isolated `%TEMP%` `file:///` check, and `140/140` frozen hashes + `4/4` `I2` digests.
  - **Strict non-spoiling progressive disclosure on `S06a` and `S06b` (`src/slides/MainSlidesPart2.tsx`, `tools/qa-presentation.mjs`, `presentation/deliverables/*`):** Replaced dimmed ghost Stage 3 output on `S06a` Steps 1–2 with a locked-height full-contrast step guide (raw `a_i, s_i` on Step 1 -> `m_i = 0/1` masking on Step 2 -> column sums & `h_r = [+0,60; +0,40; +0,10]` revealed only on Step 3 and Static exports) and replaced dimmed `α_k` bars/values on `S06b` Step 1 with neutral dashed tracks and `–` placeholders (revealing `α_k` only on Step 2 and `d` only on Step 3 and Static exports). Rebuilt affected deliverables, verified `typecheck`, `42/42` presentation tests, `QA_ALL=1` (`0` issues), real-browser server + isolated `%TEMP%` `file:///` offline HTML + dual-window cue sync (`0` issues), `140/140` frozen hashes + `4/4` `I2` digests + `0`-byte protected diff, and packaged `output/VietTrust-Final-Interaction-Consistency-Review.zip`.

- Completed Seamless Presentation Control & Scientific Visual Precision pass on top of `VietTrust-World-Class-Presentation-Mastery-Review.zip` (`presentation/`, `outputs/defense-prep/`; zero redesign, zero changes to Art Direction v0.2, Warm Light, Inter, KaTeX, zero-dependency `proj3d.ts`, frozen ML artifacts, `F01–F33`, `B01–B05`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, baseline review ZIPs, or submitted `02-model-report.pdf`):
  - **Unified 3-level presentation navigation (`slidesMeta.ts`, `routeNav.ts`, `App.tsx`, `PresenterConsole.tsx`, `Overlays.tsx`, `tests/route-nav.test.mjs`):** Lifted all sequential internal visualization states (`S05a` 3 stages, `S06a` 3 stages, `S06b` 3 stages, `S10a` 2 stages) out of local component `useState` into a single canonical SSOT (`INTERNAL_STEP_SPECS` + 3-tuple `DeckPosition = { id, step, subStep }`, 46 canonical positions). `ArrowRight / Space / PageDown` now seamlessly steps through internal visualization stages -> reveal states -> logical slides along the active route (`5p: 12 / 290s`, `10p: 20 / 560s` landing on complete summaries; `15p: 38 / 820s`, `20p: 43 / 1,120s`, `Full: 46 / 1,285s` stepping through meaningful internal stages while preserving exact Huy/Minh `B05` totals and per-subStep spoken cues); `ArrowLeft / PageUp` reverses symmetrically; `Shift + ArrowRight / ArrowLeft` skips directly to next/previous logical slide; `R` replays current animation; `Shift + R` resets current slide, exploration state, and closes opt-in controls. Replaced `setTimeout(0)` sync flag with deterministic `senderId` + last-applied signature guard to eliminate cross-window echo races.
  - **Audience stage decluttering & Presenter-synced exploration (`PresenterConsole.tsx`, `Overlays.tsx`, `MainSlidesPart{1,2,3}.tsx`):** Removed default on-stage simulator button bars across `S05a`, `S06a`, `S06b` (previously 10 simultaneous buttons), `S08b`, `S10a`, and `S10b`, replacing them with clean editorial step indicators while preserving silent direct 3D mouse drag; moved interactive exploration controls (`S06b` 4 query presets & 3 camera angles, `S10a` custom `T` slider, `S08b`/`S10b` view toggles) into a private Presenter Console strip synced live to the Audience stage AND an explicit opt-in stage bar toggled via hotkey `I` or `Tương tác (I)` inside the `U` Control Dock.
  - **S06b visual contrast & deck-wide scientific/numerical precision (`MainSlidesPart{2,3}.tsx`, `AppendicesPart2.tsx`, `slidesMeta.ts`, `tests/{math,scientific-regression}.test.mjs`):** Eliminated `opacity: activeFocus >= 3 ? 1 : 0.38` on the `S06b` 3D panel and implemented 100%-opacity selective guided focus (Step 1: crisp axes, keys, query & similarity rays `s₁–s₃` with `d` hidden; Step 2: illuminated 3D simplex & proportional `α₁–α₃` halos with `d` hidden; Step 3: synthesized barycentric vector `d = Σ α_k w_k` on the convex hull, with callout box and `SvgMath` locked in rigid `<g>` transforms); labeled all 3 axes explicitly as synthetic illustrative coordinates (`e₁ (giả lập: Pin)`, `e₂ (giả lập: Chống ồn)`, `e₃ (giả lập: Bảo hành)`, contrasting M5's real 256-dim latent space and stating weights are not causal explanations); standardized all 4 `S06b` query presets to exact 1-decimal inputs (`[1.2, 0.3, 0.1]`, `[0.3, 1.2, 0.1]`, `[0.2, 0.3, 1.0]`, `[1.0, 1.0, 0.1]`) displayed in full precision across HTML, interactive states, SVG 3D, Static PDF, PPTX, and speaker notes (zero recomputation discrepancy, all 4 queries summing to displayed `1,00`); unified `S10a` and `Appendix K` to exact `EV` M4 Dev temperature `T = 1,212031`.
  - **Verification, documentation & review package (`presentation/deliverables/*`, `presentation/README.md`, `outputs/defense-prep/*`, `docs/{submission_checklist,ROADMAP}.md`, `README.md`, `output/VietTrust-Seamless-Control-Visual-Precision-Review.zip`):** Verified `typecheck`, `41/41` presentation tests, full `QA_ALL=1` (`46` main states + `17` appendices + `5` viewports + all `5` routes `12/20/38/43/46` forward/reverse/sync, `0` issues), dedicated real-browser verification on both `tools/serve-offline.mjs` (`OPEN-PRESENTATION.cmd`) and isolated `%TEMP%` `file:///` `VietTrust-Presentation-Offline.html` (`0` issues, `0` external requests, continuous keyboard-only `.webm` recording of all 7 `S06` states, live 2-window Presenter->Audience explore sync, exact 4-query DOM check, `1280x720` & `1920x1080` visual inspection, Static PDF `34p` `28,897` chars & Static PPTX `34s` precision audit), `140/140` frozen hashes + `4/4` `I2` digests + `0`-byte protected diff, rebuilt all 5 deliverables, and packaged `output/VietTrust-Seamless-Control-Visual-Precision-Review.zip`.

- Completed World-Class Academic Presentation Mastery & Independent Quality Optimization cycle (Phases A–H) on top of the `VietTrust-Final-Mathematical-Delivery-Closure-Review.zip` baseline (`presentation/`, `outputs/defense-prep/`; zero modifications to Art Direction v0.2 identity, frozen ML artifacts, `F01–F33`, `B01–B05`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, baseline review ZIP, or submitted `02-model-report.pdf`):
  - **Phase C competing visual exploration & True 3D vs 2D/2.5D scientific decision (`src/lib/proj3d.ts`, `src/slides/MainSlidesPart2.tsx`, `tests/math.test.mjs`):** Built and compared actual `1920x1080` prototypes for `S06a` (3D tensor vs clean 2D full-stage matrix -> selected 2D matrix because a single review has 2 real axes `token x hidden`, avoiding spurious 3rd-axis decoration) and `S06b` (True 3D interactive orthogonal semantic attention space $\mathbb{R}^3$ via zero-dependency perspective projection `proj3d.ts` vs 2D hull -> selected True 3D with 4 formula-computed query presets, `<pad>` strictly masked at `-\infty / \alpha_4 = 0,00`, interactive pointer drag orbit + `3D chuẩn` / `Nhìn đỉnh` / `Góc bên` presets, and static 3D fallback); upgraded layout architecture across `S02–S17` (`S02a`, `S03a`, `S04a/b`, `S05a/b/c`, `S06a/b/c`, `S07a/c`, `S08a/b`, `S09a/b`, `S10b`, `S11a/b`, `S12a/b/c`, `S13a`, `S14a/b/c`, `S15a/b`, `S16a/b`, `S17`).
  - **Phase G independent 4-proxy challenge & Phase H convergence remediation (`MainSlidesPart{1,2,3}.tsx`, `AppendicesPart{1,2}.tsx`, `Charts.tsx`, `App.tsx`, `PresenterConsole.tsx`, `Overlays.tsx`, `slidesMeta.ts`, `defenseQa.ts`, `tools/{serve-offline,qa-presentation}.mjs`, `tests/scientific-regression.test.mjs`):** Executed four context-isolated AI-proxy audits (`Reviewer A` blind first-time audience, `Reviewer B` scientific/code expert, `Reviewer C` blind visual designer, `Reviewer D` reliability & integrity auditor) and closed all actionable Major and Minor findings:
    - *Scientific & citation accuracy (`Reviewer B`):* Corrected `S06b` projected keys `W` label (`chiếu huấn luyện từ cache 768d đóng băng` per `neural.py:125`) and explicit `-\infty` padding mask in formula + full 4-element `\boldsymbol{\alpha}`; corrected `S07a` & `qa-12` to exact `7/9` M4 / `6/9` M5 optimal at Epoch 2 (`median = 2`) without circular overfitting phrasing; corrected `S15a` & `qa-31` `+2,16 pp` Paired Precision to micro-pooled `64/76 - 64/78` over 29 shared products (`endtoend.py:176-183`); separated measured E05 diacritic-removal shifts (`SPAM-1 -> 0%`, `SPAM-2 -> 13,3%`, `219 NO-SPAM -> SPAM-3`) from tokenizer hypothesis on `S11a` & `qa-14`; added strict `>` on `S07c`, `z_logit` disambiguation on `S06c`, `a_i/s_i` legend on `S06a`, service MatchGate bypass on `S12b`, `73,6%` on `AppC`, `J > K >= 2` on `AppF`, `~2 pp` on `AppH`, `80 -> 66,55` on `AppN`, separated `R03/R04/R05` on `AppP`/`qa-25`, and added `Vaswani et al. (2017)`, `Cohen (1960)`, and `Kim Thi-Thanh Nguyen et al. (2021)` to `AppQ`.
    - *Visual craftsmanship & first-time audience alignment (`Reviewers A & C`):* Eliminated all 3D label collisions across all 6 `S06b` query/camera views; eliminated vertical layout shift across `S14` steps `0 -> 1 -> 2` (top-anchored object constancy); centered `S12a` 4-branch Bezier curves and balanced `S12b/c` content boxes; routed `S15b` Sankey pills clear of crossing ribbons; upgraded `ConfusionHeatmap` contrast threshold (`frac > 0.36`), `ForestPlot` vector legend & Unicode minus signs, `S13a` inactive tile contrast, `S10b/S16a` KPI descender clearance, and `S03a` `q` label; aligned `S09`, `S11`, `S15`, and `S16` spoken delivery scripts with slide claims.
    - *Adaptive delivery, runtime & test reliability (`Reviewer D`):* Added per-stop `spokenCue` (`<= 142` wpm) across all 11 skipped-step stops of default `15m` (plus `20m` skipped stops) so Presenter Console and `SpeakerNotesDrawer` never show skipped step scripts; fixed vacuous `Slide12PipelineOverview` regression selector to `Slide12ApplicationPipeline` + 5 new Reviewer B regression locks (`40/40` tests); fixed React Rules of Hooks order, `hashchange` route state sync, route-aware `1-9` keys, `Shift+Arrow` in Presenter Console, `.ttf` MIME in `serve-offline.mjs`, and `qa-presentation.mjs` `s04` check.
  - **Verification, deliverables & review package (`presentation/deliverables/*`, `outputs/defense-prep/*`, `presentation/README.md`, `docs/{submission_checklist,ROADMAP}.md`, `README.md`, `output/VietTrust-World-Class-Presentation-Mastery-Review.zip`):** Verified `typecheck`, `40/40` presentation tests, full `QA_ALL=1` (`0` issues, `165` Static PDF KaTeX nodes, `0` `.katex-error`, `28.727` `PyMuPDF` chars across `34` pages), isolated `%TEMP%` `file:///` offline HTML (`0` external requests, `Inter` + `KaTeX_Main`/`KaTeX_Math` loaded, interactive 3D orbit offline, `32/32` `15p` stops + `39/39` `Full` stops), `5` viewports (`1920x1080`..`1280x720` + `1440x900` 16:10, `0` overflow), `6` continuous `.webm` recordings + `21` filmstrip frames, `140/140` frozen hashes + `4/4` `I2` digests + `0`-byte protected diff + intact baseline ZIP, synced all defense-prep guides from SSOT, rebuilt all 5 deliverables, and assembled `output/VietTrust-World-Class-Presentation-Mastery-Review.zip` (human audience comprehension, `W03` timed rehearsal, physical projector check, and `R07` backup demo video honestly remain `NOT VERIFIED`).

- Completed Final Mathematical & Delivery Quality Closure pass on top of the `VietTrust-Final-Delivery-Craftsmanship-Review.zip` baseline (`presentation/`, `outputs/defense-prep/`; zero redesign, zero changes to Art Direction v0.2, route stops, frozen ML artifacts, `F01–F33`, `B01–B05`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, or `release-3` runtime):
  - **Mandatory scientific correction (`S07c`, `MainSlidesPart2.tsx`, `defenseQa.ts`, `outputs/defense-prep/03-knowledge-map.md`, `tests/scientific-regression.test.mjs`):** Removed the unsupported sharpness inference (`"tái cân bằng làm giảm độ sắc nét xác suất trên PhoBERT"`) from `S07c` and aligned `qa-09` and `03-knowledge-map.md` strictly with measured `loss_study.json` metrics (`L1` and `L2` have lower Macro-F1 and higher NLL than `L0` under `cv3_row`, seed 42); added regression locks banning `"độ sắc nét xác suất"` across slides, notes, and appendices.
  - **Adaptive documentation arithmetic consistency (`slidesMeta.ts`, `presentation/README.md`, `outputs/defense-prep/01-storyboard-scripts-and-adaptive-delivery.md`, `tests/route-nav.test.mjs`):** Derived `reserveSec = budgetSec - plannedAcademicSec` in `buildAdaptivePath(...)` without altering any route stops and separated `planned academic duration` (`Huy + Minh`: `290 / 560 / 820 / 1.120 / 1.285 s`), `reference total budget` (`planned + reserve`: `300 / 600 / 900 / 1.200 s` / `Free`), and separate `Live Demo` across SSOT strings, Presenter Console tooltips, `presentation/README.md`, and synced defense-prep guides, eliminating conflated equations (`290s = 165s + 125s + 10s`, etc.) with automated regression locks.
  - **Targeted `1280x720` mathematical readability (`MainSlidesPart{2,3}.tsx`, `presentation/deliverables/*`):** Upgraded primary display fractions to `\dfrac` inside clean editorial math boxes on `S06a` (`Masked Mean Pooling`, `21 px`), `S06b` (`Scaled Dot-Product Attention`, `20 px`), `S07c` (`NLL`, `19,5 px`), `S10a` (`Temperature Scaling`, `21,5 px`), and `S13a` (matched 2-line `Softmax + argmax` `21 px` vs `Sigmoid + threshold` `20 px`), plus contrast/sizing refinements on `S06c` (`|\mathbf{r}-\mathbf{d}|`, `\mathbf{r}\odot\mathbf{d}`, `256+...+1=1057`, classifier head); verified via `typecheck`, `38/38` presentation tests, `QA_ALL=1` (`0` issues, `0` `.katex-error`, `169` Static PDF KaTeX nodes), isolated `%TEMP%` offline HTML (`1280x720` math/font audit + all `5` routes `12/20/32/36/39` stops, `0` external requests), direct `1280x720` Before/After & rasterized Static PDF inspection, `34/34` `F33` audit (`27,447` `PyMuPDF` chars), `140/140` frozen hashes + `4/4` `I2` digests + `0`-byte protected diff, rebuilt all 5 deliverables, and packaged `output/VietTrust-Final-Mathematical-Delivery-Closure-Review.zip` (retiring 10 superseded presentation review archives in `output/`).

- Completed Final Delivery Consistency, Micro-Editorial Craftsmanship & Mandatory Mathematical Typography / LaTeX Standardization pass on top of the `VietTrust-Final-Excellence-Review.zip` baseline (`presentation/`, `outputs/defense-prep/`; zero modifications to Art Direction v0.2, frozen ML artifacts, `F01–F33`, `B01–B03`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **Adaptive delivery consistency (`B04`, `B05`, `src/data/slidesMeta.ts`, `src/slides/MainSlidesPart2.tsx`, `tests/route-nav.test.mjs`, `outputs/defense-prep/*`, `presentation/README.md`):** Closed **B04** so the concise `5p` overview defines `M4` (review-only, Hướng A) vs `M5` (+ product description & category context, Hướng B) serving RQ1 at `S03b` before `S08a` results and reinforces both meanings directly on `S08a` bar labels (`M4 Chỉ đọc đánh giá (chọn)`, `M5 + Ngữ cảnh SP`) without adding slides or leaking premature shorthands onto `S01–S05`; closed **B05** via `buildAdaptivePath(...)` deriving `plannedAcademicSec` directly from `stops` so stop sums, totals, and Huy/Minh splits reconcile identically across all 5 routes (`5p: 290s = 165+125`, `10p: 560s = 310+250`, `15p: 820s = 440+380`, `20p: 1,120s = 610+510`, `Full: 1,285s = 695+590`) and synced all defense-prep guides.
  - **Mandatory Mathematical Typography & LaTeX Standardization (`Gate G25`, `src/components/MathTex.tsx`, `src/styles/theme.css`, `src/slides/MainSlidesPart{1,2,3}.tsx`, `src/slides/AppendicesPart{1,2}.tsx`, `src/components/Charts.tsx`, `tests/scientific-regression.test.mjs`, `tools/qa-presentation.mjs`):** Extended existing self-hosted KaTeX (`MathTex`) with SVG `<foreignObject>` helper `SvgMath` (zero MathJax, zero new dependencies, zero external CDN requests) and enforced `text-transform: none; letter-spacing: 0` across `.vt-math-*`; standardized bold vector/matrix notation, upright operators, true AMS indicator `\mathbb{I}[p_j \ge \tau]`, and Vietnamese decimal commas `{,}` across all main slides (`S03a`, `S05b/c`, `S06a/b/c`, `S07a/c`, `S08a`, `S09a/b`, `S10a/b`, `S11a/b`, `S12`, `S13a/c`, `S14`, `S15a/b`, `S16a`), `ForestPlot` (`\Delta = 0`), and Technical Appendices `A–Q` (including unifying `Appendix E` pooling/occlusion notation, fixing `0,5` on `Appendix F` and `\alpha = 0,05` on `Appendix J`, and adding exact `\operatorname{ECE}_{15}` on `Appendix K`).
  - **Optional micro-editorial polish, verification & packaging (`presentation/deliverables/*`, `docs/{submission_checklist,ROADMAP}.md`, `README.md`, `output/VietTrust-Final-Delivery-Craftsmanship-Review.zip`):** Streamlined `S06a` tensor summary card, enlarged `S06b` convex-hull caption, removed verbatim chart-number repetition on `S07c` right panel, tightened `S15a` hero-to-table hierarchy, and elevated contrast on `S16a` RQ1 conclusion card (reducing Static PDF density from `27,673` to `27,373` `PyMuPDF` chars, `−1.08%`); verified `typecheck`, `38/38` presentation tests, `QA_ALL=1` (`39` states + `17` appendices + `34` static pages + `5` viewports + `5/5` routes + `B01`/`B02` + `0` `.katex-error` + `0` clipped `SvgMath` + `0` raw LaTeX tokens + `164` Static PDF KaTeX nodes), isolated `%TEMP%` offline HTML (`39/39` states, `0` external requests, `Inter` + `KaTeX_Main`/`KaTeX_Math`/`KaTeX_AMS` loaded, `B01`/`B02` PASS), `6` continuous `.webm` recordings, `34/34` F33 Static PDF audit, frozen integrity (`140/140` file hashes / `138` unique paths, `4/4` I2 digests, `0`-byte protected diff), full repo verification, and assembled `output/VietTrust-Final-Delivery-Craftsmanship-Review.zip`.

- Completed Final Excellence pass for adaptive delivery (`B02–B03`), scientific precision (`F29–F33`), and visual craftsmanship on top of the VietTrust `v0.2` Modern Academic Editorial deck (`presentation/`, `outputs/defense-prep/`; zero modifications to frozen ML artifacts, `F01–F28`, `B01`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **Route-aware adaptive navigation & state-level depth (`B02`, `B03`, `src/lib/routeNav.ts`, `src/App.tsx`, `src/components/PresenterConsole.tsx`, `src/data/slidesMeta.ts`, `tests/route-nav.test.mjs`):** Implemented deterministic route-aware navigation synced via `BroadcastChannel` / `localStorage` / `postMessage` so `Next`/`Prev`, `Next Preview`, reverse navigation, off-route manual detours (`Ngoài lộ trình` + `← Về lộ trình`), and non-jumping route switches obey the selected route across Presenter and Audience; replaced the crammed slide-only `5p` profile (~26 states / 11.5s) with 5 strictly increasing state-level depth routes (`5p: 12`, `10p: 20`, `15p: 32`, `20p: 36`, `Full: 39` stops) with tailored `5p`/`10p` scripts, preserving Huy `S01–S09`, Minh `S10–S17` + Live Demo, and standalone `S18` strictly after `S17`; verified exact B02 repro (`5p -> S06 -> 3x Next -> S08:0`) and all 5 routes forward/reverse/sync in live Chromium (`QA_ALL=1`) and isolated `%TEMP%` offline HTML.
  - **Scientific precision closures (`F29–F33`, `MainSlidesPart{1,2,3}.tsx`, `defenseQa.ts`, `outputs/defense-prep/{README,01-*,03-*}.md`, `tests/scientific-regression.test.mjs`):** Fixed **F29** (`S07c`: exact `NLL = -(1/N) sum log p_theta(y_i | x_i)` and exact L1/L2 comparison vs L0), **F30** (`S13a` & `qa-16`: separated Softmax + `argmax` from Sigmoid score + `τ = 0,50` threshold), **F31** (`S06b` & `qa-11`: exact general convex-hull theorem cleanly separated from the concrete worked example), **F32** (`S05a`, `slidesMeta.ts`, `03-knowledge-map.md`: distinguished product-group / shared-description overlap and shortcut risk from proven label leakage), and **F33** (programmatic `34/34` Static PDF mapping audit confirming `p28 = S14 unified`, `p29 = S15a`, `p30 = S15b`, `p34 = S18` and correcting `MOTION_VERIFICATION.md` & `01-storyboard-scripts-and-adaptive-delivery.md`).
  - **Visual craftsmanship, Pure Vector 2.5D flagship sequence & packaging (`MainSlidesPart{2,3}.tsx`, `presentation/deliverables/*`, `presentation/README.md`, `docs/{submission_checklist,ROADMAP}.md`, `README.md`, `output/VietTrust-Final-Excellence-Review.zip`):** Elevated `S06a` (full-width 2.5D isometric tensor hero, removed competing top pipeline and `135,20M`), `S06b` (enlarged flows + 2D convex hull + sequential focus toggle), `S06c` (enlarged 2.5D 6-block `1.057`-dim fusion prisms), `S07a` (`LearningCurveChart` hero without competing 4-box strip), `S09a` (enlarged `920px` ForestPlot & focused CI), `S12` (compact 6-stage locator rail + enlarged `1380x390` dedicated stage visuals per step while keeping unified 6-stage static page `p24`), `S15a` (streamlined 4-column table + enlarged `810px` ForestPlot), and `S16a/b` (generous whitespace, removed redundant Appendix Q footer), reducing Static PDF text density from `27,673` to `27,012` `PyMuPDF` chars (`−2.39%`); passed `typecheck`, `35/35` presentation tests, full `QA_ALL=1` (`0` issues), isolated `%TEMP%` offline HTML (`39/39` states, `0` external requests, `B01`/`B02` PASS), `6` continuous `.webm` recordings, frozen integrity (`140/140` file hashes / `138` unique paths, `4/4` I2 digests, `0`-byte protected diff), full repo checks, and assembled `output/VietTrust-Final-Excellence-Review.zip`.

- Completed Ultimate Academic Presentation Excellence independent audit, adaptive upgrade, dual-perspective independent AI-proxy review (`Reviewer A` blind first-time audience + `Reviewer B` scientific/code auditor), remediation, and final packaging on top of the `v0.2` Modern Academic Editorial deck (`presentation/`, `outputs/defense-prep/`; zero modifications to frozen ML artifacts, `F01–F28`, `B01`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **Context correction & single-canonical adaptive architecture (`slidesMeta.ts`, `release3.ts`, `PresenterConsole.tsx`, `Overlays.tsx`, `presentation/README.md`, `outputs/defense-prep/*`):** Verified from `docs/course/{course_requirements,ml-data,ml-model}.pdf` that no official defense date (`03/01/2027`) or fixed duration (`15m + 5m`) is mandated by the course; implemented one canonical adaptive deck (`18` main slides / `39` interactive states / `34` static pages / `17` appendices `A–Q`) with `core` vs `extended` tier metadata, 5 reference delivery paths (`5p / 10p / 15p / 20p / Full`) selectable privately inside the Presenter Console, 3 flexible Live Demo paths (`2–3p / 5p / 7p+`, Minh owns Live Demo), and preserved single-handoff team assignment (Huy `S01–S09`, Minh `S10–S17` + Live Demo, standalone `S18` Thank You & Q&A); synced all canonical defense-prep documents in `outputs/defense-prep/` (`README.md`, `01-storyboard-scripts-and-adaptive-delivery.md`, `02-live-demo-plan-and-r07.md`, `03-knowledge-map.md`, `04-qa-bank-and-rehearsal.md`).
  - **2D/2.5D scientific visualization, purposeful motion & scientific corrections (`MainSlidesPart{1,2,3}.tsx`, `AppendicesPart{1,2}.tsx`, `Charts.tsx`, `theme.css`, `defenseQa.ts`, `tests/scientific-regression.test.mjs`):** Upgraded `S05a` (interactive object-constancy Row CV vs Group CV morph + cross-product leak bridge `#2 SP A2 -> #3 SP A1`), `S06a` (2.5D isometric tensor slabs + 3-stage interactive scrubber), `S06b` (3-query Softmax Attention + synchronized Bezier flows + live 2D convex hull proving `d = W^T alpha` strictly inside hull `W1–W3` with clean non-overlapping legend and `w_k` / `dim = 2` notation), `S06c` (explicit `|r−d|` / `r⊙d` derivation, `Vector đánh giá (khởi tạo mới)` matching `neural.py`, `s_c` copy feature disambiguation, and 2.5D 1057-dim schematic), `S07a/c` (4-stage training loop + NLL loss bar strip correcting `NLL tăng = xác suất lệch khỏi P(y|x) thực nghiệm`), `S09a` (expanded OOF + explicit seed-42 LR holdout & shuffled control), `S10a` (live reactive right-column routing synced to `curRes.probs[0]`), `S11b` (1-line Anchor definition), `S12` (Static PDF `Nguyên tắc xuyên suốt:` footer), `S13` split into 3 pedagogical steps (`S13a` Softmax vs `10×3` Sigmoid grid; `S13b` measured domain-shift vs unverified vocabulary hypothesis + accurate `STORAGE = 0%` in-domain `n = 34`; `S13c` explicit `Giảm bằng chứng sai SP` & `23 / 89 ca tráo`), `S15a/b` (enlarged 720p-crisp ForestPlot, `85`/`91` `gộp 30 SP` vs `TB 29 SP`, white-halo Sankey labels), `S16a` (clean pre-Test 3-seed gate vs Train Group CV 2-seed bootstrap chronology), and `Appendix D/G/K/L/O` (`maxY = 0.7` enclosing M5 Ep 1 `0.6363`, neutral `0,00 pp` styling, teal positive `+0,17 pp`, unified `S10a`/App K preset, `ML_SPEC §7.3`).
  - **Verification, frozen integrity & final review package (`presentation/deliverables/*`, `docs/{PROJECT_STATUS,submission_checklist,ROADMAP}.md`, `README.md`, `output/VietTrust-Ultimate-Presentation-Excellence-Review.zip`):** Independently reconciled `reproducibility/freeze.md` (`140/140` file-hash entries = `138` unique file paths [`67` tracked table rows / `65` unique files + `72` private G4 files + `1` bulleted `event_receipt.json`], `bad = 0`, plus `4/4` private `I2` weight digest occurrences across `3` unique `.safetensors` files outside the 140 count, and `0`-byte protected diff vs `HEAD`); verified `typecheck`, `29/29` presentation tests, full `QA_ALL=1` (`39` states + `17` appendices + `34` static pages + `5` viewports + `30` `720p` renders + `B01`, `0` issues), isolated `%TEMP%` offline HTML (`39/39` states, `0` overflow, `0` external requests, `0` console errors, `Inter` loaded, interactive math & `B01` PASS), `6` continuous `.webm` motion recordings + mid-transition frames, `validate_docs.py`, `tests/web/*.test.mjs`, `ruff`, `mypy`, and rebuilt all 5 deliverables (`Static.pdf` 34p / `27,673` `PyMuPDF` chars, `Static.pptx` 34s + 34 notes, `Appendix-A-Q.pdf` 17p, `Complete.pdf` 51p, `Offline.html`) plus `output/VietTrust-Ultimate-Presentation-Excellence-Review.zip`.

- Completed Final Scientific Visualization Sign-Off pass on top of the approved VietTrust `v0.2` Content Diet & Scientific Visual Teaching deck (`presentation/`; zero changes to Art Direction, palette, font, storyboard, timing budget, frozen ML artifacts, `F01–F22`, `B01`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **Mandatory scientific corrections (`F23–F28`, `MainSlidesPart{1,2,3}.tsx`, `AppendicesPart1.tsx`, `slidesMeta.ts`, `defenseQa.ts`, `tests/scientific-regression.test.mjs`):** Fixed **F23** (`S06a` toy `5 × 3` Masked Mean Pooling output relabeled `Vector 1 × 3 (minh họa)` while keeping real `768` on the M4 architecture diagram; `S06b` explicitly labels `Vector d ∈ ℝ² (minh họa; thực tế ℝ²⁵⁶)`); fixed **F24** (`S05b` & `Appendix H` changed to `"Vì sao chọn Macro-F1 làm thước đo chính?"`); fixed **F25** (`S05c` separated official ViSpamReviews Test `3.963` rows from the separate 30-product `VietTrust-Eval` E2E evaluation without premature model IDs); fixed **F26** (`S07c` headline changed to `"Vì sao giữ Cross-Entropy chuẩn?"` matching the `Macro-F1` + `NLL` `DeltaDotPlot`); fixed **F27** (`S09a` & `S16a` clarified `1.637` product groups belong to `Train Group CV`, unseen in the corresponding training fold rather than an external dataset); fixed **F28** (removed statistical-independence phrasing across `S13a`, `Appendix A`, notes, and `qa-16`, describing exact `30 đầu ra Sigmoid` sharing the PhoBERT representation with `BCEWithLogitsLoss` and `p ≥ τ = 0,50`).
  - **Targeted scientific visualization polish & frozen integrity reconciliation (`theme.css`, `MainSlidesPart{2,3}.tsx`, `presentation/deliverables/*`, `presentation/README.md`, `docs/{submission_checklist,ROADMAP}.md`):** Added sequential 4-step transformation strip and `340–430 ms` masking/arrival CSS motion on `S06a`, row-centered live proportional SVG weighted-sum flows on `S06b` (`strokeWidth` & `strokeOpacity` synchronized with `alpha_k`, `<pad>` blocked at `× 0`), and proportional Softmax vs `30`-Sigmoid threshold (`τ = 0,50`) visual contrast on `S13a` (retaining `S12` unchanged); reconciled frozen hash counts (`139/139` markdown table rows = `67` tracked [`65` unique files] + `72` private G4 + `1/1` bulleted `artifacts/predictions/test_event/event_receipt.json` on line 130 = `140/140` verified disk files, `bad = 0`, `reproducibility/freeze.md` untouched); verified `typecheck`, `28/28` presentation tests, full `QA_ALL=1` (`38` states + `17` appendices + `33` static pages + `5` viewports + `27` `720p` renders + `B01`, `0` issues), isolated `%TEMP%` offline HTML (`38/38` states, `0` external requests, `B01` offline PASS), Static PDF text density (`25,349` `PyMuPDF` chars, `−34.9%` vs pre-diet `38,951`), direct Before/After `1080p`/`720p`/Static-PDF visual inspection, re-exported all 5 deliverables, and packaged `output/VietTrust-Final-SignOff-Evidence.zip`.

- Completed Final Content Diet & Scientific Visual Teaching pass on top of the VietTrust `v0.2` Modern Academic Editorial presentation (`presentation/`; zero changes to Art Direction, frozen ML artifacts, `F01–F14`, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `67/67` tracked freeze SHA-256 hashes, `72/72` private G4 files, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **Audience content diet & state-specific headlines (`slidesMeta.ts`, `App.tsx`, `theme.css`, `MainSlidesPart{1,2,3}.tsx`):** Reduced Static PDF text density by **−36.3%** across all 33 pages (`38,951 -> 24,824` chars via `PyMuPDF / fitz`, `−36.4%` non-whitespace, with overloaded states `S09b`, `S07b`, `S04b`, `S03b`, `S16b`, `S05c` cut by `45%–55%`) by adding per-reveal `stepTitles`, removing repeated multi-step subtitles and summary footers, and retaining only required short academic attribution plus `Appendix Q`; preserved all `F01–F14` and `B01` fixes and `13m40s` (`820s`: Huy `440s` + Minh `380s`) + `5m` Minh Live Demo + `S18` Q&A structure (`38` interactive reveal states).
  - **Formula-computed scientific teaching visuals & mandatory remediation `F15–F22` (`lib/math.ts`, `tests/math.test.mjs`, `tests/scientific-regression.test.mjs`, `AppendicesPart2.tsx`):** Added `computeMaskedMeanPooling` and `computeScaledDotAttention` (exact parity with `src/reviewtrust/models/neural.py`) powering live numerical `[5 x 3]` Masked Mean Pooling (`S06a`) and interactive Softmax Attention (`S06b`, proving `d = sum alpha_k d_k != argmax` and `-Infinity` padding mask); rebuilt `S02` with four `5-star` reviews first and fixed **F15** (`93,3%` Train `13.322 / 14.284` in both HTML and static PDF); trimmed `S04a` to the two main training corpora; rebuilt `S05a` with object-constant `#1..#6` reviews labeled `1 fold trong 3-fold CV` and fixed **F16** (removed `"chống lệch lớp"`); added explicit **F17** not-to-scale schematic labeling on `S06c`; enlarged `LearningCurveChart` on `S07a`, fixed **F18** (`"xuất hiện dấu hiệu overfitting"`), and dropped redundant tables on `S07c`; enlarged Group CV `+0,30 pp` & `95% CI` on `S09a` and fixed **F19** (distinguishing both seed set and aggregation method on `S09a` & `Appendix I`); fixed **F20** (`S11a` tokenizer explanation framed strictly as hypothesis without ablation); converted `S12` to guided per-step spotlight; built concrete Softmax vs 30 Sigmoid contrast on `S13a` and moved `90,43%` evidence span hit rate (`312/345` Eval Primary / `5.013/5.249` UIT Test) cleanly to `Appendix L` (**F21**); rebuilt `S14` as true 3-step `0 -> 1 -> 2` sequential accumulation without revealing answers early; and fixed **F22** on `S16a` (distinguishing Recall unchanged vs unfiltered `75,29%` and `+10,12 pp` vs random on spam reference).
  - **Verification & packaging (`tools/qa-presentation.mjs`, `presentation/deliverables/*`, `presentation/README.md`, `docs/{submission_checklist,ROADMAP}.md`):** Verified `typecheck`, `27/27` presentation tests, full `QA_ALL=1` (`38` main states + `17` appendices `A–Q` + `33` static pages + `5` viewports + `27` `1280x720` readability captures + `B01`, `0` issues), isolated `%TEMP%` `file:///` offline check (`38/38` states, `0` external requests, `0` console errors, `B01` offline PASS), direct visual audit of `1080p`/`720p` renders, multi-frame runtime motion GIFs/strips, re-exported all 5 deliverables, and assembled `output/VietTrust-Content-Diet-Scientific-Teaching-Review.zip`.

- Completed Definitive Scientific Communication, Pedagogical Storyboard & Presentation Redesign on top of the approved VietTrust `v0.2` Modern Academic Editorial visual system (`presentation/`; zero modifications to frozen ML artifacts, `F01–F14` scientific findings, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `67/67` tracked freeze SHA-256 hashes, `72/72` private G4 files, `release-3` runtime, or submitted `02-model-report.pdf`):
  - **First-time-audience pedagogical storyboard & zero repository leakage (`slidesMeta.ts`, `defenseQa.ts`, `MainSlidesPart{1,2,3}.tsx`, `AppendicesPart2.tsx`):** Rebuilt the 18-slide (`37` reveal states, `33` static pages) learning progression (`Problem via examples -> Supervised ML formulation & plain-language RQ1 -> Datasets & 49.8:1 / 99.3% challenges -> Row CV vs Product-Group CV, Macro-F1 & sealed protocol -> Neural M4->M5 architectures -> Overfitting learning curve, screening & loss study -> ReviewGuard Test & 4x4 error analysis -> Central RQ1 & pre-Test selection -> Temperature Scaling simulation & Test reliability -> Noise robustness & descriptive Live 2026 -> 6-stage Application pipeline -> Multi-label I2 & MatchGate -> Synthetic worked example -> 30-product impact & 33-error Sankey -> Conclusion -> Minimal Demo transition -> Standalone Q&A`), eliminating all internal `.json` filenames, repo paths, spec citations, gate/decision IDs, and premature model shorthands (`M4/M5/M2w/I2/R1`) before prerequisites; added `Appendix Q` (`Tài liệu tham khảo học thuật`, verified against `docs/reports/model_report/references.bib` with corrected surname `Kim Nguyen et al. (2021)`); rebalanced speaker split with one handoff after `S09` (Huy `S01–S09` `440s` / Minh `S10–S17` `380s` + Minh's separate 5-min Live Demo + `S18` Q&A = `820s = 13m40s`, `1,760` spoken words, `128.8` wpm average, `106.8–138.9` wpm per slide, leaving `80s` reserve inside `15m00s`).
  - **Teaching-oriented 2D/2.5D scientific visualization, motion & Bug B01 fix (`Charts.tsx`, `theme.css`, `App.tsx`, `Overlays.tsx`, `PresenterConsole.tsx`, `tools/{export-pdf,export-pptx,qa-presentation}.mjs`, `tests/scientific-regression.test.mjs`):** Added side-by-side Row CV vs Product-Group CV diagram (`S05a`), 2.5D isometric tensor walkthrough & Object-Constancy `M4 -> M5` attention/fusion visuals verified against `src/reviewtrust/models/neural.py` (`S06a/b/c`), shaded Overfitting Region on balanced Ep 1–4 `LearningCurveChart` (`S07a`, aligned `0,327` / `0,163`), Multi-class vs Multi-label contrast strip (`S13a`), opacity-only `.svg-stagger-*` and normalized `pathLength="1"` `.vt-path-draw` motion primitives honoring `prefers-reduced-motion`; fixed Bug **B01** so pressing `Alt+Shift+P` while `LiveDemoModal` (`L`), `DefenseNavigatorModal` (`V`), or `NotesDrawer` (`N`) is open immediately closes all private overlays and restores `audience-strict`.
  - **Independent dual-pass review & remediation (`Reviewer A` blind first-time audience proxy answering 14 questions + `Reviewer B` scientific/code auditor):** Resolved all 7 Major and 11 Minor scientific findings plus Critical/Major comprehension findings (`Softmax(z / T)` notation, accurate M5 gradient & `1:1` `α` bar scale, strictly 0-anchored `S04a` imbalance bars & consistent dataset legend, MatchGate `display_only` & fixed-template `Tính năng (Tiêu cực)` alignment on `S14`, unrounded `-8,35 pp` I2 Precision, exact M4 Recall `96,05% -> 95,88%` in S11 notes, neutral non-causal `Macro-F1 (%)` chart labels & structural `SPAM-1 = 0` / Tiki `63,66%` note on `S11b`, 2-seed vs 3-seed reconciliation on `S09`, compact Router rules on `S12`, and Appendix J `<= 0` bootstrap formula); verified `typecheck`, `24/24` tests, full `QA_ALL=1` (`37` main states + `17` appendices `A–Q` + `33` static pages + `5` viewports + `22` `1280x720` readability renders + B01 regressions, `0` issues), isolated `%TEMP%` `file:///` offline HTML check (`0` external requests, `0` console errors), rebuilt all 5 deliverables (`Offline.html`, `Static.pdf` 33p, `Static.pptx` 33s, `Appendix-A-Q.pdf` 17p, `Complete.pdf` 50p), and assembled `output/VietTrust-Definitive-Scientific-Presentation-Review.zip`.

- Completed Final Editorial, Scientific & Presentation Polish on top of the approved VietTrust `v0.2` Modern Academic Editorial deck (`presentation/`; zero changes to Art Direction, palette, typography identity, frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `67/67` tracked freeze SHA-256 hashes, `72/72` private G4 files, or submitted `02-model-report.pdf`):
  - **Scientific accuracy remediation (`F07–F14`) & academic terminology (`MainSlidesPart{1,2,3}.tsx`, `AppendicesPart2.tsx`, `slidesMeta.ts`, `defenseQa.ts`, `tests/scientific-regression.test.mjs`):** Corrected `S06` (`F07`: Macro-F1 evaluates 4 classes equally rather than handling imbalance in training); aligned `S08b` & `qa-11` with `src/reviewtrust/models/neural.py:124-126` (`F08`: softmax attention weighted sum `d = D^T alpha`, not hard selection); removed `"không thiên lệch"` from `S11a`, Appendix I, notes, and `qa-05` (`F09`: OOF pooled 2-seed `{13, 2026}` product-cluster bootstrap excluding seed 42); reconciled unrounded values for `F10` consistently across slides, notes, Q&A, and Appendices I/J (Test `C2 = -0.015975 -> -1,60 pp` vs Train CV 3-seed M5 drop `= -0.015920 -> -1,59 pp`); separated verified E06/E07 metrics (`FEATURES -36,71 pp`, `PERFORMANCE -31,71 pp`, `STORAGE 0%`) from qualitative error-audit explanation on `S13a` & `qa-16` (`F11`); scoped `S15b` & `qa-22` honestly to the 30-product `C* spam` sample (`0/21` M4-only alongside `2/21` combined `I2 + M4` missed claims and `-1,10 pp` Recall on `C*_rel`, `F12`); replaced `"Kết quả âm tính có kiểm soát"` with clear RQ1 wording (`F13`); removed `SHA-256`, `139/139`, `G4`, and packaging metadata from audience-facing `S16` (`F14`, retained in Appendix P & `presenterReference`); standardized Vietnamese academic terminology (`seed`, `attention`, `calibration`, `baseline`, `bootstrap`; removed informal phrasing).
  - **Targeted visual readability (`1280x720`), pacing & strict Audience/Presenter isolation (`App.tsx`, `Overlays.tsx`, `PresenterConsole.tsx`, `tools/qa-presentation.mjs`, `presentation/README.md`, `presentation/deliverables/*`):** Redesigned `S09` into one dominant visual tracking `P(NO-SPAM)` crossing `50%` (`53,16% -> 47,81%`, `argmax` invariant, `NO_SPAM_TOP -> MIXED_EVIDENCE`, 2 steps); refocused `S14` storytelling on `Pin (2/2)` vs `Micro (1/2)` first with supporting reviews revealed in step 2 (`40s` budget, balanced by `S11` `65s` and `S16` `40s`; total `820s = 13m40s` + `80s = 1m20s` reserve = `15m00s` + Minh's separate 5-min Live Demo); streamlined `S16a` to 3 core metrics (`+5,15 pp`, `-68,7% ECE-15`, `-9,15 pp`) + prominent RQ1 conclusion and simplified `S17` to a pure minimal Live Demo transition (`-5,0%` further static PDF text reduction from `38.308` to `36.385` chars across `28` pages); enforced strict default Audience Mode isolation (`data-presenter-isolation="audience-strict"`, disabling `L`/`V`/`N` hotkeys and removing private `Q&A`/`Demo`/`Notes` buttons from `ControlDock` on `/` and `file://`), synced Presenter Console Q&A appendix jump + `Backspace` return-to-origin across windows, and preserved explicit non-automatic single-window fallback via `?fallback=single` or `Alt + Shift + P`; verified `typecheck`, `23/23` tests, `QA_ALL=1` (`34` main slide states + `16` appendices + `28` static pages + `5` viewports + `15` `1280x720` readability captures, `0` issues), isolated temp-dir offline HTML check, and rebuilt all 5 deliverables plus `output/VietTrust-Final-Polished-Release-Review.zip`.

- Completed Definitive Final Academic Presentation Redesign (`v0.2` Modern Academic Editorial visual system) across the entire VietTrust defense deck (`presentation/`; zero modifications to frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/`, `reproducibility/freeze.md`, `67/67` tracked freeze SHA-256 hashes, `72/72` private G4 files, or submitted `02-model-report.pdf`):
  - **Visual architecture, typography & flat editorial system (`index.html`, `src/styles/{inter-fonts,theme}.css`, `src/assets/fonts/OFL-1.1.txt`, `src/components/{SlideFrame,Charts,Overlays}.tsx`, `src/slides/{MainSlidesPart1,MainSlidesPart2,MainSlidesPart3,AppendicesPart1,AppendicesPart2}.tsx`):** Standardized the logical presentation stage to `1600x900` (`80px` horizontal safe margin, quiet top bar with interlocking teal square mark + uppercase section, quiet bottom 1px hairline footer), warm archival paper (`#F7F6F2`), slate ink (`#172B38`), and disciplined semantic tokens (`#164F9F` M4, `#087869` evidence, `#B4512A` caution, `#68538E` M5); switched primary typography to self-hosted `Inter` Vietnamese/Latin-Ext/Latin WOFF2 (`SIL OFL 1.1` embedded verbatim for offline export) paired with `JetBrains Mono` and `KaTeX`; removed nested SaaS card grids, drop shadows, folded corners (`.evidence-sheet`), decorative pill overload, internal `Cao trào` labels, and pointer-triggered audience chrome (`.control-dock` opens only via explicit `U` hotkey); redesigned all 18 main slides, all intermediate reveal states, all 5 chart components, and all 16 technical appendices (`A–P`) while preserving 100% of validated scientific findings (`F01–F06`, `D-103`, `D-114`, `D-116`, balanced Ep 1–4 learning curves, `VT-09` robustness separation, `C* spam` vs `C*_rel match`, and `28/3/2` mutually exclusive E06 error attribution).
  - **Strict ending separation, speaker pacing & audience/presenter isolation (`src/data/{slidesMeta,defenseQa}.ts`, `src/App.tsx`, `src/components/PresenterConsole.tsx`, `tools/{export-pdf,export-pptx,qa-presentation}.mjs`, `tests/scientific-regression.test.mjs`, `presentation/README.md`, `presentation/deliverables/*`):** Separated Research Conclusion & Limitations (`S16`), minimal Live Demo Transition (`S17`), Minh's separate 5-minute Live Demo (off-slide), and standalone post-demo Thank You / Q&A (`S18`); moved operational Live Demo B1–B5 steps, Azure `release-3` URLs, `/readyz`, container specs, and local `:8000` fallback exclusively into the private Presenter Console (`Demo 5 phút (Minh)` tab) and `L` hotkey modal (with deployment/R05 evidence retained in Appendix P); verified Huy (`S01–S08`, `380s`) -> single handoff -> Minh (`S09–S17`, `450s` = `13m50s` planned + `70s` reserve = `15m00s` + Minh's 5-min Demo + `S18` Q&A); passed `typecheck`, `22/22` tests (including audience/presenter isolation and `AGENTS.md §28` Em Dash / Middle Dot hygiene), full `QA_ALL=1` (`36` main slide states + `16` appendices + `28` static pages + `5` viewports `1920x1080`..`1280x720` + 2-window Presenter sync + `0`-external-request offline HTML), visual PNG audit with 12 layout/chart polish fixes, and rebuilt all 5 deliverables (`Offline.html`, `Static.pdf` 28p, `Static.pptx` 28s `1920x1080` + 28 notes, `Appendix-A-P.pdf` 16p, `Complete.pdf` 44p).

- Completed comprehensive final academic defense presentation audit, scientific/statistical remediation, visual polish, two-speaker delivery refactor, independent Red-Team verification, and deliverable regeneration (`presentation/`; zero modifications to frozen ML artifacts, `src/reviewtrust/`, `web/`, `scripts/build_bundle.py`, `requirements*.lock`, `Dockerfile`, `pyproject.toml`, `reproducibility/freeze.md`, `67/67` tracked freeze SHA-256 hashes, `72/72` private G4 files, or submitted `02-model-report.pdf`):
  - **Scientific & statistical precision (`F01–F06`, `MainSlidesPart{1,2,3}.tsx`, `AppendicesPart{1,2}.tsx`, `Charts.tsx`, `lib/math.ts`):** Separated dataset denominators on S02 (`13.322/14.284` Train 5-star, `5.236/19.836` P_bench spam, `10.507/211` Train imbalance; moved E08 `13,74%` to S15); scoped S06 protocols explicitly (`M4/M5` vs `R1`, `ReviewInsight`, `MatchGate N19 D-114`, Holm restricted to `{C1, C2}`); rewrote S11b chronologically separating pre-Test Gate G2 (`D-116`, 3-seed point means `+0,38 pp / -0,93 pp / -3,31 pp`) from 2-seed pooled bootstrap and post-hoc Test confirmation; fixed Appendix J bootstrap p-value formula to exact `src/reviewtrust/evaluation/bootstrap.py` (`min(1, (2/B)*#{opposite_tail})`) and `C2` 95% CI `[−3,51; −0,003]`; rebuilt S15b Sankey into 3 mutually exclusive root-cause buckets (`28/33` I2-only, `3/33` combined I2+M4, `2/33` M4-only) matching `e06_error_analysis.json`; distinguished `C* spam (85)` vs `C*_rel match (91)` references on S15a and Appendix N; reported ReviewInsight `I2` Precision shift (`−8,34 pp`) honestly alongside Recall (`−24,97 pp`) and `D-114`; filtered `LearningCurveChart` to balanced `n = 9` common epochs (`Ep 1–4`) eliminating Ep 5 early-stopping survivorship bias (`S07` & Appendix G); labeled Anchor pool-weighted OOF bars (`S12`); redesigned `S16` as an academic closing with unified 5-step Live Demo SSOT (`LIVE_DEMO_5MIN_STEPS` in `release3.ts`).
  - **Two-speaker delivery, Defense Navigator & verification (`slidesMeta.ts`, `defenseQa.ts`, `PresenterConsole.tsx`, `Overlays.tsx`, `tools/export-pptx.mjs`, `tests/scientific-regression.test.mjs`, `presentation/README.md`, `presentation/deliverables/*`):** Split notes into two layers (`deliveryScript` + `presenterReference` + `shortPathCue` + `transitionCue`) with Huy (`S01–S08`, `385s`) -> single handoff -> Minh (`S09–S16`, `445s` + 5-min Live Demo; `830s` planned + `70s` reserve = `15m00s`); expanded Defense Navigator to `31` evidence-backed Q&As covering 40 adversarial topics with direct Slide & Appendix jumps; added `scientific-regression.test.mjs` (`22/22` presentation tests passing), preserved `0` Em Dash (`U+2014`) and `0` Middle Dot (`U+00B7`), verified `QA_ALL=1` (`34` main states + `16` appendices + `26` static pages) and 5 desktop/projection viewports, and rebuilt all 5 deliverables in `presentation/deliverables/`.

- Completed independent `release-3` public verification, release-documentation polish, and Web Presentation defense-deck synchronization (`D-132`; zero modifications to `src/reviewtrust/`, `web/`, `scripts/build_bundle.py`, `requirements*.lock`, `reproducibility/freeze.md`, 67/67 tracked freeze SHA-256 hashes, 72/72 private G4 files, or submitted `02-model-report.pdf`):
  - **Independent public `release-3` verification & doc consistency (`reproducibility/release/release3_azure_acceptance.json`, `reproducibility/release.md`, `reproducibility/decisions.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/submission_checklist.md`, `docs/WEB_DEPLOYMENT_VI.md`, `README.md`):** Recorded Huy's 2026-12-20 independent browser verification of public Azure `release-3` (`bundle_id = 0f54d7e49fa0`, `6/6` Web App v2 pages with `0` console/network errors, `POST /api/v1/explain` returning `explanation.status = "complete"`, D-131 `5.56%` FRR verified on `/model.html`, `0` diff on `Dockerfile`/lockfiles from `release-2` inheriting the 8-risk-group approval); clarified `67/67` freeze entries (`65` unique files: `59` G2a/G2 + `6` G4), removed stale pre-push `local tag` and `release-2`-active wording, and aligned `submission_checklist.md` R01/R03-R06/R08/W02/W04 with `release-3`.
  - **Defense presentation synchronization to `release-3` (`presentation/src/data/release3.ts`, `presentation/src/slides/MainSlidesPart3.tsx`, `presentation/src/slides/AppendicesPart1.tsx`, `presentation/src/slides/AppendicesPart2.tsx`, `presentation/src/components/Overlays.tsx`, `presentation/src/data/slidesMeta.ts`, `presentation/src/data/defenseQa.ts`, `presentation/tests/math.test.mjs`, `presentation/deliverables/*`):** Updated Slide 16, Appendix H/P, Live Demo modal, speaker notes, and Defense Q&A (`qa-15`) to report official public `release-3` (`0f54d7e49fa0`, R05 5-minute load test, rollback `release-2` `2377ef1b19bb`), validated `release3.ts` against `reproducibility/release/release3_*.json` in `presentation/tests/math.test.mjs`, preserved `181/181` `source_sha256` identical to Azure `release-3`, and rebuilt all 5 deliverables in `presentation/deliverables/`.

- Built, verified, and deployed official **`release-3`** (Web App v2 + D-131 errata on `main` `ebc7b59`, annotated tag `release-3` `c445895d...`) to public Azure Container Apps `viettrust-demo`, preserving all 67/67 frozen SHA-256 hashes (`bad = 0`), frozen `M4 + I2` weights, and `release-2` (`2377ef1b19bb`, `sha256:71b74121...`) in ACR as the verified rollback target:
  - **Deterministic `release-3` bundle & Docker R03/R06 verification (`models/bundles/release-3`, `viettrust:release-3`):** Built `M4 + I2` with `vncorenlp-serving-v1` (all 6 pinned JARs SHA-256 verified) twice on clean `ebc7b59` with byte-identical `manifest.json` (`bundle_id = 0f54d7e49fa0`, `stage = release_bundle_verified_g4`, `38` payloads, `181/181` `source_sha256`); verified staged `linux/amd64` container (`230/230` `/app` allowlist, UID/GID `10001`, `--verify-only` & `pip check` PASS, 1-byte tamper fail-closed, `--network none` warm-up `16.312 s`, 60 s 2-user cgroup v2 `memory.peak = 1.2862 GiB` / `VmHWM = 2.1321 GiB <= 3.6 GiB`); scanned all `14` OCI layers / `47,147` files + `9` metadata files with `0` credentials outside `hf_xet.abi3.so` ELF symbols (`0` `testing_utils`, `0` `ensurepip`/`wheel`, `0` GitHub PAT/AWS keys).
  - **Azure deployment, R04/R05/R08 production verification & documentation sync (`configs/deployment/azure_container_apps_v1.yaml`, `reproducibility/release/release3_{azure_acceptance,r05_load_test}.json`, `reproducibility/release.md`, `reproducibility/README.md`, `docs/WEB_DEPLOYMENT_VI.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/submission_checklist.md`, `README.md`):** Pushed immutable OCI index `sha256:be8c04c54540e17435a67f4fd051ff95a75258be704ac8369e9c64c539e022ea` (Linux/amd64 `sha256:5c31047d...`, config `sha256:4049663e...`) to private ACR `viettrustminhcf34d9af.azurecr.io` and updated `viettrust-demo` (`2 vCPU / 4 GiB`, `min 0 / max 2`, `allowInsecure = false`, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, `spendingLimit = On`); verified `0`-replica cold start (`26.462 s <= 120 s`), clean 5-minute 2-user R05 load test (`124` requests: `103` HTTP 200, `21` HTTP 429, `0` errors/5xx; `analyze p95 = 0.9816 s`, `explain p95 = 1.8580 s`, `product_50 p95 = 10.3853 s`, `batch_200 = 2/2 HTTP 200 max 2.9468 s`), HTTP->HTTPS `301`, `Content-Type: font/woff2`, `?include_trace=1`, `/product/import = 404`, and public Playwright Edge across all 6 Web App v2 pages (`0` page errors, D-131 `5.56%` FRR verified on `/model.html`).

- Applied targeted pre-defense scientific errata on branch `fix/defense-scientific-errata` (`D-131`; zero redesign, zero retraining, zero modifications to frozen datasets, weights, `02-model-report.pdf`, `reproducibility/freeze.md`, 67/67 tracked freeze SHA-256 hashes, or 72/72 private G4 files):
  - **MatchGate `display_only` policy rationale (`MainSlidesPart3.tsx`, `AppendicesPart2.tsx`, `defenseQa.ts`, `slidesMeta.ts`, `web/model.html`):** Corrected the Dev policy gate explanation to match frozen N19 (`matchgate_dev_d113_20261208.json`, `D-113`, `ML_SPEC §17.7`): on the 5 held-out Dev products (`78` items), Swap Recall passed (`5/13 = 38.46% >= 30%`) while gold-`MATCH` FRR failed (`3/54 = 5.56% > 5%`), explicitly separated from independent Test E09 (`Natural FRR = 1.21%`, `Swap Recall = 25.84%`).
  - **Slide 07 protocol separation & generated evidence binding (`scripts/export_presentation_evidence.py`, `MainSlidesPart2.tsx`, `AppendicesPart1.tsx`, `slidesMeta.ts`, `evidence.generated.ts`, `evidence-data.mjs`):** Removed incorrect hardcoded classical values (`M2w 68.60%`, `M1 66.44%`, `M3 51.74%`), bound all Slide 07 bars and Appendix D deltas directly to `EV`, separated same-protocol `cv3_row` (`M4 74.84% > M4-B 73.41% > M2w 71.58% > M4-V 69.87%`) from `cv5_row` classical reference (`M2w 72.33%`, `M1 67.33%`, `M3 51.52%`, `M0 21.19%`), clarified Pooled OOF Macro-F1 vs fold mean and scoped `39 fits` strictly to N03 3-backbone screening.
  - **M4 architecture & effective batch size consistency (`AppendicesPart1.tsx`, `reproducibility/decisions.md` `D-131`):** Fixed Appendix G `batch hiệu dụng 32` -> `16` from `e01_refit.json`; recorded traceable erratum `D-131` for the prose typo at `reproducibility/freeze.md:74` while preserving `reproducibility/freeze.md` unchanged; rebuilt all 5 canonical deliverables in `presentation/deliverables/` and added regression assertions in `tests/web/evidence-consistency.test.mjs`.

- Recorded final project closeout, PR #182 integration into `main`, Model report submission confirmation, local source packaging, and `release-3` handover to Minh (`D-130`; zero modifications to source code, frozen artifacts, 67/67 tracked SHA-256 entries in `reproducibility/freeze.md`, 72/72 private G4 files, submitted reports, or 5 presentation deliverables):
  - **Main integration & closeout status (`docs/PROJECT_STATUS.md`, `docs/submission_checklist.md`, `docs/ROADMAP.md`, `README.md`, `reproducibility/decisions.md`):** Recorded merge of `feature/presentation-and-web-v2` (Prompt 8 verified checkpoint `3b543ea`) into `main` via PR #182 (`56a6ce42a0c19e9a4781b82f79eff1da749851ff`, GitHub Actions `ci` and `docs` green); recorded Huy's confirmation (`USER CONFIRMED`) that `02-model-report.pdf` was submitted on Moodle (without recording unprovided timestamp, Moodle filename, receipt, or grade) while keeping `R07`, `W03`, and remaining `W04` deliverables accurately open.
  - **Source packaging & Release 3 handover (`docs/WEB_DEPLOYMENT_VI.md`, `reproducibility/release.md`):** Packaged and verified `output/VietTrust-source.zip` locally from `main` `56a6ce4` (`24,496,072` bytes, SHA-256 `1f925b587225cc1d47b7cb01efd24233533e9d599f94031f9cb463d235ecfa0f`, `752` files, `0` private data/weights/secrets, not uploaded); distinguished public Azure `release-2` (`2377ef1b19bb`, `c506451`) from Minh-owned `release-3` and documented provenance/source-fingerprint requirements including the `web/fonts/OFL-1.1.txt` Windows CRLF/LF caveat on pre-merge `models/bundles/release-3-candidate` (`8091c5b08ba1`).

- Completed Prompt 8 final integration, targeted review corrections, verification, and release-candidate readiness on `feature/presentation-and-web-v2` (merged `origin/main` `09ec0dd` / PR #181 at `ad314ed`; zero modifications to frozen artifacts, 67/67 tracked SHA-256 hashes in `reproducibility/freeze.md`, 72/72 private G4 files, protected `models/bundles/release-2-final-20261211/`, or accepted `presentation/` deliverables):
  - **Product report & browser regression fixes (`web/index.html`, `web/js/product.js`, `web/css/product.css`, `tests/test_r02_browser.py`, `tests/web/product.test.mjs`, `tests/web/design-contract.test.mjs`):** Replaced `"ít nhất 2 đánh giá độc lập"` with accurate distinct-review phrasing (`"ít nhất 2 đánh giá riêng biệt cùng hỗ trợ một khía cạnh và sắc thái"`); rebuilt `buildJourneySvg()` as an explicitly labeled conceptual flow diagram depicting `SER&ACC` service evidence from `product ∪ service`, strictly separating bucket review counts, aspect-polarity pairs, claims at `m_min = 2`, selected evidence reviews, and `display_only` MatchGate flags without double-counting; updated `buildSupportBar()` and `drawClaims()` to render discrete unit indicators and direct counts (no `%` or proportional width bar) when `support < 10` and proportional visualization only when `support >= 10`; updated `tests/test_r02_browser.py` to semantically verify the visible `/review.html` scientific occlusion disclaimer while preserving all highlight, partial, unavailable, and XSS assertions (`5/5` Playwright browser tests passing).
  - **RQ1 statistical precision & Forest Plot comparators (`web/model.html`, `web/js/model.js`, `web/css/research.css`, `tests/web/evidence-consistency.test.mjs`):** Eliminated overstated RQ1 claims, separated 2-seed `{13, 2026}` paired cluster bootstrap inference from 3-seed `{42, 13, 2026}` pre-Test promotion criteria (`D-116`), qualified the `60/10.507 (0,571%)` N16 cross-category swap probe strictly as `decision_state` sensitivity, and expanded the RQ1 Forest Plot to label all 5 distinct bootstrap contrasts (`M5 − M4` on `cv3_row`, `M5 − M4` on `gcv3_product`, `Row − Group` difference of gains, `M5 (mô tả thật) − M5 (mô tả xáo)`, and ViSpamReviews Test `C2`) with a Gelman & Stern interpretation note.
  - **Integrated verification, local `M4 + I2` smoke & `release-3-candidate` bundle (`8091c5b08ba1`):** Merged `origin/main` (`09ec0dd`) preserving `configs/deployment/azure_container_apps_v1.yaml` and `reproducibility/release/release2_{azure_acceptance,r05_load_test}.json`; synced canonical docs (`README.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/DELIVERABLES.md`, `docs/submission_checklist.md`, `docs/WEB_DEPLOYMENT_VI.md`, `docs/reports/model_report/README.md`, `reproducibility/release.md`, `reproducibility/README.md`); verified `ruff`, `mypy` (129 files), `pytest` (`1,083` passed, `19` deselected), `node --test tests/web/*.test.mjs` (`46/46`), Playwright Edge (`5/5`), `validate_docs.py` (`1,272/1,272`), `presentation/` (`typecheck`, `11/11` tests, `vite build`), and live local `M4 + I2` runtime across all 6 pages; built non-destructive `models/bundles/release-3-candidate` (`bundle_id = 8091c5b08ba1`, `base_commit = 752b887`, `stage = release_bundle_verified_g4`) passing offline G4 parity (`M4 max_abs_diff = 2.41e-8`, `I2 5/5` UIT & Eval) and staged container `--verify-only` (`229` runtime files, `181/181` `source_sha256` match; Docker build/run remains blocked locally by OS Administrator UAC); cleaned temporary staged context and superseded `outputs/prompt-7.1-visual-evidence/`.

- Completed Prompt 7.2 fundamental redesign of the **Khám phá AI** (`/explore.html`, `web/js/explore.js`, `web/css/explore.css`) and **Nghiên cứu** (`/model.html`, `web/js/model.js`, `web/css/research.css`) experiences on branch `feature/presentation-and-web-v2` (preserving *Editorial Paper & Forest Ink*, strict CSP, 22 self-hosted fonts, `web/js/sim-math.mjs`, out-of-scope Web App pages `/`, `/review.html`, `/batch.html`, `/about.html`, Web Presentation `presentation/` with `0` diff, all 67/67 tracked SHA-256 entries in `reproducibility/freeze.md`, all 72/72 private G4 files, and protected `models/bundles/release-2-final-20261211/`):
  - **Khám phá AI — Interactive Visual Learning Studio (`web/explore.html`, `web/js/explore.js`, `web/css/explore.css`):** Replaced the nested technical tabs with a natural hero (`"Một đánh giá được xử lý như thế nào?"`) and 5 flat WAI-ARIA tabs defaulting to a 5-step **Guided Visual Journey** (`#journey`) built around one continuous worked example (`Điện thoại SmartX Pro 5G`, explicitly labeled as illustrative simulation and proving `m_min = 2` on Step 5 with 21 verified PhoBERT tokens on Step 2); rebuilt **Architecture Explorer** (`#arch`) with 5 separate lenses over full-width 960px interactive SVGs (`role="group"` with high-contrast keyboard focus retention) and a horizontal Component Detail Strip with collapsed source details; rebuilt **Execution Trace** (`#trace`) eliminating triple repetition into one unified interactive stage strip (explicitly enclosing per-review aggregated loop stages and proportional `<progress>` meters) plus one Active Stage Focus Spotlight while preserving `VT-06` provenance and `window.opener` `postMessage` sync; split **Algorithm Playground** (`#playground`) into 7 single-concept labs using `web/js/sim-math.mjs` clearly separated into active runtime (`M4 + I2`, fixing Temperature slider `step="0.002"` for exact `T = 1,212`) vs research control (`M5`); rebuilt **Two Types of Explanations** (`#explain`) with a same-context interactive `<mask>` occlusion demo versus verbatim `I2` clause splitting (`90,43%`) and strict non-causal separation.
  - **Nghiên cứu — Focused Scientific Editorial Reader (`web/model.html`, `web/js/model.js`, `web/css/research.css`):** Replaced the 10,645 px desktop / 18,062 px mobile scroll wall with a focused single-chapter editorial reader (reducing initial viewport height to 2,020 px desktop / 3,671 px mobile while preserving an optional `"Xem tất cả trên 1 trang"` toggle, deep links with legacy `#sec-*` alias support, keyboard arrow navigation, and heading focus on chapter pager transitions); reorganized evidence into 8 plain-Vietnamese chapters led by research questions, adding a dedicated Chapter 04 for headline RQ1 (`M5` vs `M4`) with a full-width 4-row paired bootstrap 95% CI Forest Plot and explicit 2-seed (`13, 2026`) vs 3-seed qualifier; rendered all primary SVG charts full-width with zero cramped side-by-side charts, strict `VT-09` robustness metric separation (`Macro-F1` on 3,963 vs `NO-SPAM Recall` on 2,911), zero artificial bar-width floors, always-visible 8 limitations in Chapter 07, live MatchGate `FRR: 0,00%` fallback fix, and 100% preserved `web/about.html` CSS selectors.
  - **Scientific claim corrections, accessibility & verification (`tests/web/design-contract.test.mjs`, `tests/test_r02_browser.py`):** Removed absolute and unscoped claims across both pages (routing spam leakage grounded in 4.59% end-to-end evidence, `I2` out-of-domain unvalidated warning, `90.43%` = `312/345` clause-match rate, removed observation-independence wording for Test/Dev rows, corrected `STORAGE` 0% across both domains, corrected RQ3c Live `34/35` short-review count, distinguished public Azure `release-2` bundle `2377ef1b19bb` from local candidate `0063c4380092`, removed internal `VT-06`/`E08` ticket IDs from primary visible UI copy, fixed ARIA 1.2 `aria-prohibited-attr` and interactive SVG focus retention). Extended `tests/web/design-contract.test.mjs` (`42/42` web tests passing), updated `tests/test_r02_browser.py::test_model_page_renders_live_card_not_ready_and_mobile` for chapter navigation while preserving all original assertions, and verified `1,083` Python tests, `ruff`, `mypy`, `validate_docs.py`, `presentation/` (`typecheck` + `11/11` tests), and live local `M4 + I2` runtime across `1440×900`, `1366×768`, `768×1024`, and `360×800` (`0` console/network errors, `0` horizontal overflow).

- Completed Prompt 7.1 full product design, art direction, typography, scientific visualization, motion, and UX redesign of the VietTrust Web Application (`web/`) on branch `feature/presentation-and-web-v2` while keeping the approved Web Presentation (`presentation/` and its 5 deliverables), all 67/67 tracked SHA-256 entries in `reproducibility/freeze.md`, all 72/72 private G4 files, protected `models/bundles/release-2-final-20261211/`, `web/js/sim-math.mjs`, `web/fonts/*`, and frozen `M4 + I2` semantics unchanged:
  - **Product identity & design system (`web/css/{app,product,review,explore,research}.css`, `web/js/ui-motion.mjs`):** Established the *Editorial Paper & Forest Ink* visual language (`#F6F3EC` warm paper canvas, `#FFFFFF` focused reading surfaces, `#0E5A4C` Forest Spruce brand accent, WCAG AA/AAA semantic palette, restrained `Plus Jakarta Sans` 600/700 + `Inter` + `JetBrains Mono` hierarchy, purposeful `prefers-reduced-motion`-safe animations, and strict CSP with zero inline styles, zero `innerHTML`, zero `localStorage`, zero external CDNs).
  - **Product-first information architecture & primary workflows (`web/index.html`, `web/review.html`, `web/batch.html`, `web/js/{product,review,batch}.js`):** Consolidated global navigation into 4 clear top-level pillars (`Phân tích`, `Khám phá AI`, `Nghiên cứu`, `Giới thiệu`, reducing 360px mobile header height from `221 px` to `89 px`) paired with an in-workspace 3-mode analysis switcher; moved primary product reviews composer and `"Phân tích"` CTA above the fold on both `1440×900` and `1366×768` alongside an animated Review-to-Evidence filter SVG; elevated Product Reports with inline verbatim `<mark>` evidence previews, a data-driven clickable Review-to-Evidence Journey SVG, and progressive technical disclosure; added a sticky two-column Single Review Studio with bespoke empty state and spaced word-occlusion reading strip; added a drag-and-drop CSV upload zone with visual format preview and human-readable batch table labels.
  - **Interactive AI exploration & narrative research (`web/explore.html`, `web/model.html`, `web/about.html`, `web/js/{explore,model}.js`):** Rebuilt `/explore.html` with editorial underline tabs, a connected 5-step architecture progress rail, warm-paper interactive SVG canvases, an above-the-fold Execution Trace flow diagram explicitly enclosing the per-review loop (`VT-06`), enhanced `sim-math.mjs` interactive labs (including a live `m_min = 2` consensus bar), and SVG-illustrated explanation comparison; transformed `/model.html` into a 5-chapter narrative research report with sticky chapter navigation, editorial SVG charts, strict `VT-09` robustness metric separation, heatmap confusion matrix, and collapsible deep statistical tables; refreshed `/about.html` with a clear two-column *"VietTrust làm / VietTrust không làm"* transparency charter.
  - **Verification & regression coverage (`tests/web/design-contract.test.mjs`):** Added automated checks verifying shared 4-pillar navigation, zero inline styles, zero Em Dash (`U+2014`), zero decorative Middle Dot (`U+00B7`), and `ui-motion.mjs` headless compatibility (`40/40` web tests passing); verified live local `M4 + I2` runtime across all 6 pages and `1440×900`, `1366×768`, `768×1024`, and `360×800` viewports (`0` console/network errors, `0` horizontal overflow), `3/3` Playwright browser acceptance tests, `ruff`, `mypy`, `pytest`, `validate_docs.py`, and `0` modifications to `presentation/`.

- Completed Prompt 7 final targeted corrections (`VT-08` through `VT-14`), focused visual/motion polish, independent cross-verification, obsolete artifact cleanup, and release-readiness verification on branch `feature/presentation-and-web-v2` (preserving all 67/67 tracked SHA-256 entries in `reproducibility/freeze.md`, all 72/72 private G4 files, protected `models/bundles/release-2-final-20261211/`, and frozen `M4 + I2` selection):
  - **M5 mathematical notation & architecture precision (`VT-08`):** Corrected Slide 08 attention notation to exact `a_j = softmax_j(r^T d_j / sqrt(256))` and `alpha = softmax(D r / sqrt(256))` with `D in R^(K x 256)` rows and column vector `r in R^256`, replaced `[CLS]`/`[SEP]`/`[PAD]` with RoBERTa `<s>`/`</s>`/`<pad>`, clearly separated architecture reuse from trained-weight reuse (review branch initialized fresh from pretrained PhoBERT), separated frozen pretrained description encoder (`1,637` unique descriptions -> `3,402` cached windows, `K <= 4`) from trainable `768 -> 256` description projection, aligned Appendix F, speaker notes, and Defense Q&A, and corrected Slide 07/10 M3 handcrafted feature count to `12`.
  - **Robustness metric separation & truthful chart geometry (`VT-09`):** Added `metricLabelVi`, `evaluationPopulationVi`, and `evaluationRows` (`3,963` vs `2,911`) in `scripts/export_presentation_evidence.py`, `presentation/src/lib/robustness.ts`, and `presentation/tests/robustness.test.mjs`; redesigned Slide 12 Step 1, Appendix O, and `/model.html` (`web/js/model.js`) to isolate `repeated_characters` (`Delta NO-SPAM Recall`, `n = 2,911`) from the three `Delta Macro-F1` perturbations (`n = 3,963`) and removed deceptive minimum bar-width floors (`Math.max(3/4, ...)`) in favor of strictly proportional bars and zero-anchored markers across Slide 09, Slide 12, `/model.html`, and `/explore.html`.
  - **Scientific claim scoping & deployment distinction (`VT-10`):** Replaced absolute or unscoped phrasing across Slides 02, 11, 15, 16, Appendix P, `slidesMeta.ts`, `defenseQa.ts`, `Overlays.tsx`, and `web/js/explore.js`, explicitly separating historical `release-1` R05 5-minute load measurements (`bundle 8d0004773519`: `102/125 HTTP 200`, `23 HTTP 429`, `0` 5xx/timeout), public Azure `release-2` (`bundle 2377ef1b19bb`, commit `c506451`), and pre-release local `feature/presentation-and-web-v2`.
  - **Font licensing, container asset packaging & WOFF2 MIME serving (`VT-11`, `VT-12`):** Added verbatim SIL OFL 1.1 and KaTeX MIT license files (`web/fonts/OFL-1.1.txt`, `presentation/src/assets/fonts/OFL-1.1.txt`) and embedded the full verbatim license text inside `presentation/src/styles/be-vietnam-pro.css` so standalone `VietTrust-Presentation-Offline.html` satisfies SIL OFL 1.1 Condition 2; extended `src/reviewtrust/serving/packaging.py` and `.dockerignore` narrowly for `web/fonts/*.woff2` and `web/fonts/OFL-1.1.txt`, enforced `Content-Type: font/woff2` in `src/reviewtrust/serving/app.py`, and added regression tests in `tests/test_serving_packaging.py` and `tests/test_serving_web.py`.
  - **CI coverage & release-bundle fingerprint readiness (`VT-13`, `VT-14`):** Updated `.github/workflows/ci.yml` to discover all `tests/web/*.test.mjs` dynamically and added a `presentation` CI job (`npm ci`, `typecheck`, `test`, `build` on Node 24); added VT-09/VT-11 checks in `tests/web/evidence-consistency.test.mjs`; verified `VT-14` release bundle rebuild and `scripts/prepare_container.py --mode release` compatibility (177/177 tracked sources including all 22 `.woff2` fonts and `OFL-1.1.txt`) on a separate non-destructive candidate destination while preserving `models/bundles/release-2-final-20261211/`.
  - **Focused visual/UX polish, live runtime verification & cleanup:** Upgraded Slides 01, 03, 08, 09, 12, 14, and 16 (`QA_ALL=1` 50/50 states + 26 static pages passing, all 5 deliverables rebuilt in `presentation/deliverables/`), fixed Web App `:focus-visible`, WCAG AA contrast, `/batch.html` dead height, status feedback styling, disclosure chevrons, and mobile navbar (`web/css/{app,product}.css`, `web/index.html`, `OPEN-WEB-APP.cmd`), verified live `M4 + I2` runtime across all 6 Web App pages, and removed 14 verified obsolete pre-release/audit artifacts (`2,480.27 MB` logical / `1,450.03 MB` reclaimed on disk).

- Consolidated project documentation, optimized AI-agent context, and cleaned disposable workspace artifacts on branch `feature/presentation-and-web-v2` prior to Prompt 7 (preserving all 67/67 tracked SHA-256 hashes in `reproducibility/freeze.md`, all 72 private G4 files, and all VT-01 through VT-07 remediation deliverables):
  - **Canonical documentation consolidation (78 -> 52 project-managed Markdown files):** Consolidated 10 intermediate M1 lowercase/case-weight/`C_none` documents into one concise study (`docs/reports/M1_CASE_STUDY_VI.md`), merged `docs/R01_R08_LOCAL_VI.md` into `docs/WEB_DEPLOYMENT_VI.md`, merged `docs/KAGGLE_SETUP_VI.md` and D07/N03 summaries into `docs/LOCAL_GPU_VI.md`, merged `docs/G2A_MINH_VI.md` reproduction commands into `reproducibility/g2a/README.md`, merged `docs/annotation/CHAY_LABEL_STUDIO_VI.md` into `docs/annotation/CONG_CU_GAN_NHAN.md`, merged `reproducibility/b04/HANDOFF_REVIEW_VI.md` into `reproducibility/b04/README.md`, and retired obsolete weekly guides, intermediate agent review/sync checklists, superseded D-80/D-81 session prompts, and Week-6 progress drafts (`docs/progress/` removed).
  - **Entry-point, status, and context optimization:** Updated `README.md` (verified G4 results, public `release-2` status, local Web App and Web Presentation launchers, canonical doc map, zero Em Dash U+2014 or decorative Middle Dot U+00B7), optimized `AGENTS.md` for progressive disclosure and protected zones, refreshed `CONTRIBUTING.md`, `docs/PROJECT_GUIDE_VI.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/DELIVERABLES.md`, `docs/submission_checklist.md`, `reproducibility/release.md`, `reproducibility/README.md`, `models/README.md`, and `data/README.md`, and eliminated all 4 hardcoded local machine paths found in tracked docs.
  - **Workspace hygiene:** Removed verified disposable temporary/audit artifacts (`tmp/`, `build/viettrust-audit-*`, empty `build/lib/`, reproducible `dist/`, obsolete `output/pdf/`, untracked `docs/reports/model_report/main.log`, and empty `docs/slides/`), reclaiming 375.45 MB logical (382.10 MB on disk) while retaining official `release-2` acceptance records, `output/independent-review/*.zip`, `models/bundles/release-2-final-20261211/`, and all presentation deliverables.

- Completed Independent Review Remediation (`VT-01` through `VT-07`), targeted Web Presentation redesign, static export completeness overhaul, and targeted Web Application UX redesign on branch `feature/presentation-and-web-v2` without modifying frozen datasets, frozen SHA-256 artifacts (67/67 tracked hashes in `reproducibility/freeze.md` verified unchanged), deployed model selection (`M4 + I2`), or frozen backend preprocessing:
  - **Scientific interpretation fixes (`VT-01` to `VT-04`):** Removed hypothesis-testing/significance overclaims from C4 end-to-end reporting across `src/reviewtrust/serving/model_card.py`, `web/js/model.js`, presentation slides/notes/Q&A/appendices (preserving exact frozen point estimates and 95% bootstrap CIs, explicitly distinguishing 30-product pooled vs 29-product paired Precision and noting that a CI containing 0 is not proof of equivalence); softened RQ1 wording to reflect inconclusive generalization on unseen products (`+0.30 pp`, `p = 0.673`), inconclusive row-minus-group difference-of-gains (`+0.96 pp`, `p = 0.200`), and exact N16 swap-probe scope/output (`0.571%` `decision_state` flip on 10,507 gold `NO-SPAM` OOF predictions); corrected Slide 09 Temperature Scaling framing to illustrative simulation state shift (removed "phát hiện đúng") and removed absolute safety phrasing ("An toàn tuyệt đối") on Slide 12 while distinguishing dataset-level ECE from single-prediction accuracy; replaced the Slide 12 Live 2026 causal waterfall with an honest 4-dataset descriptive comparison (`a=77.18%`, `b=76.45%`, `c=56.69%`, `d=37.63%`) and clarified Slide 15 I2 error attribution (including out-of-domain vocabulary, in-domain errors, and `m_min = 2` boundary sensitivity).
  - **JavaScript/Python simulation math parity (`VT-05`):** Generated `web/js/html5-entities.mjs` from Python stdlib `html.entities.html5`, rewrote `web/js/sim-math.mjs` (plus `web/js/sim-math.d.mts`) to match Python `html.unescape` (named entities, numeric/out-of-range `\uFFFD`, Windows-1252 remapping), 29-codepoint `str.split()` whitespace collapse, and Unicode code-point (`Array.from`) character 5-gram containment, delegated `presentation/src/lib/math.ts` directly to `web/js/sim-math.mjs` as one shared implementation, corrected `"cụm 5 từ"` to `"5-gram ký tự"` in `/explore.html`, and added cross-language regression tests (`tests/web/sim-math.test.mjs`, `presentation/tests/math.test.mjs`, `tests/test_sim_math_parity.py`).
  - **Execution trace measurement & semantics (`VT-06`):** Eliminated duplicate `project_light_v2` preprocessing on `/api/v1/analyze?include_trace=1` via `prepare()` / `predict_prepared()` (`src/reviewtrust/serving/inference.py`, `app.py`); made `TraceStage.duration_ms` nullable with explicit `timing_scope` (`measured`, `fused_unmeasured`, `aggregated_per_review`, `skipped`) and `ExecutionTrace.execution_model` / `timing_note` (`schemas.py`); reported calibrated `calibration` stage honestly as `duration_ms = None` (`fused_unmeasured`) instead of `< 0.01 ms`; separated single-run `target_detection` from per-review aggregated timings in `src/reviewtrust/product/report.py`, separated pre-MatchGate initial buckets from post-MatchGate final buckets, attributed truncation to `guard_inference` and raw vs retained pairs to `insight`, updated `web/js/{explore,product,review}.js`, re-recorded `web/js/recorded-demo.mjs` from a live `M4 + I2` run, and added targeted trace truthfulness tests in `tests/test_execution_trace.py`.
  - **Static export completeness & targeted Presentation redesign (`VT-07`, `presentation/`):** Verified `Be Vietnam Pro + JetBrains Mono` directly on representative slides before switching typography; fixed S01 Hero sequential/conditional pipeline order and Input/Output contract strip, elevated central RQ1 on S03, replaced S07 truncated-baseline loss bar chart with an honest zero-referenced `DeltaDotPlot`, enlarged S08 M4/M5 tensor diagrams with illustrative activation disclosures, built a 5-stage left-to-right flow on S09, added ForestPlot reading guides on S10/S11/S15, introduced mechanism-first I2/MatchGate framing on S13, and unified the 6-review-to-report flow on S14. Replaced incomplete 16-page static exports with unambiguous content-complete static deliverables (`VietTrust-Submission-Static.pdf` [26p], `VietTrust-Submission-Static.pptx` [26 slides + 26 notes], `VietTrust-Defense-Appendix-A-P.pdf` [16p], `VietTrust-Submission-Complete.pdf` [42p]) separated from the interactive 16-slide offline defense deck (`VietTrust-Presentation-Offline.html`), removed legacy filenames, and expanded `tools/qa-presentation.mjs` to check all 26 static pages plus reverse navigation, replay (`R`), and `prefers-reduced-motion`.
  - **Targeted Web Application UX redesign (`web/`):** Layered top navigation into primary analysis workflows vs technical exploration with clean 360px mobile grouping across all 6 HTML pages; compacted the `/` entry hero so `#product-form` is immediately accessible above the fold; reordered product report hierarchy to lead with KPI summary and primary evidence-backed strengths/weaknesses while moving internal version IDs and 4-class guard distribution into collapsible technical details; added explicit clarification distinguishing `context_mismatch = 0` (`display_only` bucket) from MatchGate reference flags; and refactored `/explore.html` Model Playground from a cramped 3-column grid into a focused 3-step interactive lab.

- Completed Final Acceptance, export verification, remediation, and ready-to-use packaging on branch `feature/presentation-and-web-v2` without altering frozen datasets, frozen SHA-256 hashes (65/65 tracked files in `reproducibility/freeze.md` verified unchanged), or deployed ML semantics:
  - **Presentation scientific, PDF, and appendix fixes (`presentation/`):** Fixed Appendix D screening status badge so only the selected backbone `phobert (2e-5)` shows `Chọn B*` while non-selected backbones' best LRs show `LR tốt nhất`; fixed Slide 08 M5 diagram label (`3.402 cửa sổ cache` instead of `3.402 mô tả`); aligned Slide 09 Scenario 1 speaker notes to the live calibrated value (`83,90%` at `T = 1,212`); stacked clipped KaTeX display formulas on Appendices E and J; eliminated the Chromium PDF `background-clip: text` hairline border on Slide 01 `"Trust"` via `@media print` override; removed `AGENTS` references from Appendices E, M, P and `defenseQa.ts`; aligned `LiveDemoModal` button labels with the live Web UI; removed SVG `<g>` stagger opacity lag in `ForestPlot` and added `.formula-box` clipping checks + `560 ms` appendix settle wait to `tools/qa-presentation.mjs`; fixed `package.json` `"package"` script and removed Em Dash from `OPEN-PRESENTATION.cmd`. Rebuilt and directly inspected all 6 deliverables (`VietTrust-Presentation-Offline.html` verified with `context.setOffline(true)` and 0 external requests; all 4 PDFs verified via `pdfinfo`/`pdffonts` with 0 unembedded fonts and visual `pdftoppm` page inspection; PPTX 16 slides + 16 notes verified via XML/image extraction).
  - **Web Application polish & local launcher (`web/`, `OPEN-WEB-APP.cmd`):** Fixed `.facet-bar` SVG width on `/batch.html` (`preserveAspectRatio="none"` + aligned semantic palette); added minimal local launcher `OPEN-WEB-APP.cmd` verified to start `M4 + I2` (`models/bundles/release-2-final-20261211`) to `/readyz = 200`; verified `/batch.html` CSV upload/filter/sort, validation error messages, `768×1024` tablet layout across 4 pages (`scrollWidth == 768`), and live `M4 + I2` Execution Trace + Architecture Explorer + keyboard tab navigation on `/explore.html`.
- Completed a full Art Direction, Typography, Scientific Visualization, and Product Experience redesign across both VietTrust Web Presentation (`presentation/`) and VietTrust Web Application (`web/`) on branch `feature/presentation-and-web-v2` (benchmarked against `UniSearch-SimCSE V5`, a 6-font live Vietnamese Chrome specimen test, and 2 representative design directions), while keeping all frozen datasets, frozen G4 artifacts, deployed ML semantics, and `UniSearch-SimCSE-Presentation-Ready-V5.zip` untouched:
  - **Master Typography System (`presentation/` and `web/`):** Replaced `Be Vietnam Pro` with paired self-hosted SIL OFL **`Plus Jakarta Sans`** (500–800 for Display, Headings, and proportional `tabular-nums` hero metrics — eliminating wide monospace comma gaps) + **`Inter`** (400–700 for body copy, tables, diagrams, and Web UI) + **`JetBrains Mono`** (strictly for code/IDs/tensor notation) + KaTeX. Replaced `web/fonts/` with 22 verified `.woff2` files (253.3 KB, strict CSP `default-src 'self'`, zero CDN) and updated `presentation/package.json` and `presentation/README.md`.
  - **Web Presentation (`presentation/`):** Rebuilt all 16 main slides (`MainSlidesPart{1,2,3}.tsx`, `theme.css`, `Charts.tsx`, `SlideFrame.tsx`, `slidesMeta.ts`) with bespoke communication-driven compositions: mathematically smooth 5-tile rounded-glass 3D isometric hero (S01), 4.9★ rating illusion feed + proportional stats (S02), interactive 5-RQ verification arc (S03), interactive 6-stage conditional pipeline ending in a folded-corner report cutout (S04), proportional 5-dataset split bars + 200-dot waffle + Venn overlap + live token erasure (S05), 4-stage sealed SHA-256 protocol timeline (S06), unboxed ladder + RDRSegmenter demo + loss promotion-threshold SVG (S07), deep M4/M5 tensor architecture SVGs showing token masking, 12-layer PhoBERT, Masked Mean Pooling (`m_t`), and 6-block fusion (S08), interactive Temperature slider (`0.60–2.20`) with a live vertical 50% boundary crossing on worked example S09 (and dynamic calibrated text fix), enlarged ForestPlot + highlighted ConfusionHeatmap (S10–S11), shaded calibration-gap ReliabilityDiagram + Tiki Live 2026 Waterfall SVG (S12), MatchGate 3-step SVG with clean line breaks (S13), folded-corner 6-review worked report (S14), bespoke Sankey error-attribution flow (S15), and production topology + latency bullet-bars + full-circle editorial finale (S16). Verified 50/50 states (0 overflow, 0 SVG clipping, 0 console/KaTeX errors), laptop 1366×768 readability & live interactions, 0 Em Dashes (`U+2014`), 0 decorative Middle Dots (`U+00B7`), 0 internal repo codes in main flow, and rebuilt all 6 deliverables in `presentation/deliverables/` (`VietTrust-Presentation-Offline.html` verified offline via `file://` with 0 errors, 4 PDFs, and PPTX).
  - **Web Application (`web/`):** Upgraded `web/css/{app,product}.css`, `web/explore.html`, and `web/js/{product,review,explore,model}.js` with unified luminous porcelain surfaces and hairline elevation (eliminating repetitive 4px rainbow top borders), folded-corner hero flow & report header, proportional `Plus Jakarta Sans` hero metrics, semantic 4-class colored probability bars and verdict banners on `/review.html`, collapsed 1-line review text previews in `"Tất cả review"` and collapsed-by-default MatchGate callout on `/` (preserving `test_product_browser.py` toggle contract), cleanly docked Execution Trace playback bar + upgraded SVG stage nodes and 3-column non-truncating Playground on `/explore.html`, and shaded-gap ReliabilityDiagram + ForestPlot SVGs on `/model.html`. Verified on live local `M4 + I2` server (`bundle_id 0063c4380092`, 1440×900 + 360×800 across all 6 pages with `scrollWidth == 360`, 0 console/network errors, all fonts verified loaded).
- Completed a fundamental visual, typography, scientific visualization, and audience-first communication redesign across both VietTrust Web Presentation (`presentation/`) and VietTrust Web Application (`web/`) on branch `feature/presentation-and-web-v2`, benchmarked against `UniSearch-SimCSE V5`, without modifying frozen datasets, frozen G4 artifacts, deployed model selection, or ML semantics:
  - **Web Presentation (`presentation/`):** Rebuilt the 1920×1080 typography and layout system (`theme.css`, `Charts.tsx`) for projector readability (`44 px` single-line main titles, `20–26 px` body/table copy, `92 px` hero), restructured the narrative into 16 focused audience-first main slides with zero internal repo codes in main headlines/eyebrows/takeaways while keeping dedicated worked-example slides separated (Slide 09 for ReviewGuard `softmax(z/T)` step-by-step and Slide 14 for the 6-review End-to-End product report), upgraded `ForestPlot` margins, `ConfusionHeatmap`, `ReliabilityDiagram`, and bespoke visual compositions (isometric 4-tier hero on S01, 200-dot 99.3% overlap waffle on S05, interactive 6-stage conditional pipeline on S04, exact PyTorch tensor schematic on S08, and 3-pillar editorial conclusion on S16). Verified 50/50 states via Chrome QA (`QA_ALL=1`: 34 main steps + 16 appendices, 0 overflow, 0 SVG clipping, 0 console/KaTeX errors), regenerated `VietTrust-Presentation-Offline.html`, 4 PDFs, and `VietTrust-Defense-Main-16-Slides.pptx`, and removed stale 17-slide PDF/PPTX exports.
  - **Web Application (`web/`):** Self-hosted 16 OFL `.woff2` font files (`Be Vietnam Pro` 400–800 and `JetBrains Mono` 400/600/700) in `web/fonts/` + `web/css/fonts.css` (strict CSP `'self'`, zero external CDNs; updated `tests/test_serving_web.py` to validate `.woff2` magic bytes). Rebuilt `web/css/{app,product}.css` to a `16 px` base body scale aligned with VietTrust's indigo-emerald identity, removed internal jargon (`Kết quả G4`, `perf_counter`, `AGENTS #22`, `D-116`, `release-2`) from primary user flows across all 6 HTML pages, upgraded `/` with an audience-first role-based hero, full-width stacked quality bar, human-readable class breakdown, and collapsible execution trace, redesigned `/explore.html` with a 5-level progressive Architecture Explorer and non-truncated 2-line Execution Trace SVG cards with proportional timing bars, and upgraded `/model.html` with a 3-finding summary strip and larger Vietnamese-labeled scientific charts.
- Completed a typography, natural academic writing, and anti-generic-AI visual refinement pass across both VietTrust Web Presentation and VietTrust Web Application 2.0 without modifying frozen datasets, frozen G4 artifacts, or ML semantics: eliminated all Em Dashes (`—`, U+2014) and decorative Middle Dots (`·`, U+00B7) across all 17 main slides, 16 technical appendices, Presenter Console, Defense Navigator Q&A, speaker notes, `presentation/README.md`, all 6 Web App HTML/JS/CSS pages, `scripts/export_presentation_evidence.py`, `src/reviewtrust/serving/app.py`, and `src/reviewtrust/serving/model_card.py` (with display normalization in `web/js/model.js` for immutable bundle cards), while preserving mathematical minus (`−`), conventional ranges (`–`/`-`), `Holm–Bonferroni`, formulas, and identifiers; tightened Slide 13 title to one line, enabled `reducedMotion: "reduce"` in `export-pptx.mjs` and settled wait timing in `qa-presentation.mjs` so staggered blocks capture at full opacity, replaced the purple-blue gradient on `.stage-progress-fill` with solid brand blue, removed the generic `"Review Intelligence"` brand tag across Web App headers and unused `.brand-tag` CSS, simplified the 4-badge `.lead` overload on `/explore.html`, aligned `tests/web/product.test.mjs`, and rebuilt all presentation deliverables (offline HTML, 4 PDFs, PPTX).
- Completed a visual excellence and experience refinement pass benchmarked against `UniSearch-SimCSE V5` across both products without altering ML semantics or frozen results: upgraded Web Presentation with directional slide transitions (`vtSlideForward`/`vtSlideBackward`), non-flickering step reveals, a 3D isometric stacked diamond hero architecture (Slide 01), an editorial 100%-stacked corpus and inline Vietnamese token-highlight layout (Slide 02), an interactive review-archetype tracer with `SKIPPED` branch indicators (Slide 05), an animated M4 token-mask pooling schematic and interactive M5 schematic window-attention explorer (Slide 07), animated leaderboard role badges (Slide 10), a persistent 6-review tracking ribbon (Slide 13), and an asymmetric editorial KPI + 3-tier isometric contribution closer (Slide 17), then rebuilt the offline HTML, all 4 PDFs, and PPTX. Upgraded Web Application 2.0 with clickable Quality Bar bucket filtering, proportional count SVG mini-bars in the aspect table, an amber MatchGate `MISMATCH` callout, a synchronized horizontal SVG Execution Trace flow timeline (`#trace-flow-host`), animated Architecture flow dashes with direct Jump-to-Trace navigation, live `p_NO(T)` vs `0.50` threshold curve and M5 window-coverage strip SVGs in Model Playground, balanced 3-column desktop Playground layout, fixed active-tab hover specificity, and corrected `web/js/recorded-demo.mjs` trace source labels to `RECORDED_EXECUTION`.
- Completed an independent critical review and remediation pass across both products: fixed verified scientific discrepancies in presentation appendices (TF-IDF `lowercase=False`, M3 12 handcrafted features, M1c `copy_containment + category`, `C ∈ {0.5, 1, 2}`, M2w/M1c CV metrics, occlusion limit 128 words, N06 1,637 Train descriptions, M4 `gcv3_product` Epoch 2 NLL 0.3146, ViSoBERT screen per-class F1, MatchGate `ML_SPEC §17.7` dev gate, and I2 Eval Primary evidence hit rate 90.43%), fixed SVG text box-overflow on Slide 09 and ForestPlot clipping on Appendix I, added canonical slide-step PDF/PPTX exports, Go-to-slide (`G`), and `postMessage` Presenter sync fallback; fixed stale hardcoded ReviewInsight metrics in `web/js/model.js` (now 100% derived from `evidence-data.mjs` plus C1/C2 Forest Plot and E05 Robustness SVGs), added `tests/web/evidence-consistency.test.mjs`, upgraded `/explore.html` with ARIA arrow-key tabs, custom 1-review live trace runner, and fused calibration trace summary, and regenerated `web/js/recorded-demo.mjs` from a real local `M4 + I2` run populating Strengths, Weaknesses, Service Strengths, Flagged Spam, and MatchGate `MISMATCH`.
- Added VietTrust Web Presentation — Final Defense Edition (`presentation/`): 17 interactive main slides with separated worked examples (Slides 08 and 13), 16 technical appendices (A–P), searchable Defense Navigator (20 Q&A items), synchronized two-window Presenter Console, standalone offline HTML package, PDF exports (Main 17, Appendix A–P, Complete 33, Steps 37), and static PPTX export. All metrics trace to frozen `reproducibility/` artifacts through `scripts/export_presentation_evidence.py`.
- Upgraded VietTrust Web Application 2.0 (`web/`) and added backward-compatible opt-in `?include_trace=1` execution trace instrumentation on `/api/v1/analyze` and `/api/v1/product/analyze` (default responses remain unchanged; zero review text logged or echoed in traces). Added `/explore.html` (Execution Trace Explorer separating `ACTUAL EXECUTION` and `RECORDED EXECUTION`, verified Interactive System Architecture, Interactive Model Playground using `web/js/sim-math.mjs`, and explanation distinction), data-driven SVG charts on `/model.html`, and removed stale internal trial copy.
- Deployed and verified `release-2` (`c506451`, `bundle_id` `2377ef1b19bb`) on Azure Container Apps on 2026-12-17. All 61 frozen G2a and G2 entries stayed unchanged:
  - Verified the 41-file handoff packet (`40/40 SHA256SUMS`, 20 OCI blobs) and pushed the exact OCI index `sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea` (platform `sha256:ffa396ad...`, config `sha256:cedc65da...`) to the private ACR.
  - Verified the pulled ACR digest: `196/196` `/app` files, UID/GID `10001`, clean `--verify-only` and `pip check`, and zero credentials across 14 layers (47,113 files).
  - Applied IP restrictions (`403 IpAccessDenied` outside allowlist, `200` inside), deployed `viettrust-demo` with `VIETTRUST_ENABLE_PRODUCT_IMPORT=0` and HTTPS-only (`allowInsecure=false`), and measured zero-replica cold start (28.19 s <= 120 s).
  - Ran the clean 5-minute, 2-user load test (`reproducibility/release/release2_r05_load_test.json`): 102 HTTP 200, 23 HTTP 429, 0 network errors, and 0 HTTP 5xx. All four endpoints met `SYSTEM_SPEC §7`: `analyze` p95 1.0184 s, `explain` p95 1.2224 s, `product_50` p95 7.1554 s, `batch_200` 2/2 HTTP 200 max 3.0278 s, and local container cgroup peak memory 2.7380 GiB.
  - Recorded conditional `ACCEPT` from Huy and Minh for all eight risk groups in `RISK_DECISIONS_VI.md`, removed `ipSecurityRestrictions` after dual approval, and verified public HTTPS redirect (`301`), `/readyz`, `/api/v1/model`, `/model.html`, and the built-in sample product flow via Playwright Edge (`reproducibility/release/release2_azure_acceptance.json`). Huy independently confirmed public access from outside the old allowlist (`2377ef1b19bb`), clearing R06 (`#146`) for closure.
- Align SYSTEM_SPEC with D-128 and D-129. Record the serving JAR pins, release image checks, residual risk approval and recovery requirements.
- D-129 adds a versioned VnCoreNLP serving artifact with pinned Log4j 2 bridge and Guava dependencies. The serving image excludes the unused Transformers testing module and its bytecode in the install layer. The research artifact retains its frozen hash.
- Pin the serving JAR ZIP creator field so the approved bytes reproduce on Windows and Linux.
- Record the release-1 R06 credential failure, release-2 residual risk review, digest handoff and recovery gates in the audit and deployment guides.

- Applied the available Bookworm security updates and pinned the PyPI installer
  wheels by SHA-256 for the next local release-2 candidate. The final filesystem
  drops the inherited wheel builder and Python bootstrap bundle. The dependency
  gate remains open pending the frozen Java dependencies and residual risks.
  [Security remediation](reproducibility/reviews/workspace_audit_20261210.md#security-remediation-checklist)

- Recorded local release-2 candidate verification on `4a0bd24`. Runtime and
  browser checks passed. The installed-package scan found Debian, Java and
  pip advisories. [Candidate evidence](reproducibility/reviews/workspace_audit_20261210.md#nghiệm-thu-candidate-release-2-ngày-11122026)

- Prepared integration and the `release-2` runbook. The runbook identifies which
  checks must be repeated, preserves the rollback digest and records the
  storage and Azure limits. [Integration evidence](reproducibility/reviews/workspace_audit_20261210.md#nghiệm-thu-trước-tích-hợp)

- Clarified the Tiki import deadline and the inference slot contract in SYSTEM_SPEC (D-127).

- Fixed inference slot cancellation, expired executor work and startup cleanup.
  The release context now verifies the copied payload against the verified bundle manifest.
- Bounded Tiki import wait time, removed repeated upstream reviews and fixed
  source notices and independent cancellation on the product page.
- Restricted E06 replay replacement, moved private candidate preparation before
  publication and made E06 CLI output use UTF-8. Strengthened the reliability
  bin test and aligned the release and submission procedures. R06 remains blocked
  on access to the deployed image. [Independent audit](reproducibility/reviews/workspace_audit_20261210.md#tái-xác-minh-độc-lập-ngày-11122026)
- Fixed the product and CSV pages on Windows. The server sets JavaScript MIME
  for module files. A new input clears stale results.
- Fixed batch OpenAPI references, made Tiki requests stateless, and stopped
  product-report work between model calls after its deadline.
- Made annotation and Test metric CLI output use UTF-8 on Windows.
- Bound load measurements and staged release sources to their bundle identity.
  Updated the serving pins for `filelock` and `transformers` under D-124.
  Standardized hashed text to LF.
- Protected run registry writes, the one-time calibration receipt, and sealed
  error-analysis inputs. Corrected model-card provenance and added the primary
  ReviewInsight result and a supplemental G4 reliability figure.
  [Workspace audit](reproducibility/reviews/workspace_audit_20261210.md)
- Completed R03, R04, and R05 on the tagged `release-1` commit (`4cab208`, PR #175). All 61 frozen G2a and G2 entries stayed unchanged:
  - Rebuilt the deterministic M4 + I2 release bundle (`bundle_id` `8d0004773519`) and built the `linux/amd64` image `viettrust:release-1`.
  - Verified the local 2 vCPU / 4 GiB container: 190/190 manifest files, UID/GID `10001`, clean `pip check`, 14.47 s offline warm-up, fail-closed tamper refusal, HTTP 200 checks, and Playwright Edge checks (`reproducibility/release/r03_docker_checks.json`).
  - Pushed `viettrust:release-1` to the private ACR (`adminUserEnabled = false`). Updated Azure Container App `viettrust-demo` by digest `sha256:dc88bb24d459bb9722620c4b1eeab00bb7b2b35e3662868c28096b105f2209cc` with `VIETTRUST_ENABLE_PRODUCT_IMPORT=1`, `spendingLimit = On`, `log_destination = null`, 2 vCPU, 4 GiB RAM, and scale 0 to 2.
  - Verified cloud HTTP smoke, Playwright Edge checks, and zero-replica cold start (26.37 s <= 120 s) on the Azure URL (`reproducibility/release/r04_azure_deployment.json`).
  - Ran the 5-minute, 2-user load test (`scripts/load_test.py`) on Azure with authored text only. Every endpoint met `SYSTEM_SPEC §7`: `analyze` p95 0.8903 s, `explain` p95 1.8655 s, `product/analyze` (50 reviews) p95 6.7032 s, `batch` (200 rows) max 2.9692 s, and local container cgroup peak memory 2.7049 GiB (`reproducibility/release/r05_load_test.json`).
  - Updated `reproducibility/release.md`, `reproducibility/README.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/submission_checklist.md`, `docs/WEB_DEPLOYMENT_VI.md`, and `configs/deployment/azure_container_apps_v1.yaml`. R06, R07, and W02–W04 remain open.
- Added D-123: the team writes no Vietnamese final report; the reviewed English model report
  `02-model-report.pdf` covers W01 (#148). Updated `docs/ROADMAP.md`, `docs/DELIVERABLES.md` (§1, §4 kept as
  history), `docs/IMPLEMENTATION_PLAN.md`, `docs/submission_checklist.md` and `docs/PROJECT_STATUS.md`.
- Recorded in `docs/PROJECT_STATUS.md` and `docs/submission_checklist.md` that PR #172 fixed the
  model report and that the team reviewed its main content on 2026-12-10. Submission (W04 `#151`) and
  the final report (W01 `#148`) stay open.
- Fixed content errors in the model report and rebuilt `02-model-report.pdf`: Table 11 now names
  the `NO-SPAM` recall metric of the repeated-characters row (2,911 gold `NO-SPAM` reviews, ML_SPEC
  §11) instead of calling it macro-F1; Tables 18 and 19 lose two Vietnamese words; Section 2.1 and
  Table 1 state the R1 Dev exception; Section 6.1 limits the C1 claim to M2w; the RQ3c text and
  Table 23 describe κ as first pass versus AI-assisted second pass (Live v1); Section 5.1 reports
  the minimum validation NLL of each curve. `tests/test_model_report.py` adds three regression tests.
- Corrected Appendix B (Use of AI Tools) of the model report: it now states the N18 suggestions
  (D-110), the AI-drafted second annotation pass and the meaning of its agreement values (D-119),
  and the GPT-6.2 Sol consensus proposals (D-120). Rebuilt `02-model-report.pdf`.
- Updated the R02, R09 and R10 rows in `docs/ROADMAP.md`, `docs/PROJECT_STATUS.md`,
  `docs/submission_checklist.md` and `reproducibility/release.md`: PR #168 merged them at `15b8bfd`
  on 2026-12-10 (issues `#140–#142` closed).
- Updated the Model report rows in `docs/PROJECT_STATUS.md` and `docs/submission_checklist.md`:
  PR #167 merged the report at `b27e8b8` on 2026-12-10. Submission is still open (Appendix B
  review, W01 `#148`, W04 `#151`).
- Added the English model report `docs/reports/model_report/` (`02-model-report.pdf`, D-117) on the
  data-report template. `scripts/model_report_assets.py` and
  `src/reviewtrust/evaluation/model_report.py` generate all tables, figures and number macros from
  `reproducibility/metrics/*.json`. `scripts/export_learning_curves.py` and
  `src/reviewtrust/evaluation/learning_curves.py` export the verified per-epoch fold histories to
  `reproducibility/metrics/learning_curves.json` (D-122). `tests/test_model_report.py` covers
  formatting, registered claims, privacy and drift of the committed LaTeX tables.
- Completed R02, R09, and R10 locally on top of merged R01/R08 (`7b7e987`) without modifying any frozen G2a or G2 file:
  - Added whole-word mask occlusion (`src/reviewtrust/explain/occlusion.py`), `POST /api/v1/explain` (4 requests/minute/peer, 30 s deadline that keeps the baseline prediction on timeout), verified G4 model-card extraction (`src/reviewtrust/serving/model_card.py`), review explanation highlights in `web/review.html` and `web/js/review.js`, and the live model page `web/model.html` and `web/js/model.js` (R02).
  - Added the feature-flagged Tiki product importer (`src/reviewtrust/serving/importer.py`, `POST /api/v1/product/import`, default OFF via `VIETTRUST_ENABLE_PRODUCT_IMPORT=0`, strict URL allow-list, ID-only upstream calls, 1 request/10 s peer limit, 1 request/s upstream pacing, PII masking, and zero persistence) and the dashboard import panel in `web/index.html` and `web/js/product.js` (R09). Re-checked `tiki.vn/robots.txt` on 2026-12-10 and verified one live Tiki product demo (23 sanitized reviews, aggregate metrics only).
  - Added synchronous CSV batch scoring (`src/reviewtrust/serving/batch.py`, `POST /api/v1/batch`, `multipart/form-data`, 1 MiB and 200-row caps, 2 requests/5 minutes/peer, 120 s deadline, JSON and formula-safe CSV output with zero review text echoed), the batch page (`web/batch.html`, `web/js/batch.js`, `web/js/batch-contract.mjs`), consistent 5-page navigation, unit/API/Node/Playwright tests, and `.github/workflows/ci.yml` coverage for `tests/web/batch.test.mjs` (R10).
- Completed R01 and R08 on the merged G4/E06 baseline (`108cbd7`):
  - Added `scripts/build_bundle.py`, `src/reviewtrust/serving/release_bundle.py`,
    `src/reviewtrust/serving/neural.py`, and `scripts/smoke_test.py` to build,
    verify, and smoke-test the immutable M4 + I2 release bundle (`bundle_id`
    `a94fecde69ca`, deterministic across rebuilds, CPU `fp32` parity
    `2.41e-8 <= 1e-4` against sealed G4 Test predictions).
  - Updated `src/reviewtrust/serving/app.py`, `src/reviewtrust/serving/schemas.py`,
    `web/index.html`, and `web/js/product.js` so `/api/v1/model` exposes
    `backbone`, `window_policy`, and the bundle `insight_threshold`, zero-content-token
    reviews return `EMPTY_REVIEW`, `aggregation.json` lists only the validated
    category under `supported_categories`, and the dashboard uses the pinned
    category selector, shows `bundle_id` in the footer, links to `/about.html`,
    validates product responses, and passes offline Playwright checks on the
    release bundle.
- Added `src/reviewtrust/evaluation/error_analysis.py`,
  `scripts/run_error_analysis.py`, and synthetic unit tests in
  `tests/test_error_analysis.py` to compute E06 (`#137`) post-Test error
  analysis strictly from sealed Test-event predictions without re-running
  any model. Exported leak-checked aggregates to
  `reproducibility/metrics/e06_error_analysis.json`, authored the redacted
  and paraphrased report `docs/reports/E06_ERROR_ANALYSIS_VI.md`, and
  synchronized project status documents.
- Executed the single coordinated Gate G4 Test event (`E03`, `E04`, `E05`,
  `E07`, `E08`, `E09`) once on clean `main` (`70ff9b5`) in pure `fp32`
  after verifying all three N13 I2 checkpoints from Minh (`PREFLIGHT_EXIT = 0`),
  exported six leak-checked public aggregate JSON files to
  `reproducibility/metrics/`, appended the 72 private phase SHA-256 hashes
  and 6 public export hashes to `reproducibility/freeze.md`, and updated
  project status documents (`E06` error analysis and G5 remain open).
- Added `src/reviewtrust/evaluation/test_event_stats.py`,
  `scripts/export_test_metrics.py`, and synthetic tests in
  `tests/test_test_event_stats.py` to compute E04 statistics (C1/C2 paired
  product-cluster bootstrap, two-sided p-values, Holm-Bonferroni adjustment,
  three-seed mean/SD for M4/M5/R1, and Wilson recall intervals) and export
  six write-once, leak-checked public aggregate JSON files after verifying
  `event_receipt.json` checksums. G4 remains pending.
- Added the E03/E07 script and notebook, local prerequisite checks, and
  saved-prediction replay for the single Test event. Synthetic runs use a separate directory.
- Locked all 1,318 A05/A06 labels in four private JSONL files. D-120 records
  the team's approval of the 570 GPT-6.2 Sol proposals. G4 is still pending.
- Recorded local A05/A06 intake. The official importer accepted all 1,318
  SV1 items. A manual check confirmed that the percent sign belongs in
  both flagged evidence spans. D-119 records the team's decision to use
  the AI-assisted SV2 labels that Minh reviewed. The pre-adjudication
  comparison found 570 differences.
- Added synthetic checks for A05/A06 draft conversion and agreement.
  Prepared four private SV2 task bundles and local Label Studio projects.
  Recorded the bulk acceptance of the SV2 AI-assisted labels and the
  validated private handoff.
- Completed **E01** (`#129`) and **E02** (`#130`, gate **G3**) after `design-freeze` (`717cb55`), recorded **D-118**, and preserved all 61 frozen G2a/G2 SHA-256 files byte-for-byte:
  - Fixed `src/reviewtrust/data/annotation_io.py` (`live/v3/viettrust_live_v3.json` matching `reproducibility/LIVE_V3_FACTS.json`) with regression tests in `tests/test_annotation_io.py`, and exported SV1's blind A06 package (`382` items: `178` Live v1 + `37` Live v3 + `167` Anchor) privately to `data/annotations/labelstudio/spam_live.SV1`.
  - Added pickle-free classical registry export/load (`src/reviewtrust/models/classical_registry.py`, `.npy` with `allow_pickle=False`, UTF-8 LightGBM `booster.txt`), full-Train neural refit (`src/reviewtrust/training/refit.py`, `configs/refit_v1.yaml`, `scripts/run_refit.py`), label-free held-out pre-segmentation (`src/reviewtrust/text/presegment_heldout.py`, `configs/text/presegment_heldout_v1.yaml`, `scripts/presegment_heldout.py`), one-time `fp32` Dev calibration (`src/reviewtrust/training/calibration_run.py`, `configs/calibration_v1.yaml`, `scripts/run_calibration.py`), and synthetic CPU test suites (`tests/test_classical_registry.py`, `tests/test_refit.py`, `tests/test_presegment_heldout.py`, `tests/test_calibration_run.py`).
  - Executed E01 on RTX 3070 Laptop (`code_commit = df7f9c2`, `code_dirty = false`, `held_out_used = false`, `2,309.07 s` total): 7 classical models (`parity_max_abs_error = 0.0`), 8 neural models (`18` epochs total, saved as finite `float32` `.safetensors`), and 3 verified N09 R1 checkpoints; published aggregate metadata and checksums to `reproducibility/metrics/e01_refit.json`.
  - Executed E02 label-free pre-segmentation (`23,855` rows, `29,633` round-trip verified fields, `0` empty fields, `labels_read = false`) into separate private cache `data/interim/segmented_heldout_v2.parquet` (`reproducibility/metrics/heldout_presegment.json`), then ran ViSpamReviews Dev (`1,589` rows) strictly once in pure `fp32` (autocast off, TF32 off, `code_commit = 93ad34f`, `code_dirty = false`, `test_used = false`): M4 seed 42 `T = 1.212031` (`applied = true`, NLL `0.280986 -> 0.270818`, Brier `0.141166 -> 0.137506`, ECE15_top `0.041002 -> 0.022507`, ECE15_q `0.035934 -> 0.024136`, macro-F1 `0.682440`); M5 seed 42 `T = 1.342032` (`applied = true`, NLL `0.335243 -> 0.306936`, Brier `0.162554 -> 0.153672`, ECE15_top `0.059338 -> 0.040626`, ECE15_q `0.054988 -> 0.038815`, macro-F1 `0.668695`). Published `reproducibility/metrics/calibration.json` and `reproducibility/e01_e02/README.md`, and synchronized `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/submission_checklist.md` and `reproducibility/README.md`.
- Recorded D-116 (N10: do not promote M5 per ML_SPEC §7.4; select `M4 + I2` runtime with verified Linux 2 vCPU / 4 GiB CPU budget; keep M5 in the Test registry for RQ1) and D-117 (N12: added official brief `docs/course/ml-model.pdf`, clarified that no separate pre-G2 progress report is required, scheduled `02-model-report.pdf` after G4 with Test results, and recorded the official Moodle deadline `12/12/2026 23:30` with `21:30` internal buffer).
- Finalized the G2 ReviewGuard design freeze record (`reproducibility/freeze.md`, N11) with complete ML_SPEC §9 inventory, verified `final_epochs` (`M4=2`, `M5=2`, `M4-V=2`, `M4-B=4`), full Test registry and 36 verified SHA-256 hashes on `main` (`eed9cf3`) for annotated tag `design-freeze`, unblocking A06, E01 and E02.
- Fixed post-`insight-freeze` CI failure (`test_cli_refuses_locked_exports_without_reading_data`, run `48121996425`): hardened `git_gate` to fail closed on `OSError`, hardened `require_gate` to require a strict boolean `True`, parameterized `scripts/annotation_export.py` and `scripts/annotation_import.py` `main()` for gate-independent CLI testing without weakening production checks, and added isolated Git ancestry and fail-closed subprocess tests in `tests/test_annotation_io.py`.
- Fixed three defects in `scripts/validate_docs.py` and `docs/IMPLEMENTATION_PLAN.md`: parsed CommonMark fenced code blocks line-by-line and converted the B09 prompt block to a four-backtick fence so inline ```` ```json ```` no longer swallows 56 headings (including Section 6) and skips link validation; excluded `.venv-gpu` (and all `.venv*` directories) from doc walks; reconfigured stdout to UTF-8 on Windows to prevent `UnicodeEncodeError` when running `python -I scripts/validate_docs.py .`; added regression test `tests/test_validate_docs.py`.
- Synchronized `reproducibility/freeze.md` (`G2a — FROZEN`, tag `insight-freeze` `8391b836` on `9464533`), `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/submission_checklist.md`, `docs/LOCAL_GPU_VI.md`, `docs/WEB_DEPLOYMENT_VI.md`, `docs/G2A_MINH_VI.md`, `README.md` and `reproducibility/README.md` with merged PRs #153/#155/#156/#157, closed issues `#113–#120/#122/#126/#127`, Minh's verified RTX 4060 CUDA run, and complete `reproducibility/metrics/` indexing.
- Finalized the G2a freeze record (`reproducibility/freeze.md`, N20) with verified SHA-256 hashes on `main` (`133a5d4`) for tag `insight-freeze`, and marked G2a deliverables (B09, B10, B12, N13, N14, N15, N19, N20) complete to unblock A05.
- Implemented and ran N09 (`R1` authors' PhoBERT recipe, 3 seeds under the registered Dev exception) and N16 (M5 context-sensitivity probe on `gcv3_product` seed 42 and three remaining M5 controls `category_only`, `description_only`, `no_copy_signal` on `cv3_row` seed 42), recorded D-115, and added aggregate evidence in `reproducibility/metrics/r1_dev.json` and `reproducibility/metrics/context_probe.json`.
- Updated `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/submission_checklist.md` and `reproducibility/README.md` with N09, N16 and the merged PR #155 state.
- Corrected B12 service references and evidence support for gold SPAM-2
  reviews. Documented the metric in ML_SPEC §17.
- Corrected product-report warnings for the M1 trial bundles and review-only
  M4. Added API, dashboard and smoke coverage for these warnings.

- Recorded D-114 and restricted the N19 audit exception to the two approved term and aspect pairs.
- Paired end-to-end scores and references by product ID. Added regression tests
  for reordered products, invalid product IDs and unknown policy names.
- Included the product dashboard tests in CI. Added an N19 audit for whole-term
  conflicts with the aspect lexicon.
- Recorded the N19 term conflict and the B12 input checks that need review before G2a.
- Updated the G2a handoff with the local dashboard result and the missing CI tests.

- Applied D-113 to I1 and I2 evidence selection. Added tests for exact ties,
  duplicate clauses, original offsets and reviews with no clauses.
- Recorded the MatchGate Dev result and configured the trial to display match results.

- Recorded the verified A04 Dev handoff from Huy to Minh.
- Added the complete I2 screen and the recorded ReviewInsight runtime scores.
- Recorded the I1 and I2 evidence ties from the UIT Dev rerun.
- Added the CPU benchmark for the M4 and I2 endpoint and the four-encoder memory check.
- Recorded the I2 choice after the CPU benchmark and the evidence tie in the MatchGate review.
- Corrected the G2a Dev data boundary, CPU budget checks and end-to-end metrics.
- Added a private I2 logit export and checks for the full set of registered fits.
- Made the product dashboard the local home page and corrected the product request schema.

- Added the I2 Train/Dev screen runner and tests for the registered Dev selection rule (N13).
  The timing and screen results are tracked separately from the implementation.
- Added the product-report rules, endpoint and trial dashboard (B09 and B10).
- Added end-to-end policy tests, evidence evaluation and Dev decision tools (B12, N14, N15 and N19).
- Added the G2a runbook, local evidence and freeze checklist. Documented the pending A04 files, I2 results and shared approval.

## Unreleased — 2026-12-08 (shared local CUDA lock, D-112)

- Added tracked `requirements-cuda.lock` (`torch==2.15.0+cu132`, CUDA 13.2) with the same package pins as `requirements.lock` so Huy (RTX 3070 Laptop) and Minh (RTX 4060, requires NVIDIA driver `>= 580`) use one local GPU environment (D-112).
- Added `tests/test_cuda_lock.py` to keep `requirements-cuda.lock` synchronized with `requirements.lock`.
- Kept `requirements.lock` (CPU) for GitHub Actions CI and kept Azure Container Apps CPU (2 vCPU, 4 GiB, D-93) for public web serving. Updated `docs/LOCAL_GPU_VI.md`, `docs/KAGGLE_SETUP_VI.md`, `docs/PROJECT_GUIDE_VI.md`, `docs/ROADMAP.md`, `CONTRIBUTING.md`, `README.md`, `docs/IMPLEMENTATION_PLAN.md` and `docs/PROJECT_STATUS.md`.

## Unreleased — 2026-12-07 (N18 answers)

- Recorded 200 N18 answers from Huy's confirmations in chat (D-111). All four transforms passed the Train spot check. Froze `robustness_v1.yaml` and recorded the counts and configuration hashes.
- Recorded Huy's confirmation that he checked all 200 pairs. Updated the CI status after the repository became public.

## Unreleased — 2026-12-05 (N18 review procedure)

- Recorded D-110: for the N18 spot check, the coding agent suggests an answer for each of the 200 items, and Huy reviews and decides each item. Huy's answer is the final answer. The rejection rule of D-109 does not change. The suggestions and the review view stay private in `artifacts/n18/`.
- Updated the N18 rows of PROJECT_STATUS and IMPLEMENTATION_PLAN.

## Unreleased — 2026-12-05 (GitHub issue tracker reset)

- Closed all 66 old task issues (#15–#80). The 27 issues of completed tasks have a comment with the evidence. The other 39 issues point to their new issues.
- Opened one new issue for each of the 39 remaining tasks (#113–#151). Each issue has the owner, tier, gate and done condition from ROADMAP, and the gate labels `G2a`, `G2`, `G3-G4` and `G5`. Opened and pinned the plan issue #112, which lists them in gate order.
- Linked #112 from CONTRIBUTING and the submission checklist. ROADMAP and the checklist stay the source of truth (D-54).

## Unreleased — 2026-12-05 (N07, N08 and N17 results)

- Recorded the N07/N08 result: 30 fits on commit `205cc6e` with a clean tree, 2.99 h of fit time. The M5 learning rate is 2e-5 (no edge rule). Pooled OOF macro-F1 is 0.7419 ± 0.0035 on `cv3_row` and 0.7259 ± 0.0048 on `gcv3_product`. The paired product-cluster bootstrap gives M5 − M4 +0.0126 [0.0048, 0.0201] on `cv3_row`, +0.0030 [−0.0108, 0.0171] on `gcv3_product`, and M5 − M5 shuffled +0.0092 [0.0009, 0.0170]. Added aggregate evidence in `reproducibility/metrics/rq1_cv.json`. The promotion inputs are recorded; N10 decides.
- Added `configs/eval_oof_v1.yaml` and recorded the N17 result: seed-42 `gcv3_product` OOF logits of M4 and M5 for 386 VietTrust-Eval rows and 167 VietTrust-Anchor rows, on commit `9af9dc9` with a clean tree. Added counts and hashes in `reproducibility/metrics/eval_oof.json`. The logits stay private.
- Recorded that the N18 spot-check sheet exists and waits for Huy's answers. The registered sample has no `SPAM-1` row.

## Unreleased — 2026-12-05 (N06 result, N07/N08, N17 and N18 runners)

- Recorded the N06 result: E(x) for 14,284 of 14,284 Train rows, so `M4_E` is not needed. 1,637 unique descriptions, 3,402 windows, token coverage mean 0.9941 and minimum 0.3211; 30 descriptions have more than four windows. Run on commit `393a8ae` with a clean tree. Added aggregate evidence in `reproducibility/metrics/description_cache.json`.
- Added `training/context_cv.py`, `configs/neural_context_v1.yaml` and `scripts/run_context_cv.py` for N07 and N08: the M5 learning-rate screen with the edge rule, `cv3_row` and `gcv3_product` with three seeds, the shuffled-description control, the paired product-cluster bootstrap, `final_epochs` and the seed-42 fold models for N17. The runner verifies the N03–N06 summaries by hash before corpus access. Promotion inputs are computed; N10 decides. No N07 corpus fit has run.
- Added `training/eval_oof.py` and `scripts/run_eval_oof.py` for N17: seed-42 `gcv3_product` out-of-fold logits for VietTrust-Eval and VietTrust-Anchor rows. The config waits for the N07 summary hash. No N17 run has happened.
- Added `evaluation/robustness.py`, `configs/robustness/robustness_v1.yaml` (status `proposed`), `configs/robustness/teencode_v1.yaml` (25 entries chosen by Huy) and `scripts/robustness_spot_check.py` for N18. The spot-check sheet excludes VietTrust-Eval and VietTrust-Anchor rows. The config is frozen only after Huy's manual check.
- Recorded D-108 (readings of ML_SPEC §7 for N07 and N08) and D-109 (readings of ML_SPEC §11 and the teencode dictionary for N18).
- Added CPU tests with synthetic data for the three runners and the four transforms.

## Unreleased — 2026-12-05 (N05 result, N06 runner, local checks instead of CI)

- Recorded the N05 result: M4 on `gcv3_product`, 9 fits on commit `ee9ac48` with a clean tree. Pooled OOF macro-F1 is 0.7353 ± 0.0191 (three seeds) against 0.7381 ± 0.0110 on `cv3_row`. Added aggregate evidence in `reproducibility/metrics/m4_group_cv.json`. The seed-42 fold models stay for N17.
- Added `training/description_cache.py`, `configs/description_cache_v1.yaml` and `scripts/run_description_cache.py` for N06. The runner verifies the N03 summary and `B*` before corpus access and records the context-eligibility count (DATA_SPEC §10). No N06 corpus run has happened yet.
- `_description_cache` now also reports `coverage_below_one`, `windows_total_max` and `descriptions_over_four_windows` (ML_SPEC §6.2 step 4). The cache arrays are unchanged.
- Recorded D-107: the submission does not require a green CI run, because GitHub Actions cannot start jobs on this account. The evidence is the local checks on the submitted commit. Updated DELIVERABLES §7, the submission checklist, PROJECT_STATUS and CONTRIBUTING.

## Unreleased — 2026-12-05 (N05 runner)

- Added `training/group_cv.py`, `configs/neural_group_v1.yaml` and `scripts/run_m4_group_cv.py` for N05 (M4 on `gcv3_product`, three seeds). The runner verifies the N03 and N04 summaries by hash before corpus access, keeps the seed-42 fold models with their SHA-256 for N17 and writes an aggregate-only row/group table. It selects nothing.
- Added an optional `keep_best` flag to the checkpoint cleanup in `training/screen.py`; N03 and N04 behavior is unchanged.
- Added CPU tests with synthetic data. No N05 corpus fit has run.
- Recorded in PROJECT_STATUS that GitHub Actions has not run since PR #107 (account spending limit); evidence is local only.

## Unreleased — 2026-12-05 (one submission deadline, no weekly deadlines)

- Added `docs/submission_checklist.md`: the only deadline (final submission, 12/12/2026 21:30), the five deliverables, the remaining tasks in gate order with owners and tiers, the rules that cannot be cut, the registered cut order and a final pre-submission check.
- Removed weekly deadlines and future week dates from PROJECT_SPEC §10, ROADMAP, IMPLEMENTATION_PLAN, PROJECT_GUIDE_VI, ML_SPEC §9, DATA_SPEC §14.3 and DELIVERABLES (D-106). Gate order, owners, scope tiers and protocol rules are unchanged. Completed dates stay as history.
- Replaced the "move the Test event to week 12" fallback: the default is to wait for A05 before the single Test event. Running it without complete A05 is a recorded last resort that loses Minimum-tier items and is reported as a failure.
- Removed week numbers from the annotation guideline (version 3.3.0 and its rules unchanged).
- Recorded the open question about a separate progress report 2 (N12).

## Unreleased — 2026-11-21 (N04 result, G0/G1, G2a delay, course submissions)

- Recorded the N04 loss study (D-103): L1 and L2 are both below L0, so L0 stays. Added aggregate evidence in `reproducibility/metrics/loss_study.json`.
- Recorded Minh's confirmation of G0 and G1 acceptance (D-103).
- Recorded the decision to delay G2a to 27/11 and keep its full scope (D-104). The week-10 Test-event rule stays.
- Recorded the week-3 proposal and week-6 Data report submissions (D-105). B06 is complete; DELIVERABLES §3 and the week-6 draft now state that the course required no separate progress document.

## Unreleased — 2026-11-21 (N04 runner)

- Added `training/loss_study.py`, `configs/neural_loss_v1.yaml` and `scripts/run_loss_study.py`. The runner verifies the N03 seed-42 L0 baseline by hash before corpus access, fits L1 and L2, applies `choose_loss` and runs seeds 13 and 2026 only if a loss replaces L0.
- Added CPU tests with synthetic data for the recipe check, baseline tamper and row checks, both decision paths, session limits, resume and output safety. No N04 corpus fit has run.
- Documented the runner interface and commands in IMPLEMENTATION_PLAN and the status in PROJECT_STATUS.

## Unreleased — 2026-11-21 (N04 `choose_loss`)

- Added `choose_loss`, `LossScores` and `LossDecision` to `training/selection.py`. The function applies ML_SPEC §7.3 step 4 and D-102 with exact decimal comparisons and records a reason code for each candidate.
- Added CPU tests for each boundary, the D-101 thresholds and a randomized check that D-102 never changes the keep/replace outcome. The N04 runner is not implemented yet.

## Unreleased — 2026-11-21 (N04 choice rule)

- Registered D-102 before any N04 fit. When L1 and L2 both pass the L0 replacement threshold, L2 is selected only if it exceeds L1 by more than `max(0.005, SD_L0)`; otherwise L1 is selected. The keep/replace outcome of ML_SPEC §7.3 step 4 does not change.
- Added references to D-102 in the N04 task description and the project status.

## Unreleased — 2026-11-21 (status consistency after D-101)

- Removed stale "G1 pending" and "machine hours pending" statements from PROJECT_STATUS, ROADMAP (N01/N02), IMPLEMENTATION_PLAN and the local GPU guide. These statements contradicted D-101.
- Kept `viettrust-week6-huy.ipynb` and its outputs unchanged, because D-75 and `reproducibility/week6/README.md` use the file and its SHA-256 as N02 evidence.

## Unreleased — 2026-11-21 (G1 acceptance and N03 backbone screen)

- Recorded Huy's report of G1 acceptance and a dated N03 readiness file with the public review URL and the local GPU budget. Kept the 2026-11-13 readiness file as a historical record.
- Recorded the completed N03 screen (39 local fits). `B*` is PhoBERT-base at learning rate 2e-5, and `SD_L0` is 0.011028. Added aggregate evidence in `reproducibility/metrics/backbone_screen.json`; predictions and logits stay private. D-101 records the result and its limits.
- Updated project status, roadmap, implementation plan, Week-7 guide, README and evidence index. Listed N04/N05 as Huy's next step and the overdue G2a decision as a team item.

## Unreleased — 2026-11-15 (Data report final presentation)

- Shortened the calibration kappa paragraph to its reporting rule and omission count. Preserved the mathematical distinction and three label names in a footnote.
- Compacted the n-gram method, caption and interpretation. Kept its introduction and Figure 4 on printed page 25 and let the interpretation continue into the conclusion on page 26. Shortened the conclusion without changing claims and removed its forced page break. References retain a separate page.
- Rebuilt the PDF and standalone source ZIP without changing body font, figure dimensions, results, labels, calculation rules or scientific gates. D-100 records this presentation revision.

## Unreleased — 2026-11-15 (Data report kappa reporting correction)

- Corrected the report's claim that all nine omitted calibration kappas are mathematically undefined. Six are undefined and three are zero but omitted by the existing reporting rule. Clarified the corresponding dev split of five undefined and four defined zeros.
- Verified all 60 aggregate pair tables against exact Cohen kappa calculations, installed scikit-learn and the existing implementation. Kept calculation rules, stored metrics, labels and gates unchanged.
- Replaced introductory exchange history with the annotation method and added a dev agreement summary with explicit units. Updated the source evidence index and related current documentation. D-99 records the correction.

## Unreleased — 2026-11-15 (Data report annotation wording)

- Recorded Huy's clarification that both annotators jointly reviewed content, discussed differences, and agreed on final labels (D-98). Preserved SV1 provenance, independent annotations and earlier receipts.
- Revised the report to explain agreement before adjudication, conditional polarity agreement, evidence-span differences and the MATCH/NONE distinction. Kept export checks in reproduction records and distinguished consensus from independent semantic validation.
- Clarified planned context-aware behavior and occurrence ranking versus review coverage in the term figure. Updated related documentation and prepared a rebuilt PDF and source ZIP. This revision changes no labels, measurements, runtime behavior or scientific gate.

## Unreleased — 2026-11-14 (Data report layout)

- Removed decorative section rules through a report-local override. Added separation between prose-table rows and kept numeric-table typography unchanged.
- Improved long-table pagination, kept the directory tree on one page, and adjusted figure placement. Separated figure titles from method notes and shortened the display-method and interpretation paragraphs without changing scientific meaning.
- Rebuilt the PDF and source ZIP. Recorded layout verification separately from the PR #96 evidence and preserved the original template, figure data, statistics and private annotations.

## Unreleased — 2026-11-14 (joint dev adjudication)

- Recorded Huy's confirmation that both annotators agreed to adopt SV1 for dev. Created and validated separate private adjudicated files for 84 aspect records, 168 match records and 10 product types. Preserved independent annotations and pre-adjudication agreement.
- Marked A04 complete and `completed.eval_dev=true`, with evidence in D-95. Updated current guides, project status and the Data report. Test and Live/Anchor completion flags remain false.

## Unreleased — 2026-11-14 (Data report revision and organization)

- Revised the English Data report from Minh's feedback: clarified research terms, dates and populations; removed internal task instructions and the unrelated lowercase experiment. Preserved numerical aggregates and scientific constraints.
- Moved the final PDF and source ZIP beside the LaTeX source under `docs/reports/data_report/`, and the assignment into `docs/course/`. Removed superseded report build intermediates after verification.
- Stored the supplied calibration export privately, recovered all 50 SV2 annotations and reproduced the earlier annotation hash and agreement. Validated the four additional dev files, matched aspect UI/JSONL records and calculated agreement before adjudication. A04 now awaits human adjudication.
- Verified PR #94 merge and successful PR checks; synchronized current status without claiming web deployment, submission or gate completion.

## 2026-11-14 — Azure demo deployment (D-93)

- Recorded Minh's Azure for Students registration report and selection of Azure Container Apps instead of Cloud Run. Updated current plans, specifications, status, handoff and deployment guide. Added a preparation-only Azure config.
- Deployed the verified Docker image to Azure Malaysia West with a private Basic registry, pull-only managed identity, HTTPS and 2 CPU/4 GiB with zero to two replicas. Verified the student spending limit and USD 10/month budget notifications. Public web/API and real-model smoke passed. Recorded REST log-destination and Express revision-name corrections.
- Preserved model bytes, historical evidence and scientific gates. Browser layout, credit balance/expiration, CI/merge and final release audits remain separate.

## Unreleased — 2026-11-14 (Goal 4 review web and trial packaging)

- Recorded Minh's manual local-UI acceptance and authorization to continue B11. Kept automated browser evidence separate. Installed Docker Desktop and Google Cloud CLI. Added explicit runtime pins for cloudpickle, opentelemetry-api and tzdata from the main lock after the first Linux build exposed their transitive resolution; added a dependency-closure check.

- Added Vietnamese review and about pages with same-origin API integration, four probability bars, API decision states, uncalibrated M1 warnings and safe DOM rendering. Added Unicode, transport, stale-response and UI controller tests without a frontend build.
- Served the web directory after API routes and redirected the trial home to the review page under D-92. Kept inference, model bytes and preprocessing unchanged.
- Added a digest-pinned Dockerfile, a runtime lock subset, a private context builder, image integrity checks, a single-worker entrypoint and a Cloud Run runbook. Fixed Linux PyJNIus startup by setting JAVA_HOME to the installed JRE 17. Verified real-model Docker HTTP smoke, non-root execution, offline warm-up and readiness rejection of a corrupted disposable bundle copy. Measured local fresh-container startup at 4.299 seconds. Cloud login, identity, budget and public deployment remain pending; Minh chose cloud login later.
- Reviewed tracked Markdown for Goal 4 consistency. Updated current status, roadmap, implementation steps, README, C_none/B04 guidance and release evidence. Preserved historical snapshots and group gates. New English text is STE-INSPIRED.

## Unreleased — 2026-11-14 (review API branch integration)

- Resolved conflicts with main while retaining strict model export checks, shared experimental loading, API safeguards and both verified model paths.
- Assigned API decision IDs D-88/D-89/D-90 under D-91. Preserved the research IDs, numerical evidence and dated JSON snapshots.
- Kept main's Data report and GPU documentation and added the existing API delivery to current status. The integration remains local until the merge commit is created and pushed.

## Unreleased — 2026-11-14 (B04 C_none default)

- Reviewed Goal 3 against the original B04 request before handoff. Fixed background logging that reported expected EMPTY_REVIEW/TEXT_TOO_LONG errors as inference failures. Kept HTTP 422 responses and safe logging unchanged; added regression coverage and a final handoff review.

- Selected Huy's unchanged D-82 C_none artifact for the local API under Minh's authorization and D-90. Kept the original M1 artifact and benchmark selection.
- Added a loader for the pinned candidate manifest, versioned default selection, the C word preprocessing path and truthful experimental API metadata.
- Added synthetic selection, parity and failure tests. Checked real Java/API parity and case stability. Updated startup instructions, model guidance, specifications, status and the B04 evidence record.
- Kept calibration, Test, release and group gates pending. Recorded the original API D-78/D-79 identifier conflict; D-91 later maps these to D-88/D-89.

## Unreleased — 2026-11-10 (B04 local M1 API)

- Fixed the repeated B04 review findings under D-89. Cancellation retains inference capacity until the worker finishes. Background failures are retrieved safely. Shutdown waits for tracked workers, including failed or timed-out warm-up. Excessive JSON nesting returns a client error. The documented uvicorn command disables access logs and proxy headers and enables the versioned safe metadata logger. Added real-server privacy/rate-limit tests and worker lifecycle regressions. Recorded the native-worker shutdown limit and removed obsolete local-server commands.

- Added the strict FastAPI B04 slice for one-review M1 inference, with verified startup-only bundle loading, D05 segmentation, full probability checks, bounded concurrency, rate limits, safe errors and security headers.
- Added synthetic API/bundle/decision tests and a real M1 plus Java smoke check. The real smoke records bundle `9c7d990c280a`, five successful endpoints and zero direct/API probability difference without saving prediction values.
- Hardened the B04 review after code review: expired peer keys no longer accumulate in the rate limiter; startup verifies the M1 Train identity and exact D05 preprocessing source hashes; probability responses require the fixed four-label distribution; unexpected failures keep the safe error shape and security headers. Kept direct-peer rate limiting for B04 under D-88; trusted-proxy handling remains part of B11.
- Recorded D-88 for the M1-only diagnostics and usability boundary. Updated current status and PowerShell instructions. Frontend, Docker, Cloud Run, final runtime selection, Test evaluation and G1 acceptance remain pending.

## Unreleased — 2026-11-14 (main integration and cleanup)

- Prepared the user-authorized integration of all pending code, documentation, aggregate evidence and the reviewed English Data report into `main` through a pull request.
- Removed 350 verified temporary files: 302 duplicate render files and 48 LaTeX build intermediates (67,437,123 bytes). Retained each duplicate's identical copy.
- Preserved private data, environments, model artifacts, frozen evidence and published documents. Updated current delivery guidance without closing scientific gates.

## Unreleased — 2026-11-14 (Data report publication review)

- Reviewed the assignment, corpus evidence, statistical methods, bibliography and source-package boundaries. Corrected UIT-ViSD4SA author names against the primary paper PDF and labeled the Unicode-quality population as all-split `P_raw`; statistical values are unchanged.
- Prepared the authorized GitHub publication on an isolated `docs/english-data-report` branch. Preserved unrelated dirty work and historical validation; no merge, deployment, submission or scientific gate closure is implied.

## Unreleased — 2026-11-14 (English Data report)

- Converted the Data report, cover, tables and figure labels to English. Used the published English proposal as a presentation reference while retaining the official template, contents page and Data-report scope.
- Moved internal evidence paths and JSON keys to the source README and provenance records. The PDF retains public scholarly references, explicit populations and methods for the team's measurements. No statistical values or corpus populations changed.
- Rechecked layout, numerical consistency and the extracted source build locally. The English validation is recorded separately from the earlier Vietnamese snapshot. No submission or project gate was completed.

## Unreleased — 2026-11-13 (course Data report)

- Added a Vietnamese Data report for `ml-data.pdf` with the instructor template at commit `d1705c3`. Kept the original style and logo. Included a requirement map, citations, source hashes and local build instructions.
- Added reproducible Train statistics and four aggregate figures. Checked corpus hashes before access, reused loaders and the verified cache, and excluded Eval/Anchor from term displays. Preserved historical evidence, private data and the existing workspace changes.
- Compiled and inspected the PDF, checked embedded fonts and rebuilt the extracted source package locally. Recorded verification in the report README and `reproducibility/data_report/`; linked the report from current project documents. Submission, annotation and group gates remain pending.

## Unreleased — 2026-11-13 (D-86 local N02 timing)

- Completed the five fixed N02 one-epoch jobs on the RTX 3070 Laptop after source, fold and cache verification. Recorded epoch, preparation, checkpoint and memory measurements; kept models and row-level artifacts private.
- Calculated four N03 planning scenarios with a separate 25% reserve. Recorded the local estimate in readiness; available hours and G1 acceptance remain pending. No N03 selection fits ran.
- Corrected the operating guide: fixed N02 timing prepares G1 evidence; N03 HPO requires G1. Aligned current local/Kaggle budget instructions with the existing specification. Preserved dated evidence, both environments, scientific contracts and uncommitted work.

## Unreleased — 2026-11-13 (D-85 local CUDA feasibility)

- Prepared a separate Python 3.11.9 / torch 2.15.0+cu132 environment for Huy's RTX 3070 Laptop GPU. Preserved the CPU lock/environment, D-84 code/configs and protected artifacts.
- Measured 21 synthetic neural conditions with pinned pretrained resources. All three M4 backbones passed batch 16 at 256 tokens. Preserved three initial AMP-skipped conditions and separate diagnostics with matching initial sequences and five subsequent measured updates each.
- Verified actual GPU checkpoint/resume on a three-epoch synthetic PhoBERT fit. Loss/update history, logits and final/best weight hashes matched the uninterrupted run exactly.
- Clarified that GPU budgets use the intended Kaggle or local hardware and its available time. Kept selection, fit counts, batch configuration and stage gates. Added a local guide and separate aggregate evidence; no corpus training, model promotion or Git delivery.

## Unreleased — 2026-11-13 (D-84 D07 and N03 preparation)

- Added a label-free D07 audit on all 14,284 Train rows with pinned tokenizers. Recorded context eligibility, row-weighted coverage and review truncation without model fitting.
- Added the finite N03 screen, strict readiness checks, pooled OOF selection, seed variation and verified resume. Prepared a clean Kaggle notebook; corpus execution and B* remain pending.
- Added opt-in latest/best checkpoint retention and safe retirement of completed N03 fold checkpoints. Existing trainer defaults and required group-CV models remain unchanged.
- Corrected Kaggle package bookkeeping: each new package writes its own manifest and preserves the immutable Week-6 report. Added a focused N03 package profile and checked private resume extraction.
- Consolidated current status, repaired damaged Vietnamese text and aligned specifications with the fixed M3 recipe, backbone preprocessing and token content masks. Recorded sample SD and the classical fit count in D-84.
- Archived two completed instruction documents, repaired references and removed verified disposable copies. Preserved scientific artifacts, user work and historical evidence; cleanup and checks are recorded in `reproducibility/week7/validation.json`.

## Unreleased — 2026-11-11 (D-83 authorized GitHub handoff)

- Prepared the authorized commit/push of the controlled baseline work to experiment/m1-lowercase. Added a Vietnamese handoff guide and authored-only probability references.
- Packaged the experimental C_none bundle and pinned segmentation resources for private transfer. Verified the extracted package with the raw inference checker; kept weights and corpus data out of Git.

## Unreleased — 2026-11-11 (D-82 integration preparation)

- Added facts CLI preflight hash and destination checks, exclusive writes and valid CLI help. Kept historical facts and manifests unchanged.
- Corrected I0 rule-hit score to 1.0 without changing polarity, pair order, offsets or the lexicon. Added behavioral regressions.
- Prepared a separate C_none integration candidate under the fixed D-81 recipe. Kept production A and the D-81 study immutable. Recorded parity checks and pending API/web acceptance.

## Unreleased — 2026-11-11 (D-81 M1 export and case-by-weight study)

- Reproduced the legacy M1 export defect before the fix. Added complete configured and fitted recipe checks before output creation. Preserved the delivered bundle and canonical model defaults.
- Added a separate experimental array schema, a shared raw-text adapter and regressions for serialization, malformed bundles, case placement, fold isolation, OOF coverage, determinism and verified resume.
- Registered four fixed C=2, seed-42 recipes on four frozen Train manifests, with a 64-fit limit. Added aggregate quality, per-class errors, raw-case stability, feature diagnostics, registered slices and exploratory product-group intervals. Kept probabilities private and production selection pending.
- Completed all 64 fold fits and 24 intervals with 2,000 valid draws each. Reproduced A/C control probabilities exactly and historical M1w metrics where available. Both C recipes had zero measured case flips; balanced weights increased false spam alarms and worsened probability metrics. Published aggregate tables and a short Vietnamese report without promoting a model.
- Completed the first-party review ledger and recorded two out-of-scope findings for their owners. Removed unsafe historical manifest-regeneration commands from current onboarding. Corrected the reporting description to use pooled OOF Macro-F1; fold mean/SD remain descriptive under the existing ML contract.
- Synchronized current documentation and preserved historical records, gates, ownership and uncommitted work. No files were deleted in D-81.

## Unreleased — 2026-11-11 (architecture review and next-session handoff)

- Added an evidence-based architecture review and a Vietnamese Codex prompt for a finite baseline study. Distinguished the M2w benchmark winner, the temporary M1 handoff, case stability and class trade-offs. Reported review coverage and limits; ran no new corpus experiment.
- Reproduced a legacy export mismatch for a non-default TF-IDF recipe on synthetic inputs. Recorded the defect and regression requirements for the next implementation; kept the existing bundle and behavior unchanged.
- Removed 2,254 reviewed temporary files, totaling 53,780,250 bytes. Kept the PDF, its renderer and all protected model, fold and historical evidence files. The first batch deletion was blocked; explicit scoped deletion succeeded. Four older cleanup paths were already absent and are not counted as removed.
- Synchronized current navigation and status. Replaced obsolete whole-tmp cleanup commands with the current record and corrected the validator's stale description. Preserved scientific contracts, historical snapshots, task ownership and gates under D-80.

## Unreleased — 2026-11-11 (controlled M1 lowercase study)

- Added an opt-in M1 experiment with both TF-IDF branches lowercased. Default calls retain case. Other model factories reject the experimental option. The legacy bundle exporter rejects representations its loader cannot reproduce.
- Ran fresh paired fits on all four frozen Train manifests with C=2 and seed 42. Recorded OOF classification, raw-case stability, preprocessing checks and authored probes in a separate aggregate report. Kept predictions private and preserved the delivered bundle, data, manifests and historical registry.
- B increased observed macro-F1 and greatly reduced case flips. Product-group SPAM-1 F1 decreased in the five-fold comparison. Retained A pending further uncertainty analysis and a separate baseline decision. No Dev/Test selection, calibration, production replacement or deployment occurred.
- Added regressions and a Vietnamese report with Windows CMD commands. Synchronized current status, roadmap, implementation interfaces, preprocessing and model guides. Kept scientific rules, task ownership, schedules and gates unchanged.
- Follow-up: added reproducible exploratory intervals from the existing OOF arrays, resampling product groups 2,000 times at seed 2026. Kept the original study snapshot and probabilities unchanged. Refit no model and made no confirmatory superiority claim.
- D-79: compared lowercasing before tone normalization and segmentation with refitted A/B controls. Added mixed-case OOF stress, C-minus-B product-group intervals and replay checks that accept new timing/commit metadata while preserving scientific identity. Kept C experimental and the delivered bundle unchanged.
- Added a shareable Vietnamese explanation of the tester's images, measured results and next steps. Prepared a local PDF, excluded generated PDFs from Git, and synchronized current guides. Kept official data, fold manifests, historical registries and D-78 evidence unchanged.

## Unreleased — 2026-11-10 (authorized Week-6 merge)

- Prepared PR #91 for Huy's explicit request to merge the pushed Week-6 branch into main. Current status and the Week-6 index point to the PR's merge commit and checks. Earlier JSON delivery fields retain their pre-merge snapshot scope.
- Rechecked the current main and branch, local validation and GitHub CI. This handoff changes no code, dataset, labels, scientific gate or completion claim.

## Unreleased — 2026-11-10 (Week-6 integration and cleanup)

- Integrated Minh's merged B07/B08 work from PR #90 into Huy's feature branch. Updated current status, specifications, guides and the progress draft with actual IB/I0/I1 Dev results and their delivery evidence. Kept group gates, API/web/deployment and B06 submission pending.
- Preserved both TF-IDF input interfaces and added a regression for equivalent features from arrays and named DataFrames. Kept registered vectorizers, fitting boundaries and saved experiment results unchanged.
- Resolved duplicate decision identifiers: Minh keeps published D-67–D-71; Huy's entries use D-72–D-76. D-77 records aliases for unchanged historical JSON/notebook snapshots.
- Identified obsolete build copies, temporary previews and duplicate check packages. Automatic approval blocked filesystem deletion; retained these files and supplied scoped CMD cleanup commands. Kept datasets, labels, model resources, canonical figures/manifests and original run evidence. Exact inventory and verification records are in `reproducibility/week6/validation.json`.
- Added the existing pinned EDA extra to the CI installation after the first pushed run reported missing Matplotlib imports in mypy. Kept type checks and tests unchanged. Updated the annotation-data index and historical setup guides to point to completed Week-6 evidence.
- Pushed the integrated branch. Both GitHub workflows passed on `7ab0d28`; CI reported 332 passed, one skipped and 11 deselected tests. Local verification reported 341 passed and three skipped tests. The delivery record retains the initial failed run and later success. The branch is not merged into main.

## Unreleased — 2026-11-10 (A04 workbook imported into Label Studio)

- Imported Huy's supplied human annotations into the three existing projects: 84 aspect tasks, 10 product-type tasks and 168 match tasks. Preserved original task data and 310 exact evidence spans, including two aspect records with no pairs. Kept the source workbook unchanged and private.
- Backed up the database, retained earlier annotations and used Label Studio's normal annotation API and JSON exporter. The existing importer validated all three final JSONL files, and their records match the workbook. No AI result file was used; annotation rules and gates remain unchanged (D-76).
- Updated current status and instructions to distinguish Huy's completed SV1 pass from pending SV2, agreement, adjudication, B06 and group acceptance. Technical validation does not establish semantic label accuracy.

## Unreleased — 2026-11-09 (CMD instructions for independent dev annotation)

- Updated Huy's existing Week-6 guide for VS Code Command Prompt, the existing 84-task aspect project and the three private A04 exports. The aspect project has no submitted tasks at this check. Preserved all tasks, labels and files.
- Explained that AI-proposed labels followed by human approval do not meet the existing independent annotation protocol in DATA_SPEC §14.3. Kept the protocol, ownership, deadlines and gates unchanged; B06 submission remains unconfirmed.

## Unreleased — 2026-11-09 (Goal 1 final verification)

- Document the PowerShell UTF-8 pipe setting and observed I1 false positives on two self-written sentences. Keep the registered model configuration and Dev scores unchanged.
- Clarify the boundary between baseline completion and later evidence selection, model persistence, runtime selection and Test tasks.

## Unreleased — 2026-11-09 (compact Goal 1 file index)

- Remove duplicate guides, narrative review files, transient inventories and obsolete configs v1–v3. Keep code, tests, config v4, resources and actual run evidence.
- Replace incoming guide links with one short file index. Update the test fixture to use config v4. Algorithms and scores do not change.

## Unreleased — 2026-11-09 (Goal 1 complete locally)

### Added

- IB, Train-span lexicon mining, itemwise review decisions and D-49 I0 rules, with actual UIT Dev results.
- I1 with the registered TF-IDF branches, thirty liblinear estimators and joint C/threshold selection.
- Resource/schema validation, convergence checks, complete snapshots and an aggregate-only saved-run checker.
- A task guide that explains inputs, processing, outputs and verification. B07/B08 complete locally under D-70.
- Versioned review/resource/config metadata and a consolidated handoff. Source hashes, terms, decisions, thresholds and Dev scores are unchanged.
## Unreleased — 2026-11-07 (N02 records received and A03 confirmation)

- Remove completed Week-6 preparation from the README next steps and update the reproducibility index to include the verified GPU evidence.

- Verified the retained 17,419-byte N02 metadata archive: exactly 12 JSON files, consistent registry/config/result records, expected fingerprints and matching runtime source. Preserved both this measurement set and the earlier notebook snapshot; their timings differ. The Target budget decision remains unchanged.
- Recorded Huy's confirmation that A03 discussion is complete and A04 has not started. Huy's dedicated technical tasks are complete by existing evidence; shared A04/B06 work and group gates remain open. Week-6 code is still local.

## Unreleased — 2026-11-07 (N02 CUDA evidence and D-75 budget)

- Clarified N02 retention: preserve the notebook and original run/config/result JSON files. Downloading temporary timing checkpoints and cache arrays is optional; a small metadata archive is sufficient. Later experiment and release retention requirements remain unchanged.
- Verified Huy's exported timing notebook: five completed CUDA jobs on Tesla T4, expected partitions and no exception outputs. Preserved the supplied notebook and its output bytes.
- Recorded measured epoch times, separate M5 cache setup, reported GPU balances and a 97-fit Target budget. The 39.809-hour planning scenario includes 10 epochs per fit, repeated cache setup and a 25% reserve; approximately 48.533 hours were reported available. Retained Target without cuts; group gates remain pending.
- Synchronized current status, the Week-6 handoff and draft progress report. Archive retention and independent private-artifact checks remain unconfirmed.
- Moved notebook guard regressions from a temporary download to the maintained template. Separated preflight and fitting cells while retaining all guard assertions and the supplied evidence notebook.

## Unreleased — 2026-11-07 (D-74 Kaggle repair)

- Reproduced the N02 tokenizer failure, then replaced legacy special-token assembly with the public tokenizer call. Retained exact content IDs, masks, whole-word truncation and model pins.
- Verified all three real pinned tokenizers and five synthetic N02 branches with small CPU encoders. GPU timing remains pending.
- Updated both existing notebooks: session installation, tokenizer preflight, verified archive restoration, wheel-specific output directories and export guards. Cleared stale outputs and marked the repaired notebooks NOT EXECUTED.
- Rebuilt the existing wheel and code archive. Preserved the data archive and earlier N01 evidence; added no launcher or duplicate data bundle.
- Restored Vietnamese Markdown in both notebooks after text was saved as question marks. Preserved all code cells, metadata and outputs.

## Unreleased — 2026-11-07 (N01 Kaggle evidence)

- Recorded Huy's exported notebook: one completed M4/PhoBERT smoke fold on Kaggle CUDA, with aggregate metrics and no exception outputs.
- Updated current status and handoff documents. N02 timing, budget decisions and group gates remain pending.
- Recorded the restoration of source ZIP bytes after Kaggle extraction, retaining the pinned commit and fingerprint checks.

## Unreleased — 2026-11-07 (Kaggle input paths)

- Corrected fixed Dataset mount paths in the Week-6 notebook. Startup now discovers the unique code bundle and data cache under `/kaggle/input` and reports missing or ambiguous inputs clearly.
- Reproduced the empty wheel lookup with relocated synthetic inputs. Added startup regressions for direct paths, nested paths, missing inputs and duplicate bundles. Package installation is mocked in these tests.
- Kept wheel/archive bytes, dependency pins, corpus hashes and training configuration unchanged. Actual Kaggle training remains pending.

## Unreleased — 2026-11-07 (calibration results)

- Validated Huy's completed 50-task Label Studio export and imported private SV1 labels with declared code-point offsets. Preserved the original export and SV2 file.
- Scored the registered UIT Train calibration sample: pair micro-F1 is 0.883721 for SV1 and 0.827815 for SV2. Both meet 0.7. No additional round is required. Saved aggregate agreement and synchronized current status documents.
- Kept discussion of differences unconfirmed and dev annotation pending. No corpus labels, annotation rules, frozen hashes or group gates changed.

## Unreleased — 2026-11-07 (SV1 calibration project setup)

- Prepared Huy's separate local calibration project with the verified 50-task blind bundle, zero annotations and zero predictions. Preserved the Week-5 project and annotations; kept a private database backup.
- Documented direct local startup commands. Automatic command review blocked both server startup attempts, so the user must start the server. Removed temporary setup helpers and the separate launcher at Huy's request. No corpus labels were created or scored.

## Unreleased — 2026-11-07 (Huy Week 6, D-72/D-73)

### Added

- B01 temperature fitting, paired cluster bootstrap, Holm, Wilson and evidence-hit utilities with synthetic regressions.
- Eight aggregate Train EDA figures and a clean notebook; protected Eval/Anchor rows are excluded from displayed n-grams.
- B02/B03 pipelines, immutable private OOF arrays and aggregate run records. The final study completed 112 fold fits on frozen Train manifests; M2w with C=0.5 leads the classical screen.
- A private full-Train M1 C=2 JSON/NumPy handoff with verified loader parity for Minh's G1 integration.
- Pinned neural backbone adapters, M4/M5/I2, losses, checkpoint/resume, one-fold smoke and measured-epoch runners. GPU execution remains pending.
- Two local private Kaggle archives, a clean Kaggle notebook, the shared A03 agreement CLI and prepared SV1 calib/dev annotation bundles. These steps do not create human annotations or upload data.
- A Week-6 runbook, progress-report draft and synchronized status documents. No group gate, submission, deployment, CI or merge is claimed for this local branch.

### Fixed

- Windows Unicode module discovery at the pinned threadpoolctl boundary and Java resource loading from paths with non-ASCII characters or spaces. Pins and the registered segmentation cache hash remain unchanged.
- Resume transactions now bind to source/environment identities and verify private prediction hashes. Interrupted earlier jobs remain as historical records.

## Unreleased — 2026-11-07 (D05 final acceptance audit)

### Added

- Minh's confirmation of D05 local completion and a final audit with no new critical finding in the checked scope.
- Evidence from an isolated wheel installation: current source files, external config loading, Java Unicode, exact permitted cache keys and rejection of the old Unicode cache.
- A separate final validation record. Runtime code, dependency pins, cache bytes and scientific gates did not change in this review.

## Unreleased — 2026-11-07 (D05 Java Unicode correction and hands-on demo)

### Fixed

- The pinned Python/Java bridge truncated supplementary Unicode in the Java String text constructor. An explicit UTF-8 byte constructor preserves emoji and other supplementary characters.
- Segmenter v2 records the bridge version and rejects old cache metadata. The corrected cache replaces 4,317 affected fields, with all 23,181 official rows preserved.
- The original cache, sidecar and config remain in a private archive. Earlier aggregate validation snapshots remain historical evidence, superseded for Unicode acceptance.

### Added

- Real-Java tests for supplementary emoji, ZWJ, musical symbols and CJK characters. Aggregate verification checks all 37,465 permitted source fields.
- `scripts/demo_preprocessing.py` and self-written examples for normalization, clauses/offsets, containment, windows, cache and actual Java backbone preparation.
- Hands-on commands in the preprocessing guide and new evidence under `reproducibility/d05/`. D-66 records the correction and cache lifecycle.

## Unreleased — 2026-11-07 (D05 correctness review)

### Fixed

- Segmenter configuration now rejects missing wseg fingerprints, malformed hashes and a transform order that the implementation does not execute.
- Tone normalization caches parsed tables by their bytes. A changed file cannot silently reuse an old table from the same path.
- Backbone preparation and cache generation use the tone table verified by the selected Segmenter configuration, with a digest check on each use.
- Explicit configurations in a relocated `configs/text/` tree resolve relative resources from that artifact root, independently of the installed wheel location.

### Added

- Regression tests for these failures and a synthetic cache build with all 23,181 permitted row keys. The review also checked 16,953 synthetic HTML and Unicode cases.
- D-65 and a separate review validation record. The original private cache and the 2026-11-06 validation snapshot retain their bytes.

## Unreleased — 2026-11-06 (D05 shared preprocessing)

### Added

- Shared `project_light_v2` normalization, raw-offset maps, tone normalization, backbone paths, word windows, copy containment and evidence clauses.
- A locked, hash-verified `py_vncorenlp==0.1.4` wrapper and private Parquet cache v2. The cache contains only ViSpamReviews Train and UIT-ViSD4SA Train/Dev.
- Pinned VnCoreNLP resources and the upstream tone table. PyArrow 26.0.1 supplies Parquet support without changes to existing pins.
- Synthetic regression tests, a real Java test and aggregate cache/tokenizer evidence in `reproducibility/d05/`.
- A preprocessing guide for Minh and Huy, including cache integrity checks and Kaggle paths.

### Changed

- Current status, roadmap, implementation instructions and affected guides now describe D05 local evidence. Scientific rules and earlier validation snapshots retain their meaning.
- D-64 records resource, dependency and cache choices. The handoff distinguishes local checks from CI, merge and group gates.
- The documentation review records the four private fold files absent on this machine and the Windows JVM startup diagnostic. Neither observation changes a frozen hash.

## Unreleased — 2026-11-02 (Simpler collaboration workflow)

### Changed

- D-63 removes T02 from active task tracking, implementation instructions, the per-person schedule and pending work.
- The matching GitHub issue #14 is closed as `not_planned`, with its historical content retained.
- GitHub branch-protection verification and required-check configuration are optional. They are no longer task, week or milestone completion criteria. CI continues to run on pushes and pull requests.
- CONTRIBUTING defines the shared workflow: branch, scoped change, checks, pull request and authorized merge. The local checks, optional peer review and scientific gates retain their requirements.
- The old GitHub handoff now contains historical observations only. Earlier decisions, validation snapshots and delivery records retain their dates and evidence.

## Unreleased — 2026-11-01 (Week-5 readiness and documentation handoff)

### Fixed

- The report outline now names `project_light_v2`, as D-38 requires.
- The implementation plan uses one current weekly index and the recorded merge evidence. Its PR instructions and R1, ablation and annotation-gate exceptions agree with the controlling documents.
- The annotation guide links to the current compact UI procedure and uses fresh names for new smoke bundles. Existing bundles and completed annotations retain their original contents.

### Changed

- D-62 adds a mandatory Markdown review and synchronization before closing a task or moving to another task, week or milestone.
- Huy confirmed that his Kaggle notebook is Private. The status record distinguishes this confirmation from observed runtime checks and lists the remaining Week-6 scope.

## Unreleased — 2026-11-01 (Week-5 integration)

### Changed

- Huy requested merging the completed Week-5 work. PR #85 integrated the reviewed branch into `main` at `b2e53a4`.
- Current status and delivery records now distinguish the initial push, PR checks and CI on the merge commit. Earlier local validation snapshots retain their original results.
- Huy's Week-5 scope is complete. The remaining B01 work, D05 implementation and group gates retain their recorded owners and requirements.

## Unreleased — 2026-11-01 (Week-5 documentation synchronization)

### Changed

- D-61 adds a current status record for Huy's completed local Week-5 scope, evidence and remaining shared delivery.
- Specifications and guides distinguish implemented data tools, pending preprocessing, partial B01 metrics and later annotation work.
- The module table and operating instructions describe the implemented interfaces and explicit source offset units.
- English changes follow the project's Issue-9 writing policy. Vietnamese changes apply clarity principles without a claim of full STE compliance.
- Historical records, scientific requirements, frozen hashes and annotation rules retain their original meaning.

## Unreleased — 2026-11-01 (compact annotation workspace)

### Changed

- D-60: compact reading and labeling columns replace repeated instruction cards; the marking tool starts selected, while all aspect/polarity decisions remain manual.
- Optional notes use one editable Enter-to-add value. The canonical `guided_v2` result schema and old immutable bundles remain supported.
- Huy's submitted five-task synthetic UI export imported successfully. Week-5 local evidence now distinguishes the completed tool round trip from later corpus annotation calibration.

## Unreleased — 2026-10-31 (guided annotation interface)

### Added

- D-59: opt-in `guided_v2` aspect UI with Vietnamese aspect/polarity menus, three numbered steps, readable review text, scoped colors and responsive spacing.
- Strict conversion of per-region taxonomy paths into the existing canonical pair/span schema, with explicit bundle versioning and support for existing `pairs_v1` bundles.
- Synthetic tests for exact offsets, empty annotations, multiple pairs, invalid region links and the export/import CLI. Huy's five-task UI round trip remains pending.

## Unreleased — 2026-10-30 (D-38 preprocessing decision)

### Changed

- Huy confirmed the team's choice of `project_light_v2`: decode HTML entities once in reviews and descriptions before the existing normalization steps.
- DATA_SPEC, ML_SPEC, SYSTEM_SPEC and the implementation guides agree on v2 and raw-offset mapping. Raw data, frozen groups and folds remain unchanged. D05 implementation is pending.

## Unreleased — 2026-10-30 (Week-5 data foundations)

### Added

- D03: verified benchmark/raw loaders, exact product-description groups and UIT aspect comments with invalid-offset labels preserved.
- D04: temporary reconstruction of the four frozen fold manifests, checked hashes, immutable storage and fold-local early-stopping splits.
- B01 started: fixed-label classification, probability, pair and aspect metrics with synthetic formula tests. Calibration and statistical inference remain pending.
- D-58 and the Week-5 evidence checklist. Held-out labels stay behind the design freeze, with the registered R1 Dev exception.

## Unreleased — 2026-10-30 (Huy's Week-4 task scope)

### Changed

- D-57 removes Huy's proposed repository-owner support for T02 and records his confirmed Week-4 completion in ROADMAP and IMPLEMENTATION_PLAN.
- T02 remains assigned to Minh with its existing requirements and pending verification.

## Unreleased — 2026-10-30 (consolidated annotation workflow)

### Changed

- D-56 consolidates the related annotation and task-tracking work into one delivery branch and one PR.
- Branch names use descriptive English words; ROADMAP codes remain in PR descriptions for traceability.

## Unreleased — 2026-10-30 (A02 source offset correction)

### Fixed

- The verified Label Studio UI export uses code-point offsets. The importer previously assumed UTF-16 and rejected the valid span after an emoji.
- D-55 adds an explicit source offset option. Both units require exact raw-text span matches; no unit guessing or annotation repair is performed.

## Unreleased — 2026-10-30 (T02 tracking simplification)

### Changed

- D-54 removes mandatory GitHub issues, issue labels and assignee maintenance from T02. ROADMAP records task progress and evidence; GitHub Project is optional.
- Repository access, pull requests, required CI checks and branch protection remain T02 requirements.
- Task completion remains tied to recorded evidence in the plan.

## Unreleased — 2026-10-30 (A02 annotation tools)

### Added

- Private Label Studio exports and write-once imports, exact UTF-16 span conversion and frozen-source identity checks.
- Verified sample manifests, product sampling and display filtering for unfinished Eval and Anchor sets. Test and Live exports require their freeze gates.
- Synthetic tests and a real Label Studio server API round trip. The UI round trip remains pending; no corpus annotation was created.
- A Vietnamese local setup and annotation-tool guide.

## Unreleased — 2026-10-30 (D02 foundations)

### Added

- Python 3.11 package foundations, fixed label orders, configurable data paths and offline CI checks.
- Pinned backbone revisions, a synthetic compatibility script, Kaggle requirements and an installed-environment lock.
- Decisions D-52 and D-53. Minh approved the source-only exception for exactly py_vncorenlp 0.1.4.

### Changed

- Lint fixes in the existing scripts. Regenerated data facts equal the committed facts byte for byte.
- The documentation scanner excludes private data subdirectories, virtual environments, caches and build outputs. Project documentation checks remain enabled.

## Unreleased — 2026-10-26 (plan tables, dataset catalog, STE fixes)

### Added

- ROADMAP: a table of phases and owners, with the meaning of each gate (PROJECT_SPEC §10).
- IMPLEMENTATION_PLAN §9.2: a weekly plan for each student after the rollback. The official calendar does not change.
- `data/README.md`: a dataset catalog (role, version, path, facts file, card, use, source on a new machine). No data file moved.
- PROJECT_GUIDE_VI §2: rows for the dataset catalog, the data report and the writing policy.

### Changed

- IMPLEMENTATION_PLAN §4.2: a note about the six rows of 2026-10-24. The rows do not change.
- STE fixes (Rules 6.4 and 6.6) in README, PROJECT_SPEC, DATA_SPEC, ML_SPEC, the dataset cards and `data/README.md`. The meaning does not change.

## Unreleased — 2026-10-26 (selective rollback to the week-4 implementation state)

### Removed

- The early code of 2026-10-24 and 2026-10-25 is not in the active tree: `src/reviewtrust/` (30 files), `tests/` (14), `pyproject.toml`, `.github/workflows/ci.yml`, `configs/annotation.yaml` and 12 scripts. The Git tag `archive/pre-rollback-e13f25d` keeps it without change.
- The 9 EDA figures, `docs/figures/eda_summary.json` and `reproducibility/diagnostics/dx1_char_lr.json` are not in the active tree. The tag keeps them.

### Changed

- ROADMAP D02, D03, D04, D05, D06 and A02 are "not done" again. T02 is "partly done" (GitHub settings checked on 2026-10-26). IMPLEMENTATION_PLAN gets back the detailed steps of these tasks from `ec6a856`.
- The status lines and the references to removed files agree with this state. The changed files are README, CONTRIBUTING, the pull-request template, `data/README.md`, `reproducibility/README.md`, PROJECT_SPEC, SYSTEM_SPEC, DATA_SPEC, the dataset cards, DATA_UPGRADE_VI, ROADMAP and IMPLEMENTATION_PLAN. No rule, number or interface changes.
- `scripts/collect_live.py`: the message of the v1 guard refers to the Git tag. The guard does not change.

### Unchanged

- All data, the facts files, the audits, the four fold manifests, `reproducibility/folds.md`, the collection configs and `configs/text/informal_lexicon_v0.yaml`.

## Unreleased — 2026-10-25 (A03 export command, D-51)

### Fixed

- D-51: IMPLEMENTATION_PLAN A03 step 1 gives the real export command (`scripts/annotation_export.py aspect calib data`, positional arguments) in place of the flag `--subset calib`, which the script does not have. The sampling rule is already in `configs/annotation.yaml` (section `calibration`). `docs/PROJECT_SPEC.md` §12 lists D-51.

## Unreleased — 2026-10-25 (documentation consistency, D-50)

### Fixed

- D-50: the documentation agrees with the current state of the repository. No live document refers to the removed tasks T01 and D12. The VietTrust-Live labeling pass is 382 items (≈ 1.6 hours for each person) in IMPLEMENTATION_PLAN A06 and in the annotation guideline (version stays 3.3.0, time estimate only). The data branches are merged (PR #4). P_rand and VietTrust-Live are in the guide and the deliverables. The Minimum tier includes M5. A pull-request review is optional (D-47) in all documents. T02 has its checked status.
- `docs/PROJECT_SPEC.md` §12 lists D-46 to D-50. README and SYSTEM_SPEC §1.1 show `docs/writing/`. CONTRIBUTING and the pull-request template give the current install and test commands.

## Unreleased — 2026-10-25 (D-48 review items, D-49)

### Changed

- D-49: ML_SPEC §16.3 gives an explicit I0 negation rule: a window of a maximum of three word tokens before the first token of each polarity term (word or bigram) in the same clause, left-to-right matching with priority for bigram terms, parity for double negation, full-token matching, the "không những / không chỉ" exception, one-word negators not polarity terms, and 13 examples of the expected rule output (not gold sentiment) for the unit tests. Two examples are known limits of I0. `IMPLEMENTATION_PLAN.md` B07 and SYSTEM_SPEC §8 agree with it. `apply_i0` is not implemented yet.
- "See" about models or data becomes "train on", "occur in", "use" or "measure" (11 sentences and one column header in ML_SPEC, DATA_SPEC, PROJECT_SPEC, SYSTEM_SPEC and README). ML_SPEC §16.2 now names the one use of ViSpamReviews labels by ReviewInsight: the runtime choice of §16.6 selects the gold-NO-SPAM reviews.
- `docs/writing/`: the project does not require 100% STE compliance, and research and legal terms stay when they keep the meaning. The D-48 review items are closed (`STE_AUDIT.md` section 13).

## Unreleased — 2026-10-25 (full STE pass, D-48)

### Changed

- D-48: ASD-STE100 Issue 9 pass on the English prose of 11 Markdown files (`README.md`, `AGENTS.md`, the four specifications, the dataset cards, `docs/REFERENCES.md` and the three folder READMEs). Prose and tables have no semicolons (the PROJECT_SPEC §12 decision register is history and does not change). Long sentences are split, and long lists are vertical. Normative words change by the meaning of each sentence, and the level of obligation stays the same. Headings, code, fixtures, numbers, hashes, labels, links and quotations do not change. Details: `docs/writing/STE_AUDIT.md` section 12.
- `docs/writing/STE_POLICY_VI.md` (sections 2 and 3, new section 9) and `docs/writing/IT_TERMINOLOGY.md` (new technical verbs, replacement words with their dictionary pages, counts of normative words).

### Fixed

- Ambiguous wording is now explicit, with the same meaning: numeric tolerances ("within 0.005" → "a difference of 0.005 or less"), the range rule of `final_epochs` (ML_SPEC §7.3), and "one span per comment" (DATA_SPEC §7, dataset card A2).

## Unreleased — 2026-10-25 (STE review items, D-47)

### Changed

- D-47: the review items of the D-46 audit are applied (`docs/writing/STE_AUDIT.md` section 11). Binding documents get changes of sentence structure and punctuation only: AGENTS rule 7, PROJECT_SPEC §6.3 and §7, ML_SPEC §7.1, SYSTEM_SPEC §3.6 and §9.3, dataset card B5. The clauses, numbers, conditions and normative words do not change.
- American spelling (ASD-STE100 Rule 1.14) in the English prose of 10 files, 73 lines. Code, keys, quotations, history files and Vietnamese documents do not change.
- `docs/writing/IT_TERMINOLOGY.md` is adopted. `CONTRIBUTING.md`: a pull-request review is optional, because the branch protection of `main` requires 0 approvals.

### Fixed

- `README.md` quick start asked for a freeze of the fold manifests, but ROADMAP D04 froze them on 2026-10-24. It now refers to step 4 of `data/README.md`.
- `data/README.md` step 7: check out the pinned ViLexNorm commit, because the scripts check the hash of each file. Step 4 names the printed SHA-256 values. The redaction rule follows DATA_SPEC §11 (order codes, screenshots).

## Unreleased — 2026-10-25 (English writing policy, D-46)

### Added

- D-46: `docs/writing/STE_POLICY_VI.md` (writing policy from ASD-STE100 Issue 9, with rule and page references), `docs/writing/IT_TERMINOLOGY.md` (project technical nouns and verbs, status: review) and `docs/writing/STE_AUDIT.md` (audit of the English documents).
- `.gitignore`: `ASD-STE100*.pdf`. ASD does not permit redistribution of the standard.

### Changed

- `data/README.md`, `models/README.md`, `reproducibility/README.md`: changes to sentence structure and to some words, to agree with ASD-STE100 Issue 9. The meaning, the commands and the step numbers do not change. Details are in `docs/writing/STE_AUDIT.md`.
- `README.md` (documentation map) and `CONTRIBUTING.md` (section 6) refer to the writing policy.

## Unreleased — 2026-10-24/25 (branch `data/extra-pool-v1-20261024`)

### Added

- D-43 (the user's choice "relax collection"): no caps or quotas per source, robots.txt read per RFC 9309, Hoàng Hà Mobile added (`hoangha.py`, `configs/data/hoangha_extra_v1.yaml`); D-44: Thế Giới Di Động code 10004 skips the product. Final pool: Tiki 151 products / 3,792 reviews, Thế Giới Di Động 394 / 5,768, Hoàng Hà 428 / 11,166 — 20,726 unlabelled reviews (19,270 after the overlap audit); snapshots `d43` frozen; facts in `reproducibility/*_EXTRA_V1_FACTS.json`.
- `extra_pool.py finalize … TAG` freezes a tagged snapshot; run records and facts carry adapter counters.
- D-41/D-42: VietTrust-Extra v1, a multi-source unlabelled development pool (never Test or holdout; no site granted permission). Rule files `configs/data/tiki_extra_v1.yaml` and `tgdd_extra_v1.yaml` committed before each pilot. State after D-42: Tiki-Extra 77 products / 1,853 reviews, TGDD-Extra 46 / 666 (stopped by rule at review-API `code` 10004); final numbers in the D-43 entry above. FPT Shop, CellphoneS, Hoàng Hà and Lazada observed and not collected (reasons in D-41). Counts: `reproducibility/TIKI_EXTRA_V1_FACTS.json`, `TGDD_EXTRA_V1_FACTS.json`; doc `docs/data/DATA_UPGRADE_VI.md` §17.
- `access.py`: robots.txt rules (wildcards, `$`, longest match) checked before every request, `read_robots`, POST, `DiskCache`, urllib fetch, policy from the rule file; `tiki_extra.py`, `tgdd.py` (category pages, JSON-LD, review views, seeded sitemap frame), `protected.py`; `scripts/extra_pool.py` (plan, collect, audit, facts, finalize, export-annotation; request cap counted over all runs); `extra_pool.py`: product exclusion, listed-count skip, cross-product duplicate key, page caps.

### Changed

- D-45: simpler collection procedure for the unlabelled Extra pools — no rule-file commit or decision entry before a run (the config hash is recorded automatically), optional pilot, no terms record; any review-API error code skips its product (five in a row stop). Access protections, privacy and VietTrust-Live's pre-committed rule unchanged.
- Documentation synchronised with the repository: README layout and quick start, SYSTEM_SPEC §1.1 layout and status, PROJECT_SPEC status and decision register (D-33…D-44), ROADMAP and IMPLEMENTATION_PLAN statuses (D01 versions, D02, D05, D06, D08, D09, A01, A02), finished tasks reduced to their outcome, §9.1 commands as CI runs them, module table, `reproducibility/README.md`, dataset cards B4–B6, `DATA_UPGRADE_VI.md` §1–§17.

### Removed

- `docs/proposal/02-project-proposal.pdf` and `02-project-proposal_VN.pdf`: byte-identical copies of `VietTrust_Proposal_EN.pdf` and `VietTrust_Proposal.pdf`, referenced nowhere.

### Fixed

- README quick start: a literal `\n` broke the `insight_data_facts.py` command (since `ec6a856`).
- `ruff` `extend-exclude = ["data"]` also excluded `src/reviewtrust/data/`, so CI never linted the data package; anchored to `./data` and the 102 findings fixed (formatting, docstring wrapping, `StrEnum`, `itertools.pairwise`; no behaviour change).
- D-41's terms-of-use basis corrected (site-restricted searches, not direct reads; Thế Giới Di Động's agreement read directly).

## Unreleased — 2026-10-24 (branch `data/shopee-extra-v1-20261024`)

### Added

- D-40: VietTrust-Shopee-Extra v1 scope change requested by the user (Shopee has not granted permission), budget and rule committed before any request; observed method record: login wall on search and CAPTCHA (`scene=crawler_item`) on the home page; source stopped with 0 products and 0 reviews (`reproducibility/SHOPEE_EXTRA_V1_FACTS.json`).
- Source-agnostic pool pipeline: `src/reviewtrust/data/access.py` (pacing, budgets, bounded retries, `Retry-After`, stop on 403/CAPTCHA/login wall), `extra_pool.py` (schema `extra_review_v1`, `description_text_v1`, A/B sampling, checkpoints, overlap audit, annotation batch, CSV guard), `shopee.py` (observed status only, no endpoint), `scripts/shopee_extra.py`; fixture tests.

## Unreleased — 2026-10-24 (branch `data/upgrade-20261024`)

Data system upgrade. No contract version change: no count, sample, manifest hash, rule or metric of 4.2.0 changes; new facts are added and recorded in decisions D-33 to D-39.

### Added

- `src/reviewtrust/` data slice with tests and CI (`.github/workflows/ci.yml`): hash-checked loaders for ViSpamReviews (Train only by default, label-free Dev/Test option) and UIT-ViSD4SA, product groups, write-once fold manifests and inner split, Eval/Swap/Anchor manifests with the blindness filter, text-quality and near-duplicate audits, Live loader/validator, polite resumable Tiki collector, annotation validation, Label Studio import/export and agreement (D-35).
- ROADMAP D04: four fold manifests frozen; hashes and supports in `reproducibility/folds.md`.
- VietTrust-Live v2 (empty by rule: the phone/tablet listing cannot supply products) and v3 (4 products, 37 reviews) under rules committed before collection (D-33, D-34; DATA_SPEC §15.7); pre-registered RQ3c sensitivity analysis without the 2 Live products whose names equal corpus product names.
- `reproducibility/DATA_AUDIT.json`, `CANDIDATE_POOLS.json`, `diagnostics/dx1_char_lr.json`; DATA_SPEC §7 extended audit table and §17 (ViLexNorm lexicon, ViOCD audited and rejected, D-37); `configs/text/informal_lexicon_v0.yaml`; Train-only EDA figures in `docs/figures/` (`scripts/eda_train.py`).
- `docs/data/DATA_UPGRADE_VI.md` (audit, source ledger, collection pilot, plan, rubric matrix, defence questions) and `docs/data/DATASET_CARDS.md`.

### Changed

- Wording only (D-36): annotator agreement and the oracle policy are described as reference points, not ceilings, in DATA_SPEC §4, ML_SPEC §16.5, PROJECT_SPEC §4 and §13, IMPLEMENTATION_PLAN A03, ROADMAP A03 and PROJECT_GUIDE_VI.
- `scripts/collect_live.py` refuses to overwrite the frozen v1 dataset.

### Proposed (not adopted; team decision needed)

- D-38: decode HTML entities before preprocessing (`project_light_v2`).
- D-39: in-domain ReviewInsight training set from 1,053 pool reviews; do not extend VietTrust-Eval test (every remaining pool is spam-depleted by the anchor sample).

## 4.2.0 — 2026-10-23

Adds a small team-labelled anchor sample so the out-of-time check (RQ3c) can separate annotator shift from temporal shift, and fixes three gaps in the data protocol found in a dataset review before any modelling or annotation (D-31), and resolves an environment conflict (D-32). No earlier count, sample or manifest hash changes; only the recorded numpy version does.

### Added

- **VietTrust-Anchor** (DATA_SPEC §16): 167 `P_bench` Train rows of "Điện Thoai - Máy Tính" outside the 40 VietTrust-Eval products, stratified by corpus label (NO-SPAM 80, SPAM-1 7, SPAM-2 40, SPAM-3 40; seed 2028), drawn by `scripts/insight_data_facts.py --anchor-manifest`; manifest hash in DATA_SPEC §16.2 and `reproducibility/INSIGHT_DATA_FACTS.json` (`viettrust_anchor_*`). Labelled blind in the VietTrust-Live pass after G2 (≈ 42 min per person); never used to correct corpus labels or to train.
- RQ3c four-step decomposition (DATA_SPEC §15.4): Test → anchor with product-group out-of-fold predictions against corpus labels → against team labels → Live. Descriptive, with product-cluster bootstrap intervals; H3c unchanged.
- ROADMAP **D13** (anchor manifest, done); `validate_docs.py` checks the anchor counts, the manifest hash and the annotation time.
- Claim precision and recall per polarity (strengths, weaknesses) as exploratory end-to-end metrics, computed only with at least 10 claims in the pool (ML_SPEC §17.4); C4 unchanged.

### Changed

- AGENTS rule 7: no labelled-example display shows anchor rows until VietTrust-Live labelling ends; rule 8a: anchor labels measure annotator shift only.
- DATA_SPEC §15.2: Live products need at least 5 reviews with text; the rule records platform, listing URL, sort order and date; Live products take the category input "Điện Thoai - Máy Tính". §15.4: if Live comes from one platform, Test and anchor are also reported on that platform's rows.
- Annotation guideline 3.3.0 (§11 covers the anchor; Live/anchor items stored by an opaque `item_id`); ROADMAP A02, A06, N17, E03 and the matching plan sections; time estimate for the Live pass ≈ 1.95 h per person.

### Recorded

- ROADMAP D10: Shopee's terms forbid robots and copying (not allowed); Tiki's terms, operating rules and `robots.txt` allow the small non-commercial study under conditions.
- ROADMAP D11: VietTrust-Live collected from Tiki under a rule committed before the first request: 16 products, 178 reviews (2025-02 to 2026-10), phone/tablet quota short by 4 (DATA_SPEC §15.6, `reproducibility/LIVE_FACTS.json`, `scripts/collect_live.py`).
- ROADMAP D08/D09 verified on 2026-10-23: UIT-ViSD4SA commit `0a503883101dd6ead3c55a4c4a3e382d35981c6a`, every hash and both earlier manifests match.

### Fixed

- D-32: the pinned numpy 2.5.3 required Python ≥ 3.12 while the project pins Python 3.11. Now Python 3.11 with `numpy==2.4.6` and `scipy==1.17.1` (wheels for CPython 3.11 and for Kaggle's Python 3.13); `INSIGHT_DATA_FACTS.json` regenerated in the project environment, only `numpy_version` changed; IMPLEMENTATION_PLAN 3.2 notes Kaggle's Python 3.13.

## 4.1.0 — 2026-10-18

Adds the step-by-step implementation plan and fixes the inconsistencies found while writing it and in two independent reviews. The research design is unchanged; the spec edits below clarify procedures that were ambiguous.

### Added

- `docs/IMPLEMENTATION_PLAN.md` (Vietnamese): weeks 4–14 with real dates; the team's agreed module and function interfaces; for every ROADMAP task its steps, files, tests, commands, done criteria and, where useful, a prompt for AI coding tools; a working loop and review checklist for AI-written code; Kaggle, Google Cloud and local setup; runbooks for G2a, G2, the Test event and release; decision points; final checklist.
- `validate_docs.py` checks that ROADMAP task IDs are unique, that every task has a section and an index entry in the plan, and that the plan's week dates match the faculty calendar.

### Fixed

- ROADMAP had two tasks numbered D11; the ViSoBERT licence check is now **D12** (references updated in DATA_SPEC §11, models/README, decisions).
- CONTRIBUTING rule 3 said VietTrust-Eval test labelling waits for `design-freeze`; it waits for `insight-freeze` (G2a), as in DATA_SPEC §14.3; VietTrust-Live labelling waits for `design-freeze`.
- DELIVERABLES §3: progress report 1 shows the single-review page (the product page comes at G2a); report 2 lists the backbone screen and no longer says the test set is labelled after the design freeze.
- data/README step 5 includes `--swap-manifest`; SYSTEM_SPEC §1 notes when the segmenter is used.
- ROADMAP D11 (VietTrust-Live collection) moved to milestone 2b, done before week 10; new task **B12** (`evaluation/endtoend.py`, end-to-end policies and metrics coded and tested before G2a, as PROJECT_SPEC §10 requires); D05 also builds the segmentation cache used on Kaggle; the week-12 heading no longer calls week 12 the G5 gate (G5 passes in weeks 13–14, PROJECT_SPEC §10).
- ML_SPEC: §7.3 step 5 gives `final_epochs` for the two non-selected backbones; §7.6 makes the description permutation deterministic; §8 and §9 (G2) record and calibrate the licence-fallback model; §16.3 chooses I1's `C` and `τ`, and I2's backbone, rate and `τ`, jointly on Dev; §17.1 P_rand seeds `2026 + i`, i = 0…19; §17.2 stores unscaled logits, applies `T` after the freeze and keeps the seed-42 `gcv3_product` fold weights; §17.7 freezes the product-type list at G2a and names dev products 0–4 (edit) and 5–9 (rule).
- DATA_SPEC §11 fallback rule and §14.2 sample order (`product_index`); PROJECT_SPEC §6.2 G2a wording; SYSTEM_SPEC §9.1 base image `python:3.11-slim-bookworm`; REFERENCES V20 note on BamiBERT's `transformers` example; annotation guideline 3.2.1 defines `product_index`.
- `scripts/data_facts.py` and `scripts/insight_data_facts.py` write UTF-8 with LF line endings on every OS, so regenerated facts and manifests are byte-identical on Windows (hashes unchanged).

## 4.0.0 — 2026-10-18

Re-centres the project on the team's original idea — a **product-context-aware** ReviewGuard — and upgrades the model ladder for the strongest defensible final model. Major version because the research questions are renumbered and the ReviewGuard backbone is no longer fixed. Still a specification (D-28–D-30).

### Added

- **Backbone screen** (ML_SPEC §6.0, §7.3 step 2): PhoBERT-base, **ViSoBERT** (social-media pre-training; 79.06 vs 76.18 four-class macro-F1 for PhoBERT-base on ViSpamReviews in its paper) and **BamiBERT** (2026) on `cv3_row` with the same learning-rate grid; M4 and M5 use the winner `B*`; the two others get a seed-42 refit for an exploratory Test comparison and the robustness study. I2 screens the same three on UIT-ViSD4SA Dev. Word units, mask tokens, segmentation and licences per backbone; reasons for not using large encoders, LLMs or ensembles.
- Selection safeguards from an independent review: PhoBERT-base stays the default unless a challenger wins by more than 0.005; the RQ1 cross-validation comparison and the shuffled-description control use seeds 13 and 2026, which chose nothing; edge rule at both ends of the learning-rate grid; per-backbone description coverage; ViSoBERT licence confirmation before public serving (ROADMAP D12) with a fallback; an early smoke deployment (ROADMAP B11).
- REFERENCES 28–30 and ledger entries V19–V20; proposal cites ViSoBERT and BamiBERT.
- Real dates from the faculty calendar 2026–2027 in PROJECT_SPEC §10, ROADMAP and PROJECT_GUIDE_VI (progress reports in weeks 6 and 10, Test event in week 11, reserve week 12, report in weeks 13–14).

### Changed

- **RQ1 is now the context question** (was RQ2); RQ2 covers model, backbone and imbalance choice (was RQ1) with the new exploratory H2c.
- **M5 with its own learning-rate grid, product-group CV and shuffled-description control, plus M1c, move to the Minimum tier** and are never cut; budget: Minimum 80, Target 86 ReviewGuard fits + 11 I2 fits = 97 (validator recomputes these).
- Proposal (VI/EN): new title naming the product-context-aware filter, abstract and contributions led by context, figure with a product-context input to ReviewGuard and "noise-controlled aggregation", backbone paragraph, app section as a list, real-date timeline; 9 pages each.
- AGENTS rules 13 and 17, DATA_SPEC §9–§11, SYSTEM_SPEC bundle/memory/licence notes, DELIVERABLES defence answers.

## 3.2.0 — 2026-10-18

Third independent review (course rubric, ML methodology, proposal readability) before submitting the proposal. Same three ideas (ReviewGuard, ReviewInsight, MatchGate), smaller committed scope, stronger controls, a small recent-review set, and a rewritten proposal. Still a specification; recorded before any data was used for modelling (D-23–D-27).

### Added

- **Product groups** for group cross-validation: products sharing a normalized description are one group (1,637 groups; 25 multi-product groups covering 72 products and 530 rows; max 19 products) — `scripts/data_facts.py`, `DATA_FACTS.json` `product_groups` (D-23).
- **Scope tiers** Minimum / Target / Extension with a cut order; R1, P2, losses L3/L4 and extra M5 controls move to Extension; Target budget 63 ReviewGuard neural fits + 5 I2 = 68 (D-24).
- **VietTrust-Live**: ≤ 300 reviews from 2025–2026 of 20 products through the marketplace's public API, only after a recorded terms-of-use and robots check; anonymized on ingestion; out-of-time test (RQ3) and demo only; `/product/import` for up to 50 recent reviews, nothing stored (D-25; DATA_SPEC §15; ROADMAP D10).
- Early freeze **G2a** `insight-freeze` (week 8) so VietTrust-Eval test labelling happens in weeks 8–10 (D-26).
- End-to-end controls: random filter **P_rand** (same removal count, 20 seeds), pooled claim precision as primary, product-evidence-only contamination, IB majority baseline for ReviewInsight; M5 gets its own LR grid and a shuffled-description control with the copy signal recomputed (D-27).

### Changed

- Research questions consolidated from RQ1–RQ9 to **RQ1–RQ5** (old 1, 2, 4 → RQ1; 3 → RQ2; 5, 6 + Live → RQ3; 7 → RQ4; 8, 9 → RQ5a/b).
- MatchGate `relevance_v1`: head-type detection, bundle markers, diacritic-sensitive matching; dev rule on 5/5 products.
- Annotation guideline 3.2.0; time estimates ≈ 7.0 h (7.6 h with calibration), 5.5 h, 1.25 h; ROADMAP rewritten by tier.
- Proposal (VI/EN) rewritten for readability: new title, abstract, input/output example, RQ → experiment table, larger pipeline figure, longer web-app section, scope tiers, AI-use statement; 9 pages each (cover + 8).
- `validate_docs.py` recomputes the budget and annotation hours from the specs and flags stale RQ6–RQ9 references.

## 3.1.0 — 2026-10-18

Integrates the product-match addendum from the team (a review can be fluent and not spam yet be about another product). Lean version: one rule-based gate, its own labels and a stress test; the ReviewGuard benchmark, the four labels, M0–M5/R1 and P0–P* are unchanged. Still a specification.

### Added

- **MatchGate** `relevance_v1` (PROJECT_SPEC §6.2, D-22): product–review match check on the product bucket from a hand-written product-type list (terms, possible aspects, types a review may name); statuses `MATCH` / `MISMATCH` / `UNCERTAIN` / `NOT_CHECKED` with reasons; `MISMATCH` → new bucket `context_mismatch`; report warning `CONTEXT_NOT_CHECKED`; `HIGH_FILTER_SHARE` now counts `context_mismatch`; runtime mode decided on dev (`active` or `display_only`).
- **RQ9** and ML_SPEC §17.7: mismatch recall/precision, false-rejection rate, coverage, "beyond the guard" share; policies P1+R and P1+R*; natural and injected end-to-end comparisons (exploratory).
- **Data** (DATA_SPEC §14.3, §14.6): three-way `match_gold` label and product type in the VietTrust-Eval annotation; **VietTrust-Swap** — each of the 386 reviews re-paired with another product of its subset (seed 2027; 84 dev / 302 test pairs), manifest hash published; annotation time now ≈ 4.3 h per person.
- `scripts/insight_data_facts.py --swap-manifest`; `INSIGHT_DATA_FACTS.json` gains `viettrust_swap_*` (all other facts unchanged).
- API: `match` object per review, `context_mismatch` count, `relevance` version and mode (SYSTEM_SPEC §3.8); dashboard list "Có thể nói về sản phẩm khác"; MatchGate fixtures G1–G14 and aggregation fixture A5, recomputed by `validate_docs.py`.
- Annotation guideline 3.1.0 (`match` replaces `product_relevant`; product-type list; swap pass); roadmap tasks N19, E09; `docs/history/ADDENDUM_v3.1.0_VI.md`.

### Changed

- Proposal (VI/EN): T3 includes the gate, RQ9, VietTrust-Swap, Tier C adds P1+R; still 9 pages.

## 3.0.0 — 2026-10-17

The project becomes **VietTrust**: the VietTrust product idea (a product-level, evidence-backed review summary for shoppers) merged with the ReviewTrust VN specification (a rigorous four-class spam study). The ReviewGuard protocol of v2.1.0 is kept unchanged; the product, data, evaluation and application around it are extended. Still a specification: no code, models or deployment exist yet. Repository and package names are unchanged (D-12).

### Added

- **Product report** as the primary output (PROJECT_SPEC §3.1, §6.2–§6.3): deterministic `routing_v1` (product / service / flagged / uncertain buckets, nothing deleted, `SPAM-2` → service section) and `aggregate_v1` (a strength or weakness needs at least two reviews, counts instead of scores, up to three evidence reviews per claim, report warnings; no trust, product or star score; template sentences only).
- **ReviewInsight** (ML_SPEC §16): aspect × sentiment as 30-label multi-label classification with evidence clauses; ladder I0 (lexicon), I1 (TF-IDF + LR), I2 (PhoBERT); selection on UIT-ViSD4SA Dev; runtime choice on VietTrust-Eval dev; 5 extra neural fits (80 in total).
- **End-to-end evaluation** (ML_SPEC §17): policies P0 (no guard), P1 (runtime routing), P2 (soft weighting, research only), P* (oracle with gold spam labels) and gold-aspect variants; claim precision/recall, evidence support and contamination with product-bootstrap intervals; pre-registered comparison C4; M5 context-sensitivity probe.
- **Data** (DATA_SPEC §13–§14): UIT-ViSD4SA verified and pinned by SHA-256 (11,122 comments, 35,396 spans; file/README split counts differ by one comment; 122 spans with invalid offsets); UIT-ViSFD rejected after measuring that 10,093 texts are shared but only 5,398 in the same split; VietTrust-Eval sample frozen (40 Train products of "Điện Thoai - Máy Tính", 386 reviews, 10 dev / 30 test products) with a double-blind annotation protocol.
- `scripts/insight_data_facts.py` and `reproducibility/INSIGHT_DATA_FACTS.json`.
- `docs/annotation/HUONG_DAN_GAN_NHAN.md`: VietTrust-Eval annotation guideline (UIT aspect definitions and span rule, project polarity and marketplace rules, blind procedure, agreement, JSON Lines format, practice examples).
- `docs/history/MERGE_v3.0.0_VI.md`: how the two VietTrust discussion documents (S1–S10, checklist) map to the repository and what was changed.
- API `POST /api/v1/product/analyze` with schema, limits, errors, invariants and aggregation fixtures A1–A4 (SYSTEM_SPEC §3.8, §4); product report dashboard as the home page (§5.4); bundle, performance, rate-limit and test additions.
- RQ7 (aspect transfer) and RQ8 (does the guard make summaries more faithful); decisions D-12–D-21; new risks; roadmap tasks D08–D09, A01–A05, B07–B10, N13–N17, E07–E08, R08.
- `validate_docs.py` checks the new facts file against DATA_SPEC and recomputes the aggregation fixtures.

### Changed

- Proposal rewritten for VietTrust in Vietnamese and English (still 2 to under 10 pages, D-19); PDFs renamed `VietTrust_Proposal.pdf` and `VietTrust_Proposal_EN.pdf`.
- Home page `/` is the product report; the single-review page moves to `/review.html`. SYSTEM_SPEC §3.3 is renamed "Model choice and warnings" to avoid confusion with `routing_v1`.
- Team assignment rebalanced: ReviewInsight to SV1; routing, aggregation and dashboard to SV2; both annotate.
- Peak-memory budget 3.6 GiB and cold-start budget 120 s (up to four PhoBERT-base encoders may be loaded: M4, M5's two encoders, I2).

## 2.1.0 — 2026-10-17

Repository-ready layout for team implementation. No change to the scientific protocol.

### Added

- `docs/PROJECT_GUIDE_VI.md`: end-to-end guide in Vietnamese (phases, concepts, golden rules, FAQ).
- `docs/ROADMAP.md`: 45 tasks by milestone with owners and done criteria, ready to become GitHub issues.
- `CONTRIBUTING.md`: branches, commits, pull requests, data and code rules.
- `docs/proposal/`: week-3 project proposal in Vietnamese and English (`main_en.tex`, `sections_en/`, `references_en.bib`; `fit_hcmus.sty` gained an `[english]` option) in LaTeX (FIT-HCMUS template, font fallbacks added) and its 9-page PDF, with team details, related work and expected contributions (no callout boxes; template callout titles fixed for readability; no orphaned headings); implementation details (health endpoints, bundle hashes, hosting comparison) kept out of the proposal.
- `reproducibility/decisions.md` (decision log seeded with D-01–D-11) and `reproducibility/README.md`.
- `.github/workflows/docs.yml` (runs `scripts/validate_docs.py` on every push/PR) and a pull-request template.
- LaTeX build files in `.gitignore`.

### Moved

- `reports/DATA_FACTS.json` → `reproducibility/DATA_FACTS.json`; `reports/tools/data_facts.py` → `scripts/data_facts.py`; `reports/tools/validate_package.py` → `scripts/validate_docs.py`.
- `reports/REVIEW_VI.md` → `docs/history/REVIEW_v2.0.0_VI.md`; `references/course_requirements.pdf` → `docs/course/course_requirements.pdf`.

### Removed

- `CLAUDE.md`: Claude Code reads `AGENTS.md` when no `CLAUDE.md` exists, so `AGENTS.md` is the single instruction file for every coding agent (its working rules were merged into `AGENTS.md`).
- `SHA256SUMS` (Git already guarantees file integrity), `reports/VALIDATION.json` (regenerated by CI), and the 201-entry dataset catalog (dataset choice is final; the catalog is not needed to build the project).

## 2.0.0 — 2026-10-17

Base: v1.3.0 design package. This release replaces assumptions with facts verified on the real dataset and the authors' notebooks, simplifies the system to what a course project can build and defend, and adds the submission guide. Still a specification: no code, models or deployment exist yet.

### Corrected facts

- Data is downloadable from the author GitHub repository (pinned commit, archive and file SHA-256); Hugging Face copies are gated mirrors.
- The benchmark is the authors' preprocessed set (19,836 rows); raw v2 has 19,870 rows. The 34-row difference is stopword-only reviews.
- Train class counts corrected to the artifact (NO-SPAM 10,507, SPAM-3 2,463); paper Table 2 differs and the discrepancy is documented.
- The published 71.56 / 73.49 are standard `sklearn` macro-F1 (verified in the notebooks), not the harmonic formula printed in the paper; the v1.3.0 "metric caveat" is withdrawn.
- Authors' recipe documented from code: pooler output, max length 100, lr 2e-5, balanced class weights, Dev early stopping, single seed; paper/code mismatches in epochs recorded.
- Product keys exist (`link`); 99.3% of Test rows share a product with Train; data covers Shopee and Tiki, not only Shopee.
- v1 and v2 have equal split sizes but different row assignments.
- Hugging Face Docker/Gradio Spaces now require a paid plan to create; deployment target changed.
- `py_vncorenlp` behaviour (pyjnius, unpinned downloads, `os.chdir`) documented.

### Protocol changes

- Product-group CV (`gcv3_product`, `gcv5_product`) is mandatory; context claims need it plus a shuffled-description control.
- M5 description encoder frozen with cached windows (was tied and fine-tuned), plus a copy-containment signal; M1c added as a cheap context control.
- Loss study now includes the authors' balanced weighting (L1).
- R1 reproduction of the authors' recipe with three seeds added to the Test registry.
- Final registry refits M4/M5 with three seeds to show seed variation on Test; runtime stays seed 42.
- Test bootstrap is clustered by product.
- Robustness study defined (no diacritics, teencode, repetition, spacing).
- Budget recomputed: 75 neural fits, with a documented cut order.

### Product and system simplifications

- ReviewTrust Score removed (D-07). Decision states renamed `NO_SPAM_TOP`, `SPAM_TOP`, `MIXED_EVIDENCE`.
- Next.js replaced by static HTML/JS served by FastAPI in one container (D-08).
- Async batch jobs with bearer tokens replaced by synchronous batch ≤ 200 rows (D-10).
- Separate `/explain` endpoint; explanations on the segmented display text instead of raw offsets (D-11); `expected_bundle_sha256`/409 removed.
- Deployment on Google Cloud Run with documented alternatives and a mandatory local/video backup.
- Optional, flag-gated product-lookup integration with a terms-of-use check.

### New documents

- `docs/DELIVERABLES.md` (Vietnamese): five deliverables, proposal and progress-report contents, report and slide outlines, demo script, rubric checklist, defense Q&A.
- `reports/DATA_FACTS.json` and `reports/tools/data_facts.py`: regenerable dataset facts.
- `reports/tools/validate_package.py` and `reports/VALIDATION.json`: package checks.
- `reports/REVIEW_VI.md` rewritten as the v1.3.0 → v2.0.0 audit.
- Catalog entry 20 updated with verified facts.

### Migration notes

Nothing to migrate: no code existed. Any number produced under v1.3.0 assumptions (paper Train counts, Next.js, score gate) must not be reused.
