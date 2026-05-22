"""Tests for bigowiz.cli — argument parsing and function extraction."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from bigowiz.cli import _extract_function, main


class TestExtractFunction:
    def test_single_function_no_name_required(self) -> None:
        code = "def only_one(xs):\n    return sorted(xs)\n"
        assert "only_one" in _extract_function(code, None)

    def test_multiple_functions_requires_name(self) -> None:
        code = "def a(): pass\ndef b(): pass\n"
        import click

        with pytest.raises(click.UsageError, match="multiple"):
            _extract_function(code, None)

    def test_named_function_extracted(self) -> None:
        code = "def a():\n    return 1\n\ndef target(xs):\n    return [x*2 for x in xs]\n"
        out = _extract_function(code, "target")
        assert "target" in out
        assert "x*2" in out

    def test_unknown_function_errors(self) -> None:
        code = "def a(): pass\n"
        import click

        with pytest.raises(click.UsageError, match="not found"):
            _extract_function(code, "nope")


class TestCli:
    def test_analyze_json_output(self, tmp_path: Path, sample_report_payload) -> None:
        src = tmp_path / "f.py"
        src.write_text("def linear_search(xs, t):\n    return t in xs\n")

        from bigowiz.analyzer import Analyzer
        from bigowiz.schema import ComplexityReport

        report = ComplexityReport.model_validate(sample_report_payload)

        runner = CliRunner()
        with patch.object(Analyzer, "analyze", return_value=report):
            result = runner.invoke(main, ["analyze", str(src), "--json"])
        assert result.exit_code == 0, result.output
        payload = json.loads(result.output)
        assert payload["function_name"] == "linear_search"
        assert payload["complexity"]["time"] == "O(n)"
