export type SpamLabel = "NO-SPAM" | "SPAM-1" | "SPAM-2" | "SPAM-3";
export type DecisionState = "NO_SPAM_TOP" | "SPAM_TOP" | "MIXED_EVIDENCE";
export type Bucket = "product" | "service" | "flagged" | "uncertain" | "context_mismatch";
export type MatchStatus = "MATCH" | "MISMATCH" | "UNCERTAIN" | "NOT_CHECKED";

export interface SoftmaxResult {
  probs: [number, number, number, number];
  q: number;
  label: SpamLabel;
  decisionState: DecisionState;
  entropy: number;
  maxProb: number;
}

export interface ClaimSupportResult {
  total: number;
  strengths: boolean;
  weaknesses: boolean;
  mixed: boolean;
  lowSupport: boolean;
}

export declare const LABELS: readonly ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"];

export declare function htmlUnescape(raw: string): string;
export declare function projectLightV2(raw: string): string;
export declare function copyContainment5Gram(review: string, description: string, n?: number): number;
export declare function selectDescriptionWindows(totalWindows: number, maxWindows?: number): number[];
export declare function softmaxWithTemp(
  logits: readonly [number, number, number, number],
  temperature?: number,
): SoftmaxResult;
export declare function routeReviewV1(
  probs: readonly [number, number, number, number],
  matchStatus?: MatchStatus | null,
  relevanceMode?: "active" | "display_only",
): { label: SpamLabel; decisionState: DecisionState; q: number; bucket: Bucket };
export declare function evaluateClaimSupport(
  posCount: number,
  negCount: number,
  mMin?: number,
): ClaimSupportResult;
