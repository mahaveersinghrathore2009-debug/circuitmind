import { useEffect, useRef, useState } from "react";
import { useStore } from "../store";

export default function ChatPanel() {
  const { chat, sendChat } = useStore();
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat, busy]);

  const submit = async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    try {
      await sendChat(text);
    } catch {
      /* backend unavailable */
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-slate-800 bg-slate-950/60 px-4 py-2.5">
        <div className="text-xs font-bold text-white">CircuitMind Assistant</div>
        <div className="text-[10px] text-slate-500">Ask anything about this project</div>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {chat.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-500">
            Ask me anything — e.g. “Is my pump wired correctly?” or “Explain the relay.”
          </div>
        )}
        {chat.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                m.role === "user"
                  ? "rounded-br-sm bg-gradient-to-r from-cyan-600 to-indigo-600 text-white"
                  : "rounded-bl-sm border border-slate-800 bg-slate-900/70 text-slate-200"
              }`}
            >
              {m.content}
              {m.role === "assistant" && m.model && (
                <div className="mt-1.5 text-right text-[9px] text-slate-500">{m.model}</div>
              )}
            </div>
          </div>
        ))}
        {busy && (
          <div className="flex justify-start">
            <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-sm border border-slate-800 bg-slate-900/70 px-4 py-3">
              <span className="h-1.5 w-1.5 animate-pulse-dot rounded-full bg-cyan-400" />
              <span className="h-1.5 w-1.5 animate-pulse-dot rounded-full bg-cyan-400" style={{ animationDelay: "0.2s" }} />
              <span className="h-1.5 w-1.5 animate-pulse-dot rounded-full bg-cyan-400" style={{ animationDelay: "0.4s" }} />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="border-t border-slate-800 p-3">
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder="Ask about this project…"
            className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2.5 text-xs text-slate-100 placeholder-slate-600 outline-none transition focus:border-cyan-500/60"
          />
          <button
            onClick={submit}
            disabled={!input.trim() || busy}
            className="rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 px-4 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-50"
          >
            ➤
          </button>
        </div>
      </div>
    </div>
  );
}
