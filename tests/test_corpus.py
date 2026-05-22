"""Tests over the tests/corpus/ snippets — the model's reasoning trace
should at least produce a sane time class for canonical algorithms.

These tests use scripted responses (FakeClient) to keep CI offline; the
corpus snippets serve as fixtures for prompt construction tests, and as a
human-readable inventory of what bigowiz claims to handle.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from bigowiz.prompts import build_messages

CORPUS = Path(__file__).parent / "corpus"


@pytest.mark.parametrize(
    "snippet",
    [
        "linear_search.py",
        "merge_sort.py",
        "fibonacci_naive.py",
        "two_sum_quadratic.py",
        "binary_search.py",
    ],
)
def test_prompt_envelope_includes_function_body(snippet: str) -> None:
    source = (CORPUS / snippet).read_text()
    messages = build_messages(source)
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert "MiMo" in messages[0]["content"]
    assert messages[1]["role"] == "user"
    # The function body must appear verbatim inside the user message
    fn_first_line = next(line for line in source.splitlines() if line.startswith("def "))
    assert fn_first_line in messages[1]["content"]
