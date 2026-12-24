import type { RenderInput } from "../types.js";

const BOUNDARY_UNAVAILABLE =
  "View unavailable: official authoritative boundary asset is not bundled.";
const PLACEHOLDER_UNAVAILABLE =
  "View unavailable: placeholder geo renderer disabled pending real geometry implementation.";

export function renderChoropleth(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderProportionalSymbol(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderPointMap(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderHeatMap(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderFlowMap(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderHexbinMap(_input: RenderInput): Element {
  throw new Error(BOUNDARY_UNAVAILABLE);
}

export function renderCartogram(_input: RenderInput): Element {
  throw new Error(PLACEHOLDER_UNAVAILABLE);
}

export function renderIsopleth(_input: RenderInput): Element {
  throw new Error(PLACEHOLDER_UNAVAILABLE);
}
