"use client";

import { useMemo } from "react";
import {
  buildCurvePoints,
  computeSaturationScore,
  CURVE_MAX_WEIGHT,
  CURVE_REFERENCE_WEIGHTS,
  type GatekeeperCase,
} from "@/lib/scoring-model";
import type { Thresholds } from "@/types/audit";

export type ChartMarker = {
  weight: number;
  score: number;
  label: string;
  gatekeeperCase: GatekeeperCase;
};

type Props = {
  anchor: number;
  thresholds: Thresholds;
  primaryPoint?: ChartMarker | null;
  comparePoint?: ChartMarker | null;
  compareThresholds?: Thresholds | null;
};

const WIDTH = 640;
const HEIGHT = 276;
const PAD = { top: 22, right: 24, bottom: 38, left: 46 };
const PLOT_W = WIDTH - PAD.left - PAD.right;
const PLOT_H = HEIGHT - PAD.top - PAD.bottom;

export function SaturationCurveChart({
  anchor,
  thresholds,
  primaryPoint,
  comparePoint,
  compareThresholds,
}: Props) {
  const maxWeight = useMemo(() => {
    const peak = Math.max(
      CURVE_MAX_WEIGHT,
      primaryPoint?.weight ?? 0,
      comparePoint?.weight ?? 0,
    );
    return peak > CURVE_MAX_WEIGHT ? Math.ceil((peak + 4) / 6) * 6 : CURVE_MAX_WEIGHT;
  }, [primaryPoint, comparePoint]);

  const points = useMemo(
    () => buildCurvePoints(maxWeight, 1, anchor),
    [maxWeight, anchor],
  );

  const xOf = (w: number) => PAD.left + (Math.min(maxWeight, Math.max(0, w)) / maxWeight) * PLOT_W;
  const yOf = (s: number) => PAD.top + (1 - Math.min(100, Math.max(0, s)) / 100) * PLOT_H;

  const { curvePath, areaPath } = useMemo(() => {
    const toX = (w: number) => PAD.left + (Math.min(maxWeight, Math.max(0, w)) / maxWeight) * PLOT_W;
    const toY = (s: number) => PAD.top + (1 - Math.min(100, Math.max(0, s)) / 100) * PLOT_H;
    const line = points
      .map((pt, idx) => `${idx === 0 ? "M" : "L"} ${toX(pt.weight).toFixed(1)} ${toY(pt.raw).toFixed(1)}`)
      .join(" ");
    const area = points.length
      ? `${line} L ${toX(points[points.length - 1].weight).toFixed(1)} ${toY(0).toFixed(1)} L ${toX(0).toFixed(1)} ${toY(0).toFixed(1)} Z`
      : "";
    return { curvePath: line, areaPath: area };
  }, [points, maxWeight]);

  const xTicks = useMemo(() => {
    const step = maxWeight <= 48 ? 12 : Math.ceil(maxWeight / 4 / 6) * 6;
    const ticks: number[] = [];
    for (let w = 0; w <= maxWeight; w += step) ticks.push(w);
    if (ticks[ticks.length - 1] !== maxWeight) ticks.push(maxWeight);
    return ticks;
  }, [maxWeight]);

  const anchorScore = computeSaturationScore(anchor, 100, anchor);
  const medY = yOf(thresholds.medium);
  const highY = yOf(thresholds.high);

  const renderCallout = (
    point: ChartMarker,
    color: string,
    offsetY: number,
  ) => {
    const cx = xOf(point.weight);
    const cy = yOf(point.score);
    const alignLeft = cx > PAD.left + PLOT_W * 0.62;
    const textX = alignLeft ? cx - 10 : cx + 10;
    const textAnchor = alignLeft ? "end" : "start";
    const liftedTag = point.gatekeeperCase === "lifted_by_gatekeeper" ? " · 红线抬升" : "";
    const line1 = `${point.label} (W=${point.weight} → ${point.score}分${liftedTag})`;

    return (
      <g>
        <line
          x1={cx}
          y1={cy}
          x2={cx}
          y2={yOf(0)}
          stroke={color}
          strokeWidth={1.2}
          strokeDasharray="3 3"
          opacity={0.65}
        />
        <line
          x1={PAD.left}
          y1={cy}
          x2={cx}
          y2={cy}
          stroke={color}
          strokeWidth={1.2}
          strokeDasharray="3 3"
          opacity={0.65}
        />
        <circle cx={cx} cy={cy} r={6} fill="white" stroke={color} strokeWidth={2.5} />
        <circle cx={cx} cy={cy} r={2.5} fill={color} />
        <text
          x={textX}
          y={Math.max(PAD.top + 13, Math.min(yOf(0) - 8, cy + offsetY))}
          textAnchor={textAnchor}
          fontSize="11"
          fontWeight="600"
          fill={color}
          paintOrder="stroke"
          stroke="white"
          strokeWidth="3.5"
          strokeLinejoin="round"
        >
          {line1}
        </text>
      </g>
    );
  };

  const ariaSummary = primaryPoint
    ? `指数饱和评分曲线，锚点 k=${anchor}，阈值 ${thresholds.medium}/${thresholds.high}，当前落点累计权重 ${primaryPoint.weight} 对应 ${primaryPoint.score} 分。`
    : `指数饱和评分曲线，锚点 k=${anchor}，阈值 ${thresholds.medium}/${thresholds.high}。`;

  return (
    <div className="space-y-4">
      <div className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white p-4 sm:p-5">
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-[16px] font-semibold text-[#14243a]">指数饱和映射曲线</h2>
            <p className="mt-0.5 text-xs text-[#526478]">
              横轴为去重后的累计权重 <code className="font-mono">W</code>，纵轴为复核优先级分{" "}
              <code className="font-mono">S = min(100, round(100 × (1 − e^(−W/{anchor}))))</code>
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs text-[#526478]">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-[#0969da]" /> 饱和曲线
            </span>
            {primaryPoint && (
              <span className="inline-flex items-center gap-1.5 font-medium text-[#cf222e]">
                <span className="h-2.5 w-2.5 rounded-full bg-[#cf222e]" /> {primaryPoint.label}
              </span>
            )}
            {comparePoint && (
              <span className="inline-flex items-center gap-1.5 font-medium text-[#8250df]">
                <span className="h-2.5 w-2.5 rounded-full bg-[#8250df]" /> {comparePoint.label}
              </span>
            )}
          </div>
        </div>

        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label={ariaSummary}
          className="h-auto w-full select-none"
        >
          {/* Risk level bands */}
          <rect
            x={PAD.left}
            y={yOf(100)}
            width={PLOT_W}
            height={highY - yOf(100)}
            fill="#ffebe9"
            opacity={0.55}
          />
          <rect
            x={PAD.left}
            y={highY}
            width={PLOT_W}
            height={medY - highY}
            fill="#fff8c5"
            opacity={0.6}
          />
          <rect
            x={PAD.left}
            y={medY}
            width={PLOT_W}
            height={yOf(0) - medY}
            fill="#dafbe1"
            opacity={0.4}
          />

          {/* Horizontal Y grid & labels */}
          {[0, 25, 50, 75, 100].map((tick) => {
            const y = yOf(tick);
            return (
              <g key={tick}>
                <line x1={PAD.left} y1={y} x2={PAD.left + PLOT_W} y2={y} stroke="#dbe4ee" strokeWidth={1} />
                <text x={PAD.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#59636e">
                  {tick}
                </text>
              </g>
            );
          })}

          {/* Vertical X grid & labels */}
          {xTicks.map((tick) => {
            const x = xOf(tick);
            return (
              <g key={tick}>
                <line x1={x} y1={PAD.top} x2={x} y2={yOf(0)} stroke="#eaeef2" strokeWidth={1} />
                <text x={x} y={yOf(0) + 17} textAnchor="middle" fontSize="11" fill="#59636e">
                  W={tick}
                </text>
              </g>
            );
          })}

          {/* Axes */}
          <line x1={PAD.left} y1={PAD.top} x2={PAD.left} y2={yOf(0)} stroke="#8c959f" strokeWidth={1.2} />
          <line x1={PAD.left} y1={yOf(0)} x2={PAD.left + PLOT_W} y2={yOf(0)} stroke="#8c959f" strokeWidth={1.2} />

          {/* Threshold lines */}
          <line
            x1={PAD.left}
            y1={highY}
            x2={PAD.left + PLOT_W}
            y2={highY}
            stroke="#cf222e"
            strokeWidth={1.4}
            strokeDasharray="5 4"
          />
          <text x={PAD.left + PLOT_W - 4} y={highY - 5} textAnchor="end" fontSize="10.5" fontWeight="600" fill="#cf222e">
            优先复核 ≥ {thresholds.high}
          </text>

          <line
            x1={PAD.left}
            y1={medY}
            x2={PAD.left + PLOT_W}
            y2={medY}
            stroke="#9a6700"
            strokeWidth={1.3}
            strokeDasharray="5 4"
          />
          <text x={PAD.left + PLOT_W - 4} y={medY - 5} textAnchor="end" fontSize="10.5" fontWeight="600" fill="#9a6700">
            建议复核 ≥ {thresholds.medium}
          </text>

          {/* Optional compare high threshold reference if different */}
          {compareThresholds && compareThresholds.high !== thresholds.high && (
            <g>
              <line
                x1={PAD.left}
                y1={yOf(compareThresholds.high)}
                x2={PAD.left + PLOT_W}
                y2={yOf(compareThresholds.high)}
                stroke="#8250df"
                strokeWidth={1.2}
                strokeDasharray="2 3"
              />
              <text
                x={PAD.left + 6}
                y={yOf(compareThresholds.high) - 4}
                textAnchor="start"
                fontSize="10"
                fontWeight="600"
                fill="#8250df"
              >
                对照策略优先阈值 ≥ {compareThresholds.high}
              </text>
            </g>
          )}

          {/* Saturation anchor k=12 reference */}
          <circle cx={xOf(anchor)} cy={yOf(anchorScore)} r={3.5} fill="#0969da" opacity={0.45} />
          <text
            x={xOf(anchor) + 6}
            y={yOf(anchorScore) + 14}
            fontSize="10"
            fill="#526478"
            paintOrder="stroke"
            stroke="white"
            strokeWidth="3"
          >
            锚点 k={anchor} → {anchorScore}分
          </text>

          {/* Curve fill & stroke */}
          <path d={areaPath} fill="#0969da" opacity={0.07} />
          <path d={curvePath} fill="none" stroke="#0969da" strokeWidth={2.5} strokeLinecap="round" />

          {/* Connector between primary and compare */}
          {primaryPoint && comparePoint && (
            <line
              x1={xOf(primaryPoint.weight)}
              y1={yOf(primaryPoint.score)}
              x2={xOf(comparePoint.weight)}
              y2={yOf(comparePoint.score)}
              stroke="#8250df"
              strokeWidth={1.6}
              strokeDasharray="4 3"
            />
          )}

          {/* Compare & Primary markers */}
          {comparePoint && renderCallout(comparePoint, "#8250df", 16)}
          {primaryPoint &&
            renderCallout(
              primaryPoint,
              primaryPoint.gatekeeperCase !== "none" || primaryPoint.score >= thresholds.high
                ? "#cf222e"
                : "#0969da",
              -10,
            )}

          {/* Axis caption */}
          <text x={PAD.left + PLOT_W / 2} y={HEIGHT - 4} textAnchor="middle" fontSize="11" fill="#526478">
            去重后累计规则权重 W（pts）
          </text>
        </svg>

        {/* Reference conversion strip */}
        <div className="mt-3 grid grid-cols-4 gap-2 border-t border-[#eaeef2] pt-3 sm:grid-cols-8">
          {CURVE_REFERENCE_WEIGHTS.map((w) => {
            const s = computeSaturationScore(w, 100, anchor);
            const active = primaryPoint?.weight === w;
            return (
              <div
                key={w}
                className={`rounded-md border px-2 py-1.5 text-center font-mono text-xs ${
                  active
                    ? "border-[#0969da] bg-[#edf6ff] text-[#075ebf]"
                    : "border-[#eaeef2] bg-[#f6f8fa] text-[#526478]"
                }`}
              >
                <div className="text-[10px] opacity-80">W={w}</div>
                <strong className="text-[13px] text-[#14243a]">{s}分</strong>
              </div>
            );
          })}
        </div>

        <div className="mt-3 grid gap-2 text-xs leading-relaxed text-[#526478] sm:grid-cols-2">
          <p className="rounded-md bg-[#f6f8fa] px-3 py-2">
            <strong className="text-[#14243a]">抑制刷分：</strong>
            曲线前陡后缓（凹函数），配合“同规则多处命中只计一次”，防止单个高频异味规则或大量低危线索把 PR 无限刷爆。
          </p>
          <p className="rounded-md bg-[#f6f8fa] px-3 py-2">
            <strong className="text-[#14243a]">跨策略尺度稳定：</strong>
            与总启用规则权重上限解耦（不除以分母），从 36 条全量策略切换到 16–20 条专项子集时，同一组命中规则的分数基准保持一致。
          </p>
        </div>
      </div>
    </div>
  );
}
