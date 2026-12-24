import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ClaimList } from "../src/components/ClaimList";

describe("ClaimList abstention and citation contract", () => {
  it("renders exact literal 'not found' with no citations or formula controls on absent answers", () => {
    render(<ClaimList answer={{ answer: "not found", citations: [] }} onSelectCitation={() => {}} />);
    const el = screen.getByTestId("missing-answer");
    expect(el.textContent?.trim()).toBe("not found");
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("renders clickable inline citations for supported claims", () => {
    render(
      <ClaimList
        answer={{
          answer: "Punjab revenue was 58 crore.",
          claims: [{ id: "c1", text: "Punjab revenue was 58 crore.", value: "58", citation_ids: ["a1"] }],
          citations: [{ id: "a1", version_id: "v1", file: "Annual.pdf", page: 3, folio: "1", box: [0.1, 0.2, 0.5, 0.3], role: "value", quote: "Punjab 58" }],
        }}
        onSelectCitation={() => {}}
      />,
    );
    expect(screen.getByRole("button", { name: "[1]" })).toBeTruthy();
  });
});
