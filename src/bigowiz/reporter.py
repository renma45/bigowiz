"""Rich-formatted reporter for ComplexityReport.

Kept separate from the analyzer so non-CLI callers (e.g. a future LSP server
or a Jupyter widget) can import the data path without pulling in Rich.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bigowiz.schema import ComplexityClass, ComplexityReport, order_rank


def _color_for(c: ComplexityClass) -> str:
    rank = order_rank(c)
    if rank <= 1:
        return "green"
    if rank <= 3:
        return "yellow"
    if rank <= 5:
        return "red"
    return "bright_red"


def render(report: ComplexityReport, console: Console | None = None) -> None:
    """Pretty-print a ComplexityReport to stdout (or a supplied Console)."""

    console = console or Console()
    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="bold")
    summary.add_column()
    summary.add_row("Function", report.function_name)
    summary.add_row(
        "Time",
        f"[{_color_for(report.complexity.time)}]{report.complexity.time.value}[/]"
        f"  — {report.complexity.time_reason}",
    )
    summary.add_row(
        "Space",
        f"[{_color_for(report.complexity.space)}]{report.complexity.space.value}[/]"
        f"  — {report.complexity.space_reason}",
    )
    summary.add_row("Worst-case input", report.worst_case_input or "(not provided)")
    summary.add_row("Confidence", f"{report.confidence:.0%}")

    console.print(Panel(summary, title="bigowiz", border_style="cyan"))

    if report.reasoning:
        trace = Table(title="Reasoning trace", show_header=True, header_style="bold")
        trace.add_column("#", justify="right", width=3)
        trace.add_column("Note")
        for step in report.reasoning:
            trace.add_row(str(step.step), step.note)
        console.print(trace)
