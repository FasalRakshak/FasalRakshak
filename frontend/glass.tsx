import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  X,
  CloudRain,
  Wind,
  Droplets,
  Thermometer,
  ArrowUpRight,
  CalendarDays,
} from "lucide-react";
import type { Row } from "./forms";

export function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <section>
        <div className="row">
          <h2>{title}</h2>
          <button className="icon" aria-label="Close dialog" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </section>
    </dialog>
  );
}

export function Weather({
  data,
  onOpen,
  preview = false,
}: {
  data: Row;
  onOpen?: () => void;
  preview?: boolean;
}) {
  const content = (
    <>
      <span className="weatherTitle">
        <Thermometer size={18} />
        {preview ? "Weather preview" : "Saved weather"}
        {onOpen && <ArrowUpRight size={17} />}
      </span>
      <span className="reading">
        {data.temperature}°C{" "}
        <span>
          <Droplets size={16} />
          {data.humidity}% RH
        </span>
      </span>
      <span className="weatherItems">
        <span>
          <CloudRain size={17} />
          {data.rain} mm rain (
          {data.source === "Manual" ? "past 24 h" : "current interval"})
        </span>
        <span>
          <Wind size={17} />
          {data.wind == null ? "Wind unknown" : data.wind + " km/h"}
        </span>
      </span>
      <span className="source">
        {data.source} · {data.location || data.lat + ", " + data.lon} ·{" "}
        {data.time.slice(0, 16).replace("T", " ")} IST
      </span>
    </>
  );
  return onOpen ? (
    <button className="weather" onClick={onOpen}>
      {content}
    </button>
  ) : (
    <div className="weather">{content}</div>
  );
}

const colors = [
  "#54ebae",
  "#61d8e9",
  "#ffcb69",
  "#c3ed7c",
  "#90afff",
  "#d5abff",
];
const rupees = (n: number) =>
  "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
export function Spending({ estimate }: { estimate: Row }) {
  const [hover, highlight] = useState<number | null>(null);
  const [pinned, pin] = useState<number | null>(null);
  const active = hover ?? pinned;
  const parts = Object.entries(estimate.costs) as [string, number][];
  const total = estimate.cost as number;
  let offset = 0;
  const arcs = parts.map(([name, amount], i) => {
    const share = total ? (100 * amount) / total : 0;
    const start = offset;
    offset += share;
    return share > 0 ? (
      <circle
        key={name}
        r="49"
        cx="60"
        cy="60"
        pathLength="100"
        fill="none"
        stroke={colors[i]}
        strokeWidth={active === i ? 17 : 13}
        strokeDasharray={Math.max(share * 0.85, share - 0.65) + " 100"}
        strokeDashoffset={-start}
        opacity={active == null || active === i ? 1 : 0.4}
        onPointerEnter={() => highlight(i)}
        onPointerLeave={() => highlight(null)}
        onClick={() => pin(pinned === i ? null : i)}
      />
    ) : null;
  });
  return (
    <div className="spending">
      <div className="ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle
            cx="60"
            cy="60"
            r="49"
            fill="none"
            stroke="#ffffff26"
            strokeWidth="13"
          />
          {arcs}
        </svg>
        <div>
          <span>{active == null ? "Total costs" : parts[active][0]}</span>
          <b>{rupees(active == null ? total : parts[active][1])}</b>
          {active != null && total > 0 && (
            <span>{((parts[active][1] * 100) / total).toFixed(1)}%</span>
          )}
        </div>
      </div>
      <div className="legend" onMouseLeave={() => highlight(null)}>
        {parts.map(([k, v], i) => (
          <button
            aria-pressed={pinned === i}
            className={active === i ? "lit" : ""}
            key={k}
            onFocus={() => highlight(i)}
            onBlur={() => highlight(null)}
            onMouseEnter={() => highlight(i)}
            onClick={() => {
              highlight(null);
              pin(pinned === i ? null : i);
            }}
          >
            <i style={{ background: colors[i] }} />
            {k}
            <b>{rupees(v)}</b>
          </button>
        ))}
      </div>
    </div>
  );
}

export function RainChart({ rows }: { rows: [number, number | null][] }) {
  const [index, select] = useState(114);
  const values = new Map(rows),
    peak = Math.max(0, ...rows.map((r) => r[1] ?? 0));
  const value = values.get(1901 + index);
  return (
    <div className="chart">
      <div className="row">
        <b>
          <CalendarDays size={16} /> {1901 + index} ·{" "}
          {value == null ? "Missing" : value + " mm"}
        </b>
        <span>Peak {peak} mm</span>
      </div>
      <div
        className="bars"
        onPointerMove={(e) => {
          if (e.pointerType === "mouse") {
            const r = e.currentTarget.getBoundingClientRect();
            select(
              Math.max(
                0,
                Math.min(
                  114,
                  Math.floor((115 * (e.clientX - r.left)) / r.width),
                ),
              ),
            );
          }
        }}
      >
        {Array.from({ length: 115 }, (_, i) => (
          <span
            key={i}
            className={index === i ? "chosen" : ""}
            style={{
              height: (100 * (values.get(1901 + i) ?? 0)) / (peak || 1) + "%",
            }}
          />
        ))}
        <input
          type="range"
          aria-label="Annual rainfall year"
          aria-valuetext={
            index + 1901 + ", " + (value == null ? "missing" : value + " mm")
          }
          min={0}
          max={114}
          value={index}
          onChange={(e) => select(+e.target.value)}
        />
      </div>
      <div className="row">
        <span>1901</span>
        <span>2015</span>
      </div>
      <p>Drag across the chart or use the arrow keys to inspect each year.</p>
    </div>
  );
}
