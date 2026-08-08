import { create } from "zustand";
import { api } from "./api";
import type {
  BoardDef,
  BomLine,
  BuildStep,
  CircuitComponent,
  CircuitSpec,
  ComponentDef,
  Connection,
  FirmwareResult,
  Project,
  SimData,
  ValidationReport,
} from "./types";

export type Tab = "canvas" | "simulate" | "code" | "bom" | "guide" | "chat";

interface State {
  view: "projects" | "builder";
  openProjectId: number | null;
  projects: Project[];
  loadProjects: () => Promise<void>;
  components: ComponentDef[];
  boards: { id: string; name: string }[];
  project: Project | null;
  board: BoardDef | null;
  boardId: string;
  instances: CircuitComponent[];
  connections: Connection[];
  selectedId: string | null;
  selectedKind: "component" | "connection" | "board" | null;
  validation: ValidationReport | null;
  firmware: FirmwareResult | null;
  bom: BomLine[] | null;
  guide: BuildStep[] | null;
  chat: { role: string; content: string; model: string }[];
  tab: Tab;
  busy: boolean;
  wireMode: boolean;
  pendingPin: { component: string; pin: string; x: number; y: number } | null;

  go: (view: "projects" | "builder") => void;
  loadComponents: () => Promise<void>;
  openProject: (id: number) => Promise<void>;
  createProject: (name: string) => Promise<void>;
  createFromTemplate: (slug: string) => Promise<void>;
  planIdea: (idea: string) => Promise<string>;
  deleteProject: (id: number) => Promise<void>;
  setBoard: (boardId: string) => Promise<void>;
  addComponent: (part: ComponentDef) => void;
  removeComponent: (id: string) => void;
  moveComponent: (id: string, x: number, y: number) => void;
  select: (id: string | null, kind: "component" | "connection" | "board" | null) => void;
  startWire: (component: string, pin: string, x: number, y: number) => void;
  completeWire: (component: string, pin: string) => void;
  cancelWire: () => void;
  removeConnection: (id: string) => void;
  regenerateFirmware: () => Promise<void>;
  loadBom: () => Promise<void>;
  loadGuide: () => Promise<void>;
  sendChat: (text: string) => Promise<string>;
  setTab: (t: Tab) => void;
  scheduleSave: () => void;
  validateNow: () => Promise<ValidationReport | null>;

  // simulation
  sim: SimData | null;
  simRunning: boolean;
  simTime: number;
  simSpeed: number;
  simInputs: Record<string, Record<string, unknown>>;
  simHistory: { t: number; pins: Record<string, { value: string | number; mode: string }> }[];
  simPlayPause: () => void;
  simReset: () => void;
  simSetSpeed: (speed: number) => void;
  simStep: () => Promise<void>;
  simInput: (componentId: string, key: string, value: unknown) => void;
}

let uid = 1;
const nextId = (prefix: string) => `${prefix}${Date.now().toString(36)}${(uid++).toString(36)}`;

let saveTimer: ReturnType<typeof setTimeout> | null = null;
let validateTimer: ReturnType<typeof setTimeout> | null = null;

export const useStore = create<State>((set, get) => {
  const scheduleValidate = () => {
    if (validateTimer) clearTimeout(validateTimer);
    validateTimer = setTimeout(() => get().validateNow(), 700);
  };

  const scheduleSave = () => {
    if (saveTimer) clearTimeout(saveTimer);
    // Snapshot the target project + circuit NOW so a pending save can never
    // leak into another project if the user switches before it fires.
    const s = get();
    const pid = s.project?.id ?? null;
    const circuit: CircuitSpec = { board: s.boardId, components: s.instances, connections: s.connections };
    saveTimer = setTimeout(() => {
      if (pid !== null) api.patchProject(pid, { circuit }).catch(() => undefined);
    }, 600);
  };

  return {
    view: "projects",
    openProjectId: null,
    projects: [],
    loadProjects: async () => {
      set({ projects: await api.projects() });
    },
    components: [],
    boards: [],
    project: null,
    board: null,
    boardId: "arduino_uno",
    instances: [],
    connections: [],
    selectedId: null,
    selectedKind: null,
    validation: null,
    firmware: null,
    bom: null,
    guide: null,
    chat: [],
    tab: "canvas",
    busy: false,
    wireMode: false,
    pendingPin: null,

    // simulation
    sim: null,
    simRunning: false,
    simTime: 0,
    simSpeed: 1,
    simInputs: {},
    simHistory: [],

    go: (view) => set({ view }),

    loadComponents: async () => {
      const [components, boards] = await Promise.all([api.components(), api.boards()]);
      set({ components, boards: boards.map((b) => ({ id: b.id, name: b.name })) });
    },

    openProject: async (id) => {
      // flush any pending debounced work before switching projects
      if (saveTimer) clearTimeout(saveTimer);
      if (validateTimer) clearTimeout(validateTimer);
      set({ busy: true, openProjectId: id });
      try {
        const project = await api.getProject(id);
        const board = await api.board(project.board);
        const firmware = project.firmware?.code ? (project.firmware as FirmwareResult) : null;
        set({
          project,
          board,
          boardId: project.board,
          instances: project.circuit?.components ?? [],
          connections: project.circuit?.connections ?? [],
          firmware,
          selectedId: null,
          selectedKind: null,
          view: "builder",
          tab: "canvas",
          chat: [],
          sim: null,
          simRunning: false,
          simTime: 0,
          simInputs: {},
          simHistory: [],
        });
        await get().validateNow();
        const msgs = await api.messages(id).catch(() => []);
        set({ chat: msgs });
      } finally {
        set({ busy: false });
      }
    },

    createProject: async (name) => {
      const p = await api.createProject({ name });
      await get().openProject(p.id);
    },

    createFromTemplate: async (slug) => {
      const p = await api.createProject({ template: slug });
      await get().openProject(p.id);
    },

    planIdea: async (idea) => {
      set({ busy: true });
      try {
        const plan = await api.plan(idea);
        await get().openProject(plan.project_id);
        return plan.ai;
      } finally {
        set({ busy: false });
      }
    },

    deleteProject: async (id) => {
      await api.deleteProject(id);
      if (get().openProjectId === id) set({ view: "projects", openProjectId: null, project: null });
    },

    setBoard: async (boardId) => {
      const board = await api.board(boardId);
      set({ boardId, board });
      if (get().project) await api.patchProject(get().project!.id, { board: boardId });
      scheduleSave();
    },

    addComponent: (part) => {
      const id = nextId("c");
      const refBase = part.slug === "resistor" ? "R" : part.slug === "led" ? "LED" : part.slug.toUpperCase().slice(0, 4);
      const n = get().instances.length;
      const x = 90 + (n % 6) * 160;
      const y = 340 + Math.floor(n / 6) * 150;
      const inst: CircuitComponent = {
        id,
        part: part.slug,
        ref: `${refBase}${get().instances.length + 1}`,
        canvas: { id, x, y },
      };
      set({ instances: [...get().instances, inst], selectedId: id, selectedKind: "component" });
      scheduleSave();
      scheduleValidate();
    },

    removeComponent: (id) => {
      set({
        instances: get().instances.filter((i) => i.id !== id),
        connections: get().connections.filter((c) => c.from.component !== id && c.to.component !== id),
        selectedId: get().selectedId === id ? null : get().selectedId,
        selectedKind: get().selectedId === id ? null : get().selectedKind,
      });
      scheduleSave();
      scheduleValidate();
    },

    moveComponent: (id, x, y) => {
      set({
        instances: get().instances.map((i) => (i.id === id ? { ...i, canvas: { ...i.canvas, x, y } } : i)),
      });
      scheduleSave();
    },

    select: (id, kind) => set({ selectedId: id, selectedKind: kind }),

    startWire: (component, pin, x, y) => set({ wireMode: true, pendingPin: { component, pin, x, y } }),

    completeWire: (component, pin) => {
      const p = get().pendingPin;
      if (!p) return;
      set({ wireMode: false, pendingPin: null });
      if (p.component === component && p.pin === pin) return;
      const conn: Connection = {
        id: nextId("w"),
        from: { component: p.component, pin: p.pin },
        to: { component, pin },
      };
      set({ connections: [...get().connections, conn] });
      scheduleSave();
      scheduleValidate();
    },

    cancelWire: () => set({ wireMode: false, pendingPin: null }),

    removeConnection: (id) => {
      set({ connections: get().connections.filter((c) => c.id !== id) });
      scheduleSave();
      scheduleValidate();
    },

    regenerateFirmware: async () => {
      const project = get().project;
      if (!project) return;
      const firmware = await api.firmware(project.id);
      set({ firmware });
    },

    loadBom: async () => {
      const project = get().project;
      if (!project) return;
      const { items } = await api.bom(project.id);
      set({ bom: items });
    },

    loadGuide: async () => {
      const project = get().project;
      if (!project) return;
      set({ guide: await api.buildGuide(project.id) });
    },

    sendChat: async (text) => {
      const project = get().project;
      if (!project) return "";
      const id = project.id;
      set({ chat: [...get().chat, { role: "user", content: text, model: "you" }] });
      const res = await fetch(`/api/v1/ai/projects/${id}/chat?message=${encodeURIComponent(text)}`, { method: "POST" });
      const data = await res.json();
      set({ chat: [...get().chat, { role: "assistant", content: data.reply, model: data.model }] });
      return data.reply;
    },

    setTab: (t) => set({ tab: t }),

    simPlayPause: () => set((s) => ({ simRunning: !s.simRunning })),

    simReset: () => set({ simTime: 0, sim: null, simInputs: {}, simHistory: [] }),

    simSetSpeed: (speed) => set({ simSpeed: speed }),

    simStep: async () => {
      const s = get();
      if (!s.project) return;
      // evaporation: watered soil dries back out so the pump restarts. Cap at
      // 700 — comfortably past the 600 dry threshold after the engine's blend
      // pulls the reading toward the natural curve — so the pump always
      // restarts; slider positions above 700 stay put as a stable setpoint.
      const inputs = { ...s.simInputs };
      for (const [cid, kv] of Object.entries(inputs)) {
        if (typeof kv.moisture === "number" && kv.moisture < 700) {
          inputs[cid] = { ...kv, moisture: Math.min(700, kv.moisture + 4 * s.simSpeed) };
        }
      }
      const circuit: CircuitSpec = { board: s.boardId, components: s.instances, connections: s.connections };
      const data = await api.simTick(circuit, s.simTime, inputs);
      const history = [...s.simHistory, { t: data.t, pins: data.pins }].slice(-400);
      set({ sim: data, simTime: s.simTime, simHistory: history, simInputs: inputs });
    },

    simInput: (componentId, key, value) => {
      set((s) => ({
        simInputs: { ...s.simInputs, [componentId]: { ...(s.simInputs[componentId] ?? {}), [key]: value } },
      }));
      get().simStep().catch(() => undefined);
    },

    scheduleSave,
    validateNow: async () => {
      const s = get();
      const circuit: CircuitSpec = { board: s.boardId, components: s.instances, connections: s.connections };
      const report = await api.validate(circuit);
      set({ validation: report });
      return report;
    },
  };
});
