import { useEffect, useMemo, useState } from "react";
import { computeSyncHash } from "../sync";
import { useStore } from "../store";

/** Very small Arduino/C++ syntax highlighter (strings, comments, numbers, keywords, preprocessor). */
function highlight(code: string): string {
  const KEYWORDS =
    "void|int|float|long|char|bool|if|else|for|while|return|const|static|HIGH|LOW|INPUT|OUTPUT|INPUT_PULLUP|true|false|delay|delayMicroseconds|digitalWrite|digitalRead|analogRead|analogWrite|pinMode|Serial|Serial.begin|Serial.print|Serial.println|tone|noTone|attach|write|readTemperature|readHumidity|pulseIn|abs|map|min|max";
  const escaped = code
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  // Preprocessor
  let html = escaped.replace(
    /(#[^\n]*)/g,
    '<span class="text-fuchsia-400">$1</span>',
  );
  // Comments
  html = html.replace(
    /(\/\/[^\n]*)/g,
    '<span class="text-slate-500 italic">$1</span>',
  );
  // Strings
  html = html.replace(
    /("(?:[^"\\]|\\.)*")/g,
    '<span class="text-emerald-300">$1</span>',
  );
  // Keywords + builtins
  html = html.replace(
    new RegExp(`\\b(${KEYWORDS})\\b`, "g"),
    '<span class="text-cyan-300">$1</span>',
  );
  // Numbers
  html = html.replace(
    /\b(\d+)\b/g,
    '<span class="text-orange-300">$1</span>',
  );
  return html;
}

export default function CodePanel() {
  const { project, instances, connections, boardId, firmware, regenerateFirmware } = useStore();
  const [outOfDate, setOutOfDate] = useState(false);
  const [copied, setCopied] = useState(false);

  const code = firmware?.code ?? "// Press “Generate code” to create Arduino code from this circuit.";

  useEffect(() => {
    let alive = true;
    if (!firmware) {
      setOutOfDate(false);
      return;
    }
    computeSyncHash(boardId, instances, connections).then((hash) => {
      if (alive) setOutOfDate(hash !== firmware.sync_hash);
    });
    return () => {
      alive = false;
    };
  }, [boardId, instances, connections, firmware]);

  const html = useMemo(() => highlight(code), [code]);

  const generate = async () => {
    await regenerateFirmware();
    const hash = await computeSyncHash(useStore.getState().boardId, useStore.getState().instances, useStore.getState().connections);
    setOutOfDate(hash !== useStore.getState().firmware?.sync_hash);
  };

  const copy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-slate-800 bg-slate-950/60 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-white">main.ino</span>
          <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">Arduino C++</span>
          <span className="hidden text-[10px] text-slate-600 sm:block">generated from the wiring · pin numbers come from the circuit</span>
        </div>
        <div className="flex items-center gap-2">
          {outOfDate && (
            <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px] font-semibold text-amber-300">
              ⚠ Wiring changed since this code was generated
            </span>
          )}
          <button onClick={copy} className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] font-semibold text-slate-300 transition hover:bg-slate-800">
            {copied ? "✓ Copied" : "Copy"}
          </button>
          <button
            onClick={generate}
            className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1.5 text-[11px] font-bold text-cyan-300 transition hover:bg-cyan-500/20"
          >
            {firmware ? "⟳ Regenerate" : "Generate code"}
          </button>
        </div>
      </div>

      {!firmware && (
        <div className="flex flex-1 items-center justify-center">
          <div className="max-w-sm rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-center">
            <div className="text-2xl">⌨️</div>
            <div className="mt-2 text-sm font-bold text-white">No code yet</div>
            <p className="mt-1 text-xs leading-relaxed text-slate-400">
              CircuitMind generates Arduino code from your circuit — pin constants, setup and loop,
              matching every wire you drew. It stays in sync: move a wire and the code knows.
            </p>
            <button
              onClick={generate}
              className="mt-4 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 px-4 py-2 text-xs font-bold text-white transition hover:brightness-110"
            >
              ⚡ Generate code from circuit
            </button>
          </div>
        </div>
      )}

      {firmware && (
        <div className="relative flex-1 overflow-auto bg-[#151514]">
          {outOfDate && (
            <button
              onClick={generate}
              className="absolute left-1/2 top-3 z-10 -translate-x-1/2 rounded-full border border-amber-500/50 bg-slate-950/95 px-4 py-1.5 text-[11px] font-bold text-amber-300 shadow-lg backdrop-blur transition hover:bg-amber-500/10"
            >
              ⟳ Update code to match the circuit
            </button>
          )}
          <pre className="p-5 font-mono text-[12.5px] leading-relaxed text-slate-300">
            <code dangerouslySetInnerHTML={{ __html: html }} />
          </pre>
        </div>
      )}
    </div>
  );
}
