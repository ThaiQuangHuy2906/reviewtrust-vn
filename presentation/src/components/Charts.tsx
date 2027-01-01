import { SvgMath } from "./MathTex";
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
  width = 960,
  rowHeight = 86,
  leftPad = 315,
  rightPad = 240,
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
  const topPad = 42 + guideH;
  const bottomPad = 48;
  const plotW = width - leftPad - rightPad;
  const height = topPad + items.length * rowHeight + bottomPad;
  const scaleX = (v: number) => leftPad + ((v - minX) / (maxX - minX)) * plotW;
  const zeroX = scaleX(0);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label="Biểu đồ khoảng tin cậy 95% bootstrap">
      {showGuide && (
        <g transform={`translate(${Math.max(12, leftPad - 12)}, 16)`}>
          <circle cx="6" cy="0" r="5.5" fill="#172b38" />
          <text x="19" y="6" fontSize="18" fontWeight="600" fill="#54646c">Ước lượng điểm</text>
          <line x1="178" x2="210" y1="0" y2="0" stroke="#172b38" strokeWidth="2.8" />
          <line x1="178" x2="178" y1="-5.5" y2="5.5" stroke="#172b38" strokeWidth="2.2" />
          <line x1="210" x2="210" y1="-5.5" y2="5.5" stroke="#172b38" strokeWidth="2.2" />
          <text x="219" y="6" fontSize="18" fontWeight="600" fill="#54646c">95% CI</text>
          <line x1="302" x2="302" y1="-7.5" y2="7.5" stroke="#b4512a" strokeWidth="2.2" strokeDasharray="3 2" />
          <text x="313" y="6" fontSize="18" fontWeight="600" fill="#54646c">Vạch đỏ đứt: mốc 0</text>
        </g>
      )}

      {ticks.map((t) => {
        const x = scaleX(t);
        const isZero = Math.abs(t) < 1e-9;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={topPad - 4}
              y2={height - bottomPad}
              stroke={isZero ? "#b4512a" : "#dde4e4"}
              strokeWidth={isZero ? 2.4 : 1.1}
              strokeDasharray={isZero ? "5 4" : "2 4"}
            />
            <text
              x={x}
              y={height - 13}
              textAnchor="middle"
              fontSize="18"
              fontWeight={isZero ? 760 : 540}
              fill={isZero ? "#b4512a" : "#54646c"}
            >
              {t > 0 ? `+${(t * 100).toFixed(0)}` : t < 0 ? `−${Math.abs(t * 100).toFixed(0)}` : "0"}
            </text>
          </g>
        );
      })}

      <SvgMath x={zeroX - 42} y={topPad - 34} width={84} height={26} tex={String.raw`\Delta = 0`} fontSize={17.5} color="#b4512a" />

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
                y={cy - rowHeight / 2 + 4}
                width={plotW}
                height={rowHeight - 8}
                fill="#efece5"
                fillOpacity="0.62"
              />
            )}
            <text
              x={leftPad - 18}
              y={cy - (item.sublabel ? 12 : 0)}
              textAnchor="end"
              dominantBaseline="middle"
              fontSize="21.5"
              fontWeight="740"
              fill="#172b38"
            >
              {item.label}
            </text>
            {item.sublabel && (
              <text
                x={leftPad - 18}
                y={cy + 15}
                textAnchor="end"
                dominantBaseline="middle"
                fontSize="17.5"
                fontWeight="540"
                fill="#54646c"
              >
                {item.sublabel}
              </text>
            )}

            <line x1={x1} x2={x2} y1={cy} y2={cy} stroke={item.color} strokeWidth="4.8" />
            <line x1={x1} x2={x1} y1={cy - 11} y2={cy + 11} stroke={item.color} strokeWidth="3" />
            <line x1={x2} x2={x2} y1={cy - 11} y2={cy + 11} stroke={item.color} strokeWidth="3" />
            <circle cx={xm} cy={cy} r="8.5" fill={item.color} />

            <text
              x={width - rightPad + 18}
              y={cy - (item.tag ? 12 : 0)}
              dominantBaseline="middle"
              fontSize="23.5"
              fontWeight="780"
              fill={item.color}
            >
              {valStr}
            </text>
            {item.tag && (
              <text
                x={width - rightPad + 18}
                y={cy + 15}
                dominantBaseline="middle"
                fontSize="17.5"
                fontWeight="580"
                fill="#54646c"
              >
                {item.tag}
              </text>
            )}
          </g>
        );
      })}

      <text x={leftPad - 18} y={height - 13} textAnchor="end" fontSize="18" fontWeight="680" fill="#54646c">
        Đơn vị: {unit}
      </text>
      <line x1={leftPad} x2={width - rightPad} y1={height - bottomPad} y2={height - bottomPad} stroke="#9fb0b3" strokeWidth="1.5" />
    </svg>
  );
}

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
  width = 960,
  rowHeight = 82,
}: {
  items: readonly DeltaDotItem[];
  thresholdPp: number;
  minPp?: number;
  maxPp?: number;
  ticks?: readonly number[];
  width?: number;
  rowHeight?: number;
}) {
  const leftPad = 278;
  const rightPad = 280;
  const topPad = 48;
  const bottomPad = 42;
  const plotW = width - leftPad - rightPad;
  const height = topPad + items.length * rowHeight + bottomPad;
  const sx = (v: number) => leftPad + ((v - minPp) / (maxPp - minPp)) * plotW;
  const zeroX = sx(0);
  const thrX = sx(thresholdPp);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label="Biểu đồ chấm chênh lệch Macro-F1 so với Cross-Entropy chuẩn L0">
      <rect
        x={thrX}
        y={topPad - 4}
        width={Math.max(0, width - rightPad - thrX)}
        height={height - topPad - bottomPad + 4}
        fill="#e5eeed"
      />
      <line x1={thrX} x2={thrX} y1={topPad - 8} y2={height - bottomPad} stroke="#087869" strokeWidth="2.4" strokeDasharray="5 4" />
      <text x={thrX + 6} y={topPad - 16} textAnchor="start" fontSize="14.5" fontWeight="700" fill="#087869">
        Ngưỡng +{thresholdPp.toFixed(2).replace(".", ",")} pp
      </text>

      {ticks.map((t) => {
        const x = sx(t);
        const isZero = Math.abs(t) < 1e-9;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={topPad - 4}
              y2={height - bottomPad}
              stroke={isZero ? "#164f9f" : "#dde4e4"}
              strokeWidth={isZero ? 2.2 : 1.1}
              strokeDasharray={isZero ? undefined : "2 4"}
            />
            <text
              x={x}
              y={height - 12}
              textAnchor="middle"
              fontSize="15"
              fontWeight={isZero ? 700 : 500}
              fill={isZero ? "#164f9f" : "#54646c"}
            >
              {t > 0 ? `+${t.toFixed(1).replace(".", ",")}` : t === 0 ? "0,0" : `−${Math.abs(t).toFixed(1).replace(".", ",")}`}
            </text>
          </g>
        );
      })}
      <text x={zeroX - 8} y={topPad - 16} textAnchor="end" fontSize="14.5" fontWeight="700" fill="#164f9f">
        Mốc L0 (0,00)
      </text>

      {items.map((item, idx) => {
        const cy = topPad + idx * rowHeight + rowHeight / 2;
        const x = sx(item.deltaPp);
        const sign = item.deltaPp > 0 ? "+" : item.deltaPp < 0 ? "−" : "";
        const deltaStr = `${sign}${Math.abs(item.deltaPp).toFixed(2).replace(".", ",")} pp`;
        return (
          <g key={item.label}>
            {idx % 2 === 0 && (
              <rect x={leftPad} y={cy - rowHeight / 2 + 5} width={plotW} height={rowHeight - 10} fill="#efece5" fillOpacity="0.58" />
            )}
            <text x={leftPad - 16} y={cy - 10} textAnchor="end" dominantBaseline="middle" fontSize="18.5" fontWeight="700" fill="#172b38">
              {item.label}
            </text>
            <text x={leftPad - 16} y={cy + 13} textAnchor="end" dominantBaseline="middle" fontSize="14.5" fill="#54646c">
              {item.sublabel}
            </text>
            <line x1={zeroX} x2={x} y1={cy} y2={cy} stroke={item.color} strokeWidth="5" />
            <circle cx={x} cy={cy} r="9" fill={item.color} />
            <text x={width - rightPad + 16} y={cy - 10} dominantBaseline="middle" fontSize="20" fontWeight="760" fill={item.color}>
              {deltaStr} ({item.absolutePct.toFixed(2).replace(".", ",")}%)
            </text>
            <text x={width - rightPad + 16} y={cy + 13} dominantBaseline="middle" fontSize="14.5" fontWeight="550" fill="#54646c">
              {item.statusTag}
            </text>
          </g>
        );
      })}
      <text x={leftPad - 32} y={height - 12} textAnchor="end" fontSize="14.5" fontWeight="650" fill="#54646c">
        Đơn vị: pp
      </text>
      <line x1={leftPad} x2={width - rightPad} y1={height - bottomPad} y2={height - bottomPad} stroke="#9fb0b3" strokeWidth="1.4" />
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
          gridTemplateColumns: "184px repeat(4, 1fr)",
          gap: 6,
          alignItems: "stretch",
        }}
      >
        <div style={{ fontSize: 14, fontWeight: 600, color: "var(--muted)", display: "flex", alignItems: "flex-end", paddingBottom: 8 }}>
          Nhãn thật \ Dự đoán
        </div>
        {LABELS.map((lbl) => (
          <div
            key={lbl}
            style={{
              textAlign: "center",
              padding: "9px 6px",
              borderBottom: "1.5px solid var(--ink)",
            }}
          >
            <div className="mono" style={{ fontSize: 15, fontWeight: 700, color: "var(--ink)" }}>{lbl}</div>
            <div style={{ fontSize: 14.5, fontWeight: 520, color: "var(--muted)", marginTop: 2 }}>{SHORT_CLASS_VI[lbl]}</div>
          </div>
        ))}
        {matrix.map((row, r) => (
          <div key={LABELS[r]} style={{ display: "contents" }}>
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                padding: "10px 10px 10px 0",
                borderRight: "1.5px solid var(--ink)",
              }}
            >
              <span className="mono" style={{ fontSize: 15, fontWeight: 700, color: "var(--ink)" }}>
                {LABELS[r]}
              </span>
              <span style={{ fontSize: 14.5, color: "var(--muted)", marginTop: 2 }}>
                {SHORT_CLASS_VI[LABELS[r]]} ({rowSums[r].toLocaleString("vi-VN")})
              </span>
            </div>
            {row.map((val, c) => {
              const frac = rowSums[r] > 0 ? val / rowSums[r] : 0;
              const isDiag = r === c;
              const isTopErr = r === 2 && c === 0;
              const bg = isDiag
                ? `rgba(8, 120, 105, ${0.14 + frac * 0.78})`
                : val === 0
                  ? "#f7f6f2"
                  : `rgba(180, 81, 42, ${0.09 + Math.min(1, frac * 2.15) * 0.62})`;
              const textColor = (isDiag && frac > 0.56) || (!isDiag && frac > 0.36) ? "#ffffff" : "#172b38";
              return (
                <div
                  key={`${r}-${c}`}
                  style={{
                    background: bg,
                    color: textColor,
                    padding: "16px 8px",
                    textAlign: "center",
                    border: isTopErr
                      ? "2.5px solid #b4512a"
                      : isDiag
                        ? "1px solid rgba(8, 120, 105, 0.4)"
                        : "1px solid #d9e0e0",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                  }}
                >
                  <span className="num-display" style={{ fontSize: 27, lineHeight: 1.08 }}>
                    {normalized ? `${(frac * 100).toFixed(1).replace(".", ",")}%` : val.toLocaleString("vi-VN")}
                  </span>
                  <span className="num-tabular" style={{ fontSize: 14, opacity: 0.88, marginTop: 4, fontWeight: 500 }}>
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
  width = 660,
  height = 420,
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
  const padL = 74;
  const padR = 24;
  const padT = 40;
  const padB = 56;
  const pw = width - padL - padR;
  const ph = height - padT - padB;
  const sx = (v: number) => padL + v * pw;
  const sy = (v: number) => padT + (1 - v) * ph;

  const validRaw = rawBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);
  const validCal = calBins.filter((b) => b.count > 0 && b.meanConfidence !== null && b.meanObserved !== null);

  const toPath = (bins: readonly RelBin[]) =>
    bins.map((b, i) => `${i === 0 ? "M" : "L"} ${sx(b.meanConfidence!).toFixed(1)} ${sy(b.meanObserved!).toFixed(1)}`).join(" ");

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
      <text x={padL} y={22} fontSize="18.5" fontWeight="700" fill="#172b38">
        {title}
      </text>
      <rect x={padL} y={padT} width={pw} height={ph} fill="#ffffff" stroke="#cdd7d7" strokeWidth="1.2" />
      {ticks.map((t) => (
        <g key={t}>
          <line x1={padL} x2={width - padR} y1={sy(t)} y2={sy(t)} stroke="#e6ebeb" strokeWidth="1" />
          <line x1={sx(t)} x2={sx(t)} y1={padT} y2={height - padB} stroke="#e6ebeb" strokeWidth="1" />
          <text x={padL - 10} y={sy(t)} textAnchor="end" dominantBaseline="middle" fontSize="15" fill="#54646c">
            {t.toFixed(1).replace(".", ",")}
          </text>
          <text x={sx(t)} y={height - padB + 22} textAnchor="middle" fontSize="15" fill="#54646c">
            {t.toFixed(1).replace(".", ",")}
          </text>
        </g>
      ))}
      {gapPoly && <path d={gapPoly} fill="#b4512a" fillOpacity="0.11" />}
      <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} stroke="#54646c" strokeWidth="1.8" strokeDasharray="6 5" />
      <text x={sx(0.24)} y={sy(0.31)} fontSize="14" fontWeight="600" fill="#54646c" transform={`rotate(-32 ${sx(0.24)} ${sy(0.31)})`}>
        Lý tưởng (y = x)
      </text>

      <path d={toPath(validRaw)} fill="none" stroke="#b4512a" strokeWidth="2.8" strokeLinejoin="round" />
      <path d={toPath(validCal)} fill="none" stroke="#087869" strokeWidth="3.8" strokeLinejoin="round" />
      {validRaw.map((b) => (
        <rect
          key={`r-${b.bin}`}
          x={sx(b.meanConfidence!) - 4}
          y={sy(b.meanObserved!) - 4}
          width="8"
          height="8"
          fill="#b4512a"
        />
      ))}
      {validCal.map((b) => (
        <circle
          key={`c-${b.bin}`}
          cx={sx(b.meanConfidence!)}
          cy={sy(b.meanObserved!)}
          r="5.5"
          fill="#087869"
          stroke="#ffffff"
          strokeWidth="1.8"
        />
      ))}

      <rect x={padL + 14} y={padT + 14} width="322" height="72" fill="#f7f6f2" stroke="#cdd7d7" strokeWidth="1.2" />
      <line x1={padL + 26} x2={padL + 54} y1={padT + 36} y2={padT + 36} stroke="#b4512a" strokeWidth="3" />
      <text x={padL + 64} y={padT + 41} fontSize="15.5" fontWeight="600" fill="#b4512a">
        Chưa hiệu chỉnh (ECE {rawEce.toFixed(4).replace(".", ",")})
      </text>
      <line x1={padL + 26} x2={padL + 54} y1={padT + 64} y2={padT + 64} stroke="#087869" strokeWidth="3.8" />
      <text x={padL + 64} y={padT + 69} fontSize="15.5" fontWeight="700" fill="#087869">
        Đã hiệu chỉnh (ECE {calEce.toFixed(4).replace(".", ",")})
      </text>

      <text x={padL + pw / 2} y={height - 10} textAnchor="middle" fontSize="15.5" fontWeight="600" fill="#172b38">
        Xác suất dự đoán trung bình (15 khoảng đều nhau)
      </text>
      <text
        x={20}
        y={padT + ph / 2}
        textAnchor="middle"
        fontSize="15.5"
        fontWeight="600"
        fill="#172b38"
        transform={`rotate(-90 20 ${padT + ph / 2})`}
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
  width = 660,
  height = 360,
  showAnnotations = false,
}: {
  points: readonly { epoch: number; runs?: number; trainLossMean: number; stopNllMean: number }[];
  title: string;
  bestEpoch?: number;
  width?: number;
  height?: number;
  showAnnotations?: boolean;
}) {
  // Filter to balanced common epochs (all runs present, e.g., n = 9 for Ep 1-4)
  // to avoid survivorship bias when early stopping (patience = 2) halts most folds at Ep 4.
  const maxRuns = Math.max(...points.map((p) => p.runs ?? 0));
  const balancedPoints = maxRuns > 0 ? points.filter((p) => (p.runs ?? maxRuns) === maxRuns) : points;
  const plotPoints = balancedPoints.length >= 2 ? balancedPoints : points;

  const padL = 62;
  const padR = 54;
  const padT = 62;
  const padB = 44;
  const pw = width - padL - padR;
  const ph = height - padT - padB;
  const maxEp = Math.max(...plotPoints.map((p) => p.epoch), 4);
  const minY = 0.1;
  const maxY = 0.7;
  const sx = (ep: number) => padL + ((ep - 1) / Math.max(1, maxEp - 1)) * pw;
  const sy = (v: number) => padT + (1 - (v - minY) / (maxY - minY)) * ph;

  const trainPath = plotPoints.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.epoch)} ${sy(p.trainLossMean)}`).join(" ");
  const valPath = plotPoints.map((p, i) => `${i === 0 ? "M" : "L"} ${sx(p.epoch)} ${sy(p.stopNllMean)}`).join(" ");
  const bestPt = plotPoints.find((p) => p.epoch === bestEpoch);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ display: "block" }} role="img" aria-label={title}>
      <text x={padL} y={20} fontSize="16.5" fontWeight="740" fill="#172b38">
        {title}
      </text>

      {/* Non-overlapping horizontal legend bar above the plot box */}
      <g transform={`translate(${padL}, 33)`}>
        <line x1="0" x2="22" y1="9" y2="9" stroke="#164f9f" strokeWidth="3.6" />
        <text x="30" y="14" fontSize="15" fontWeight="650" fill="#164f9f">Train loss (TB {maxRuns || 9} lượt)</text>
        <line x1="234" x2="256" y1="9" y2="9" stroke="#b4512a" strokeWidth="3.6" />
        <text x="264" y="14" fontSize="15" fontWeight="650" fill="#b4512a">Val NLL (10% nội bộ)</text>
      </g>

      <rect x={padL} y={padT} width={pw} height={ph} fill="#ffffff" stroke="#cdd7d7" strokeWidth="1.2" />

      {/* Overfitting region highlight after optimal Epoch 2 */}
      {maxEp > bestEpoch && (
        <g>
          <rect
            x={sx(bestEpoch)}
            y={padT}
            width={Math.max(0, width - padR - sx(bestEpoch))}
            height={ph}
            fill="#b4512a"
            fillOpacity="0.08"
          />
          {showAnnotations && (
            <text
              x={(sx(bestEpoch) + width - padR) / 2}
              y={padT + 22}
              textAnchor="middle"
              fontSize="14.5"
              fontWeight="740"
              fill="#b4512a"
            >
              Vùng dấu hiệu overfitting (Val NLL TB bật tăng)
            </text>
          )}
        </g>
      )}

      {[0.1, 0.25, 0.4, 0.55, 0.7].map((t) => (
        <g key={t}>
          <line x1={padL} x2={width - padR} y1={sy(t)} y2={sy(t)} stroke="#e6ebeb" strokeWidth="1" />
          <text x={padL - 10} y={sy(t)} textAnchor="end" dominantBaseline="middle" fontSize="15" fill="#54646c">
            {t.toFixed(2).replace(".", ",")}
          </text>
        </g>
      ))}
      <line x1={sx(bestEpoch)} x2={sx(bestEpoch)} y1={padT} y2={height - padB} stroke="#087869" strokeWidth="2.5" strokeDasharray="6 4" />
      <text x={sx(bestEpoch) - 10} y={padT + 22} textAnchor="end" fontSize="15" fontWeight="740" fill="#087869">
        Đáy tối ưu: Ep {bestEpoch}
      </text>

      <path className="vt-path-draw" pathLength={1} d={trainPath} fill="none" stroke="#164f9f" strokeWidth="3.6" />
      <path className="vt-path-draw" pathLength={1} d={valPath} fill="none" stroke="#b4512a" strokeWidth="3.6" />

      {plotPoints.map((p) => {
        const isBest = p.epoch === bestEpoch;
        const trainX =
          p.epoch === 1
            ? sx(p.epoch) + 6
            : isBest
              ? sx(p.epoch) - 12
              : p.epoch === maxEp
                ? sx(p.epoch) - 6
                : sx(p.epoch);
        const valX =
          p.epoch === 1
            ? sx(p.epoch) + 6
            : isBest
              ? sx(p.epoch) + 12
              : p.epoch === maxEp
                ? sx(p.epoch) - 6
                : sx(p.epoch);
        const trainAnchor = p.epoch === 1 ? "start" : isBest || p.epoch === maxEp ? "end" : "middle";
        const valAnchor = p.epoch === 1 || isBest ? "start" : p.epoch === maxEp ? "end" : "middle";
        return (
          <g key={p.epoch}>
            <circle cx={sx(p.epoch)} cy={sy(p.trainLossMean)} r="6" fill="#164f9f" stroke="#ffffff" strokeWidth="1.8" />
            <circle cx={sx(p.epoch)} cy={sy(p.stopNllMean)} r="6" fill="#b4512a" stroke="#ffffff" strokeWidth="1.8" />
            {showAnnotations && (
              <>
                <text
                  x={trainX}
                  y={sy(p.trainLossMean) + (p.epoch === 1 ? -15 : 23)}
                  textAnchor={trainAnchor}
                  fontFamily="var(--font-mono)"
                  fontSize="15.2"
                  fontWeight="720"
                  fill="#164f9f"
                >
                  {p.trainLossMean.toFixed(3).replace(".", ",")}
                </text>
                <text
                  x={valX}
                  y={sy(p.stopNllMean) - (isBest ? 18 : 14)}
                  textAnchor={valAnchor}
                  fontFamily="var(--font-mono)"
                  fontSize="15.2"
                  fontWeight="740"
                  fill={isBest ? "#087869" : "#b4512a"}
                >
                  {p.stopNllMean.toFixed(3).replace(".", ",")}
                </text>
              </>
            )}
            <text x={sx(p.epoch)} y={height - padB + 26} textAnchor="middle" fontSize="15.5" fontWeight={p.epoch === bestEpoch ? 760 : 550} fill={p.epoch === bestEpoch ? "#087869" : "#54646c"}>
              Epoch {p.epoch}
            </text>
          </g>
        );
      })}

      {bestPt && (
        <circle cx={sx(bestPt.epoch)} cy={sy(bestPt.stopNllMean)} r="10.5" fill="none" stroke="#087869" strokeWidth="2.4" />
      )}
    </svg>
  );
}
