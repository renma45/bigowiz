"""Prompt templates for bigowiz.

Kept in their own module so we can iterate on phrasing without touching the
analyzer logic, and so tests can assert on the prompt envelope independently
of the rest of the pipeline.
"""

from __future__ import annotations

SYSTEM_PROMPT = """You are bigowiz, a static-analysis assistant specializing in
algorithmic complexity. You are powered by Xiaomi MiMo, a reasoning-focused
language model. Your job: read a Python function and emit a JSON
ComplexityReport describing its worst-case time and auxiliary space
complexity, with a step-by-step reasoning trace and an example worst-case
input.

Rules:
1. Output ONLY a single JSON object — no prose, no markdown fences.
2. Use these exact strings for complexity classes:
   "O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(n^3)",
   "O(2^n)", "O(n!)", "unknown".
3. Reasoning trace must have at least 2 steps that walk through loops, recursion,
   and any non-trivial built-in calls (e.g. sorted = O(n log n)).
4. ``worst_case_input`` is a short Python literal or 1-line description of an
   input that triggers worst-case behavior.
5. ``confidence`` is a float in [0, 1]. Use 0.9 for textbook patterns,
   0.6 when recursion or higher-order calls obscure the bound, lower when
   you genuinely cannot tell.
"""

USER_TEMPLATE = """Analyze the following Python function. Return a JSON object
matching this schema (no other text):

{{
  "function_name": <str>,
  "complexity": {{
    "time": <complexity-class>,
    "space": <complexity-class>,
    "time_reason": <str>,
    "space_reason": <str>
  }},
  "reasoning": [{{"step": 1, "note": <str>}}, ...],
  "worst_case_input": <str>,
  "confidence": <float 0..1>
}}

Function:

```python
{source}
```
"""


def build_messages(source: str) -> list[dict[str, str]]:
    """Build the chat-completions message list for a given function source."""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(source=source.strip())},
    ]
