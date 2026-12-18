/**
 * Lightweight, strict-CSP-safe UI & motion helpers shared across VietTrust pages.
 * Safe in headless Node DOM-double tests (all browser APIs guarded).
 */

export const SVG_NS = "http://www.w3.org/2000/svg";

export function prefersReducedMotion() {
  return Boolean(globalThis.window?.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
}

export function createEl(tag, className = "", text = undefined) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

export function createSvgEl(tag, attrs = {}, text = null) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== undefined && value !== null) {
      node.setAttribute(key, String(value));
    }
  }
  if (text !== null) node.textContent = String(text);
  return node;
}

export function triggerReveal(element) {
  if (!element || typeof element.className !== "string") return;
  const base = element.className.replace(/\breveal-enter\b/g, "").trim();
  element.className = base;
  if (prefersReducedMotion()) return;
  if (typeof element.offsetWidth === "number") {
    void element.offsetWidth;
  }
  element.className = base ? `${base} reveal-enter` : "reveal-enter";
}

export function scrollIntoViewSafely(element, block = "start") {
  if (!element || typeof element.scrollIntoView !== "function") return;
  element.scrollIntoView({
    behavior: prefersReducedMotion() ? "auto" : "smooth",
    block,
  });
}
