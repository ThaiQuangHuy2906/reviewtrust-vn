import type { ReactNode } from "react";

export interface SlideFrameProps {
  badge: string;
  badgeVariant?: "main" | "appendix" | "example";
  title: string;
  subtitle?: string;
  eyebrow?: string;
  stepLabels?: readonly string[];
  activeStep: number;
  totalSteps: number;
  onSelectStep: (step: number) => void;
  counterLabel: string;
  footerNote: ReactNode;
  progressPct: number;
  isHero?: boolean;
  isStaticExport?: boolean;
  staticPartLabel?: string;
  headerRightExtra?: ReactNode;
  children: ReactNode;
}

export function SlideFrame({
  badge,
  badgeVariant = "main",
  title,
  subtitle,
  eyebrow,
  stepLabels,
  activeStep,
  totalSteps,
  onSelectStep,
  counterLabel,
  footerNote,
  progressPct,
  isHero = false,
  isStaticExport = false,
  staticPartLabel,
  headerRightExtra,
  children,
}: SlideFrameProps) {
  const badgeClass =
    badgeVariant === "appendix"
      ? "slide-index is-appendix"
      : badgeVariant === "example"
        ? "slide-index is-example"
        : "slide-index";
  const eyebrowClass =
    badgeVariant === "appendix"
      ? "slide-eyebrow is-appendix"
      : badgeVariant === "example"
        ? "slide-eyebrow is-example"
        : "slide-eyebrow";
  const dotClass =
    badgeVariant === "appendix"
      ? "footer-dot is-appendix"
      : badgeVariant === "example"
        ? "footer-dot is-example"
        : "footer-dot";

  return (
    <div className={`slide-frame${isHero ? " is-hero" : ""}`}>
      {!isHero && (
        <header className="slide-header">
          <div className="slide-header-main">
            <div className="slide-title-row">
              <span className={badgeClass}>{badge}</span>
              <h1 className="slide-title">{title}</h1>
            </div>
            {subtitle && <p className="slide-subtitle">{subtitle}</p>}
          </div>
          <div className="slide-header-right">
            {eyebrow && <span className={eyebrowClass}>{eyebrow}</span>}
            {isStaticExport && staticPartLabel && (
              <span className="static-part-pill">{staticPartLabel}</span>
            )}
            {!isStaticExport && stepLabels && stepLabels.length > 1 && (
              <div className="step-tabs" role="tablist" aria-label="Các bước trên slide">
                {stepLabels.map((lbl, idx) => (
                  <button
                    key={lbl}
                    type="button"
                    role="tab"
                    aria-selected={idx === activeStep}
                    className={`step-tab${idx === activeStep ? " is-active" : idx < activeStep ? " is-done" : ""}`}
                    onClick={() => onSelectStep(idx)}
                  >
                    <span className="step-tab-num">{idx + 1}</span>
                    {lbl}
                  </button>
                ))}
              </div>
            )}
            {headerRightExtra}
          </div>
        </header>
      )}

      <div className="slide-body">{children}</div>

      <footer className="slide-footer">
        <div className="footer-left">
          <span className="footer-counter">{counterLabel}</span>
          {!isHero && <span className={dotClass} aria-hidden="true" />}
          {!isHero && <span className="footer-note">{footerNote}</span>}
        </div>
        <div className="footer-right">
          {!isStaticExport && totalSteps > 1 && (
            <div className="step-dots" aria-label="Tiến độ bước trong slide">
              {Array.from({ length: totalSteps }, (_, idx) => (
                <button
                  key={idx}
                  type="button"
                  aria-label={`Bước ${idx + 1}`}
                  className={`step-dot${idx === activeStep ? " is-active" : idx < activeStep ? " is-done" : ""}`}
                  onClick={() => onSelectStep(idx)}
                />
              ))}
            </div>
          )}
        </div>
      </footer>

      <div className="stage-progress-track" aria-hidden="true">
        <div className="stage-progress-fill" style={{ width: `${Math.max(0, Math.min(100, progressPct))}%` }} />
      </div>
    </div>
  );
}
