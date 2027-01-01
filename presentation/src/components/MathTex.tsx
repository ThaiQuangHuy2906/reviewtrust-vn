import { memo, useMemo, type CSSProperties } from "react";
import katex from "katex";

const KATEX_CACHE_LIMIT = 512;
const KATEX_HTML_CACHE = new Map<string, string>();
let fontsPrewarmed = false;

const KATEX_CORE_FACES = [
  '400 16px "KaTeX_Main"',
  '700 16px "KaTeX_Main"',
  'italic 400 16px "KaTeX_Math"',
  'italic 700 16px "KaTeX_Math"',
  '400 16px "KaTeX_AMS"',
  '400 16px "KaTeX_Size1"',
  '400 16px "KaTeX_Size2"',
] as const;

function renderKatexCached(tex: string, display: boolean): string {
  const key = `${display ? "D" : "I"}:${tex}`;
  const cached = KATEX_HTML_CACHE.get(key);
  if (cached !== undefined) return cached;
  const rendered = katex.renderToString(tex, {
    displayMode: display,
    output: "htmlAndMathml",
    throwOnError: false,
    strict: "ignore",
    trust: false,
  });
  if (KATEX_HTML_CACHE.size >= KATEX_CACHE_LIMIT) {
    const oldestKey = KATEX_HTML_CACHE.keys().next().value;
    if (oldestKey !== undefined) KATEX_HTML_CACHE.delete(oldestKey);
  }
  KATEX_HTML_CACHE.set(key, rendered);
  return rendered;
}

/**
 * Triggers off-main-thread decoding of the core KaTeX WOFF2 faces once per session
 * so first-time bold-italic / radical / big-op formulas (e.g. S06b \boldsymbol{\alpha}, \sqrt{d_a})
 * do not stall Blink layout on cold slide mount.
 */
export function prewarmKatexFonts(): void {
  if (fontsPrewarmed || typeof document === "undefined" || !("fonts" in document)) return;
  fontsPrewarmed = true;
  for (const face of KATEX_CORE_FACES) {
    try {
      void document.fonts.load(face);
    } catch {
      // Ignore if browser rejects synthetic font load
    }
  }
}

export interface KatexPrewarmEntry {
  readonly tex: string;
  readonly display?: boolean;
}

/**
 * Selectively populates the bounded KaTeX HTML cache in small idle chunks (<= 6 expressions
 * per slice) so prewarming itself never creates a main-thread Long Task and adds zero startup cost.
 */
export function scheduleKatexPrewarm(entries: readonly KatexPrewarmEntry[]): () => void {
  if (typeof window === "undefined" || entries.length === 0) return () => {};
  let cancelled = false;
  let cursor = 0;
  let idleId: number | null = null;
  let timerId: number | null = null;

  const win = window as Window & {
    requestIdleCallback?: (cb: (deadline: { timeRemaining: () => number }) => void, opts?: { timeout?: number }) => number;
    cancelIdleCallback?: (id: number) => void;
  };

  const runChunk = (deadline?: { timeRemaining: () => number }) => {
    if (cancelled) return;
    let processed = 0;
    while (cursor < entries.length && processed < 6) {
      if (deadline && processed > 0 && deadline.timeRemaining() < 4) break;
      const e = entries[cursor++];
      renderKatexCached(e.tex, Boolean(e.display));
      processed += 1;
    }
    if (cursor < entries.length && !cancelled) {
      scheduleNext();
    }
  };

  const scheduleNext = () => {
    if (typeof win.requestIdleCallback === "function") {
      idleId = win.requestIdleCallback(runChunk, { timeout: 180 });
    } else {
      timerId = window.setTimeout(() => runChunk(), 24);
    }
  };

  scheduleNext();

  return () => {
    cancelled = true;
    if (idleId !== null && typeof win.cancelIdleCallback === "function") {
      win.cancelIdleCallback(idleId);
    }
    if (timerId !== null) {
      window.clearTimeout(timerId);
    }
  };
}

interface MathTexProps {
  tex: string;
  display?: boolean;
  className?: string;
  style?: CSSProperties;
}

export const MathTex = memo(function MathTex({
  tex,
  display = false,
  className = "",
  style,
}: MathTexProps) {
  const html = useMemo(() => renderKatexCached(tex, display), [tex, display]);
  if (display) {
    return <div className={`vt-math-display ${className}`.trim()} style={style} dangerouslySetInnerHTML={{ __html: html }} />;
  }
  return <span className={`vt-math-inline ${className}`.trim()} style={style} dangerouslySetInnerHTML={{ __html: html }} />;
});

interface SvgMathProps {
  x: number;
  y: number;
  width: number;
  height: number;
  tex: string;
  fontSize?: number;
  color?: string;
  align?: "left" | "center" | "right";
  display?: boolean;
  className?: string;
}

/**
 * Renders genuine KaTeX vector typography inside SVG diagrams via foreignObject
 * so mathematical annotations share identical notation, subscripts, bold vectors,
 * structured MathML accessibility, and self-hosted KaTeX fonts across live Chromium,
 * offline HTML, PDF, and PPTX.
 */
export const SvgMath = memo(function SvgMath({
  x,
  y,
  width,
  height,
  tex,
  fontSize = 16,
  color = "#172b38",
  align = "center",
  display = false,
  className = "",
}: SvgMathProps) {
  const justifyContent = align === "left" ? "flex-start" : align === "right" ? "flex-end" : "center";
  return (
    <foreignObject x={x} y={y} width={width} height={height} className={`vt-svg-math ${className}`.trim()}>
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent,
          fontSize,
          lineHeight: 1.15,
          color,
          whiteSpace: "nowrap",
          overflow: "visible",
        }}
      >
        <MathTex tex={tex} display={display} />
      </div>
    </foreignObject>
  );
});
