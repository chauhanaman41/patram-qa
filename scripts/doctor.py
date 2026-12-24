"""Run environment doctor checks."""

from __future__ import annotations

from patram_qa.runtime.cli import doctor

if __name__ == "__main__":
    doctor(profile="local")
