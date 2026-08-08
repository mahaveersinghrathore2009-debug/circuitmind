import { useEffect, useState } from "react";
import { api } from "../api";
import { useStore } from "../store";
import type { ComponentDef, ExplainResult } from "../types";

function PinChip({ caps }: { caps: string[] }) {
  const color =
    caps.includes("ground") ? "bg-slate-700 text-slate-200" :
    caps.some((c) => c.startsWith("power")) ? "bg-rose-500/20 text-rose-300" :
    caps.some((c) => c.startsWith("i2c") || c.startsWith("spi") || c.startsWith("uart")) ? "bg-teal-500/20 text-teal-300" :
    caps.includes("analog") ? "bg-amber-500/20 text-amber-300" :
    caps.includes("pwm") ? "bg-violet-500/20 text-violet-300" :
    "bg-blue-500/20 text-blue-300";
  return <span className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${color}`}>{caps[0]}</span>;
}

function ExplainBlock({ result }: { result: ExplainResult }) {
  const rows: [string, string][] = [
    ["What it is", result.what],
    ["Why it's here", result.why],
    ["How it works", result.how],
    ["If removed", result.if_removed],
    ["Common mistakes", result.mistakes],
  ].filter(([, v]) => v) as [string, string][];
  return (
    <div className="mt-3 space-y-2">
      {rows.map(([label, text]) => (
        <div key={label}>
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</div>
          <div className="whitespace-pre-wrap text-xs leading-relaxed text-slate-300">{text}</div>
        </div>
      ))}
      <div className="text-right text-[10px] text-slate-600">AI: {result.ai}</div>
    </div>
  );
}

export default function Inspector() {
  const { selectedId, selectedKind, instances, connections, components, board, boardId, removeComponent, removeConnection, select } = useStore();
  const [explain, setExplain] = useState<ExplainResult | null>(null);
  const [loading, setLoading] = useState(false);

  const partOf = (slug: string) => components.find((c) => c.slug === slug);

  useEffect(() => {
    setExplain(null);
  }, [selectedId, selectedKind]);

  const selectedComp =
    selectedKind === "component" ? instances.find((i) => i.id === selectedId) : null;
  const selectedConn =
    selectedKind === "connection" ? connections.find((c) => c.id === selectedId) : null;
  const part: ComponentDef | undefined = selectedComp ? partOf(selectedComp.part) : undefined;

  const explainPart = async () => {
    if (!part || loading) return;
    setLoading(true);
    try {
      setExplain(await api.explain(part.slug));
    } finally {
      setLoading(false);
    }
  };

  if (!selectedComp && !selectedConn) {
    return (
      <aside className="w-80 shrink-0 overflow-y-auto border-l border-slate-800 bg-slate-950/60 p-4">
        <div className="text-sm font-bold text-white">Inspector</div>
        <div className="mt-6 space-y-3 text-xs text-slate-500">
          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="font-semibold text-slate-300">🔌 Wiring</div>
            <p className="mt-1 leading-relaxed">Click a pin on the board or a part, then click a second pin to connect them.</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="font-semibold text-slate-300">🎯 Select</div>
            <p className="mt-1 leading-relaxed">Click a part to edit it here. Red wires are power, blue are signals.</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3">
            <div className="font-semibold text-slate-300">🚨 Safety first</div>
            <p className="mt-1 leading-relaxed">Motors need drivers. LEDs need resistors. 3.3V parts don't like 5V. The validator catches these.</p>
          </div>
        </div>
      </aside>
    );
  }

  return (
    <aside className="w-80 shrink-0 overflow-y-auto border-l border-slate-800 bg-slate-950/60 p-4">
      {selectedComp && part && (
        <>
          <div className="flex items-start justify-between">
            <div>
              <div className="text-sm font-bold text-white">{selectedComp.ref}</div>
              <div className="text-xs text-slate-400">{part.name}</div>
            </div>
            <button
              onClick={() => removeComponent(selectedComp.id)}
              className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[11px] font-semibold text-rose-300 transition hover:bg-rose-500/20"
            >
              Delete
            </button>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-slate-400">{part.description}</p>

          <div className="mt-3 flex flex-wrap gap-1.5 text-[10px] text-slate-400">
            <span className="rounded bg-slate-800 px-1.5 py-0.5">{part.interface}</span>
            {part.voltage_min != null && part.voltage_max != null && (
              <span className="rounded bg-slate-800 px-1.5 py-0.5">{part.voltage_min}–{part.voltage_max}V</span>
            )}
            {part.current_ma != null && <span className="rounded bg-slate-800 px-1.5 py-0.5">{part.current_ma}mA</span>}
            {part.needs_driver && <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-rose-300">needs driver</span>}
            {part.needs_resistor && <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-amber-300">needs resistor</span>}
          </div>

          <div className="mt-4">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Pins</div>
            <div className="mt-1 space-y-1">
              {part.pins.map((p) => {
                const wired = connections.some(
                  (c) =>
                    (c.from.component === selectedComp.id && c.from.pin === p.id) ||
                    (c.to.component === selectedComp.id && c.to.pin === p.id),
                );
                return (
                  <div key={p.id} className="flex items-center justify-between rounded-md border border-slate-800 bg-slate-900/40 px-2.5 py-1.5">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[11px] text-slate-200">{p.id}</span>
                      {p.name && p.name !== p.id && <span className="text-[10px] text-slate-500">{p.name}</span>}
                    </div>
                    <div className="flex items-center gap-1.5">
                      <PinChip caps={p.caps} />
                      {wired && <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" title="wired" />}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <button
            onClick={explainPart}
            disabled={loading}
            className="mt-4 w-full rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2 text-xs font-bold text-cyan-300 transition hover:bg-cyan-500/20 disabled:opacity-50"
          >
            {loading ? "Explaining…" : "🤖 Learn about this part"}
          </button>
          {explain && <ExplainBlock result={explain} />}
        </>
      )}

      {selectedConn && (
        <>
          <div className="text-sm font-bold text-white">Connection</div>
          <div className="mt-3 space-y-2 rounded-lg border border-slate-800 bg-slate-900/40 p-3 text-xs">
            <div className="flex items-center justify-between font-mono">
              <span className="text-cyan-300">{selectedConn.from.component}:{selectedConn.from.pin}</span>
              <span className="text-slate-600">→</span>
              <span className="text-cyan-300">{selectedConn.to.component}:{selectedConn.to.pin}</span>
            </div>
            <button
              onClick={() => removeConnection(selectedConn.id)}
              className="w-full rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-1.5 text-[11px] font-semibold text-rose-300 transition hover:bg-rose-500/20"
            >
              Remove wire
            </button>
          </div>
        </>
      )}

      {/* board info */}
      <div className="mt-4 rounded-lg border border-slate-800 bg-slate-900/40 p-3">
        <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Board</div>
        <select
          value={boardId}
          onChange={(e) => useStore.getState().setBoard(e.target.value)}
          className="mt-1 w-full rounded-md border border-slate-800 bg-slate-900 px-2 py-1.5 text-xs text-slate-200 outline-none focus:border-cyan-500/60"
        >
          {useStore.getState().boards.map((b) => (
            <option key={b.id} value={b.id}>{b.name}</option>
          ))}
        </select>
        <div className="mt-2 grid grid-cols-2 gap-1 text-[10px] text-slate-500">
          <span>PWM: {board?.pwm_pins.join(" ") || "—"}</span>
          <span>I2C: SDA {board?.i2c.sda} · SCL {board?.i2c.scl}</span>
        </div>
      </div>
    </aside>
  );
}
