# bigowiz

> Big-O complexity analyzer with reasoning traces — powered by [Xiaomi MiMo](https://huggingface.co/XiaomiMiMo).

[![CI](https://github.com/renma45/bigowiz/actions/workflows/ci.yml/badge.svg)](https://github.com/renma45/bigowiz/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)

`bigowiz` reads a Python function and tells you its **worst-case time and space complexity**, with the **step-by-step reasoning trace** that got it there and a **worst-case input** that triggers the bound. The reasoning trace is what makes this a MiMo project, not just another linter wrapper — pattern-matching tools (ruff, semgrep) flag known anti-patterns, but they can't *explain* why a nested-loop-with-early-return is still O(n²) in the worst case.

## Why MiMo

- **Reasoning model, not a chat model.** MiMo's training emphasises step-by-step math/code reasoning. Big-O analysis is exactly that: walk the loops, count the recursive branches, justify the bound.
- **Visible chain-of-thought.** The output schema includes a `reasoning` array — the model has to show its work, and we surface it in the CLI.
- **Cheap to run.** Each function = one prompt, one JSON response. No agent loop, no tools.

## Install

```bash
pip install -e .
```

Python 3.11+ required.

## Configure

bigowiz speaks the OpenAI-compatible chat API, so any host works:

```bash
export MIMO_API_KEY=...                              # your MiMo Orbit / vLLM / OpenRouter key
export MIMO_BASE_URL=https://api.mimo.xiaomi.com/v1  # default; override for self-hosted
export MIMO_MODEL=XiaomiMiMo/MiMo-7B-RL              # default
```

Local development against vLLM:

```bash
export MIMO_BASE_URL=http://localhost:8000/v1
export MIMO_API_KEY=anything
```

## Usage

```bash
bigowiz analyze tests/corpus/two_sum_quadratic.py
```

Output (Rich panel):

```
╭───────────────────────────── bigowiz ─────────────────────────────╮
│ Function          two_sum_quadratic                              │
│ Time              O(n^2)  — nested for-loops over xs             │
│ Space             O(1)    — only index variables allocated       │
│ Worst-case input  xs of length n, target absent                  │
│ Confidence        92%                                            │
╰───────────────────────────────────────────────────────────────────╯

         Reasoning trace
 ┌───┬─────────────────────────────────────────────────────────┐
 │ # │ Note                                                    │
 ├───┼─────────────────────────────────────────────────────────┤
 │ 1 │ outer for-loop iterates n times                          │
 │ 2 │ inner for-loop iterates up to n-i-1 times                │
 │ 3 │ total work ≈ n*(n-1)/2 = Θ(n²)                           │
 └───┴─────────────────────────────────────────────────────────┘
```

Pipe stdin or use `-`:

```bash
echo 'def f(xs): return sorted(xs)' | bigowiz analyze -
```

JSON output for downstream tooling:

```bash
bigowiz analyze tests/corpus/merge_sort.py --json
```

```json
{
  "function_name": "merge_sort",
  "complexity": {
    "time": "O(n log n)",
    "space": "O(n)",
    "time_reason": "split + merge at each of log n levels does O(n) work",
    "space_reason": "auxiliary arrays at each recursion level"
  },
  "reasoning": [
    {"step": 1, "note": "recursion halves input on each call → log n depth"},
    {"step": 2, "note": "merge is linear in subarray size"},
    {"step": 3, "note": "total = O(n) per level × log n levels"}
  ],
  "worst_case_input": "any xs of length n; bound is tight",
  "confidence": 0.95
}
```

## How it compares

| Tool        | Spots O(n²) | Explains why | Suggests worst-case input | Cross-language |
|-------------|:-----------:|:------------:|:-------------------------:|:--------------:|
| ruff        | ❌ (style)   | n/a          | n/a                       | ❌ Python       |
| pylint      | ❌           | n/a          | n/a                       | ❌ Python       |
| big-O-calculator (PyPI) | ⚠️ benchmarks only | ❌ | ❌                | ❌               |
| **bigowiz** | ✅           | ✅           | ✅                         | 🚧 (Python only today) |

bigowiz is *not* a replacement for empirical profiling. It's a fast static check — useful in code review, in CI on perf-sensitive packages, and as a teaching aid.

## Roadmap

- [ ] `--language go|rust|js` support (parser-agnostic prompt envelope)
- [ ] `bigowiz watch` — daemon that re-analyses changed functions on save
- [ ] Cache by function content-hash to dedupe in CI
- [ ] LSP server: hover tooltip shows complexity for the symbol under cursor
- [ ] Fairness check: compare claimed bound against `cProfile` over the suggested worst-case input
- [ ] Export reports as Markdown for PR descriptions

## Development

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check src tests
pytest -ra
```

The full suite runs offline using a `FakeClient` fixture that returns canned JSON — no API key required for CI.

## License

MIT — see [LICENSE](LICENSE).

## Acknowledgements

- [Xiaomi MiMo](https://huggingface.co/XiaomiMiMo) for the reasoning-tuned base models that make the step-by-step traces possible.
- The open-source Python community for sane defaults: `hatchling`, `click`, `pydantic`, `rich`.
