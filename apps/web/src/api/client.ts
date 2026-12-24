export interface CitationDTO {
  id: string;
  version_id: string;
  file: string;
  page: number;
  folio?: string | null;
  box: [number, number, number, number];
  role: string;
  quote: string;
  region_id?: string;
  cell_id?: string;
  point_id?: string;
  static_page_img?: string;
  static_crop_img?: string;
}

export interface ClaimDTO {
  id: string;
  text: string;
  value?: string;
  unit?: string;
  exactness?: string;
  citation_ids: string[];
  formula?: { op: string; args: unknown[]; value?: string; unit?: string; operand_ids?: string[] };
  warnings?: string[];
}

export interface ViewDescriptorDTO {
  id: number;
  name: string;
  family: string;
  renderer: string;
  aliases?: string[];
  intents?: string[];
  required_roles?: string[];
  required_types?: string[];
  min_rows?: number;
  max_rows?: number | null;
  restricted_complex?: boolean;
  eligible: boolean;
  missing_fields: string[];
  score: number;
  reasons?: string[];
  export_formats?: string[];
}

export interface AnswerViewsDTO {
  dataset_id: string | null;
  dataset_digest: string | null;
  rows?: Record<string, unknown>[];
  active_view?: { id: number; revision: number; dataset_id: string; dataset_digest: string; renderer: string } | null;
  descriptors: ViewDescriptorDTO[];
}

export interface AnswerDTO {
  id?: string;
  status?: "answered" | "not_found" | "clarifying" | "unavailable" | string;
  answer: string;
  snapshot_id?: string;
  dataset_id?: string;
  claims?: ClaimDTO[];
  citations: CitationDTO[];
  view?: { id: number; revision: number; dataset_id: string; mark_ids: string[]; reason?: string };
  localization_notice?: string;
  warnings?: string[];
  clarification_choices?: { slot: string; surface: string; options: { id: string; label: string }[] }[];
  reason_code?: string;
}

export interface CollectionDTO {
  id: string;
  name: string;
  locale: string;
  active_snapshot_id?: string | null;
}

export interface VersionDTO {
  id: string;
  filename: string;
  revision_label: string;
  page_count: number;
  status: string;
  source_digest: string;
  failed_pages?: number[];
  error_code?: string | null;
}

export interface HealthReadyDTO {
  status: string;
  storage_backend: string;
  patram_weights_present: boolean;
  reader?: string;
  precision?: string;
  config_hash: string;
}

interface ScanCheck { pages: number; baseline: number; bound: number; passed: number; total: number }
interface ChartScore { correct: number; total: number; relaxed: number }
export interface RunsResponseDTO {
  experiments?: {
    finqa?: NonNullable<RunsResponseDTO["measurements"]>["retrieval"];
    chart?: { scores: Record<"human" | "machine" | "combined", ChartScore> };
    scan_native?: ScanCheck;
    scan_local?: ScanCheck;
    xlit?: { exact: number; total: number };
  };
  measurements: {
    retrieval?: {
      dataset: string;
      sha256: string;
      questions: number;
      pages: number;
      records: number;
      metric: string;
      scores: Record<string, { complete: number; complete_at_5: number; page_at_5: number }>;
      header_vs_row: { delta: number; ci_low: number; ci_high: number; families: number; resamples: number; seed: number };
    };
    training?: {
      status: string;
      precision: string;
      steps: number;
      examples: number;
      base_revision: string;
      losses: number[];
      peak_bytes: number;
    };
    checks?: Record<string, boolean[]>;
    ocr_pages?: number[];
  } | null;
  runs: { id: string; filename: string; summary: Record<string, unknown> }[];
  has_blind_qa_scores: boolean;
  note: string;
}

export interface DocMetaDTO {
  slug: string;
  title: string;
  group: string;
}

export interface DocDetailDTO extends DocMetaDTO {
  content: string;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  const ct = res.headers.get("content-type") ?? "";
  if (!res.ok) {
    const err = ct.includes("application/json")
      ? await res.json().catch(() => ({ error: { message: res.statusText } }))
      : { error: { message: res.statusText } };
    throw new Error(err?.error?.message ?? `HTTP ${res.status}`);
  }
  if (!ct.includes("application/json")) {
    throw new Error("Live Patram API backend is not attached to this origin. Start FastAPI locally or proxy /v1/ to your backend.");
  }
  return (await res.json()) as T;
}
