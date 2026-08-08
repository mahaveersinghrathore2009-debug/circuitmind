import { useStore, type Tab } from "../store";
import Sidebar from "./Sidebar";
import Canvas from "./Canvas";
import Inspector from "./Inspector";
import ValidationPanel from "./ValidationPanel";
import CodePanel from "./CodePanel";
import BomPanel from "./BomPanel";
import BuildGuidePanel from "./BuildGuidePanel";
import ChatPanel from "./ChatPanel";
import SimulatePanel from "./SimulatePanel";

const TABS: { id: Tab; label: string; icon: string }[] = [
  { id: "canvas", label: "Builder", icon: "🧩" },
  { id: "simulate", label: "Simulate", icon: "▶" },
  { id: "code", label: "Code", icon: "⌨️" },
  { id: "bom", label: "BOM", icon: "📋" },
  { id: "guide", label: "Build", icon: "🔧" },
  { id: "chat", label: "AI Chat", icon: "💬" },
];

export default function Builder() {
  const { project, tab, setTab, go, loadProjects, boardId, instances } = useStore();

  const back = async () => {
    await loadProjects();
    go("projects");
  };

  return (
    <div className="flex h-full flex-col">
      {/* top bar */}
      <header className="flex items-center justify-between border-b border-slate-800 bg-slate-950/70 px-4 py-2.5 backdrop-blur">
        <div className="flex items-center gap-3">
          <button
            onClick={back}
            className="flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs text-slate-400 transition hover:bg-slate-800 hover:text-slate-200"
          >
            ← Projects
          </button>
          <div className="h-5 w-px bg-slate-800" />
          <div>
            <div className="text-sm font-bold text-white">{project?.name ?? "Project"}</div>
            <div className="text-[10px] text-slate-500">
              {project?.circuit?.components?.length ?? instances.length} parts · {project?.circuit?.connections?.length ?? 0} wires · {boardId}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setTab("chat")}
            className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-slate-300 transition hover:bg-slate-800"
          >
            💬 Ask AI
          </button>
        </div>
      </header>

      {/* tabs */}
      <nav className="flex gap-1 border-b border-slate-800 bg-slate-950/40 px-3 pt-1.5">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`relative rounded-t-lg px-4 py-2 text-xs font-semibold transition ${
              tab === t.id
                ? "text-cyan-300"
                : "text-slate-500 hover:text-slate-300"
            }`}
          >
            <span className="mr-1.5">{t.icon}</span>
            {t.label}
            {tab === t.id && (
              <span className="absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-cyan-400" />
            )}
          </button>
        ))}
      </nav>

      {/* body */}
      <div className="flex min-h-0 flex-1">
        {tab === "canvas" && (
          <>
            <Sidebar />
            <main className="min-w-0 flex-1 overflow-y-auto">
              <div className="space-y-4 p-4">
                <ValidationPanel />
                <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-3">
                  <div className="flex items-center justify-between text-xs">
                    <div className="font-semibold text-slate-300">Circuit Canvas</div>
                    <div className="text-[10px] text-slate-500">
                      Build your circuit — code, BOM and guide follow
                    </div>
                  </div>
                </div>
              </div>
              <div className="h-[calc(100%-190px)]">
                <Canvas />
              </div>
            </main>
            <Inspector />
          </>
        )}

        {tab === "simulate" && (
          <main className="min-w-0 flex-1">
            <SimulatePanel />
          </main>
        )}

        {tab === "code" && (
          <main className="min-w-0 flex-1">
            <CodePanel />
          </main>
        )}

        {tab === "bom" && (
          <main className="min-w-0 flex-1 overflow-y-auto">
            <BomPanel />
          </main>
        )}

        {tab === "guide" && (
          <main className="min-w-0 flex-1 overflow-y-auto">
            <BuildGuidePanel />
          </main>
        )}

        {tab === "chat" && (
          <main className="min-w-0 flex-1">
            <ChatPanel />
          </main>
        )}
      </div>
    </div>
  );
}
