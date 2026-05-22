"""conftest.py — FakeClient fixture for offline bigowiz tests.

Mirrors the ai-platform-grants skill template, specialised to bigowiz's
``MyClient`` + ``Analyzer`` pair.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from bigowiz.analyzer import Analyzer
from bigowiz.client import ClientConfig, MyClient


class FakeClient(MyClient):
    """In-memory client returning canned responses; subclass keeps isinstance happy."""

    def __init__(self, responder: Callable[[list[dict[str, str]]], str]):
        self.config = ClientConfig(
            api_key="test",
            base_url="http://test",
            model="fake",
            temperature=0.0,
            seed=42,
        )
        self._responder = responder

    def chat(self, messages: list[dict[str, str]], **overrides: object) -> str:  # type: ignore[override]
        return self._responder(messages)


@pytest.fixture
def make_analyzer():
    """Factory fixture: pass a dict (auto-JSON) or a raw string."""

    def _factory(payload: dict | str) -> Analyzer:
        text = payload if isinstance(payload, str) else json.dumps(payload)
        client = FakeClient(responder=lambda _msgs: text)
        return Analyzer(client=client)

    return _factory


@pytest.fixture
def sample_report_payload() -> dict:
    """A canonical ComplexityReport JSON payload for reuse across tests."""

    return {
        "function_name": "linear_search",
        "complexity": {
            "time": "O(n)",
            "space": "O(1)",
            "time_reason": "single pass over the input list",
            "space_reason": "no auxiliary structures allocated",
        },
        "reasoning": [
            {"step": 1, "note": "for-loop iterates over xs once"},
            {"step": 2, "note": "constant work per iteration"},
        ],
        "worst_case_input": "xs = [1, 2, ..., n], target absent",
        "confidence": 0.95,
    }
