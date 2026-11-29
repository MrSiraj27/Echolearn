"use client";

import { Fragment, type CSSProperties, type ReactNode } from "react";
import { Diagram, KIND_LABELS, LectureLanguage, Slide, optionLetter } from "@/lib/lectures";

const INK = "#172B3F";
const BLUE = "#1F5F8B";
const SOFT = "#EAF1F7";
const LINE = "#C9D6E2";
const MUTED = "#5F6B76";
const ACCENT = "#D96C2C";
const ACCENT_SOFT = "#FBEBDF";
const GREEN = "#2F7D4A";
const GREEN_SOFT = "#E4F2E7";
const TEAL = "#2A8C82";
const TEAL_SOFT = "#E2F3F1";

const fs = (n: number) => `${n}cqw`;

/** Visible once `step` clicks have happened (all visible when step is undefined). */
type Shown = (index: number) => CSSProperties;

function shownFor(step: number | undefined): Shown {
  return (index) => ({
    opacity: step === undefined || index < step ? 1 : 0,
    transition: "opacity 450ms ease",
  });
}

/**
 * One lecture slide drawn as a 16:9 page, the same layout as the PowerPoint download.
 * Sizes are in container units, so it looks the same as a small thumbnail or full screen.
 * `step` builds the slide up click by click (presenter mode); leave it out to show everything,
 * including the quick-check answer.
 */
export default function SlideView({
  slide,
  number,
  lectureTitle,
  language,
  step,
}: {
  slide: Slide;
  number: number;
  lectureTitle: string;
  language: LectureLanguage;
  step?: number;
}) {
  const rtl = language === "ur";
  const show = shownFor(step);

  if (slide.kind === "title") {
    return (
      <div
        dir={rtl ? "rtl" : "ltr"}
        className="relative w-full aspect-video overflow-hidden rounded-[0.6cqw] select-none"
        style={{ containerType: "inline-size", background: INK }}
      >
        <div className="absolute inset-x-[7%] top-[30%] bottom-[38%] flex items-end">
          <h2 className="font-serif font-bold leading-tight text-white" style={{ fontSize: fs(4.6), textWrap: "balance" }}>
            {slide.title}
          </h2>
        </div>
        <div className="absolute start-[7%] top-[63%]" style={{ height: "1.1%", width: "10%", background: ACCENT }} />
        {slide.subtitle && (
          <p className="absolute inset-x-[7%] top-[68%]" style={{ fontSize: fs(2), color: "#BFD3E6" }}>
            {slide.subtitle}
          </p>
        )}
      </div>
    );
  }

  const tag = slide.kind === "example" || slide.kind === "mistakes" || slide.kind === "hook" ? KIND_LABELS[slide.kind] : null;
  const total = slide.bullets.reduce((n, b) => n + b.length, 0);
  const bulletSize = total < 260 ? 2.3 : total < 420 ? 2 : 1.75;

  return (
    <div
      dir={rtl ? "rtl" : "ltr"}
      className="relative w-full aspect-video overflow-hidden rounded-[0.6cqw] bg-white select-none"
      style={{ containerType: "inline-size", color: INK }}
    >
      <div className="absolute inset-x-[4.5%] top-[5.5%] h-[12.5%] flex items-center justify-between gap-[2%]">
        <h2 className="font-serif font-bold leading-tight min-w-0" style={{ fontSize: fs(3.1), textWrap: "balance" }}>
          {slide.title || KIND_LABELS[slide.kind]}
        </h2>
        {tag && (
          <span
            className="shrink-0 rounded-full font-semibold"
            style={{ fontSize: fs(1.35), background: ACCENT_SOFT, color: ACCENT, padding: "0.5cqw 1.4cqw" }}
          >
            {tag}
          </span>
        )}
      </div>
      <div className="absolute inset-x-[4.5%] top-[19.3%]" style={{ height: 1, background: LINE }} />

      <div className="absolute inset-x-[4.5%] top-[23%] bottom-[11%]">
        {slide.kind === "hook" ? (
          <div
            className="h-full mx-[6%] flex items-center justify-center text-center rounded-[1cqw] font-semibold"
            style={{ background: SOFT, fontSize: fs(3), padding: "3cqw" }}
          >
            {slide.bullets[0]}
          </div>
        ) : slide.kind === "check" && slide.check ? (
          <div className="h-full flex flex-col gap-[4%]">
            <p className="font-semibold" style={{ fontSize: fs(2.5) }}>
              {slide.check.question}
            </p>
            <div className="grid grid-cols-2 gap-[1.6cqw] content-start">
              {slide.check.options.map((option, i) => {
                const answer = i === slide.check!.answer_index;
                const revealed = answer && (step === undefined || step >= 1);
                return (
                  <div
                    key={i}
                    className="rounded-[0.8cqw] flex items-center"
                    style={{
                      border: `0.15cqw solid ${revealed ? GREEN : LINE}`,
                      background: revealed ? GREEN_SOFT : "white",
                      color: revealed ? GREEN : INK,
                      fontSize: fs(1.9),
                      padding: "1.2cqw 1.5cqw",
                      minHeight: "8cqw",
                      transition: "all 450ms ease",
                    }}
                  >
                    <span className="font-bold" style={{ marginInlineEnd: "1cqw" }}>
                      {revealed ? "✓ " : ""}
                      {optionLetter(i, language)}
                    </span>
                    {option}
                  </div>
                );
              })}
            </div>
            {slide.check.explanation && (
              <p style={{ fontSize: fs(1.7), color: GREEN, ...show(0) }}>{slide.check.explanation}</p>
            )}
          </div>
        ) : slide.kind === "diagram" && slide.diagram ? (
          <div className="h-full flex flex-col gap-[3%]">
            {slide.bullets.length > 0 && (
              <p style={{ fontSize: fs(1.6), color: MUTED }} className="truncate">
                {slide.bullets.slice(0, 2).join("  ·  ")}
              </p>
            )}
            <div className="flex-1 min-h-0 relative">
              <DiagramView diagram={slide.diagram} show={show} rtl={rtl} bothLabel={BOTH[language]} />
            </div>
          </div>
        ) : (
          <div className="h-full flex gap-[3%]">
            <ul className="min-w-0 flex-1 space-y-[1.2cqw]" style={{ fontSize: fs(slide.example ? Math.min(bulletSize, 2) : bulletSize) }}>
              {slide.bullets.map((b, i) => (
                <li key={i} className="flex gap-[1cqw] leading-snug" style={show(i)}>
                  <span style={{ color: ACCENT }}>•</span>
                  <span className="min-w-0">{b}</span>
                </li>
              ))}
            </ul>
            {slide.example && (
              <div
                className="w-[42%] shrink-0 rounded-[1cqw] overflow-hidden"
                style={{ background: SOFT, padding: "1.8cqw", ...show(slide.bullets.length) }}
              >
                <p className="font-bold" style={{ color: BLUE, fontSize: fs(1.5) }}>
                  {KIND_LABELS.example}
                </p>
                <p className="leading-snug" style={{ fontSize: fs(slide.example.length < 300 ? 1.7 : 1.4), marginTop: "0.8cqw" }}>
                  {slide.example}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      <p className="absolute bottom-[3.5%] start-[4.5%] w-[70%] truncate" style={{ fontSize: fs(1), color: MUTED }}>
        {lectureTitle}
      </p>
      <p className="absolute bottom-[3.5%] end-[4.5%]" style={{ fontSize: fs(1), color: MUTED }}>
        {number}
      </p>
    </div>
  );
}

// ----------------------------------------------------------------------------- diagrams

function Box({
  label,
  detail,
  fill = SOFT,
  edge = BLUE,
  color = INK,
  size = 1.7,
  style,
  className = "",
}: {
  label: string;
  detail?: string;
  fill?: string;
  edge?: string | null;
  color?: string;
  size?: number;
  style?: CSSProperties;
  className?: string;
}) {
  return (
    <div
      className={`rounded-[0.8cqw] flex flex-col items-center justify-center text-center min-w-0 ${className}`}
      style={{ background: fill, border: edge ? `0.15cqw solid ${edge}` : undefined, padding: "0.8cqw", color, ...style }}
    >
      <span className="font-bold leading-tight" style={{ fontSize: fs(size) }}>
        {label}
      </span>
      {detail && (
        <span className="leading-tight" style={{ fontSize: fs(size * 0.76), color: color === INK ? MUTED : color, marginTop: "0.4cqw" }}>
          {detail}
        </span>
      )}
    </div>
  );
}

function List({ items, size = 1.7 }: { items: string[]; size?: number }) {
  return (
    <ul className="space-y-[0.6cqw]" style={{ fontSize: fs(size) }}>
      {items.map((p, j) => (
        <li key={j}>• {p}</li>
      ))}
    </ul>
  );
}

/** Points around an ellipse (percent of the area), starting at the top. */
function ring(n: number, rx: number, ry: number, rtl: boolean) {
  return Array.from({ length: n }, (_, i) => {
    const a = -Math.PI / 2 + ((rtl ? -1 : 1) * 2 * Math.PI * i) / n;
    return { x: 50 + rx * Math.cos(a), y: 50 + ry * Math.sin(a) };
  });
}

function Lines({ children }: { children: ReactNode }) {
  return (
    <svg className="absolute inset-0 w-full h-full overflow-visible" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
      <defs>
        <marker id="lec-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill={MUTED} />
        </marker>
      </defs>
      {children}
    </svg>
  );
}

const BOTH: Record<LectureLanguage, string> = { en: "Both", ur: "دونوں", roman_ur: "Dono" };

function DiagramView({ diagram: d, show, rtl, bothLabel }: { diagram: Diagram; show: Shown; rtl: boolean; bothLabel: string }) {
  switch (d.type) {
    case "flow":
      return (
        <div className="h-full flex items-center gap-[1.2cqw]">
          {d.items.map((item, i) => (
            <Fragment key={i}>
              {i > 0 && (
                <span className="shrink-0 font-bold" style={{ color: MUTED, fontSize: fs(2.4), ...show(i) }}>
                  {rtl ? "←" : "→"}
                </span>
              )}
              <div className="flex-1 min-w-0 h-[60%] grid" style={show(i)}>
                <Box label={item.label} detail={item.detail} size={d.items.length > 4 ? 1.5 : 1.8} />
              </div>
            </Fragment>
          ))}
        </div>
      );

    case "cycle": {
      const pts = ring(d.items.length, 34, 37, rtl);
      const n = pts.length;
      return (
        <div className="h-full relative">
          <Lines>
            {pts.map((p, i) => {
              const q = pts[(i + 1) % n];
              const k = 0.3;
              return (
                <line
                  key={i}
                  x1={p.x + (q.x - p.x) * k}
                  y1={p.y + (q.y - p.y) * k}
                  x2={q.x - (q.x - p.x) * k}
                  y2={q.y - (q.y - p.y) * k}
                  stroke={MUTED}
                  strokeWidth={0.5}
                  vectorEffect="non-scaling-stroke"
                  markerEnd="url(#lec-arrow)"
                  style={show(i + 1)}
                />
              );
            })}
          </Lines>
          {d.items.map((item, i) => (
            <div
              key={i}
              className="absolute grid"
              style={{ left: `${pts[i].x}%`, top: `${pts[i].y}%`, width: "22%", height: "26%", transform: "translate(-50%, -50%)", ...show(i) }}
            >
              <Box label={item.label} detail={item.detail} size={1.5} />
            </div>
          ))}
        </div>
      );
    }

    case "timeline":
      return (
        <div className="h-full relative">
          <div className="absolute inset-x-0 top-1/2" style={{ height: "0.35cqw", background: BLUE }} />
          <div className="h-full grid" style={{ gridTemplateColumns: `repeat(${d.items.length}, minmax(0, 1fr))` }}>
            {d.items.map((item, i) => (
              <div key={i} className="relative flex flex-col items-center px-[0.6cqw]" style={show(i)}>
                <div
                  className="absolute top-1/2 rounded-full"
                  style={{ width: "2.4cqw", height: "2.4cqw", background: ACCENT, transform: "translateY(-50%)" }}
                />
                <div className={`w-full h-[42%] grid ${i % 2 === 0 ? "" : "mt-auto"}`}>
                  <Box label={item.label} detail={item.detail} edge={null} size={1.6} />
                </div>
              </div>
            ))}
          </div>
        </div>
      );

    case "compare":
      return (
        <div className="h-full grid grid-cols-2 gap-[3%]">
          {[d.left, d.right].map((side, i) => (
            <div key={i} className="flex flex-col gap-[0.8cqw] min-w-0" style={show(i)}>
              <div
                className="rounded-[0.8cqw] text-center font-bold text-white"
                style={{ background: i === 0 ? BLUE : ACCENT, fontSize: fs(1.9), padding: "1cqw" }}
              >
                {side.label}
              </div>
              <div className="rounded-[0.8cqw]" style={{ background: i === 0 ? SOFT : ACCENT_SOFT, padding: "1.5cqw" }}>
                <List items={side.points} />
              </div>
            </div>
          ))}
        </div>
      );

    case "venn": {
      const sides = [d.left, d.right];
      return (
        <div className="h-full relative">
          {sides.map((side, i) => (
            <div
              key={i}
              className="absolute top-[12%] rounded-full flex items-center"
              style={{
                width: "36%",
                aspectRatio: "1",
                maxHeight: "88%",
                insetInlineStart: i === 0 ? "18%" : "42%",
                background: i === 0 ? "rgba(31,95,139,0.14)" : "rgba(217,108,44,0.14)",
                border: `0.2cqw solid ${i === 0 ? BLUE : ACCENT}`,
                ...show(i),
              }}
            >
              <div
                className="absolute -top-[13%] inset-x-0 text-center font-bold"
                style={{ color: i === 0 ? BLUE : ACCENT, fontSize: fs(1.8) }}
              >
                {side.label}
              </div>
              <div
                className="absolute"
                style={{ insetInlineStart: i === 0 ? "10%" : "36%", width: "52%", fontSize: fs(1.4) }}
              >
                <List items={side.points} size={1.4} />
              </div>
            </div>
          ))}
          <div
            className="absolute top-[38%] text-center"
            style={{ insetInlineStart: "42%", width: "12%", fontSize: fs(1.25), ...show(2) }}
          >
            <p className="font-bold">{bothLabel}</p>
            {d.both.map((b, j) => (
              <p key={j} className="leading-tight">
                {b}
              </p>
            ))}
          </div>
        </div>
      );
    }

    case "tree": {
      const n = d.children.length;
      return (
        <div className="h-full flex flex-col">
          <div className="mx-auto w-[28%] h-[16%] grid" style={show(0)}>
            <Box label={d.root} fill={BLUE} edge={null} color="white" size={1.8} />
          </div>
          <div className="relative h-[10%]">
            <Lines>
              {d.children.map((_, i) => {
                const x = ((i + 0.5) / n) * 100;
                return (
                  <path key={i} d={`M50,0 V45 H${x} V100`} fill="none" stroke={LINE} strokeWidth={0.6}
                    vectorEffect="non-scaling-stroke" style={show(i + 1)} />
                );
              })}
            </Lines>
          </div>
          <div className="flex-1 min-h-0 grid gap-[1.2cqw]" style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}>
            {d.children.map((kid, i) => (
              <div key={i} className="flex flex-col gap-[0.8cqw] min-w-0" style={show(i + 1)}>
                <Box label={kid.label} size={1.6} style={{ minHeight: "6cqw" }} />
                {kid.children.map((leaf, j) => (
                  <Box key={j} label={leaf.label} fill="white" edge={LINE} size={1.3} className="mx-[6%]" />
                ))}
              </div>
            ))}
          </div>
        </div>
      );
    }

    case "mindmap": {
      const pts = ring(d.branches.length, 36, 38, rtl);
      return (
        <div className="h-full relative">
          <Lines>
            {pts.map((p, i) => (
              <line key={i} x1={50} y1={50} x2={p.x} y2={p.y} stroke={LINE} strokeWidth={0.8}
                vectorEffect="non-scaling-stroke" style={show(i + 1)} />
            ))}
          </Lines>
          <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[24%] h-[28%] grid" style={show(0)}>
            <Box label={d.center} fill={BLUE} edge={null} color="white" size={1.9} style={{ borderRadius: "50%" }} />
          </div>
          {d.branches.map((b, i) => (
            <div
              key={i}
              className="absolute grid"
              style={{ left: `${pts[i].x}%`, top: `${pts[i].y}%`, width: "23%", height: "24%", transform: "translate(-50%, -50%)", ...show(i + 1) }}
            >
              <Box label={b.label} detail={b.detail} fill={TEAL_SOFT} edge={TEAL} size={1.45} />
            </div>
          ))}
        </div>
      );
    }

    case "cause_effect":
      return (
        <div className="h-full flex items-center gap-[3%]">
          <div className="w-[38%] h-full flex flex-col justify-center gap-[1cqw]">
            {d.causes.map((c, i) => (
              <div key={i} className="grid" style={{ ...show(i), minHeight: "7cqw" }}>
                <Box label={c.label} detail={c.detail} size={1.5} />
              </div>
            ))}
          </div>
          <div className="flex-1 self-stretch relative">
            <Lines>
              {d.causes.map((_, i) => {
                const y = ((i + 0.5) / d.causes.length) * 100;
                return (
                  <line key={i} x1={rtl ? 100 : 0} y1={y} x2={rtl ? 0 : 100} y2={50} stroke={MUTED} strokeWidth={0.6}
                    vectorEffect="non-scaling-stroke" markerEnd="url(#lec-arrow)" style={show(i)} />
                );
              })}
            </Lines>
          </div>
          <div className="w-[32%] h-[40%] grid" style={show(d.causes.length)}>
            <Box label={d.effect.label} detail={d.effect.detail} fill={ACCENT} edge={null} color="white" size={1.9} />
          </div>
        </div>
      );

    case "ipo": {
      const arrow = (i: number) => (
        <span className="shrink-0 font-bold" style={{ color: MUTED, fontSize: fs(3), ...show(i) }}>
          {rtl ? "←" : "→"}
        </span>
      );
      return (
        <div className="h-full flex items-center gap-[1.5cqw]">
          <div className="flex-1 h-[80%] grid" style={show(0)}>
            <Box label={d.inputs.join("\n")} fill={SOFT} edge={BLUE} size={1.7} style={{ whiteSpace: "pre-line" }} />
          </div>
          {arrow(1)}
          <div className="flex-1 h-[50%] grid" style={show(1)}>
            <Box label={d.process} fill={ACCENT} edge={null} color="white" size={2} />
          </div>
          {arrow(2)}
          <div className="flex-1 h-[80%] grid" style={show(2)}>
            <Box label={d.outputs.join("\n")} fill={GREEN_SOFT} edge={GREEN} size={1.7} style={{ whiteSpace: "pre-line" }} />
          </div>
        </div>
      );
    }

    case "table":
      return (
        <table className="w-full border-collapse" style={{ fontSize: fs(1.55) }}>
          <thead>
            <tr>
              {d.columns.map((c, i) => (
                <th key={i} className="text-start font-bold text-white" style={{ background: BLUE, padding: "1cqw 1.2cqw" }}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {d.rows.map((row, r) => (
              <tr key={r} style={{ background: r % 2 ? "white" : SOFT }}>
                {row.map((cell, c) => (
                  <td key={c} className={c === 0 ? "font-semibold" : ""} style={{ padding: "1cqw 1.2cqw" }}>
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );

    case "chart":
      return <ChartView chart={d} style={show(0)} />;
  }
}

function ChartView({ chart, style }: { chart: Extract<Diagram, { type: "chart" }>; style: CSSProperties }) {
  const max = Math.max(...chart.values, 0) || 1;
  const n = chart.values.length;
  const x = (i: number) => 8 + ((i + 0.5) * 90) / n;
  const y = (v: number) => 88 - (Math.max(v, 0) / max) * 75;
  return (
    <div className="h-full flex flex-col" style={style}>
      {chart.title && (
        <p className="text-center font-semibold" style={{ fontSize: fs(1.6) }}>
          {chart.title}
          {chart.unit ? ` (${chart.unit})` : ""}
        </p>
      )}
      <svg className="flex-1 w-full" viewBox="0 0 100 100" preserveAspectRatio="none" aria-label={chart.title || "Chart"}>
        <line x1={8} y1={88} x2={98} y2={88} stroke={LINE} strokeWidth={0.5} vectorEffect="non-scaling-stroke" />
        {chart.chart === "line" ? (
          <polyline
            points={chart.values.map((v, i) => `${x(i)},${y(v)}`).join(" ")}
            fill="none"
            stroke={BLUE}
            strokeWidth={2.5}
            vectorEffect="non-scaling-stroke"
          />
        ) : (
          chart.values.map((v, i) => (
            <rect key={i} x={x(i) - 30 / n} y={y(v)} width={60 / n} height={88 - y(v)} fill={BLUE} rx={0.6} />
          ))
        )}
      </svg>
      <div className="flex" style={{ paddingInlineStart: "8%", paddingInlineEnd: "2%", fontSize: fs(1.3) }}>
        {chart.labels.map((label, i) => (
          <div key={i} className="flex-1 text-center min-w-0">
            <div className="font-bold" style={{ color: BLUE }}>
              {chart.values[i]}
            </div>
            <div className="truncate" style={{ color: MUTED }}>
              {label}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
