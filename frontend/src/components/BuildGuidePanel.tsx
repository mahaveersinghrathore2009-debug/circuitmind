import { useEffect, useState } from "react";
import { useStore } from "../store";

export default function BuildGuidePanel() {
  const { guide, loadGuide, instances, connections } = useStore();
  const [done, setDone] = useState<Set<number>>(new Set());

  useEffect(() => {
    loadGuide().catch(() => undefined);
    setDone(new Set());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [instances.length, connections.length]);

  const toggle = (n: number) => {
    const next = new Set(done);
    if (next.has(n)) next.delete(n);
    else next.add(n);
    setDone(next);
  };

  const progress = guide && guide.length > 0 ? Math.round((done.size / guide.length) * 100) : 0;

  return (
    <div className="p-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm font-bold text-white">Build Mode</div>
          <div className="text-[11px] text-slate-500">Follow the steps in order — check each one off as you wire it</div>
        </div>
        {guide && guide.length > 0 && (
          <div className="text-right">
            <div className="text-xl font-extrabold text-cyan-400">{progress}%</div>
            <div className="text-[10px] text-slate-500">{done.size}/{guide.length} steps</div>
          </div>
        )}
      </div>

      {!guide || guide.length === 0 ? (
        <div className="mt-6 rounded-xl border border-dashed border-slate-800 p-10 text-center text-sm text-slate-500">
          Wire something on the canvas and CircuitMind writes the build instructions.
        </div>
      ) : (
        <div className="mt-4 space-y-2">
          <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
            <div className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-indigo-500 transition-all" style={{ width: `${progress}%` }} />
          </div>
          {guide.map((step) => {
            const isDone = done.has(step.step);
            return (
              <button
                key={step.step}
                onClick={() => toggle(step.step)}
                className={`flex w-full items-start gap-3 rounded-xl border p-3.5 text-left transition ${
                  isDone ? "border-emerald-500/40 bg-emerald-500/5" : "border-slate-800 bg-slate-900/40 hover:border-cyan-500/40"
                }`}
              >
                <span
                  className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold ${
                    isDone ? "bg-emerald-500/20 text-emerald-300" : "bg-slate-800 text-slate-300"
                  }`}
                >
                  {isDone ? "✓" : step.step}
                </span>
                <span className="min-w-0">
                  <span
                    className={`block text-xs leading-relaxed ${
                      isDone ? "text-emerald-300/80 line-through" : "text-slate-200"
                    }`}
                    dangerouslySetInnerHTML={{ __html: step.text }}
                  />
                  <span className="mt-1 block font-mono text-[10px] text-slate-500">
                    {step.from_ref} · {step.from_pin} → {step.to_ref} · {step.to_pin}
                  </span>
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
