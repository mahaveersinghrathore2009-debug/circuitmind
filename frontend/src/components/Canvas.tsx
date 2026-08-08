import { useCallback, useMemo, useRef, useState } from "react";
import { useStore } from "../store";
import type { BoardDef, CircuitComponent, ComponentDef, Connection, PinRef, SimData } from "../types";

const STAGE_W = 1120;
const STAGE_H = 660;

// ── layout helpers ────────────────────────────────────────────────────────

interface PinPos {
  id: string;
  x: number;
  y: number;
  caps: string[];
  voltage?: number | null;
}

function boardPins(board: BoardDef | null): Map<string, PinPos> {
  const map = new Map<string, PinPos>();
  if (!board) return map;
  const maxPins = Math.max(...board.rows.map((r) => r.pins.length));
  let rowIdx = 0;
  for (const row of board.rows) {
    const rowW = row.pins.length * 34;
    const x0 = (maxPins * 34 - rowW) / 2 + 50;
    const y = 60 + rowIdx * 56;
    row.pins.forEach((p, i) => {
      map.set(p.id, { id: p.id, x: x0 + i * 34, y, caps: p.caps, voltage: p.voltage });
    });
    rowIdx += 1;
  }
  return map;
}

function boardSize(board: BoardDef | null): { w: number; h: number } {
  if (!board) return { w: 700, h: 260 };
  const maxPins = Math.max(...board.rows.map((r) => r.pins.length));
  return { w: maxPins * 34 + 100, h: board.rows.length * 56 + 80 };
}

function componentPins(part: ComponentDef | undefined, w: number): { left: PinPos[]; right: PinPos[] } {
  const pins = part?.pins ?? [];
  const left = pins.slice(0, Math.ceil(pins.length / 2));
  const right = pins.slice(Math.ceil(pins.length / 2));
  const spacing = 24;
  const topPad = 34;
  return {
    left: left.map((p, i) => ({ id: p.id, x: 0, y: topPad + i * spacing, caps: p.caps, voltage: p.voltage })),
    right: right.map((p, i) => ({ id: p.id, x: w, y: topPad + i * spacing, caps: p.caps, voltage: p.voltage })),
  };
}

function componentSize(part: ComponentDef | undefined): { w: number; h: number } {
  const n = part?.pins.length ?? 2;
  const side = Math.ceil(n / 2);
  return { w: 150, h: Math.max(40, side) * 24 + 44 };
}

function pinColor(caps: string[]): string {
  const c = new Set(caps);
  if (c.has("ground")) return "#64748b";
  if (c.has("power_5v") || c.has("power_3v3") || c.has("power_vin")) return "#f87171";
  if (c.has("i2c_sda") || c.has("i2c_scl") || c.has("spi_sck") || c.has("spi_mosi") || c.has("spi_miso") || c.has("spi_ss") || c.has("uart_tx") || c.has("uart_rx")) return "#2dd4bf";
  if (c.has("analog")) return "#fbbf24";
  if (c.has("pwm")) return "#a78bfa";
  return "#60a5fa";
}

interface CanvasProps {
  sim?: SimData | null;
  simMode?: boolean;
}

// ── main component ────────────────────────────────────────────────────────

export default function Canvas({ sim = null, simMode = false }: CanvasProps) {
  const {
    board,
    instances,
    connections,
    components,
    selectedId,
    selectedKind,
    wireMode,
    pendingPin,
    moveComponent,
    select,
    startWire,
    completeWire,
    cancelWire,
    removeComponent,
    removeConnection,
    validation,
    simInput,
  } = useStore();

  const [mouse, setMouse] = useState<{ x: number; y: number } | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const dragRef = useRef<{ id: string; dx: number; dy: number } | null>(null);

  const compBySlug = useMemo(() => new Map(components.map((c) => [c.slug, c])), [components]);
  const pinsBySlug = useMemo(
    () => new Map(components.map((c) => [c.slug, componentPins(c, componentSize(c).w)])),
    [components],
  );
  const simById = useMemo(
    () => new Map((sim?.components ?? []).map((c) => [c.id, c])),
    [sim],
  );

  const toLocal = useCallback((clientX: number, clientY: number) => {
    const r = svgRef.current!.getBoundingClientRect();
    return { x: clientX - r.left, y: clientY - r.top };
  }, []);

  const resolvePin = useCallback(
    (ref: PinRef): { x: number; y: number } | null => {
      if (ref.component === "board") {
        const p = boardPins(board).get(ref.pin);
        if (!p) return null;
        return { x: 20 + p.x, y: 20 + p.y };
      }
      const inst = instances.find((i) => i.id === ref.component);
      if (!inst) return null;
      const layout = pinsBySlug.get(inst.part);
      if (!layout) return null;
      const pin = [...layout.left, ...layout.right].find((p) => p.id === ref.pin);
      if (!pin) return null;
      const { w } = componentSize(compBySlug.get(inst.part));
      return { x: inst.canvas.x + pin.x + (pin.x === 0 ? 6 : w - 6), y: inst.canvas.y + pin.y };
    },
    [board, instances, compBySlug, pinsBySlug],
  );

  const wireColorFor = (conn: Connection): string => {
    const capsOf = (ref: PinRef): string[] => {
      if (ref.component === "board") return boardPins(board).get(ref.pin)?.caps ?? [];
      const inst = instances.find((i) => i.id === ref.component);
      return compBySlug.get(inst?.part ?? "")?.pins.find((p) => p.id === ref.pin)?.caps ?? [];
    };
    const both = [...capsOf(conn.from), ...capsOf(conn.to)];
    if (both.some((c) => c === "ground")) return "#94a3b8";
    if (both.some((c) => c.startsWith("power"))) return "#f87171";
    if (both.some((c) => c.startsWith("i2c") || c.startsWith("spi") || c.startsWith("uart"))) return "#2dd4bf";
    return "#38bdf8";
  };

  const wireActive = (conn: Connection): boolean => {
    if (!simMode || !sim) return false;
    const pinState = (ref: PinRef): string | number | undefined => {
      if (ref.component === "board") return sim.pins[ref.pin]?.value;
      const st = simById.get(ref.component);
      if (!st) return undefined;
      // LED anode → its own on-state drives the wire
      if (ref.pin === "anode") return st.on ? "HIGH" : "LOW";
      if (ref.pin === "plus") return st.on ? "HIGH" : "LOW";
      return st.on ? "HIGH" : "LOW";
    };
    const a = pinState(conn.from);
    const b = pinState(conn.to);
    const isHigh = (v: string | number | undefined) => v === "HIGH" || (typeof v === "number" && v > 0) || typeof v === "string" && v.startsWith("PWM");
    return isHigh(a) || isHigh(b);
  };

  const wirePath = (conn: Connection) => {
    const a = resolvePin(conn.from);
    const b = resolvePin(conn.to);
    if (!a || !b) return null;
    const mid = (a.x + b.x) / 2;
    return { d: `M ${a.x} ${a.y} C ${mid} ${a.y}, ${mid} ${b.y}, ${b.x} ${b.y}` };
  };

  // ── pointer handlers ─────────────────────────────────────────────────────
  const onPinDown = (e: React.PointerEvent, componentId: string, pin: string) => {
    e.stopPropagation();
    if (simMode) return;
    const pos = toLocal(e.clientX, e.clientY);
    if (wireMode) completeWire(componentId, pin);
    else startWire(componentId, pin, pos.x, pos.y);
  };

  const onCompDown = (e: React.PointerEvent, id: string, slug: string) => {
    e.stopPropagation();
    if (simMode) {
      const st = simById.get(id);
      if (slug === "push_button") {
        simInput(id, "pressed", !(st?.pressed ?? false));
      } else if (slug === "switch") {
        simInput(id, "on", !(st?.on ?? false));
      } else if (slug === "soil_moisture") {
        // click the probes to water the plant
        simInput(id, "moisture", 120);
      } else if (slug === "ldr") {
        simInput(id, "light", st && st.value !== undefined && st.value > 800 ? 80 : 1000);
      }
      select(id, "component");
      return;
    }
    const pos = toLocal(e.clientX, e.clientY);
    const inst = instances.find((i) => i.id === id);
    if (!inst) return;
    dragRef.current = { id, dx: pos.x - inst.canvas.x, dy: pos.y - inst.canvas.y };
    (e.target as Element).setPointerCapture(e.pointerId);
    select(id, "component");
  };

  const onCompMove = (e: React.PointerEvent) => {
    const d = dragRef.current;
    if (!d) return;
    const pos = toLocal(e.clientX, e.clientY);
    moveComponent(d.id, Math.max(0, pos.x - d.dx), Math.max(0, pos.y - d.dy));
  };

  const onCompUp = () => {
    dragRef.current = null;
  };

  const onStageMove = (e: React.PointerEvent) => {
    const pos = toLocal(e.clientX, e.clientY);
    setMouse(pos);
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") cancelWire();
    if ((e.key === "Delete" || e.key === "Backspace") && selectedId && !simMode) {
      if (selectedKind === "component") removeComponent(selectedId);
      else if (selectedKind === "connection") removeConnection(selectedId);
    }
  };

  const bpins = boardPins(board);
  const bsize = boardSize(board);
  const errors = validation?.issues.filter((i) => i.severity === "error").length ?? 0;

  return (
    <div className="relative h-full overflow-auto bg-[#131312]">
      <svg
        ref={svgRef}
        width={STAGE_W}
        height={STAGE_H}
        tabIndex={0}
        onKeyDown={onKeyDown}
        onPointerMove={onStageMove}
        onPointerUp={onCompUp}
        onClick={() => select(null, null)}
        className="outline-none"
      >
        <defs>
          <pattern id="grid" width="26" height="26" patternUnits="userSpaceOnUse">
            <circle cx="1.4" cy="1.4" r="1.2" fill="#262620" />
          </pattern>
          <filter id="glow" x="-120%" y="-120%" width="340%" height="340%">
            <feGaussianBlur stdDeviation="6" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        <rect width={STAGE_W} height={STAGE_H} fill="url(#grid)" />

        <text x={STAGE_W / 2} y={660 - 14} textAnchor="middle" fill="#4d4d46" fontSize="12" fontFamily="Inter">
          {simMode
            ? "Simulating — click buttons & switches to interact · inputs appear in the panel"
            : wireMode
              ? "Click a second pin to complete the wire — Esc to cancel"
              : "Click a pin, then another pin to wire · drag parts to move · Del removes selection"}
        </text>

        {/* board */}
        {board && (
          <g transform="translate(20, 20)">
            <rect x={0} y={0} width={bsize.w} height={bsize.h} rx={14} fill="#1a1a17" stroke="#2e2e28" strokeWidth={1.5} />
            <text x={bsize.w / 2} y={26} textAnchor="middle" fill="#8b8b82" fontSize="13" fontWeight={700} fontFamily="Inter">
              {board.name} · {board.voltage}V logic
            </text>
            {[...bpins.values()].map((p) => {
              const color = pinColor(p.caps);
              const simPin = sim?.pins[p.id];
              const active = simPin?.value === "HIGH" || (typeof simPin?.value === "number" && simPin.value > 0);
              return (
                <g key={p.id} transform={`translate(${p.x}, ${p.y})`}>
                  <circle r={11} fill="transparent" />
                  <circle
                    r={5.5}
                    fill={color}
                    stroke={selectedKind === "board" ? "#fff" : "#111110"}
                    strokeWidth={1.5}
                    className="cursor-pointer"
                    onPointerDown={(e) => onPinDown(e, "board", p.id)}
                  />
                  {active && <circle r={9} fill="none" stroke={color} strokeWidth={2} opacity={0.7} filter="url(#glow)" />}
                  <text y={p.y > 60 ? 16 : -8} textAnchor="middle" fill="#696961" fontSize="9" fontFamily="JetBrains Mono">
                    {p.id}
                  </text>
                </g>
              );
            })}
          </g>
        )}

        {/* wires */}
        {connections.map((conn) => {
          const path = wirePath(conn);
          if (!path) return null;
          const selected = selectedId === conn.id && selectedKind === "connection";
          const active = wireActive(conn);
          const color = wireColorFor(conn);
          return (
            <g key={conn.id}>
              <path
                d={path.d}
                fill="none"
                stroke={color}
                strokeWidth={active ? 4.5 : selected ? 4 : 2.5}
                opacity={active ? 1 : selected ? 1 : 0.85}
                filter={active ? "url(#glow)" : undefined}
              />
              <path d={path.d} fill="none" stroke="transparent" strokeWidth={14} className="cursor-pointer"
                onClick={(e) => {
                  e.stopPropagation();
                  select(conn.id, "connection");
                }} />
            </g>
          );
        })}

        {/* pending wire */}
        {wireMode && pendingPin && mouse && (
          <path
            d={`M ${pendingPin.x} ${pendingPin.y} C ${(pendingPin.x + mouse.x) / 2} ${pendingPin.y}, ${(pendingPin.x + mouse.x) / 2} ${mouse.y}, ${mouse.x} ${mouse.y}`}
            fill="none" stroke="#e2e8f0" strokeWidth={2} strokeDasharray="6 4"
          />
        )}

        {/* components */}
        {instances.map((inst) => {
          const part = compBySlug.get(inst.part);
          if (!part) return null;
          const { w, h } = componentSize(part);
          const layout = pinsBySlug.get(inst.part)!;
          const selected = selectedId === inst.id && selectedKind === "component";
          const st = simById.get(inst.id);
          const on = st?.on ?? false;
          const accent = selected ? "#c4fb4e" : "#2e2e28";

          return (
            <g
              key={inst.id}
              transform={`translate(${inst.canvas.x}, ${inst.canvas.y})`}
              className={simMode ? "cursor-pointer" : "cursor-grab active:cursor-grabbing"}
              onPointerDown={(e) => onCompDown(e, inst.id, inst.part)}
              onPointerMove={onCompMove}
            >
              <rect x={0} y={0} width={w} height={h} rx={9} fill={selected ? "#23231d" : "#1c1c18"} stroke={accent} strokeWidth={selected ? 2 : 1.5} />
              <text x={w / 2} y={18} textAnchor="middle" fill={selected ? "#d6ff85" : "#d9d9d4"} fontSize="11" fontWeight={700} fontFamily="Inter">
                {inst.ref || inst.id}
              </text>
              <text x={w / 2} y={h - 10} textAnchor="middle" fill="#696961" fontSize="9" fontFamily="Inter">
                {part.name.length > 24 ? part.name.slice(0, 23) + "…" : part.name}
              </text>

              {/* ── simulation overlays ── */}
              {simMode && st && (
                <SimOverlay slug={inst.part} st={st} w={w} h={h} on={on} />
              )}

              {/* pins */}
              {[...layout.left, ...layout.right].map((p) => {
                const color = pinColor(p.caps);
                const isLeft = p.x === 0;
                const simPin = sim?.pins[p.id];
                const active = simPin?.value === "HIGH" || (typeof simPin?.value === "number" && simPin.value > 0);
                return (
                  <g key={p.id} transform={`translate(${p.x}, ${p.y})`}>
                    <circle r={10} fill="transparent" />
                    <circle r={5} fill={color} stroke="#111110" strokeWidth={1.5} className={simMode ? "" : "cursor-crosshair"} onPointerDown={(e) => onPinDown(e, inst.id, p.id)} />
                    {simMode && active && <circle r={8} fill="none" stroke={color} strokeWidth={2} opacity={0.7} filter="url(#glow)" />}
                    <text x={isLeft ? -6 : 6} y={3} textAnchor={isLeft ? "end" : "start"} fill="#696961" fontSize="8.5" fontFamily="JetBrains Mono">
                      {p.id}
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>

      {/* status pill */}
      <div className="pointer-events-none absolute left-3 top-3 rounded-full border border-slate-800 bg-slate-950/80 px-3 py-1.5 text-xs backdrop-blur">
        {simMode && sim ? (
          <span className="text-slate-300">
            <span className="mr-2 inline-block h-2 w-2 animate-pulse-dot rounded-full bg-emerald-400" />
            <span className="font-semibold text-emerald-300">SIMULATING</span>
            <span className="ml-2 text-slate-400">t = {sim.t}s</span>
          </span>
        ) : (
          <>
            <span className="text-slate-500">{instances.length} parts · {connections.length} wires</span>
            {validation && (
              <span className={`ml-2 font-bold ${errors > 0 ? "text-rose-400" : validation.issues.some((i) => i.severity === "warning") ? "text-amber-400" : "text-emerald-400"}`}>
                {errors > 0 ? `${errors} error${errors > 1 ? "s" : ""}` : validation.issues.some((i) => i.severity === "warning") ? "warnings" : "✓ valid"} · {validation.score}
              </span>
            )}
          </>
        )}
      </div>
    </div>
  );
}

// ── per-component simulation glyph ────────────────────────────────────────

function SimOverlay({ slug, st, w, h, on }: { slug: string; st: NonNullable<SimData["components"]>[number]; w: number; h: number; on: boolean }) {
  const cx = w / 2;
  const cy = h / 2 + 6;
  const color = st.color ?? "#ff2d20";

  if (slug === "led") {
    return (
      <g>
        <circle cx={cx} cy={cy} r={14} fill={color} opacity={on ? 0.9 : 0.12} filter="url(#glow)" />
        <circle cx={cx} cy={cy} r={6} fill={on ? "#fff" : "#5b6b8c"} />
        {on && (
          <g stroke={color} strokeWidth={2} opacity={0.8}>
            {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
              <line key={a} x1={cx + 17 * Math.cos((a * Math.PI) / 180)} y1={cy + 17 * Math.sin((a * Math.PI) / 180)}
                x2={cx + 23 * Math.cos((a * Math.PI) / 180)} y2={cy + 23 * Math.sin((a * Math.PI) / 180)} />
            ))}
          </g>
        )}
      </g>
    );
  }
  if (slug === "rgb_led") {
    return <circle cx={cx} cy={cy} r={13} fill={color} opacity={0.9} filter="url(#glow)" />;
  }
  if (slug === "servo") {
    const angle = st.angle ?? 90;
    const rad = ((angle - 90) * Math.PI) / 180;
    const arm = 26;
    return (
      <g>
        <circle cx={cx} cy={cy} r={12} fill="#26261f" stroke="#3d3d36" strokeWidth={2} />
        <line x1={cx} y1={cy} x2={cx + arm * Math.cos(rad)} y2={cy + arm * Math.sin(rad)} stroke="#f59e0b" strokeWidth={3.5} strokeLinecap="round" />
        <text x={cx} y={cy + 30} textAnchor="middle" fill="#f59e0b" fontSize="10" fontWeight={700} fontFamily="JetBrains Mono">{angle}°</text>
      </g>
    );
  }
  if (slug === "buzzer") {
    return (
      <g>
        <circle cx={cx} cy={cy} r={10} fill="#33332c" stroke="#696961" strokeWidth={2} />
        {on && (
          <g fill="none" stroke="#fbbf24" strokeWidth={1.5}>
            <circle cx={cx} cy={cy} r={15} opacity={0.7} />
            <circle cx={cx} cy={cy} r={20} opacity={0.4} />
            <circle cx={cx} cy={cy} r={25} opacity={0.15} />
          </g>
        )}
      </g>
    );
  }
  if (slug === "relay_module") {
    return (
      <g>
        <rect x={cx - 12} y={cy - 7} width={24} height={14} rx={3} fill={on ? "#c4fb4e" : "#1c1c18"} stroke={on ? "#d6ff85" : "#33332c"} strokeWidth={1.5} />
        <text x={cx} y={cy + 3} textAnchor="middle" fill={on ? "#111110" : "#696961"} fontSize="8" fontWeight={800} fontFamily="Inter">{on ? "ON" : "OFF"}</text>
      </g>
    );
  }
  if (slug === "push_button") {
    const pressed = st.pressed ?? false;
    return (
      <g>
        <circle cx={cx} cy={cy} r={12} fill={pressed ? "#f43f5e" : "#26261f"} stroke={pressed ? "#fb7185" : "#3d3d36"} strokeWidth={2}
          transform={pressed ? "scale(0.92)" : undefined} style={{ transformOrigin: `${cx}px ${cy}px` }} />
        <text x={cx} y={cy + 28} textAnchor="middle" fill={pressed ? "#fb7185" : "#696961"} fontSize="9" fontWeight={700} fontFamily="Inter">
          {pressed ? "PRESSED" : "CLICK"}
        </text>
      </g>
    );
  }
  if (slug === "switch") {
    return (
      <g>
        <rect x={cx - 12} y={cy - 6} width={24} height={12} rx={6} fill="#1c1c18" stroke="#33332c" strokeWidth={1.5} />
        <circle cx={on ? cx + 6 : cx - 6} cy={cy} r={4.5} fill={on ? "#10b981" : "#64748b"} />
      </g>
    );
  }
  if (slug === "potentiometer") {
    const v = st.value ?? 512;
    const ang = (v / 1023) * 270 - 135;
    return (
      <g>
        <circle cx={cx} cy={cy} r={11} fill="#1c1c18" stroke="#3d3d36" strokeWidth={2} />
        <line x1={cx} y1={cy} x2={cx + 9 * Math.cos((ang * Math.PI) / 180)} y2={cy + 9 * Math.sin((ang * Math.PI) / 180)} stroke="#fbbf24" strokeWidth={2.5} strokeLinecap="round" />
        <text x={cx} y={cy + 26} textAnchor="middle" fill="#fbbf24" fontSize="9" fontWeight={700} fontFamily="JetBrains Mono">{v}</text>
      </g>
    );
  }
  if (slug === "pir") {
    const motion = st.motion ?? false;
    return (
      <g>
        <circle cx={cx} cy={cy} r={11} fill={motion ? "#10b981" : "#1c1c18"} stroke={motion ? "#34d399" : "#33332c"} strokeWidth={2} filter={motion ? "url(#glow)" : undefined} />
        <text x={cx} y={cy + 26} textAnchor="middle" fill={motion ? "#34d399" : "#64748b"} fontSize="9" fontWeight={700} fontFamily="Inter">
          {motion ? "MOTION" : "IDLE"}
        </text>
      </g>
    );
  }
  if (slug === "oled_ssd1306" || slug === "lcd_i2c" || slug === "lcd16x2") {
    return (
      <g>
        <rect x={cx - 34} y={cy - 14} width={68} height={28} rx={3} fill="#0e0e0c" stroke="#33332c" strokeWidth={1.5} />
        <text x={cx} y={cy - 1} textAnchor="middle" fill="#4ade80" fontSize="7.5" fontFamily="JetBrains Mono">{(st.text ?? "CircuitMind").split("\n")[0]}</text>
        <text x={cx} y={cy + 9} textAnchor="middle" fill="#4ade80" fontSize="7.5" fontFamily="JetBrains Mono">{(st.text ?? "").split("\n")[1] ?? ""}</text>
      </g>
    );
  }
  if (slug === "dc_motor" || slug === "fan" || slug === "pump") {
    const speed = st.speed ?? (on ? 100 : 0);
    return (
      <g>
        <circle cx={cx} cy={cy} r={12} fill="#1c1c18" stroke="#33332c" strokeWidth={2} />
        {on && (
          <g stroke={speed > 50 ? "#38bdf8" : "#7dd3fc"} strokeWidth={2.5} opacity={0.9}>
            {[0, 120, 240].map((a) => (
              <line key={a} x1={cx} y1={cy} x2={cx + 11 * Math.cos(((a + (st.step ?? 0) * 2) * Math.PI) / 180)} y2={cy + 11 * Math.sin(((a + (st.step ?? 0) * 2) * Math.PI) / 180)} />
            ))}
          </g>
        )}
        <text x={cx} y={cy + 26} textAnchor="middle" fill={on ? "#38bdf8" : "#64748b"} fontSize="9" fontWeight={700} fontFamily="Inter">
          {on ? (slug === "fan" ? "SPINNING" : "RUNNING") : "STOPPED"}
        </text>
      </g>
    );
  }
  if (slug === "neopixel") {
    return (
      <g>
        <rect x={cx - 30} y={cy - 5} width={60} height={10} rx={4} fill={color} opacity={0.9} filter="url(#glow)" />
      </g>
    );
  }
  if (slug === "dht11" || slug === "dht22") {
    return (
      <text x={cx} y={cy + 4} textAnchor="middle" fill="#4ade80" fontSize="10" fontWeight={700} fontFamily="JetBrains Mono">
        {st.temp?.toFixed(1)}°C {st.humidity?.toFixed(0)}%
      </text>
    );
  }
  if (slug === "hcsr04") {
    return (
      <text x={cx} y={cy + 4} textAnchor="middle" fill="#38bdf8" fontSize="10" fontWeight={700} fontFamily="JetBrains Mono">
        {st.distance?.toFixed(0)} cm
      </text>
    );
  }
  if (slug === "soil_moisture" || slug === "ldr") {
    return (
      <text x={cx} y={cy + 4} textAnchor="middle" fill="#fbbf24" fontSize="10" fontWeight={700} fontFamily="JetBrains Mono">
        {st.text ?? st.value}
      </text>
    );
  }
  return null;
}
