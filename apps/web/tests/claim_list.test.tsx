import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ClaimList } from "../src/components/ClaimList";
import { AboutPage } from "../src/pages/AboutPage";
import { DocsPage } from "../src/pages/DocsPage";
import { EvalPage } from "../src/pages/EvalPage";
import { GetStartedPage } from "../src/pages/GetStartedPage";
import { LandingPage } from "../src/pages/LandingPage";

afterEach(cleanup);

describe("PATRAM QA frontend contracts & Recall-parity pages", () => {
  it("renders exact literal 'not found' neutrally with no citations on absent answers", () => {
    render(<ClaimList answer={{ answer: "not found", citations: [] }} onSelectCitation={() => {}} />);
    const el = screen.getByTestId("missing-answer");
    expect(el.textContent).toBe("not found");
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

  it("routes LandingPage Get Started buttons to /get-started, runs sandbox, and morphs EXTRACT card", () => {
    const nav = vi.fn();
    render(<LandingPage onNavigate={nav} />);
    const ctas = screen.getAllByText(/Get Started/i);
    expect(ctas.length).toBeGreaterThanOrEqual(2);
    fireEvent.click(ctas[0]);
    expect(nav).toHaveBeenCalledWith("/get-started");
    fireEvent.click(screen.getByRole("button", { name: /Absent Near-Miss/i }));
    const region = screen.getByRole("region", { name: /Pre-recorded query result/i });
    expect(within(region).getByText('{"answer":"not found","citations":[]}')).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "EXTRACT" }));
    expect(screen.getByText(/Verified Extraction/i)).toBeTruthy();
    expect(screen.getByRole("button", { name: /View Original/i })).toBeTruthy();
  });

  it("renders GetStartedPage with 5 steps and Back to Main Page navigation", () => {
    const nav = vi.fn();
    render(<GetStartedPage theme="dark" onToggleTheme={() => {}} onNavigate={nav} />);
    expect(screen.getByText(/Step 01/i)).toBeTruthy();
    expect(screen.getByText(/Step 05/i)).toBeTruthy();
    fireEvent.click(screen.getByText(/Back to Main Page/i));
    expect(nav).toHaveBeenCalledWith("/");
  });

  it("renders AboutPage, DocsPage, and EvalPage cleanly without API calls", () => {
    render(<AboutPage onNavigate={() => {}} />);
    expect(screen.getByText(/Why we built PATRAM QA/i)).toBeTruthy();
    cleanup();
    render(<DocsPage theme="dark" onToggleTheme={() => {}} onNavigate={() => {}} />);
    expect(screen.getByText(/Statically bundled from repository docs/i)).toBeTruthy();
    cleanup();
    render(<EvalPage theme="dark" onToggleTheme={() => {}} onNavigate={() => {}} />);
    expect(screen.getByText(/Bundled Static Snapshot/i)).toBeTruthy();
    expect(screen.getAllByText(/39\.30%/).length).toBeGreaterThanOrEqual(1);
  });
});

it("never substitutes a saved Punjab lookup for an unrelated question", () => {
  render(<LandingPage onNavigate={vi.fn()} />);
  const input = screen.getByRole("textbox", { name: /Ask a pre-recorded query/i });
  fireEvent.change(input, {target: { value: "How many exports were there in 2024?" }});
  fireEvent.click(screen.getByRole("button", {name: /Run pre-recorded demo/i}));
  expect(screen.getByText(/No recording matches/i)).toBeTruthy();
  expect(screen.queryByRole("region", {name: /Pre-recorded query result/i})).toBeNull();
});
