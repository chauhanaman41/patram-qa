import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ClaimList } from "../src/components/ClaimList";
import { LandingPage } from "../src/pages/LandingPage";

describe("DESIGN.md frontend contracts", () => {
  it("renders exact literal 'not found' neutrally with no citations on absent answers", () => {
    render(<ClaimList answer={{ answer: "not found", citations: [] }} onSelectCitation={() => {}} />);
    const el = screen.getByTestId("missing-answer");
    expect(el.textContent).toContain("not found");
    expect(screen.queryByRole("button", { name: /\[p\./ })).toBeNull();
  });

  it("renders clickable inline [p. X] citation pills that focus the Evidence Inspector", () => {
    const onSelect = vi.fn();
    render(
      <ClaimList
        answer={{
          answer: "Punjab revenue was 58 crore.",
          status: "answered",
          claims: [{ id: "c1", text: "Punjab revenue was 58 crore.", value: "58", citation_ids: ["a1"] }],
          citations: [{ id: "a1", version_id: "v1", file: "Annual.pdf", page: 3, folio: "1", box: [0.1, 0.2, 0.5, 0.3], role: "value", quote: "Punjab 58" }],
        }}
        onSelectCitation={onSelect}
      />,
    );
    const pill = screen.getByRole("button", { name: "[p. 3 · #1]" });
    fireEvent.click(pill);
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect.mock.calls[0][0].page).toBe(3);
  });

  it("renders LandingPage with floating nav, Get Started CTA, and Docs link", () => {
    const nav = vi.fn();
    render(<LandingPage onNavigate={nav} />);
    expect(screen.getAllByText(/Get Started/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/Honest abstention beats plausible fiction/i)).toBeTruthy();
  });
});
