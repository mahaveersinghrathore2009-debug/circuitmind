export interface PinDef {
  id: string;
  name?: string;
  caps: string[];
  voltage?: number | null;
  direction?: string;
}

export interface ComponentDef {
  id: number;
  slug: string;
  name: string;
  category: string;
  subcategory?: string | null;
  description: string;
  component_type: string;
  pins: PinDef[];
  voltage_min?: number | null;
  voltage_max?: number | null;
  current_ma?: number | null;
  interface: string;
  needs_power: boolean;
  needs_driver: boolean;
  needs_resistor: boolean;
  sim_capable: boolean;
  author: string;
  version: string;
}

export interface BoardPin {
  id: string;
  caps: string[];
  number?: number | string;
  voltage?: number | null;
  x: number;
  y: number;
}

export interface BoardRow {
  label: string;
  pins: BoardPin[];
}

export interface BoardDef {
  id: string;
  name: string;
  voltage: number;
  pwm_pins: string[];
  i2c: { sda: string; scl: string };
  rows: BoardRow[];
}

export interface CanvasPos {
  id: string;
  x: number;
  y: number;
  rotation?: number;
}

export interface CircuitComponent {
  id: string;
  part: string;
  ref: string;
  value?: string | null;
  canvas: CanvasPos;
}

export interface PinRef {
  component: string; // instance id or "board"
  pin: string;
}

export interface Connection {
  id: string;
  from: PinRef;
  to: PinRef;
}

export interface CircuitSpec {
  board: string;
  components: CircuitComponent[];
  connections: Connection[];
}

export interface ValidationIssue {
  code: string;
  severity: "error" | "warning" | "info";
  message: string;
  fix: string;
  where: string;
}

export interface ValidationReport {
  valid: boolean;
  score: number;
  issues: ValidationIssue[];
  summary: string;
}

export interface FirmwareResult {
  language: string;
  code: string;
  mapping: Record<string, string>;
  sync_hash: string;
  out_of_date: boolean;
}

export interface Project {
  id: number;
  name: string;
  description: string;
  board: string;
  circuit: { components: CircuitComponent[]; connections: Connection[] };
  firmware: FirmwareResult & Record<string, unknown>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface TemplateInfo {
  slug: string;
  name: string;
  board: string;
  explanation: string;
}

export interface PlanResult {
  project_id: number;
  board: string;
  name: string;
  explanation: string;
  components: CircuitComponent[];
  connections: Connection[];
  validation: ValidationReport;
  ai: string;
}

export interface ExplainResult {
  what: string;
  why: string;
  how: string;
  if_removed: string;
  mistakes: string;
  ai: string;
}

export interface BomLine {
  part: string;
  name: string;
  category: string;
  qty: number;
  required: boolean;
  notes: string;
}

export interface BuildStep {
  step: number;
  text: string;
  from_ref: string;
  from_pin: string;
  to_ref: string;
  to_pin: string;
}

export interface SimComponentState {
  id: string;
  ref: string;
  part: string;
  name: string;
  on: boolean;
  angle?: number;
  brightness?: number;
  color?: string;
  pressed?: boolean;
  value?: number;
  distance?: number;
  temp?: number;
  humidity?: number;
  motion?: boolean;
  text?: string;
  speed?: number;
  frequency?: number;
  step?: number;
}

export interface SimPinState {
  value: string | number;
  mode: string;
}

export interface SimData {
  t: number;
  components: SimComponentState[];
  pins: Record<string, SimPinState>;
}
