import { useEffect } from "react";
import { useStore } from "../store";
import Canvas from "./Canvas";
import Scope from "./Scope";

const SPEEDS = [0.5, 1, 2, 4];

export default function SimulatePanel() {
  const {
    sim, simRunning, simTime, simSpeed, simInputs, instances, simHistory,
    simPlayPause, simReset, simSetSpeed, simStep, simInput,
  } = useStore();

  // the virtual clock loop: advance time and ask the engine for a new frame
  useEffect(() => {
    if (!simRunning) return;
    const id = setInterval(async () => {
      useStore.setState((s) => ({ simTime: +(s.simTime + 0.2 * s.simSpeed).toFixed(2) }));
      await useStore.getState().simStep().catch(() => undefined);
    }, 200);
    return () => clearInterval(id);
  }, [simRunning]);

  useEffect(() => {
    simStep().catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [simTime === 0 && !simRunning]);

  const interactive = sim?.components.filter(
    (c) => ["push_button", "switch", "potentiometer", "pir", "hcsr04", "soil_moisture", "ldr"].includes(c.part),
  ) ?? [];

  return (
    <div className="flex h-full flex-col">
      {/* control bar */}
      <div className="flex items-center justify-between border-b border-slate-800 bg-slate-950/60 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <button
            onClick={simPlayPause}
            className={`grid h-9 w-9 place-items-center rounded-full text-sm font-bold transition ${
              simRunning
                ? "bg-amber-500/15 text-amber-300 hover:bg-amber-500/25"
                : "bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25"
            }`}
            title={simRunning ? "Pause" : "Play"}
          >
            {simRunning ? "❚❚" : "▶"}
          </button>
          <button
            onClick={simReset}
            className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-slate-300 transition hover:bg-slate-800"
            title="Reset to t=0"
          >
            ↺
          </button>
          <div className="ml-1 flex gap-1">
            {SPEEDS.map((s) => (
              <button
                key={s}
                onClick={() => simSetSpeed(s)}
                className={`rounded-md px-2 py-1 font-mono text-[11px] transition ${simSpeed === s ? "bg-cyan-500/15 text-cyan-300" : "bg-slate-900 text-slate-500 hover:text-slate-300"}`}
              >
                {s}×
              </button>
            ))}
          </div>
          <span className="ml-2 rounded-full border border-slate-800 bg-slate-900 px-3 py-1 font-mono text-xs text-cyan-300">
            t = {simTime.toFixed(1)}s
          </span>
        </div>
        <div className="text-[11px] text-slate-500">
          Deterministic virtual firmware · click parts on the canvas to interact
        </div>
      </div>

      <div className="flex min-h-0 flex-1">
        {/* canvas */}
        <main className="flex min-w-0 flex-1 flex-col">
          <div className="min-h-0 flex-1">
            <Canvas sim={sim} simMode />
          </div>
          {/* waveform scope */}
          <div className="h-32 shrink-0 border-t border-slate-800 bg-slate-950/40">
            <div className="flex items-center justify-between px-4 pt-1.5">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Waveform scope</span>
              <span className="text-[10px] text-slate-600">last {simHistory.length} frames</span>
            </div>
            <Scope history={simHistory} latest={sim?.pins} />
          </div>
        </main>

        {/* interactive inputs */}
        <aside className="w-80 shrink-0 overflow-y-auto border-l border-slate-800 bg-slate-950/60 p-4">
          <div className="text-sm font-bold text-white">Live Inputs</div>
          <div className="mt-1 text-[11px] text-slate-500">
            Drive the simulation — the engine reads these every tick.
          </div>

          {interactive.length === 0 && (
            <div className="mt-4 rounded-xl border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
              Add a button, switch, potentiometer, PIR or HC-SR04 to control it here.
            </div>
          )}

          {interactive.map((c) => {
            const st = sim?.components.find((x) => x.id === c.id);
            return (
              <div key={c.id} className="mt-3 rounded-xl border border-slate-800 bg-slate-900/40 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200">{c.ref}</span>
                  <span className="text-[10px] text-slate-500">{c.name}</span>
                </div>

                {c.part === "push_button" && (
                  <button
                    onClick={() => simInput(c.id, "pressed", !(st?.pressed ?? false))}
                    className={`mt-2 w-full rounded-lg py-2 text-xs font-bold transition ${
                      st?.pressed ? "bg-rose-500/25 text-rose-300" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                    }`}
                  >
                    {st?.pressed ? "Pressed — release" : "Hold button"}
                  </button>
                )}

                {c.part === "switch" && (
                  <button
                    onClick={() => simInput(c.id, "on", !(st?.on ?? false))}
                    className={`mt-2 w-full rounded-lg py-2 text-xs font-bold transition ${
                      st?.on ? "bg-emerald-500/25 text-emerald-300" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                    }`}
                  >
                    Switch: {st?.on ? "ON" : "OFF"}
                  </button>
                )}

                {c.part === "potentiometer" && (
                  <SliderControl
                    label="Wiper position" min={0} max={1023}
                    value={(simInputs[c.id]?.value as number) ?? st?.value ?? 512}
                    onChange={(v) => simInput(c.id, "value", v)}
                    color="text-amber-300"
                  />
                )}

                {c.part === "pir" && (
                  <button
                    onClick={() => simInput(c.id, "motion", !(st?.motion ?? false))}
                    className={`mt-2 w-full rounded-lg py-2 text-xs font-bold transition ${
                      st?.motion ? "bg-emerald-500/25 text-emerald-300" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                    }`}
                  >
                    {st?.motion ? "Motion detected" : "Trigger motion"}
                  </button>
                )}

                {c.part === "hcsr04" && (
                  <SliderControl
                    label="Distance to object" min={2} max={100} unit="cm"
                    value={(simInputs[c.id]?.distance as number) ?? st?.distance ?? 30}
                    onChange={(v) => simInput(c.id, "distance", v)}
                    color="text-sky-300"
                  />
                )}

                {c.part === "soil_moisture" && (
                  <div className="mt-2">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] uppercase tracking-wider text-slate-500">Soil moisture</span>
                      <span className={`font-mono text-[11px] font-bold ${st?.text === "DRY" ? "text-amber-300" : "text-cyan-300"}`}>
                        {st?.text ?? "—"}
                      </span>
                    </div>
                    <SliderControl
                      label="0 = soaked · 1023 = bone dry" min={0} max={1023}
                      value={(simInputs[c.id]?.moisture as number) ?? st?.value ?? 700}
                      onChange={(v) => simInput(c.id, "moisture", v)}
                      color="text-amber-300"
                    />
                    <button
                      onClick={() => simInput(c.id, "moisture", 120)}
                      className={`mt-1.5 w-full rounded-lg py-1.5 text-xs font-bold transition ${
                        st?.text === "WET" ? "bg-cyan-500/25 text-cyan-300" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                      }`}
                    >
                      💧 Water the plant
                    </button>
                  </div>
                )}

                {c.part === "ldr" && (
                  <SliderControl
                    label="Light level (0 = dark · 1023 = bright)" min={0} max={1023}
                    value={(simInputs[c.id]?.light as number) ?? st?.value ?? 512}
                    onChange={(v) => simInput(c.id, "light", v)}
                    color="text-yellow-300"
                  />
                )}
              </div>
            );
          })}

          {/* live readings */}
          <div className="mt-5">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Live readings</div>
            <div className="mt-2 space-y-1">
              {(sim?.components ?? [])
                .filter((c) => c.text || c.temp != null || c.distance != null || c.value != null)
                .map((c) => {
                  const reading =
                    c.text ??
                    (c.temp != null ? c.temp.toFixed(1) + "°C" :
                     c.distance != null ? c.distance.toFixed(0) + "cm" :
                     c.value != null ? String(c.value) : "—");
                  return (
                    <div key={c.id} className="flex items-center justify-between rounded-md border border-slate-800 bg-slate-900/40 px-2.5 py-1.5 text-[11px]">
                      <span className="text-slate-400">{c.ref}</span>
                      <span className="font-mono text-cyan-300">{reading}</span>
                    </div>
                  );
                })}
            </div>
          </div>

          <div className="mt-4 rounded-lg border border-slate-800 bg-slate-900/40 p-3 text-[11px] leading-relaxed text-slate-500">
            <span className="font-semibold text-slate-300">How it works:</span> the engine runs a virtual firmware
            loop over the same wiring as the generated code — what blinks here is what blinks on your desk.
            {instances.length === 0 && " Add parts to simulate."}
          </div>
        </aside>
      </div>
    </div>
  );
}

function SliderControl({
  label, min, max, unit, color,
  value, onChange,
}: {
  label: string;
  min: number;
  max: number;
  unit?: string;
  color: string;
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="mt-2">
      <div className="text-[10px] uppercase tracking-wider text-slate-500">{label}</div>
      <input
        type="range" min={min} max={max}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="mt-1 w-full accent-cyan-500"
      />
      <div className={`mt-1 text-right font-mono text-[11px] ${color}`}>
        {value}{unit ? " " + unit : ""}
      </div>
    </div>
  );
}
