"""Analyzer orchestrator — wires source → prompts → client → schema parse.

Public entrypoint is :class:`Analyzer`. The analyzer is intentionally thin:
build messages, call the client, validate the response against
:class:`bigowiz.schema.ComplexityReport`. Anything cleverer (e.g. AST
preflight, caching, multi-function batching) belongs in dedicated modules so
the contract here stays small and predictable.
"""

from __future__ import annotations

import json
import re
import textwrap
from dataclasses import dataclass

from pydantic import ValidationError

from bigowiz.client import MyClient
from bigowiz.prompts import build_messages
from bigowiz.schema import ComplexityReport


class AnalyzerError(RuntimeError):
    """Raised when the model output cannot be coerced into a ComplexityReport."""


@dataclass
class Analyzer:
    """Wraps a :class:`MyClient` and exposes a single :meth:`analyze` method."""

    client: MyClient

    def analyze(self, source: str) -> ComplexityReport:
        """Run the analyzer on a single Python function.

        ``source`` may include leading indentation (e.g. when a function is
        captured from a notebook cell); we ``dedent`` before sending to the
        model so the prompt size stays minimal.
        """

        if not source or not source.strip():
            raise AnalyzerError("empty source")

        cleaned = textwrap.dedent(source).strip()
        messages = build_messages(cleaned)
        raw = self.client.chat(messages)
        return _parse_report(raw)


def _strip_code_fence(raw: str) -> str:
    """Best-effort recovery if the model ignored the no-fences instruction.

    We look for the first ``{`` and last ``}`` — narrower than a full JSON
    parser, but enough to recover the typical \\`\\`\\`json ... \\`\\`\\` envelope.
    """

    fence_re = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)
    m = fence_re.search(raw)
    if m:
        return m.group(1).strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw[start : end + 1]
    return raw.strip()


def _parse_report(raw: str) -> ComplexityReport:
    cleaned = _strip_code_fence(raw)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise AnalyzerError(f"model did not return valid JSON: {e}") from e
    try:
        return ComplexityReport.model_validate(payload)
    except ValidationError as e:
        raise AnalyzerError(f"model output failed schema validation: {e}") from e
