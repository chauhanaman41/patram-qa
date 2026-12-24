import { useState } from "react";
import type { AnswerDTO, CitationDTO } from "../api/client";
import { CitationChip } from "./CitationChip";
import { StatusBadge } from "./StatusBadge";

interface Props {
  answer: AnswerDTO;
  activeCitationId?: string | null;
  onSelectCitation: (c: CitationDTO) => void;
}

export function ClaimList({ answer, activeCitationId, onSelectCitation }: Props) {
  const [traceOpen, setTraceOpen] = useState(false);

  // Exact absent-evidence rendering contract (C16): literal "not found", no chart, no citations, never styled as error.
  if (answer.answer === "not found" && answer.citations.length === 0) {
    return (
      <div role="region" aria-label="Answer" className="not-found-box" data-testid="missing-answer">
        <div style={{ marginBottom: 8 }}>
          <StatusBadge status="not_found" label="not found" />
        </div>
        <div style={{ fontSize: "1.125rem", fontWeight: 600 }}>not found</div>
        <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginTop: 6 }}>
          Abstention gate verified that no selected source contains complete supporting evidence for this constraint.
        </div>
      </div>
    );
  }

  const badgeStatus =
    answer.status === "clarifying"
      ? "warning"
      : answer.status === "unavailable"
        ? "error"
        : "verified";

  return (
    <div role="region" aria-label="Verified answer">
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10, flexWrap: "wrap" }}>
        <StatusBadge status={badgeStatus} />
        {answer.snapshot_id && (
          <span className="mini-badge">snap:{answer.snapshot_id.slice(0, 8)}</span>
        )}
        {answer.view && (
          <span className="mini-badge">view #{answer.view.id}</span>
        )}
      </div>

      <p style={{ fontSize: "1.02rem", fontWeight: 500, margin: "0 0 10px", lineHeight: 1.6 }}>
        {answer.answer}
      </p>

      {answer.localization_notice && (
        <p style={{ fontSize: "0.84rem", color: "var(--status-warning)", margin: "0 0 10px" }}>
          {answer.localization_notice}
        </p>
      )}

      {(answer.claims ?? []).map((cl) => (
        <div key={cl.id} style={{ padding: "8px 0", borderTop: "1px solid var(--border)", fontSize: "0.93rem" }}>
          <span>{cl.text}</span>
          <span style={{ marginLeft: 4 }}>
            {cl.citation_ids.map((cid) => {
              const cit = answer.citations.find((c) => c.id === cid);
              if (!cit) return null;
              const label = cit.folio ? `[p. ${cit.page} · #${cit.folio}]` : `[p. ${cit.page}]`;
              return (
                <CitationChip
                  key={cid}
                  page={cit.page}
                  label={label}
                  active={activeCitationId === cid}
                  onClick={() => onSelectCitation(cit)}
                  title={`${cit.file} · PDF p. ${cit.page} (${cit.role})`}
                />
              );
            })}
          </span>
        </div>
      ))}

      <div className="trace-drawer">
        <button
          type="button"
          className="btn-ghost"
          style={{ padding: "4px 10px", fontSize: "0.78rem" }}
          aria-expanded={traceOpen}
          onClick={() => setTraceOpen((v) => !v)}
        >
          {traceOpen ? "▾ Hide Trace & Formula" : "▸ Trace & Formula"}
        </button>
        {traceOpen && (
          <div style={{ marginTop: 10 }}>
            <pre className="json-view">
              {JSON.stringify(
                {
                  snapshot_id: answer.snapshot_id,
                  status: answer.status ?? "answered",
                  citations_count: answer.citations.length,
                  claims: (answer.claims ?? []).map((c) => ({
                    id: c.id,
                    value: c.value,
                    unit: c.unit,
                    exactness: c.exactness,
                    formula: c.formula,
                  })),
                },
                null,
                2,
              )}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
