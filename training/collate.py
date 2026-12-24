"""Assistant-only -100 label masking verified against Patram 1.5 chat_template.jinja."""

from __future__ import annotations


def build_assistant_only_labels(
    prompt_ids: list[int], target_ids: list[int], eos_id: int
) -> tuple[list[int], list[int]]:
    """Supervise assistant JSON + EOS only; mask all image/user/prompt tokens with -100."""
    input_ids = list(prompt_ids) + list(target_ids) + [eos_id]
    labels = ([-100] * len(prompt_ids)) + list(target_ids) + [eos_id]
    assert len(input_ids) == len(labels)
    assert all(lbl == -100 for lbl in labels[: len(prompt_ids)])
    assert labels[-1] == eos_id
    return input_ids, labels
