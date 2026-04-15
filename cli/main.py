#!/usr/bin/env python3
"""
Slop Cleaner CLI — five-phase pipeline: Audit → Analyze → Clean → Verify → Document
"""

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from engines.auditor import Auditor
from engines.analyzer import Analyzer
from engines.cleaner import Cleaner, PatchError
from engines.verifier import Verifier
from engines.documenter import Documenter

console = Console()


def main():
    """Entry point for slop-clean."""
    parser = argparse.ArgumentParser(
        prog="slop-clean",
        description="Automated code cleanup tool — full five-phase pipeline",
    )
    parser.add_argument("target", help="Directory or file to clean")
    parser.add_argument(
        "--output-dir", "--output", dest="output_dir", default="./slop-output",
        help="Where to write reports and JSON artifacts (default: ./slop-output)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show what would change without modifying any files",
    )
    parser.add_argument(
        "--no-verify", action="store_true",
        help="Skip the test-verification step",
    )
    parser.add_argument(
        "--complexity-threshold", "--threshold", dest="complexity_threshold", type=int, default=10,
        help="Cyclomatic complexity above which a function is flagged (default: 10)",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Print per-issue table and patch detail",
    )
    args = parser.parse_args()

    target = Path(args.target).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not target.exists():
        console.print(f"[red]Error:[/red] '{args.target}' does not exist")
        sys.exit(1)

    console.rule("[bold blue]Slop Cleaner[/bold blue]")
    console.print(f"  Target  : [cyan]{target}[/cyan]")
    console.print(f"  Output  : [cyan]{output_dir}[/cyan]")
    if args.dry_run:
        console.print("  Mode    : [yellow]DRY RUN — no files will be modified[/yellow]")
    console.print()

    # ── Phase 1 · Audit ──────────────────────────────────────────────
    with console.status("[bold]Phase 1/5 · Audit…"):
        audit_result = Auditor(complexity_threshold=args.complexity_threshold).scan(target)

    s = audit_result["summary"]
    console.print(
        f"[green]✓[/green] [bold]Audit[/bold]     "
        f"{s['total_files']} files · {s['total_symbols']} symbols · "
        f"{s['total_issues']} issues  "
        f"[dim]({s['unused_imports']} unused imports, {s['high_complexity']} high-complexity)[/dim]"
    )

    if args.verbose:
        _print_issues_table(audit_result, target)

    # ── Phase 2 · Analyze ────────────────────────────────────────────
    with console.status("[bold]Phase 2/5 · Analyze…"):
        Analyzer().analyze(audit_result)

    a = audit_result.get("analysis_summary", {})
    console.print(
        f"[green]✓[/green] [bold]Analyze[/bold]   "
        f"{a.get('total_symbols', 0)} symbols · "
        f"{a.get('dead_code_candidates', 0)} dead-code candidates"
    )

    # Write intermediate JSON artifacts
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(output_dir / "audit-results.json", audit_result)
    _write_json(output_dir / "dep-graph.json", {
        "call_graph": audit_result.get("call_graph", {}),
        "dead_code": audit_result.get("dead_code", []),
        "analysis_summary": audit_result.get("analysis_summary", {}),
    })

    # ── Phase 3 · Clean ──────────────────────────────────────────────
    cleaner = Cleaner()
    with console.status("[bold]Phase 3/5 · Clean…"):
        try:
            clean_result = cleaner.clean(audit_result, dry_run=args.dry_run)
        except PatchError as exc:
            console.print(f"[red]✗ Clean failed:[/red] {exc}")
            sys.exit(1)

    n = len(clean_result["patches"])
    mode = "(dry-run)" if args.dry_run else f"({len(clean_result['modified_files'])} files modified)"
    console.print(f"[green]✓[/green] [bold]Clean[/bold]     {n} patches applied {mode}")

    if args.verbose:
        for p in clean_result["patches"]:
            issue = p["issue"]
            rel = _rel(p["file"], target)
            console.print(f"    [dim]· {rel}:{issue['line']+1} — {issue['message']}[/dim]")

    # ── Phase 4 · Verify ─────────────────────────────────────────────
    verify_passed = True
    verify_result = {"ran": False, "passed": True, "message": "Skipped (--no-verify)", "output": ""}
    if not args.dry_run and not args.no_verify:
        with console.status("[bold]Phase 4/5 · Verify — running tests…"):
            verify_result = Verifier().verify(target)

        if verify_result["passed"]:
            cleaner.commit()
            console.print(f"[green]✓[/green] [bold]Verify[/bold]    {verify_result['message']}")
        else:
            verify_passed = False
            cleaner.rollback()
            console.print(
                f"[red]✗[/red] [bold]Verify[/bold]    {verify_result['message']} "
                f"[red]— changes rolled back[/red]"
            )
    else:
        cleaner.commit()
        console.print(f"[dim]–[/dim] [bold]Verify[/bold]    {verify_result['message']}")

    # ── Phase 5 · Document ───────────────────────────────────────────
    with console.status("[bold]Phase 5/5 · Document…"):
        doc_paths = Documenter().document(
            audit_result, clean_result, verify_result, output_dir, target
        )

    console.print(
        f"[green]✓[/green] [bold]Document[/bold]  "
        f"{len(doc_paths)} files → [cyan]{output_dir}[/cyan]"
    )
    for name in doc_paths:
        console.print(f"    [dim]· {name}[/dim]")

    console.rule()
    if verify_passed:
        console.print("[bold green]Done.[/bold green]")
        return 0
    else:
        console.print("[bold red]Done (with failures — changes were rolled back).[/bold red]")
        return 1


def audit_main():
    """Entry point for slop-audit (phase 1 + 2 only)."""
    parser = argparse.ArgumentParser(
        prog="slop-audit",
        description="Audit phase only — scan for issues without making changes",
    )
    parser.add_argument("target", help="Directory or file to audit")
    parser.add_argument(
        "--output", default="slop-audit.json",
        help="JSON output file (default: slop-audit.json)",
    )
    parser.add_argument(
        "--complexity-threshold", "--threshold", dest="complexity_threshold", type=int, default=10,
        help="Complexity threshold (default: 10)",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Print per-issue table",
    )
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Error: '{args.target}' does not exist", file=sys.stderr)
        sys.exit(1)

    console.print(f"[bold]Auditing[/bold] [cyan]{target}[/cyan]…")

    with console.status("Phase 1/2 · Audit…"):
        audit_result = Auditor(complexity_threshold=args.complexity_threshold).scan(target)

    with console.status("Phase 2/2 · Analyze…"):
        Analyzer().analyze(audit_result)

    out = Path(args.output)
    _write_json(out, audit_result)

    s = audit_result["summary"]
    a = audit_result.get("analysis_summary", {})
    console.print(
        f"[green]✓[/green] {s['total_files']} files · {s['total_symbols']} symbols · "
        f"{s['total_issues']} issues · {a.get('dead_code_candidates', 0)} dead-code → "
        f"[cyan]{out}[/cyan]"
    )

    if args.verbose:
        _print_issues_table(audit_result, target)

    # Exit 1 if any issues found — useful for CI ("did this introduce slop?")
    return 1 if s["total_issues"] > 0 else 0


# ── Helpers ──────────────────────────────────────────────────────────

def _write_json(path: Path, data: dict):
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def _rel(filepath: str, target: Path) -> str:
    try:
        return str(Path(filepath).relative_to(target))
    except ValueError:
        return filepath


def _print_issues_table(audit_result: dict, target: Path):
    issues_found = [
        (fr["file"], issue)
        for fr in audit_result.get("files", [])
        for issue in fr.get("issues", [])
    ]
    if not issues_found:
        console.print("    [dim]No issues found.[/dim]")
        return

    table = Table(title="Issues", show_lines=False)
    table.add_column("File", style="cyan", no_wrap=True)
    table.add_column("Line", justify="right")
    table.add_column("Type")
    table.add_column("Confidence")
    table.add_column("Message")

    for fpath, issue in issues_found:
        rel = _rel(fpath, target)
        line_str = str(issue.get("line", issue.get("score", "—")))
        conf = issue.get("confidence", "")
        conf_style = {"HIGH": "green", "MEDIUM": "yellow", "LOW": "dim"}.get(conf, "")
        table.add_row(rel, line_str, issue["type"], f"[{conf_style}]{conf}[/]", issue["message"])

    console.print(table)


if __name__ == "__main__":
    sys.exit(main())
