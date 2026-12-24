import { useState } from "react";
import type { AnswerDTO, CitationDTO } from "../api/client";

interface Props {
  answer: AnswerDTO;
  onSelectCitation: (c: CitationDTO) => void;
}

export function ClaimList({ answer, onSelectCitation }: Props) {
  const [showFormula, setShowFormula] = useState(false);

  // Exact absent-evidence rendering contract (C16): literal "not found", no chart, no citations.
  if (answer.answer === "not found" && answer.citations.length === 0) {
    return (
      <div role="region" aria-label="Answer" className="missing-answer" data-testid="missing-answer">
        not found
      </div>
    );
  }

  return (
    <div role="region" aria-label="Verified answer">
      <p style={{ fontSize: "1.125rem", fontWeight: 600 }}>{answer.answer}</p>
      {answer.localization_notice && (
        <p style={{ fontSize: "0.9rem", color: "#475569" }}>{answer.localization_notice}</p>
      )}
      <div style={{ marginTop: 10 }}>
        {(answer.claims ?? []).map((cl) => (
          <div key={cl.id} style={{ padding: "8px 0", borderBottom: "1px solid #e2e8f0" }}>
            <span>{cl.text}</span>
            {cl.citation_ids.map((cid) => {
              const idx = answer.citations.findIndex((c) => c.id === cid);
              const cit = answer.citations[idx];
              if (!cit) return null;
              return (
                <button
                  key={cid}
                  type="button"
                  className="cite-chip"
                  onClick={() => onSelectCitation(cit)}
                  title={`${cit.file} · PDF p. ${cit.page}`}
                >
                  [{idx + 1}]
                </button>
              );
            })}
            {showFormula && cl.formula && (
              <div className="tabular" style={{ fontSize: "0.85rem", color: "#475569", marginTop: 4 }}>
                Formula: <code>{cl.formula.op}({JSON.stringify(cl.formula.args)})</code>
              </div>
            )}
          </div>
        ))}
      </div>
      <button type="button" className="btn-secondary" style={{ marginTop: 10 }} onClick={() => setShowFormula((v) => !v)}>
        {showFormula ? "Hide formula details" : "Show formula details"}
      </button>
    </div>
  );
}
