"""Typed graph edge validation and acyclic derivation checks."""

from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from patram_qa.contracts.evidence import Edge, EdgeRelation


def validate_acyclic_derivations(edges: list[Edge]) -> tuple[bool, list[str]]:
    """Verify derived_from and follows graphs are acyclic."""
    for rel in (EdgeRelation.DERIVED_FROM, EdgeRelation.FOLLOWS):
        adj: dict[UUID, list[UUID]] = defaultdict(list)
        nodes: set[UUID] = set()
        for e in edges:
            if e.relation == rel:
                adj[e.from_id].append(e.to_id)
                nodes.add(e.from_id)
                nodes.add(e.to_id)

        state: dict[UUID, int] = {}  # 0=unvisited, 1=visiting, 2=done

        def _dfs(u: UUID, _adj: dict[UUID, list[UUID]] = adj, _state: dict[UUID, int] = state) -> bool:
            _state[u] = 1
            for v in _adj.get(u, []):
                sv = _state.get(v, 0)
                if sv == 1:
                    return False
                if sv == 0 and not _dfs(v, _adj, _state):
                    return False
            _state[u] = 2
            return True

        for n in nodes:
            if state.get(n, 0) == 0 and not _dfs(n):
                return False, [f"cycle_detected:{rel.value}:{n}"]
    return True, []


def validate_edges(edges: list[Edge], known_ids: set[UUID]) -> list[str]:
    errors: list[str] = []
    for e in edges:
        if e.from_id not in known_ids:
            errors.append(f"missing_from:{e.from_id}")
        if e.to_id not in known_ids:
            errors.append(f"missing_to:{e.to_id}")
    ok, cycle_errs = validate_acyclic_derivations(edges)
    if not ok:
        errors.extend(cycle_errs)
    return errors
