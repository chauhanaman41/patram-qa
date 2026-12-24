"""Rebuild search index verification helper."""

from __future__ import annotations

from patram_qa.runtime.cli import reindex

if __name__ == "__main__":
    print("Use: patram-qa reindex --collection <name> --verify --swap")
    void_ref = reindex
