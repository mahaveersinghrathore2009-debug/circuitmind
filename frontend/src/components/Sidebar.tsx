import { useMemo, useState } from "react";
import { useStore } from "../store";

const CATEGORY_LABEL: Record<string, [string, string]> = {
  board: ["🧠", "Boards"],
  passive: ["🔘", "Basic & Passive"],
  sensor: ["🌡️", "Sensors"],
  display: ["🖥️", "Displays"],
  actuator: ["⚙️", "Motors & Actuators"],
  communication: ["📡", "Communication"],
  power: ["🔋", "Power"],
  custom: ["✨", "My Components"],
};

export default function Sidebar() {
  const { components, addComponent } = useStore();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState<string>("all");

  const categories = useMemo(() => {
    const seen = new Set<string>();
    for (const c of components) seen.add(c.category);
    return [...seen];
  }, [components]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return components.filter(
      (c) =>
        (category === "all" || c.category === category) &&
        (!q || c.name.toLowerCase().includes(q) || c.slug.includes(q)),
    );
  }, [components, search, category]);

  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-slate-800 bg-slate-950/60">
      <div className="border-b border-slate-800 p-3">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search components…"
          className="w-full rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-slate-100 placeholder-slate-600 outline-none transition focus:border-cyan-500/60"
        />
        <div className="mt-2 flex flex-wrap gap-1">
          <button
            onClick={() => setCategory("all")}
            className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${category === "all" ? "bg-cyan-500/15 text-cyan-300" : "bg-slate-900 text-slate-400 hover:text-slate-200"}`}
          >
            All
          </button>
          {categories.map((c) => (
            <button
              key={c}
              onClick={() => setCategory(c)}
              className={`rounded-full px-2.5 py-1 text-[11px] font-medium transition ${category === c ? "bg-cyan-500/15 text-cyan-300" : "bg-slate-900 text-slate-400 hover:text-slate-200"}`}
            >
              {CATEGORY_LABEL[c]?.[0]} {CATEGORY_LABEL[c]?.[1] ?? c}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {filtered.length === 0 && (
          <div className="p-4 text-center text-xs text-slate-600">No components found.</div>
        )}
        {filtered.map((c) => {
          const label = CATEGORY_LABEL[c.category];
          return (
            <button
              key={c.id}
              onClick={() => addComponent(c)}
              title={`${c.name}\n${c.description}`}
              className="group mb-1 flex w-full items-center gap-3 rounded-lg border border-transparent bg-slate-900/40 px-3 py-2 text-left transition hover:border-cyan-500/40 hover:bg-slate-900"
            >
              <span className="grid h-8 w-8 shrink-0 place-items-center rounded-md bg-slate-800 text-base">
                {label?.[0] ?? "📦"}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-xs font-semibold text-slate-200 group-hover:text-cyan-300">
                  {c.name}
                </span>
                <span className="block text-[10px] text-slate-500">
                  {c.pins.length} pins · {c.interface}
                  {c.component_type === "custom" && " · custom"}
                </span>
              </span>
            </button>
          );
        })}
      </div>

      <div className="border-t border-slate-800 p-3 text-center text-[10px] text-slate-600">
        {components.length} parts in library · click to place on canvas
      </div>
    </aside>
  );
}
