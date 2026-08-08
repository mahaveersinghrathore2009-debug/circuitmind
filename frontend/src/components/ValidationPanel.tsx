import { useStore } from "../store";

const SEV_STYLE: Record<string, string> = {
  error: "border-rose-500/40 bg-rose-500/10 text-rose-300",
  warning: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  info: "border-sky-500/40 bg-sky-500/10 text-sky-300",
};

const SEV_ICON: Record<string, string> = { error: "✕", warning: "⚠", info: "ℹ" };

export default function ValidationPanel() {
  const validation = useStore((s) => s.validation);
  if (!validation) return null;

  const errors = validation.issues.filter((i) => i.severity === "error").length;
  const warnings = validation.issues.filter((i) => i.severity === "warning").length;
  const score = validation.score;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm font-bold text-white">Design Check</div>
          <div className="text-[11px] text-slate-500">{validation.summary}</div>
        </div>
        <div className="relative grid h-16 w-16 place-items-center">
          <svg viewBox="0 0 36 36" className="h-16 w-16 -rotate-90">
            <circle cx="18" cy="18" r="15.9" fill="none" stroke="#2e2e28" strokeWidth="4" />
            <circle
              cx="18" cy="18" r="15.9" fill="none"
              stroke={errors ? "#f43f5e" : warnings ? "#f59e0b" : "#10b981"}
              strokeWidth="4" strokeLinecap="round"
              strokeDasharray={`${(score / 100) * 100} 100`}
            />
          </svg>
          <span className="absolute text-sm font-extrabold text-white">{score}</span>
        </div>
      </div>

      {validation.issues.length === 0 ? (
        <div className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
          ✓ No issues — this circuit is wired cleanly.
        </div>
      ) : (
        <div className="mt-3 space-y-1.5">
          {validation.issues.map((issue, i) => (
            <div key={i} className={`rounded-lg border px-3 py-2 ${SEV_STYLE[issue.severity]}`}>
              <div className="flex items-start gap-2">
                <span className="mt-0.5 font-bold">{SEV_ICON[issue.severity]}</span>
                <div className="min-w-0">
                  <div className="text-xs font-medium leading-snug">{issue.message}</div>
                  {issue.fix && <div className="mt-0.5 text-[11px] text-slate-400">Fix: {issue.fix}</div>}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
