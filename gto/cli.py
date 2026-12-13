"""Command-line interface for GTO."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .doctor import inspect_environment
from .overlay import check_overlay, findings_as_dict
from .plan import load_plan, parse_plan, render_markdown


def _emit(data, fmt: str, output: str | None = None) -> None:
    if fmt == "json":
        rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    elif fmt == "markdown" and isinstance(data, str):
        rendered = data
    else:
        rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if output:
        Path(output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gto", description="Read-only Gentoo maintenance reports.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="summarize saved emerge --pretend output")
    plan.add_argument("input", help="input file, or - for stdin")
    plan.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    plan.add_argument("--output")

    overlay = sub.add_parser("overlay", help="inspect a local overlay")
    overlay_sub = overlay.add_subparsers(dest="overlay_command", required=True)
    check = overlay_sub.add_parser("check", help="run read-only structural checks")
    check.add_argument("path")
    check.add_argument("--format", choices=("text", "json"), default="text")

    doctor = sub.add_parser("doctor", help="inspect common tools and Portage paths")
    doctor.add_argument("--root", default="/", help="filesystem root to inspect (default: /)")
    doctor.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "plan":
        report = parse_plan(load_plan(args.input))
        if args.format == "markdown":
            _emit(render_markdown(report), "markdown", args.output)
        elif args.format == "json":
            _emit(report.to_dict(), "json", args.output)
        else:
            summary = report.summary
            lines = [
                f"Packages: {summary['packages']} (new {summary['new']}, upgrades {summary['upgrades']}, rebuilds {summary['rebuilds']})",
                f"Binary/source: {summary['binary']}/{summary['source']}",
                f"Parsed download size: {summary['download_mib']} MiB",
            ]
            for label, items in (
                ("Masked", report.masked), ("Skipped", report.skipped),
                ("Blockers", report.blockers), ("Unsatisfied", report.unsatisfied),
                ("USE mismatches", report.use_mismatches), ("Notes", report.warnings),
            ):
                if items:
                    lines.append(f"\n{label}:")
                    lines.extend(f"  - {item}" for item in items)
            _emit("\n".join(lines) + "\n", "markdown", args.output)
        return 0 if report.packages else 1

    if args.command == "overlay":
        findings = check_overlay(args.path)
        if args.format == "json":
            _emit(findings_as_dict(findings), "json")
        else:
            for item in findings:
                print(f"{item.level.upper():7} {item.path}: {item.message}")
            print(f"\n{len(findings)} finding(s)")
        return 1 if any(item.level == "error" for item in findings) else 0

    if args.command == "doctor":
        result = inspect_environment(args.root)
        if args.format == "json":
            _emit(result, "json")
        else:
            print(f"Root: {result['root']}")
            print("\nTools:")
            for name, path in result["tools"].items():
                print(f"  {'found ' + path if path else 'missing':30} {name}")
            print("\nPortage paths:")
            for path, exists in result["paths"].items():
                print(f"  {'present' if exists else 'missing':10} {path}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
