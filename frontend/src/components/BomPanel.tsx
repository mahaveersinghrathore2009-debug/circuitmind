import { useEffect } from "react";
import { useStore } from "../store";

export default function BomPanel() {
  const { bom, loadBom, instances, connections } = useStore();

  useEffect(() => {
    loadBom().catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [instances.length, connections.length]);

  return (
    <div className="p-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm font-bold text-white">Bill of Materials</div>
          <div className="text-[11px] text-slate-500">Auto-generated from the circuit — exportable to CSV</div>
        </div>
        <button
          onClick={() => {
            const a = document.createElement("a");
            a.href = `/api/v1/projects/${useStore.getState().project?.id}/bom?format=csv`;
            a.download = "bom.csv";
            a.click();
          }}
          className="rounded-lg border border-slate-700 px-3 py-1.5 text-[11px] font-semibold text-slate-300 transition hover:bg-slate-800"
        >
          ⬇ Export CSV
        </button>
      </div>

      {!bom || bom.length === 0 ? (
        <div className="mt-6 rounded-xl border border-dashed border-slate-800 p-10 text-center text-sm text-slate-500">
          Add parts to the canvas and the BOM appears here.
        </div>
      ) : (
        <div className="mt-4 overflow-hidden rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-[10px] uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-3 py-2">Component</th>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2 text-center">Qty</th>
                <th className="px-3 py-2">Required</th>
                <th className="px-3 py-2">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 bg-slate-950/50">
              {bom.map((l) => (
                <tr key={l.part} className="transition hover:bg-slate-900/60">
                  <td className="px-3 py-2 font-semibold text-slate-200">{l.name}</td>
                  <td className="px-3 py-2 text-slate-400">{l.category}</td>
                  <td className="px-3 py-2 text-center font-mono text-cyan-300">×{l.qty}</td>
                  <td className="px-3 py-2">
                    {l.required ? (
                      <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-300">Yes</span>
                    ) : (
                      <span className="rounded bg-slate-700/40 px-1.5 py-0.5 text-[10px] text-slate-400">Optional</span>
                    )}
                  </td>
                  <td className="max-w-[280px] truncate px-3 py-2 text-slate-500" title={l.notes}>
                    {l.notes}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
