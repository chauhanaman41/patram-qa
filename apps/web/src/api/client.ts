export interface CitationDTO {
  id: string;
  version_id: string;
  file: string;
  page: number;
  folio?: string | null;
  box: [number, number, number, number];
  role: string;
  quote: string;
}

export interface ClaimDTO {
  id: string;
  text: string;
  value?: string;
  unit?: string;
  citation_ids: string[];
  formula?: { op: string; args: unknown[]; operand_ids?: string[] };
}

export interface AnswerDTO {
  status?: string;
  answer: string;
  snapshot_id?: string;
  dataset_id?: string;
  claims?: ClaimDTO[];
  citations: CitationDTO[];
  view?: { id: number; revision: number; dataset_id: string; mark_ids: string[]; reason?: string };
  localization_notice?: string;
  warnings?: string[];
}

export interface CollectionDTO {
  id: string;
  name: string;
  locale: string;
  active_snapshot_id?: string | null;
}

export interface ViewDescriptorDTO {
  id: number;
  name: string;
  family: string;
  renderer: string;
  eligible: boolean;
  missing_fields: string[];
  score: number;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
    throw new Error(err?.error?.message ?? `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}
