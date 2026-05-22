"""Click-based CLI entrypoint.

Usage:

    bigowiz analyze path/to/file.py --function fname
    cat snippet.py | bigowiz analyze -
    bigowiz analyze - <<<'def f(xs): return sorted(xs)'
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import click

from bigowiz.analyzer import Analyzer, AnalyzerError
from bigowiz.client import ClientConfig, MyClient
from bigowiz.reporter import render


@click.group()
@click.version_option(package_name="bigowiz")
def main() -> None:
    """bigowiz — Big-O complexity analyzer powered by Xiaomi MiMo."""


@main.command()
@click.argument("source", type=click.Path(dir_okay=False, allow_dash=True))
@click.option(
    "--function",
    "-f",
    "function_name",
    default=None,
    help="Name of the function to analyze when SOURCE has multiple top-level defs",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Emit raw JSON instead of a Rich panel",
)
def analyze(source: str, function_name: str | None, as_json: bool) -> None:
    """Analyze the function in SOURCE (a path, or '-' for stdin)."""

    code = _read_source(source)
    snippet = _extract_function(code, function_name)
    client = MyClient(ClientConfig.from_env())
    analyzer = Analyzer(client=client)
    try:
        report = analyzer.analyze(snippet)
    except AnalyzerError as e:
        click.echo(f"error: {e}", err=True)
        sys.exit(2)
    if as_json:
        click.echo(report.model_dump_json(indent=2))
    else:
        render(report)


def _read_source(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text()


def _extract_function(code: str, function_name: str | None) -> str:
    """Return the source of the named function, or the whole file if unique."""

    tree = ast.parse(code)
    funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            funcs[node.name] = node
    if not funcs:
        # No top-level defs — feed the whole snippet (could be a lambda or
        # a script we want to analyze as-a-whole).
        return code
    if function_name is None:
        if len(funcs) == 1:
            (only,) = funcs.values()
            return ast.get_source_segment(code, only) or code
        names = ", ".join(sorted(funcs))
        raise click.UsageError(
            f"multiple top-level functions found: {names}. Pass --function/-f."
        )
    if function_name not in funcs:
        raise click.UsageError(
            f"function {function_name!r} not found in source (have: {sorted(funcs)})"
        )
    return ast.get_source_segment(code, funcs[function_name]) or code
