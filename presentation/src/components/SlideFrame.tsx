import type { ReactNode } from "react";

export interface SlideFrameProps {
  /** Short editorial slide number or appendix code displayed quietly in the bottom-right footer. */
  pageNumber: string;
  variant?: "main" | "hero" | "transition" | "close" | "appendix";
  title?: string;
  subtitle?: string;
  /** Quiet uppercase section label in the top-right bar. */
  sectionLabel: string;
  /** Short source / provenance label in the bottom-left footer. */
  footerLeft: ReactNode;
  /** Optional static part indicator shown quietly alongside sectionLabel on split PDF/PPTX pages. */
  staticPartLabel?: string;
  children: ReactNode;
}

export function SlideFrame({
  pageNumber,
  variant = "main",
  title,
  subtitle,
  sectionLabel,
  footerLeft,
  staticPartLabel,
  children,
}: SlideFrameProps) {
  const isSpecial = variant === "hero" || variant === "close" || variant === "transition";
  const isAppendix = variant === "appendix";
  const frameClass = `slide-frame${
    variant === "hero"
      ? " is-hero"
      : variant === "close"
        ? " is-close"
        : variant === "transition"
          ? " is-transition"
          : isAppendix
            ? " is-appendix"
            : ""
  }`;

  return (
    <div className={frameClass}>
      <header className="vt-top">
        {variant === "hero" ? (
          <span>
            FIT-HCMUS<span className="vt-section-sep">/</span>Nhập môn Học máy
          </span>
        ) : (
          <span className="vt-brand">
            <i className={`vt-mark${isAppendix ? " vt-mark--appendix" : ""}`} aria-hidden="true" />
            VietTrust
          </span>
        )}
        <span className="vt-section">
          {sectionLabel}
          {staticPartLabel && (
            <>
              <span className="vt-section-sep">/</span>
              {staticPartLabel}
            </>
          )}
        </span>
      </header>

      {!isSpecial && title && (
        <div className="vt-header">
          <h1 className="vt-headline">{title}</h1>
          {subtitle && <p className="vt-subtitle">{subtitle}</p>}
        </div>
      )}

      <div className="slide-body vt-enter">{children}</div>

      <footer className="vt-foot">
        <span>{footerLeft}</span>
        <span className="vt-foot-num">{pageNumber}</span>
      </footer>
    </div>
  );
}
