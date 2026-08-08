import { useMemo } from "react";
import type { SimData } from "../types";

interface HistoryEntry {
  t: number;
  pins: Record<string, { value: string | number; mode: string }>;
}

const W = 640;
const H = 120;
const PAD = { l: 8, r: 58, t: 8, b: 16 };

function digitalLevel(v: string | number | undefined): number {
  if (v === undefined) return 0;
  if (v === "HIGH") return 1;
  if (v === "LOW") return 0;
  if (typeof v === "string" && v.startsWith("PWM")) return 1;
  if (typeof v === "number") return v > 0 ? 1 : 0;
  return 0;
}

function analogValue(v: string | number | undefined): number | null {
  if (typeof v === "number") return v;
  return null;
}

/** Choose the most interesting pins to plot: driven signal pins, not rails. */
function pickSignals(history: HistoryEntry[]): string[] {
  const seen = new Set<string>();
  for (const h of history) Object.keys(h.pins).forEach((p) => seen.add(p));
  const ids = [...seen];
  const interesting = ids
    .filter((id) => !/^(GND|5V|3V3|VIN|GND2)$/.test(id))
    .sort((a, b) => {
      const ia = /^D/.test(a) ? 0 : /^A/.test(a) ? 1 : 2;
      const ib = /^D/.test(b) ? 0 : /^A/.test(b) ? 1 : 2;
      return ia - ib || a.localeCompare(b);
    });
  // keep pins that actually change over the window
  const changing = interesting.filter((id) => {
    const vals = new Set(history.map((h) => String(h.pins[id]?.value ?? "")));
    return vals.size > 1;
  });
  const chosen = changing.length >= 2 ? changing : interesting;
  return chosen.slice(0, 5);
}

export default function Scope({
  history,
  latest,
}: {
  history: HistoryEntry[];
  latest: SimData["pins"] | undefined;
}) {
  const signals = useMemo(() => pickSignals(history), [history]);

  if (history.length < 2) {
    return (
      <div className="flex h-full items-center justify-center text-xs text-slate-600">
        Run the simulation to capture waveforms — pins with activity appear here.
      </div>
    );
  }

  const t0 = history[0].t;
  const t1 = history[history.length - 1].t;
  const span = Math.max(0.001, t1 - t0);
  const xAt = (t: number) => PAD.l + ((t - t0) / span) * (W - PAD.l - PAD.r);

  const wave = (id: string) => {
    const row: { x: number; y: number }[] = [];
    const isAnalog = history.some((h) => analogValue(h.pins[id]?.value) !== null);
    if (isAnalog) {
      const nums = history
        .map((h) => analogValue(h.pins[id]?.value))
        .filter((v): v is number => v !== null);
      const min = Math.min(...nums);
      const max = Math.max(...nums);
      const range = Math.max(1, max - min);
      const mid = PAD.t + (H - PAD.t - PAD.b) / 2;
      for (const h of history) {
        const v = analogValue(h.pins[id]?.value);
        const y = v === null ? mid : PAD.t + ((max - v) / range) * (H - PAD.t - PAD.b);
        row.push({ x: xAt(h.t), y });
      }
    } else {
      const yHigh = PAD.t + (H - PAD.t - PAD.b) * 0.2;
      const yLow = PAD.t + (H - PAD.t - PAD.b) * 0.8;
      for (let i = 0; i < history.length; i++) {
        const lvl = digitalLevel(history[i].pins[id]?.value);
        const y = lvl ? yHigh : yLow;
        row.push({ x: xAt(history[i].t), y });
        if (i < history.length - 1) row.push({ x: xAt(history[i + 1].t), y });
      }
    }
    return row;
  };

  return (
    <div className="flex h-full gap-4 overflow-x-auto px-4 py-2">
      {signals.map((id) => {
        const pts = wave(id);
        const isAnalog = history.some((h) => analogValue(h.pins[id]?.value) !== null);
        const color = isAnalog ? "#fbbf24" : /^D/.test(id) ? "#c4fb4e" : "#a78bfa";
        const current = latest?.[id]?.value;
        return (
          <div key={id} className="shrink-0">
            <svg width={W} height={H} className="rounded-lg border border-slate-800 bg-slate-950/40">
              {/* grid */}
              {[0.25, 0.5, 0.75].map((f) => (
                <line key={f} x1={PAD.l + f * (W - PAD.l - PAD.r)} y1={PAD.t}
                  x2={PAD.l + f * (W - PAD.l - PAD.r)} y2={H - PAD.b} stroke="#26261f" strokeWidth={1} />
              ))}
              <line x1={PAD.l} y1={H / 2} x2={W - PAD.r} y2={H / 2} stroke="#1c1c18" strokeWidth={1} />
              {pts.length > 1 && (
                <polyline points={pts.map((p) => `${p.x},${p.y}`).join(" ")} fill="none" stroke={color} strokeWidth={1.8} strokeLinejoin="round" />
              )}
              <text x={W - PAD.r + 6} y={PAD.t + 10} fill={color} fontSize="10" fontFamily="JetBrains Mono" fontWeight={700}>
                {id}
              </text>
              <text x={W - PAD.r + 6} y={PAD.t + 22} fill="#696961" fontSize="9" fontFamily="JetBrains Mono">
                {String(current ?? "—")}
              </text>
              <text x={PAD.l} y={H - 4} fill="#4d4d46" fontSize="8" fontFamily="JetBrains Mono">{t0.toFixed(1)}s</text>
              <text x={W - PAD.r} y={H - 4} textAnchor="end" fill="#4d4d46" fontSize="8" fontFamily="JetBrains Mono">{t1.toFixed(1)}s</text>
            </svg>
          </div>
        );
      })}
      {signals.length === 0 && (
        <div className="flex items-center text-xs text-slate-600">No driven pins captured yet.</div>
      )}
    </div>
  );
}
