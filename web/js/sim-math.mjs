/**
 * Shared mathematical simulations & deterministic rule evaluators for VietTrust.
 * Pure ES module (no DOM, no storage, no unsafe sinks).
 *
 * Parity scope vs Python backend (`src/reviewtrust/text/normalize.py` & `copy_signal.py`):
 * - `htmlUnescape`: matches Python `html.unescape` (WHATWG HTML5 named entities + numeric
 *   charrefs including Windows-1252 remapping 0x80-0x9F, invalid codepoints, and U+FFFD
 *   replacement for 0x00, surrogates, and values > 0x10FFFF).
 * - `projectLightV2`: matches single-pass `html.unescape` -> Unicode NFC -> Python `str.split()`
 *   29-codepoint Unicode whitespace collapse -> C0/C1 control removal.
 * - `copyContainment5Gram`: matches distinct Unicode code-point 5-gram containment (`n = 5`)
 *   after `projectLightV2` and lowercase whitespace normalization. Minor Unicode case-folding
 *   differences between JS `.toLowerCase()` and Python `str.lower()` may occur on rare
 *   non-Vietnamese scripts.
 */

import { HTML5_ENTITIES } from "./html5-entities.mjs";

export const LABELS = ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"];

// Exact 29 Unicode code points where Python `str.isspace()` returns True.
const PY_WS_EDGE_RE =
  /^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]+|[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]+$/g;
const PY_WS_RUN_RE =
  /[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]+/g;

// Exact Python `html._charref` regex and `_invalid_charrefs` table.
const HTML_CHARREF_RE = /&(#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[^\t\n\f <&#;]{1,32};?)/g;

const INVALID_CHARREFS = Object.freeze({
  0x00: "\uFFFD",
  0x0d: "\r",
  0x80: "\u20AC",
  0x81: "\u0081",
  0x82: "\u201A",
  0x83: "\u0192",
  0x84: "\u201E",
  0x85: "\u2026",
  0x86: "\u2020",
  0x87: "\u2021",
  0x88: "\u02C6",
  0x89: "\u2030",
  0x8a: "\u0160",
  0x8b: "\u2039",
  0x8c: "\u0152",
  0x8d: "\u008D",
  0x8e: "\u017D",
  0x8f: "\u008F",
  0x90: "\u0090",
  0x91: "\u2018",
  0x92: "\u2019",
  0x93: "\u201C",
  0x94: "\u201D",
  0x95: "\u2022",
  0x96: "\u2013",
  0x97: "\u2014",
  0x98: "\u02DC",
  0x99: "\u2122",
  0x9a: "\u0161",
  0x9b: "\u203A",
  0x9c: "\u0153",
  0x9d: "\u009D",
  0x9e: "\u017E",
  0x9f: "\u0178",
});

function isInvalidHtmlCodepoint(num) {
  return (
    (num >= 0x01 && num <= 0x08) ||
    num === 0x0b ||
    (num >= 0x0e && num <= 0x1f) ||
    (num >= 0x7f && num <= 0x9f) ||
    (num >= 0xfdd0 && num <= 0xfdef) ||
    (num & 0xfffe) === 0xfffe
  );
}

function collapsePythonWhitespace(text) {
  return text.replace(PY_WS_EDGE_RE, "").replace(PY_WS_RUN_RE, " ");
}

/** Single-pass WHATWG HTML5 unescape matching Python `html.unescape`. */
export function htmlUnescape(raw) {
  const str = String(raw);
  if (!str.includes("&")) return str;
  return str.replace(HTML_CHARREF_RE, (_match, ref) => {
    if (ref[0] === "#") {
      const hex = ref[1] === "x" || ref[1] === "X";
      const digits = (hex ? ref.slice(2) : ref.slice(1)).replace(/;$/, "");
      const num = parseInt(digits, hex ? 16 : 10);
      if (Object.hasOwn(INVALID_CHARREFS, num)) {
        return INVALID_CHARREFS[num];
      }
      if (!Number.isFinite(num) || (num >= 0xd800 && num <= 0xdfff) || num > 0x10ffff) {
        return "\uFFFD";
      }
      if (isInvalidHtmlCodepoint(num)) {
        return "";
      }
      return String.fromCodePoint(num);
    }
    if (Object.hasOwn(HTML5_ENTITIES, ref)) {
      return HTML5_ENTITIES[ref];
    }
    for (let x = ref.length - 1; x >= 2; x -= 1) {
      const prefix = ref.slice(0, x);
      if (Object.hasOwn(HTML5_ENTITIES, prefix)) {
        return HTML5_ENTITIES[prefix] + ref.slice(x);
      }
    }
    return `&${ref}`;
  });
}

/** Single-pass HTML entity unescape + NFC + Python whitespace collapse + C0/C1 strip (DATA_SPEC §9.1). */
export function projectLightV2(raw) {
  const nfc = htmlUnescape(raw).normalize("NFC");
  const collapsed = collapsePythonWhitespace(nfc);
  let out = "";
  for (const ch of collapsed) {
    const code = ch.codePointAt(0);
    if (code < 32 || (code >= 127 && code <= 159)) continue;
    out += ch;
  }
  return out;
}

/** Character n-gram (Unicode code-point 5-gram) containment of review inside product description (ML_SPEC §4.3). */
export function copyContainment5Gram(review, description, n = 5) {
  const width = Math.max(1, Math.floor(n));
  const rText = collapsePythonWhitespace(projectLightV2(review).toLowerCase());
  const dText = collapsePythonWhitespace(projectLightV2(description).toLowerCase());
  const rChars = Array.from(rText);
  const dChars = Array.from(dText);
  if (rChars.length < width || dChars.length < width) return 0;
  const rSet = new Set();
  for (let i = 0; i <= rChars.length - width; i += 1) {
    rSet.add(rChars.slice(i, i + width).join(""));
  }
  const dSet = new Set();
  for (let i = 0; i <= dChars.length - width; i += 1) {
    dSet.add(dChars.slice(i, i + width).join(""));
  }
  let hit = 0;
  for (const g of rSet) {
    if (dSet.has(g)) hit += 1;
  }
  return rSet.size === 0 ? 0 : hit / rSet.size;
}

/** Half-up description window index selection q_t = floor(t*(J-1)/(K-1) + 0.5) (ML_SPEC §6.2). */
export function selectDescriptionWindows(totalWindows, maxWindows = 4) {
  const J = Math.max(0, Math.floor(totalWindows));
  const K = Math.max(0, Math.floor(maxWindows));
  if (J <= 0 || K <= 0) return [];
  if (J <= K) return Array.from({ length: J }, (_, i) => i);
  if (K === 1) return [0];
  return Array.from({ length: K }, (_, t) => Math.floor((t * (J - 1)) / (K - 1) + 0.5));
}

/** Numerically stable softmax with positive scalar temperature T (ML_SPEC §8). */
export function softmaxWithTemp(logits, temperature = 1.0) {
  const T = Math.max(0.05, Math.min(20, Number(temperature) || 1.0));
  const scaled = logits.map((z) => z / T);
  const m = Math.max(...scaled);
  const exps = scaled.map((x) => Math.exp(x - m));
  const sum = exps.reduce((a, b) => a + b, 0);
  const probs = exps.map((e) => e / sum);
  let bestIdx = 0;
  for (let i = 1; i < probs.length; i += 1) {
    if (probs[i] > probs[bestIdx]) bestIdx = i;
  }
  const label = LABELS[bestIdx];
  const q = 1 - probs[0];
  let decisionState = "NO_SPAM_TOP";
  if (label !== "NO-SPAM") decisionState = "SPAM_TOP";
  else if (q > 0.5) decisionState = "MIXED_EVIDENCE";
  const entropy = -probs.reduce((acc, p) => (p > 1e-15 ? acc + p * Math.log(p) : acc), 0);
  return { probs, q, label, decisionState, entropy, maxProb: probs[bestIdx] };
}

/** Deterministic routing_v1 (PROJECT_SPEC §6.2). */
export function routeReviewV1(probs, matchStatus = null, relevanceMode = "display_only") {
  let bestIdx = 0;
  for (let i = 1; i < 4; i += 1) {
    if (probs[i] > probs[bestIdx]) bestIdx = i;
  }
  const label = LABELS[bestIdx];
  const q = 1 - probs[0];
  const decisionState = label !== "NO-SPAM" ? "SPAM_TOP" : q > 0.5 ? "MIXED_EVIDENCE" : "NO_SPAM_TOP";
  let bucket = "product";
  if (decisionState === "NO_SPAM_TOP") {
    bucket = relevanceMode === "active" && matchStatus === "MISMATCH" ? "context_mismatch" : "product";
  } else if (decisionState === "MIXED_EVIDENCE") {
    bucket = "uncertain";
  } else if (label === "SPAM-2") {
    bucket = "service";
  } else {
    bucket = "flagged";
  }
  return { label, decisionState, q, bucket };
}

/** Deterministic aggregate_v1 claim threshold check (m_min = 2). */
export function evaluateClaimSupport(posCount, negCount, mMin = 2) {
  const total = Math.max(0, Math.floor(posCount)) + Math.max(0, Math.floor(negCount));
  const strengths = posCount >= mMin;
  const weaknesses = negCount >= mMin;
  const mixed = strengths && weaknesses;
  const lowSupport = total > 0 && total < 5;
  return { total, strengths, weaknesses, mixed, lowSupport };
}
