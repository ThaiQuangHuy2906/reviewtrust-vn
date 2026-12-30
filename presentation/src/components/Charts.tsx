import { LABELS } from "../lib/math";

export interface ForestItem {
  label: string;
  sublabel?: string;
  estimate: number;
  lower: number;
  upper: number;
  color: string;
  tag?: string;
}

export function ForestPlot({
  items,
  minX,
  maxX,
  ticks,
  unit = "pp",
  width = 980,
  rowHeight = 96,
  leftPad = 355,
  rightPad = 285,
  showGuide = false,
}: {
  items: readonly ForestItem[];
  minX: number;
  maxX: number;
  ticks: readonly number[];
  unit?: string;
  width?: number;
  rowHeight?: number;
  leftPad?: number;
  rightPad?: number;
  showGuide?: boolean;
}) {
  const guideH = showGuide ? 34 : 0;
  const topPad = 46 + guideH;
  const bottomPad = 50;
  const plotW = width - leftPad - rightPad;
  const height = topPad + items.length * rowHeight + bottomPad;
  const scaleX = (v: number) => leftPad + ((v - minX) / (maxX - minX)) * plotW;
  const zeroX = scaleX(0);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label="Biểu đồ khoảng tin cậy 95% bootstrap">
      {showGuide && (
        <g>
          <rect x="8" y="4" width={width - 16} height="32" rx="9" fill="#f1f5f9" stroke="#cbd5e1" strokeWidth="1" />
          <text x={width / 2} y="25" textAnchor="middle" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="600" fill="#33455e">
            Cách đọc: Chấm tròn = ước lượng điểm | Thanh ngang = khoảng tin cậy 95% | Chạm vạch đỏ (Δ = 0) = CI chứa 0
          </text>
        </g>
      )}
      {/* Subtle zero-crossing shaded zone */}
      {ticks.map((t) => {
        const x = scaleX(t);
        const isZero = Math.abs(t) < 1e-9;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={topPad - 6}
              y2={height - bottomPad}
              stroke={isZero ? "#d91c48" : "#dce4ef"}
              strokeWidth={isZero ? 2.6 : 1.3}
              strokeDasharray={isZero ? "6 4" : "3 4"}
            />
            <text
              x={x}
              y={height - 14}
              textAnchor="middle"
              fontSize="17"
              fontFamily="var(--font-sans)"
              fontWeight={isZero ? 700 : 600}
              fill={isZero ? "#b3123a" : "#4c5f79"}
            >
              {t > 0 ? `+${(t * 100).toFixed(0)}` : `${(t * 100).toFixed(0)}`}
            </text>
          </g>
        );
      })}
      {items.map((item, idx) => {
        const cy = topPad + idx * rowHeight + rowHeight / 2;
        const x1 = scaleX(Math.max(minX, item.lower));
        const x2 = scaleX(Math.min(maxX, item.upper));
        const xm = scaleX(item.estimate);
        const sign = item.estimate >= 0 ? "+" : "−";
        const valStr = `${sign}${Math.abs(item.estimate * 100).toFixed(2).replace(".", ",")} ${unit}`;
        return (
          <g key={item.label}>
            {idx % 2 === 0 && (
              <rect
                x={leftPad}
                y={cy - rowHeight / 2 + 5}
                width={plotW}
                height={rowHeight - 10}
                rx="10"
                fill="rgba(241, 245, 250, 0.78)"
              />
            )}
            <text
              x={leftPad - 18}
              y={cy - (item.sublabel ? 12 : 0)}
              textAnchor="end"
              dominantBaseline="middle"
              fontFamily="var(--font-display)"
              fontSize="20.5"
              fontWeight="700"
              fill="#0c172a"
            >
              {item.label}
            </text>
            {item.sublabel && (
              <text
                x={leftPad - 18}
                y={cy + 14}
                textAnchor="end"
                dominantBaseline="middle"
                fontFamily="var(--font-sans)"
                fontSize="16"
                fontWeight="500"
                fill="#4c5f79"
              >
                {item.sublabel}
              </text>
            )}
            {/* Confidence Interval whisker */}
            <line x1={x1} x2={x2} y1={cy} y2={cy} stroke={item.color} strokeWidth="6.5" strokeLinecap="round" opacity="0.94" />
            <line x1={x1} x2={x1} y1={cy - 13} y2={cy + 13} stroke={item.color} strokeWidth="3.2" strokeLinecap="round" />
            <line x1={x2} x2={x2} y1={cy - 13} y2={cy + 13} stroke={item.color} strokeWidth="3.2" strokeLinecap="round" />
            <circle cx={xm} cy={cy} r="9.5" fill={item.color} stroke="#ffffff" strokeWidth="3" />
            {/* Point estimate in clean proportional tabular display */}
            <text
              x={width - rightPad + 18}
              y={cy - (item.tag ? 12 : 0)}
              dominantBaseline="middle"
              fontFamily="var(--font-display)"
              fontSize="23"
              fontWeight="800"
              fill={item.color}
            >
              {valStr}
            </text>
            {item.tag && (
              <text
                x={width - rightPad + 18}
                y={cy + 14}
                dominantBaseline="middle"
                fontFamily="var(--font-sans)"
                fontSize="15.5"
                fontWeight="600"
                fill="#4c5f79"
              >
                {item.tag}
              </text>
            )}
          </g>
        );
      })}
      <line x1={leftPad} x2={width - rightPad} y1={height - bottomPad} y2={height - bottomPad} stroke="#94a3b8" strokeWidth="1.6" />
      <text x={zeroX} y={topPad - 18} textAnchor="middle" fontFamily="var(--font-display)" fontSize="16" fontWeight="700" fill="#b3123a">
        Không chênh lệch (Δ = 0)
      </text>
    </svg>
  );
}

/**
 * Honest difference dot plot relative to a baseline (0,00 pp), avoiding truncated-axis bar distortion.
 * Used for the S07 imbalance loss study against pre-registered promotion threshold (+1,10 pp).
 */
export interface DeltaDotItem {
  label: string;
  sublabel: string;
  deltaPp: number;
  absolutePct: number;
  color: string;
  statusTag: string;
}

export function DeltaDotPlot({
  items,
  thresholdPp,
  minPp = -1.6,
  maxPp = 1.6,
  ticks = [-1.5, -1.0, -0.5, 0, 0.5, 1.0, 1.5],
  width = 1040,
  rowHeight = 90,
}: {
  items: readonly DeltaDotItem[];
  thresholdPp: number;
  minPp?: number;
  maxPp?: number;
  ticks?: readonly number[];
  width?: number;
  rowHeight?: number;
}) {
  const leftPad = 310;
  const rightPad = 305;
  const topPad = 56;
  const bottomPad = 48;
  const plotW = width - leftPad - rightPad;
  const height = topPad + items.length * rowHeight + bottomPad;
  const sx = (v: number) => leftPad + ((v - minPp) / (maxPp - minPp)) * plotW;
  const zeroX = sx(0);
  const thrX = sx(thresholdPp);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label="Biểu đồ chấm chênh lệch Macro-F1 so với Cross-Entropy chuẩn L0">
      {/* Shaded promotion zone >= thresholdPp */}
      <rect
        x={thrX}
        y={topPad - 8}
        width={Math.max(0, width - rightPad - thrX)}
        height={height - topPad - bottomPad + 8}
        fill="rgba(10, 132, 101, 0.09)"
      />
      <line
        x1={thrX}
        x2={thrX}
        y1={topPad - 10}
        y2={height - bottomPad}
        stroke="#0a8465"
        strokeWidth="2.6"
        strokeDasharray="6 4"
      />
      <text x={thrX + 8} y={topPad - 20} textAnchor="start" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="700" fill="#046c50">
        Ngưỡng đổi (+{thresholdPp.toFixed(2).replace(".", ",")} pp)
      </text>

      {ticks.map((t) => {
        const x = sx(t);
        const isZero = Math.abs(t) < 1e-9;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={topPad - 6}
              y2={height - bottomPad}
              stroke={isZero ? "#1b4fd8" : "#dce4ef"}
              strokeWidth={isZero ? 2.4 : 1.2}
              strokeDasharray={isZero ? "0" : "3 4"}
            />
            <text
              x={x}
              y={height - 14}
              textAnchor="middle"
              fontSize="16"
              fontFamily="var(--font-sans)"
              fontWeight={isZero ? 700 : 500}
              fill={isZero ? "#1540b8" : "#4c5f79"}
            >
              {t > 0 ? `+${t.toFixed(1).replace(".", ",")}` : t === 0 ? "0,0" : `−${Math.abs(t).toFixed(1).replace(".", ",")}`}
            </text>
          </g>
        );
      })}
      <text x={zeroX - 10} y={topPad - 20} textAnchor="end" fontFamily="var(--font-display)" fontSize="15.5" fontWeight="700" fill="#1540b8">
        Mốc chuẩn L0 (0,00)
      </text>

      {items.map((item, idx) => {
        const cy = topPad + idx * rowHeight + rowHeight / 2;
        const x = sx(item.deltaPp);
        const sign = item.deltaPp > 0 ? "+" : item.deltaPp < 0 ? "−" : "";
        const deltaStr = `${sign}${Math.abs(item.deltaPp).toFixed(2).replace(".", ",")} pp`;
        return (
          <g key={item.label}>
            {idx % 2 === 0 && (
              <rect x={leftPad} y={cy - rowHeight / 2 + 6} width={plotW} height={rowHeight - 12} rx="10" fill="rgba(241, 245, 250, 0.72)" />
            )}
            <text x={leftPad - 18} y={cy - 11} textAnchor="end" dominantBaseline="middle" fontFamily="var(--font-display)" fontSize="20" fontWeight="700" fill="#0c172a">
              {item.label}
            </text>
            <text x={leftPad - 18} y={cy + 14} textAnchor="end" dominantBaseline="middle" fontFamily="var(--font-sans)" fontSize="15.5" fontWeight="500" fill="#4c5f79">
              {item.sublabel}
            </text>
            {/* Lollipop stem from 0 to delta */}
            <line x1={zeroX} x2={x} y1={cy} y2={cy} stroke={item.color} strokeWidth="6" strokeLinecap="round" />
            <circle cx={x} cy={cy} r="10.5" fill={item.color} stroke="#ffffff" strokeWidth="3" />
            <text x={width - rightPad + 18} y={cy - 11} dominantBaseline="middle" fontFamily="var(--font-display)" fontSize="22" fontWeight="800" fill={item.color}>
              {deltaStr} ({item.absolutePct.toFixed(2).replace(".", ",")}%)
            </text>
            <text x={width - rightPad + 18} y={cy + 14} dominantBaseline="middle" fontFamily="var(--font-sans)" fontSize="15" fontWeight="600" fill="#4c5f79">
              {item.statusTag}
            </text>
          </g>
        );
      })}
      <line x1={leftPad} x2={width - rightPad} y1={height - bottomPad} y2={height - bottomPad} stroke="#94a3b8" strokeWidth="1.6" />
    </svg>
  );
}

const SHORT_CLASS_VI: Record<string, string> = {
  "NO-SPAM": "Bình thường",
  "SPAM-1": "Quảng cáo / chép",
  "SPAM-2": "Chỉ shop / giao",
  "SPAM-3": "Không phải review",
};

export function ConfusionHeatmap({
  matrix,
  normalized = false,
}: {
  matrix: readonly (readonly number[])[];
  normalized?: boolean;
}) {
  const rowSums = matrix.map((r) => r.reduce((a, b) => a + b, 0));
  return (
    <div style={{ width: "100%" }}>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "194px repeat(4, 1fr)",
          gap: 10,
          alignItems: "stretch",
        }}
      >
        <div style={{ fontSize: 15, fontWeight: 600, color: "var(--ink-500)", display: "flex", alignItems: "flex-end", paddingBottom: 10 }}>
          Nhãn thật \ Dự đoán
        </div>
        {LABELS.map((lbl) => (
          <div
            key={lbl}
            style={{
              textAlign: "center",
              padding: "11px 6px",
              background: "var(--slate-soft)",
              borderRadius: 11,
            }}
          >
            <div className="mono" style={{ fontSize: 15.5, fontWeight: 700, color: "var(--ink-950)" }}>{lbl}</div>
            <div style={{ fontSize: 13.5, fontWeight: 500, color: "var(--ink-600)", marginTop: 2 }}>{SHORT_CLASS_VI[lbl]}</div>
          </div>
        ))}
        {matrix.map((row, r) => (
          <div key={LABELS[r]} style={{ display: "contents" }}>
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                padding: "12px 14px",
                background: "var(--slate-soft)",
                borderRadius: 11,
              }}
            >
              <span className="mono" style={{ fontSize: 15.5, fontWeight: 700, color: "var(--ink-950)" }}>
                {LABELS[r]}
              </span>
              <span style={{ fontSize: 14, color: "var(--ink-600)", marginTop: 2 }}>
                {SHORT_CLASS_VI[LABELS[r]]} ({rowSums[r].toLocaleString("vi-VN")})
              </span>
            </div>
            {row.map((val, c) => {
              const frac = rowSums[r] > 0 ? val / rowSums[r] : 0;
              const isDiag = r === c;
              const isTopErr = r === 2 && c === 0; // SPAM-2 -> NO-SPAM (117)
              const bg = isDiag
                ? `rgba(10, 132, 101, ${0.16 + frac * 0.72})`
                : val === 0
                  ? "#f8fafd"
                  : `rgba(217, 28, 72, ${0.08 + Math.min(1, frac * 2.15) * 0.56})`;
              const textColor = (isDiag && frac > 0.6) || (!isDiag && frac > 0.28) ? "#ffffff" : "#0c172a";
              return (
                <div
                  key={`${r}-${c}`}
                  style={{
                    background: bg,
                    color: textColor,
                    borderRadius: 13,
                    padding: "18px 8px",
                    textAlign: "center",
                    border: isTopErr
                      ? "2.5px solid #d91c48"
                      : isDiag
                        ? "1.5px solid rgba(10, 132, 101, 0.45)"
                        : "1px solid rgba(203, 213, 225, 0.5)",
                    boxShadow: isTopErr ? "0 8px 20px -10px rgba(217, 28, 72, 0.45)" : "none",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                  }}
                >
                  <span className="num-display" style={{ fontSize: 28, lineHeight: 1.1 }}>
                    {normalized ? `${(frac * 100).toFixed(1).replace(".", ",")}%` : val.toLocaleString("vi-VN")}
                  </span>
                  <span className="num-tabular" style={{ fontSize: 14.5, opacity: 0.88, marginTop: 5, fontWeight: 500 }}>
                    {normalized ? `${val.toLocaleString("vi-VN")} mẫu` : `${(frac * 100).toFixed(1).replace(".", ",")}%`}
                  </span>
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

export interface RelBin {
  readonly bin: number;
  readonly count: number;
  readonly meanConfidence: number | null;
  readonly meanObserved: number | null;
}

export function ReliabilityDiagram({
  rawBins,
  calBins,
  rawEce,
  calEce,
  title,
  yLabel,
  width = 680,
  height = 460,
}: {
  rawBins: readonly RelBin[];
  calBins: readonly RelBin[];
  rawEce: number;
  calEce: number;
  title: string;
  yLabel: string;
  width?: number;
  height?: number;
}) {
  const padL = 78;
  const padR = 26;
  const padT = 44;
  const padB = 60;
  const pw = width - padL - padR;
  const ph = height - padT - padB;
  const sx = (v: number) => padL + v * pw;
  const sy = (v: number) => padT + (1 - v) * ph;

  const validRaw = rawBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);
  const validCal = calBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);

  const toPath = (bins: readonly RelBin[]) =>
    bins.map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence!).toFixed(1)} ${sy(b.meanObserved!).toFixed(1)}`).join(" ");

  // Shaded calibration gap polygon between raw curve and perfect diagonal
  const gapPoly =
    validRaw.length > 1
      ? [
          ...validRaw.map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence!).toFixed(1)} ${sy(b.meanObserved!).toFixed(1)}`),
          ...[...validRaw].reverse().map((b) => `L ${sx(b.meanConfidence!).toFixed(1)} ${sy(b.meanConfidence!).toFixed(1)}`),
          "Z",
        ].join(" ")
      : "";

  const ticks = [0, 0.2, 0.4, 0.6, 0.8, 1.0];
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label={title}>
      <defs>
        <linearGradient id="relGapGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#d97706" stopOpacity="0.16" />
          <stop offset="100%" stopColor="#d97706" stopOpacity="0.04" />
        </linearGradient>
      </defs>
      <text x={padL} y={24} fontFamily="var(--font-display)" fontSize="20" fontWeight="700" fill="#0c172a">
        {title}
      </text>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={padL} x2={width - padR} y1={sy(t)} y2={sy(t)} stroke="#e3eaf3" strokeWidth="1.2" />
          <line x1={sx(t)} x2={sx(t)} y1={padT} y2={height - padB} stroke="#e3eaf3" strokeWidth="1.2" />
          <text x={padL - 12} y={sy(t)} textAnchor="end" dominantBaseline="middle" fontSize="15.5" fontFamily="var(--font-sans)" fill="#647690">
            {t.toFixed(1).replace(".", ",")}
          </text>
          <text x={sx(t)} y={height - padB + 24} textAnchor="middle" fontSize="15.5" fontFamily="var(--font-sans)" fill="#647690">
            {t.toFixed(1).replace(".", ",")}
          </text>
        </g>
      ))}
      {/* Shaded calibration error area for uncalibrated curve */}
      {gapPoly && <path d={gapPoly} fill="url(#relGapGrad)" />}
      {/* Ideal diagonal */}
      <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} stroke="#647690" strokeWidth="2.2" strokeDasharray="7 5" />
      <text
        x={sx(0.24)}
        y={sy(0.3)}
        fontSize="14"
        fontWeight="600"
        fill="#647690"
        transform={`rotate(-34 ${sx(0.24)} ${sy(0.3)})`}
      >
        Đường lý tưởng
      </text>
      <path d={toPath(validRaw)} fill="none" stroke="#d97706" strokeWidth="3.2" strokeLinejoin="round" />
      <path d={toPath(validCal)} fill="none" stroke="#0a8465" strokeWidth="4.2" strokeLinejoin="round" />
      {validRaw.map((b) => (
        <rect
          key={`r-${b.bin}`}
          x={sx(b.meanConfidence!) - 4.5}
          y={sy(b.meanObserved!) - 4.5}
          width="9"
          height="9"
          rx="2"
          fill="#d97706"
          stroke="#ffffff"
          strokeWidth="1.5"
        />
      ))}
      {validCal.map((b) => (
        <circle
          key={`c-${b.bin}`}
          cx={sx(b.meanConfidence!)}
          cy={sy(b.meanObserved!)}
          r="6"
          fill="#0a8465"
          stroke="#ffffff"
          strokeWidth="2"
        />
      ))}
      <rect x={padL + 14} y={padT + 14} width="328" height="78" rx="12" fill="rgba(255,255,255,0.96)" stroke="#d7e1ee" strokeWidth="1.4" />
      <line x1={padL + 28} x2={padL + 56} y1={padT + 38} y2={padT + 38} stroke="#d97706" strokeWidth="3.5" />
      <text x={padL + 66} y={padT + 43} fontSize="16" fontWeight="600" fontFamily="var(--font-sans)" fill="#b45309">
        Chưa hiệu chỉnh (ECE {rawEce.toFixed(4).replace(".", ",")})
      </text>
      <line x1={padL + 28} x2={padL + 56} y1={padT + 68} y2={padT + 68} stroke="#0a8465" strokeWidth="4.2" />
      <text x={padL + 66} y={padT + 73} fontSize="16" fontWeight="700" fontFamily="var(--font-sans)" fill="#046c50">
        Đã hiệu chỉnh (ECE {calEce.toFixed(4).replace(".", ",")})
      </text>

      <text x={padL + pw / 2} y={height - 10} textAnchor="middle" fontSize="16.5" fontWeight="600" fill="#33455e">
        Xác suất dự đoán trung bình (15 khoảng đều nhau)
      </text>
      <text
        x={22}
        y={padT + ph / 2}
        textAnchor="middle"
        fontSize="16.5"
        fontWeight="600"
        fill="#33455e"
        transform={`rotate(-90 22 ${padT + ph / 2})`}
      >
        {yLabel}
      </text>
    </svg>
  );
}

export function LearningCurveChart({
  points,
  title,
  bestEpoch = 2,
  width = 620,
  height = 272,
}: {
  points: readonly { epoch: number; runs?: number; trainLossMean: number; stopNllMean: number }[];
  title: string;
  bestEpoch?: number;
  width?: number;
  height?: number;
}) {
  // Filter to balanced common epochs (all runs present, e.g., n = 9 for Ep 1-4)
  // to avoid survivorship bias when early stopping (patience = 2) halts most folds at Ep 4.
  const maxRuns = Math.max(...points.map((p) => p.runs ?? 0));
  const balancedPoints = maxRuns > 0 ? points.filter((p) => (p.runs ?? maxRuns) === maxRuns) : points;
  const plotPoints = balancedPoints.length >= 2 ? balancedPoints : points;

  const padL = 58;
  const padR = 24;
  const padT = 34;
  const padB = 40;
  const pw = width - padL - padR;
  const ph = height - padT - padB;
  const maxEp = Math.max(...plotPoints.map((p) => p.epoch), 4);
  const minY = 0.1;
  const maxY = 0.7;
  const sx = (ep: number) => padL + ((ep - 1) / Math.max(1, maxEp - 1)) * pw;
  const sy = (v: number) => padT + (1 - (v - minY) / (maxY - minY)) * ph;

  const trainPath = plotPoints.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.epoch)} ${sy(p.trainLossMean)}`).join(" ");
  const valPath = plotPoints.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.epoch)} ${sy(p.stopNllMean)}`).join(" ");

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label={title}>
      <text x={padL} y={20} fontFamily="var(--font-display)" fontSize="15.5" fontWeight="700" fill="#0c172a">
        {title}
      </text>
      {[0.1, 0.25, 0.4, 0.55, 0.7].map((t) => (
        <g key={t}>
          <line x1={padL} x2={width - padR} y1={sy(t)} y2={sy(t)} stroke="#e3eaf3" strokeWidth="1.2" />
          <text x={padL - 10} y={sy(t)} textAnchor="end" dominantBaseline="middle" fontSize="14.5" fontFamily="var(--font-sans)" fill="#647690">
            {t.toFixed(2).replace(".", ",")}
          </text>
        </g>
      ))}
      <line x1={sx(bestEpoch)} x2={sx(bestEpoch)} y1={padT} y2={height - padB} stroke="#0a8465" strokeWidth="2.2" strokeDasharray="5 4" />
      <text x={sx(bestEpoch) + 8} y={padT + 18} fontSize="14.5" fontWeight="700" fill="#046c50">
        Dừng tối ưu: Ep {bestEpoch}
      </text>
      <path d={trainPath} fill="none" stroke="#1b4fd8" strokeWidth="3.5" />
      <path d={valPath} fill="none" stroke="#d91c48" strokeWidth="3.5" />
      {plotPoints.map((p) => (
        <g key={p.epoch}>
          <circle cx={sx(p.epoch)} cy={sy(p.trainLossMean)} r="5.5" fill="#1b4fd8" stroke="#fff" strokeWidth="1.8" />
          <circle cx={sx(p.epoch)} cy={sy(p.stopNllMean)} r="5.5" fill="#d91c48" stroke="#fff" strokeWidth="1.8" />
          <text x={sx(p.epoch)} y={height - padB + 22} textAnchor="middle" fontSize="15" fontFamily="var(--font-sans)" fill="#4c5f79">
            Ep {p.epoch}
          </text>
        </g>
      ))}
      <g transform={`translate(${width - 216}, ${padT + 4})`}>
        <rect width="194" height="56" rx="10" fill="rgba(255,255,255,0.95)" stroke="#d7e1ee" />
        <line x1="12" x2="32" y1="20" y2="20" stroke="#1b4fd8" strokeWidth="3.5" />
        <text x="40" y="25" fontSize="14" fontWeight="600" fill="#1540b8">Train loss ({maxRuns || 9} lượt)</text>
        <line x1="12" x2="32" y1="42" y2="42" stroke="#d91c48" strokeWidth="3.5" />
        <text x="40" y="47" fontSize="14" fontWeight="600" fill="#b3123a">Val NLL (10%)</text>
      </g>
    </svg>
  );
}
