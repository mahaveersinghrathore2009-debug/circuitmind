import type {
  BoardDef,
  BomLine,
  BuildStep,
  CircuitSpec,
  ComponentDef,
  ExplainResult,
  FirmwareResult,
  PlanResult,
  Project,
  SimData,
  TemplateInfo,
  ValidationReport,
} from "./types";

const BASE = "/api/v1";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`${res.status} ${text.slice(0, 200)}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  // projects
  projects: () => req<Project[]>("/projects"),
  createProject: (body: { name?: string; board?: string; template?: string }) =>
    req<Project>("/projects", { method: "POST", body: JSON.stringify(body) }),
  getProject: (id: number) => req<Project>(`/projects/${id}`),
  patchProject: (id: number, patch: Record<string, unknown>) =>
    req<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteProject: (id: number) => req<void>(`/projects/${id}`, { method: "DELETE" }),
  validateProject: (id: number) => req<ValidationReport>(`/projects/${id}/validate`, { method: "POST" }),
  firmware: (id: number) => req<FirmwareResult>(`/projects/${id}/firmware`, { method: "POST" }),
  bom: (id: number) => req<{ items: BomLine[]; total: number }>(`/projects/${id}/bom`),
  buildGuide: (id: number) => req<BuildStep[]>(`/projects/${id}/build-guide`),
  messages: (id: number) =>
    req<{ role: string; content: string; model: string }[]>(`/projects/${id}/messages`),
  templates: () => req<TemplateInfo[]>("/projects/templates"),

  // components
  components: () => req<ComponentDef[]>("/components"),
  categories: () => req<string[]>("/components/categories"),

  // boards
  boards: () => req<BoardDef[]>("/boards"),
  board: (id: string) => req<BoardDef>(`/boards/${id}`),

  // circuits
  validate: (spec: CircuitSpec) =>
    req<ValidationReport>("/circuits/validate", { method: "POST", body: JSON.stringify(spec) }),
  applyAction: (circuit: CircuitSpec, action: Record<string, unknown>) =>
    req<{ circuit: CircuitSpec; validation: ValidationReport; error: string | null }>(
      "/circuits/actions",
      { method: "POST", body: JSON.stringify({ circuit, action }) },
    ),

  // simulation
  simTick: (circuit: CircuitSpec, t: number, inputs: Record<string, Record<string, unknown>>) =>
    req<SimData>("/simulations/tick", {
      method: "POST",
      body: JSON.stringify({ circuit, t, inputs }),
    }),

  // AI
  plan: (idea: string, project_name?: string) =>
    req<PlanResult>("/ai/plan", { method: "POST", body: JSON.stringify({ idea, project_name }) }),
  explain: (topic: string) =>
    req<ExplainResult>("/ai/explain", { method: "POST", body: JSON.stringify({ topic }) }),
  aiStatus: () => req<{ provider: string; model?: string | null; available: boolean }>("/ai/status"),
};
