export type ViewFamily =
  | "tables"
  | "comparison"
  | "time"
  | "parts"
  | "distribution"
  | "multivariate"
  | "flow"
  | "tree"
  | "geo"
  | "text"
  | "kpi";

export interface VisualRow {
  row_id?: string;
  [key: string]: unknown;
}

export interface RenderInput {
  viewId: number;
  renderer: string;
  title?: string;
  unit?: string;
  rows: VisualRow[];
  parameters?: Record<string, unknown>;
  claimIdsByRow?: Record<string, string[]>;
  width?: number;
  height?: number;
}

export interface RenderOutput {
  viewId: number;
  renderer: string;
  container: Element;
  kind: "svg" | "html";
  markCount: number;
  accessibleSummary: string;
  companionTable: HTMLTableElement;
}

export type ViewRendererFn = (input: RenderInput) => Element;

export interface ViewRegistryItem {
  id: number;
  name: string;
  family: ViewFamily;
  renderer: string;
  restrictedComplex: boolean;
  aliases: string[];
  requiredRoles: string[];
  minRows: number;
  render: ViewRendererFn;
}
