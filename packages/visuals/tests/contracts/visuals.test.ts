import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { RENDERER_MAP, renderView } from "../../src/index.js";

const FIXTURE_ROOT = resolve(import.meta.dirname, "../../fixtures");
const DISABLED_GEO_IDS = new Set([79, 80, 81, 82, 83, 84, 85, 86]);

describe("100-view visualization engine", () => {
  it("binds all 100 consecutive IDs 1..100 with zero gaps or duplicates", () => {
    const ids = Object.keys(RENDERER_MAP).map(Number).sort((a, b) => a - b);
    expect(ids.length).toBe(100);
    expect(ids[0]).toBe(1);
    expect(ids[99]).toBe(100);
    const uniqueRenderers = new Set(Object.values(RENDERER_MAP).map((e) => e.renderer));
    expect(uniqueRenderers.size).toBe(100);
  });

  for (let id = 1; id <= 100; id += 1) {
    const pad = String(id).padStart(3, "0");
    if (DISABLED_GEO_IDS.has(id)) {
      it(`disables view ${pad} with an explicit unavailability reason`, () => {
        const valid = JSON.parse(readFileSync(resolve(FIXTURE_ROOT, pad, "valid.json"), "utf8"));
        const expected = JSON.parse(readFileSync(resolve(FIXTURE_ROOT, pad, "expected.json"), "utf8"));
        expect(expected.eligible).toBe(false);
        expect(() =>
          renderView({
            viewId: id,
            renderer: valid.renderer,
            rows: valid.rows,
            parameters: valid.parameters,
          }),
        ).toThrow(/View unavailable:/);
      });
      continue;
    }
    it(`renders view ${pad} positive fixture and rejects invalid empty fixture`, () => {
      const valid = JSON.parse(readFileSync(resolve(FIXTURE_ROOT, pad, "valid.json"), "utf8"));
      const invalid = JSON.parse(readFileSync(resolve(FIXTURE_ROOT, pad, "invalid.json"), "utf8"));
      const out = renderView({
        viewId: id,
        renderer: valid.renderer,
        rows: valid.rows,
        parameters: valid.parameters,
      });
      expect(out.renderer).toBe(RENDERER_MAP[id].renderer);
      expect(out.markCount).toBeGreaterThan(0);
      expect(out.companionTable.tagName.toLowerCase()).toBe("table");
      expect(() => renderView({ viewId: id, renderer: valid.renderer, rows: invalid.rows })).toThrow();
    });
  }

  it("enforces exact math oracles on Pivot, Decision Matrix, Pie, Waffle, Progress, and Quadrant", () => {
    const pivot = renderView({ viewId: 2, renderer: "tables.pivot", rows: [{ dept: "A", q: "Q1", value: 2 }, { dept: "A", q: "Q2", value: 3 }, { dept: "B", q: "Q1", value: 4 }] });
    expect(pivot.container.querySelector("[data-grand-total]")?.getAttribute("data-grand-total")).toBe("9");

    const dm = renderView({ viewId: 7, renderer: "tables.decision_matrix", rows: [{ option: "Alpha", scores: { c1: 80, c2: 50 } }], parameters: { weights: { c1: 0.6, c2: 0.4 } } });
    expect(dm.container.querySelector("[data-weighted-total]")?.getAttribute("data-weighted-total")).toBe("68");

    const pie = renderView({ viewId: 33, renderer: "parts.pie", rows: [{ label: "A", value: 1 }, { label: "B", value: 3 }] });
    const degs = [...pie.container.querySelectorAll("path")].map((p) => Number(p.getAttribute("data-degrees")));
    expect(degs[0]).toBeCloseTo(90, 1);
    expect(degs[1]).toBeCloseTo(270, 1);

    const waffle = renderView({ viewId: 38, renderer: "parts.waffle", rows: [{ label: "A", value: 1 }, { label: "B", value: 1 }, { label: "C", value: 1 }] });
    expect(waffle.container.querySelectorAll('[data-waffle-group="A"]').length).toBe(34);
    expect(waffle.container.querySelectorAll('[data-waffle-group="B"]').length).toBe(33);
    expect(waffle.container.querySelectorAll('[data-waffle-group="C"]').length).toBe(33);

    const prog = renderView({ viewId: 97, renderer: "kpi.progress", rows: [{ label: "Done", value: 120, target: 100 }], parameters: { target: 100 } });
    expect(prog.container.textContent).toContain("Overflow: 120%");

    const quad = renderView({ viewId: 100, renderer: "kpi.quadrant", rows: [{ entity: "Border", x: 50, y: 50 }], parameters: { x_cutoff: 50, y_cutoff: 50 } });
    expect(quad.container.querySelector("[data-quadrant]")?.getAttribute("data-quadrant")).toBe("high_high");
  });
});
