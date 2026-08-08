import { useEffect, useState } from "react";
import { api } from "../api";
import { useStore } from "../store";
import type { Project, TemplateInfo } from "../types";

const SUGGESTIONS = [
  "Automatic plant watering system",
  "Smart dustbin that opens when someone comes close",
  "Traffic light with three LEDs",
  "Temperature-controlled smart fan",
  "Line-following robot",
];

function Logo() {
  return (
    <div className="flex items-center gap-3">
      <div className="sticker grid h-10 w-10 place-items-center rounded-xl border border-cyan-500/60 bg-cyan-500/10 shadow-[3px_3px_0_#b2ec2d]">
        <svg viewBox="0 0 24 24" className="h-6 w-6 text-cyan-300" fill="none" stroke="currentColor" strokeWidth="1.8">
          <circle cx="12" cy="5" r="2.4" />
          <circle cx="5" cy="17" r="2.4" />
          <circle cx="19" cy="17" r="2.4" />
          <path d="M12 7.4v4M12 11.4l-5 3.2M12 11.4l5 3.2" />
        </svg>
      </div>
      <div>
        <div className="font-display text-lg font-bold tracking-tight text-white">
          CircuitMind <span className="text-cyan-400">AI</span>
        </div>
        <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">
          Idea → Design → Wire → Simulate → Code → Build → Learn
        </div>
      </div>
    </div>
  );
}

export default function ProjectList() {
  const { projects, loadProjects, createFromTemplate, planIdea, deleteProject, openProject, busy } = useStore();
  const [idea, setIdea] = useState("");
  const [planning, setPlanning] = useState(false);
  const [aiProvider, setAiProvider] = useState("…");
  const [templates, setTemplates] = useState<TemplateInfo[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    loadProjects().catch(() => undefined);
    api.templates().then(setTemplates).catch(() => undefined);
    api.aiStatus().then((s) => setAiProvider(s.provider)).catch(() => undefined);
  }, [loadProjects]);

  const submitIdea = async () => {
    if (!idea.trim() || planning) return;
    setPlanning(true);
    setError("");
    try {
      await planIdea(idea.trim());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setPlanning(false);
    }
  };

  return (
    <div className="min-h-full">
      {/* top bar */}
      <header className="border-b border-slate-800/70 bg-slate-950/60 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Logo />
          <div className="sticker flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/70 px-3 py-1.5 text-xs text-slate-400">
            <span className={`h-2 w-2 rounded-full ${aiProvider === "offline-engine" ? "bg-emerald-400 animate-pulse-dot" : "bg-cyan-400 animate-pulse-dot"}`} />
            AI: <span className="font-semibold text-slate-200">{aiProvider}</span>
            <span className="text-slate-600">·</span> 100% local · no account
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-20">
        {/* hero + AI idea box */}
        <section className="mt-10 grid gap-8 lg:grid-cols-5">
          <div className="lg:col-span-3">
            <h1 className="font-display text-4xl font-bold leading-[1.05] tracking-tight text-white sm:text-5xl">
              Describe your idea.
              <br />
              <span className="bg-gradient-to-r from-cyan-400 via-cyan-300 to-indigo-400 bg-clip-text text-transparent">
                CircuitMind builds it.
              </span>
            </h1>
            <p className="mt-4 max-w-lg text-slate-400">
              CircuitMind turns a sentence into a complete electronics project — board, parts, wiring,
              Arduino code, and step-by-step build instructions. Every circuit is checked by a
              deterministic engineering engine before it touches your workspace.
            </p>
            <div className="mt-6 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => setIdea(s)}
                  className="rounded-full border border-dashed border-slate-700 bg-slate-900/50 px-3 py-1.5 font-mono text-[11px] text-slate-300 transition hover:rotate-[-1deg] hover:border-cyan-500/70 hover:bg-cyan-500/10 hover:text-cyan-300"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-2">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 shadow-xl shadow-black/20">
              <div className="flex items-center justify-between">
                <label className="font-mono text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">
                  🤖 AI Project Generator
                </label>
                <span className="sticker rounded border border-cyan-500/50 bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-wider text-cyan-300">
                  beta
                </span>
              </div>
              <textarea
                value={idea}
                onChange={(e) => setIdea(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && (e.metaKey || e.ctrlKey) && submitIdea()}
                rows={4}
                placeholder="e.g. Make a smart dustbin that opens automatically when someone comes close…"
                className="mt-3 w-full resize-none rounded-xl border border-slate-700 bg-slate-950/80 p-3 text-sm text-slate-100 placeholder-slate-600 outline-none transition focus:border-cyan-500/70 focus:ring-2 focus:ring-cyan-500/20"
              />
              {error && <p className="mt-2 text-xs text-rose-400">{error}</p>}
              <button
                onClick={submitIdea}
                disabled={!idea.trim() || planning}
                className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 px-4 py-2.5 text-sm font-bold text-white shadow-lg shadow-cyan-500/20 transition hover:brightness-110 disabled:opacity-50"
              >
                {planning ? (
                  <>
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                    Planning your circuit…
                  </>
                ) : (
                  <>⚡ Generate project</>
                )}
              </button>
              <p className="mt-3 text-center text-[11px] text-slate-600">
                AI proposes · the validation engine approves every wire
              </p>
            </div>
          </div>
        </section>

        {/* templates */}
        <section className="mt-14">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-bold text-white">Start from a template</h2>
            <span className="text-xs text-slate-500">{templates.length} beginner projects</span>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {templates.map((t) => (
              <button
                key={t.slug}
                onClick={() => createFromTemplate(t.slug)}
                className="group rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-left transition hover:border-cyan-500/50 hover:bg-slate-900"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100 group-hover:text-cyan-300">{t.name}</span>
                  <span className="text-xs text-slate-600 transition group-hover:text-cyan-400">→</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-500">
                  {t.board === "arduino_uno" ? "Arduino Uno" : t.board}
                </div>
                <p className="mt-2 line-clamp-2 text-xs text-slate-400">{t.explanation}</p>
              </button>
            ))}
          </div>
        </section>

        {/* projects */}
        <section className="mt-14">
          <h2 className="font-display text-lg font-bold text-white">Your projects</h2>
          {projects.length === 0 ? (
            <div className="mt-4 rounded-xl border border-dashed border-slate-800 p-10 text-center text-sm text-slate-500">
              No projects yet. Describe an idea above, pick a template, or create one from scratch.
            </div>
          ) : (
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {projects.map((p: Project) => (
                <div
                  key={p.id}
                  onClick={() => openProject(p.id)}
                  className="group cursor-pointer rounded-xl border border-slate-800 bg-slate-900/50 p-4 transition hover:border-cyan-500/50"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">{p.name}</span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteProject(p.id).catch(() => undefined);
                      }}
                      className="rounded p-1 text-slate-600 opacity-0 transition hover:bg-rose-500/10 hover:text-rose-400 group-hover:opacity-100"
                      title="Delete project"
                    >
                      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M4 7h16M10 11v6M14 11v6M6 7l1 12h10l1-12M9 7V4h6v3" strokeLinecap="round" />
                      </svg>
                    </button>
                  </div>
                  <div className="mt-1 text-[11px] text-slate-500">
                    {p.circuit?.components?.length ?? 0} parts · {p.circuit?.connections?.length ?? 0} wires
                  </div>
                  <div className="mt-3 text-xs text-slate-400">
                    {p.description || "No description"}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* how it works */}
        <section className="mt-16 grid gap-3 sm:grid-cols-3">
          {[
            ["💡", "The AI Planner", "Your idea becomes a structured project spec — parts, pins and wiring proposals."],
            ["🔌", "Deterministic Validation", "An engineering engine — not the AI — checks voltage, pin conflicts and missing ground."],
            ["⚙️", "Code ↔ Circuit Sync", "Arduino code is generated from the wiring. Move a wire and the code flags itself out of date."],
          ].map(([icon, title, text]) => (
            <div key={title} className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
              <div className="text-2xl">{icon}</div>
              <div className="font-display mt-2 font-bold text-white">{title}</div>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">{text}</p>
            </div>
          ))}
        </section>
      </main>

      <footer className="border-t border-slate-800/70 py-6">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 text-[11px] text-slate-600">
          <span>© 2026 Mahaveer</span>
          <span>CircuitMind · MIT licensed · runs 100% on your machine</span>
        </div>
      </footer>

      {busy && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/70 backdrop-blur-sm">
          <div className="flex items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900 px-6 py-4 text-sm text-slate-200">
            <span className="h-5 w-5 animate-spin rounded-full border-2 border-cyan-500/30 border-t-cyan-400" />
            Working…
          </div>
        </div>
      )}
    </div>
  );
}
