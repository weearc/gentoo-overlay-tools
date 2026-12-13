"""Command-line interface and guided interactive menu for GTO."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
import shutil

from . import __version__
from .doctor import inspect_environment
from .metadata import render_metadata
from .completion import candidates, shell_script
from .ebuild import create_ebuild
from .i18n import detect_language, t
from .overlay import check_overlay, findings_as_dict
from .plan import load_plan, parse_plan, render_markdown
from .qa import manifest_argv, pkgcheck_argv


ECLASS_CHOICES = (
    "toolchain-funcs", "flag-o-matic", "multilib", "systemd",
    "bash-completion-r1", "desktop", "xdg", "python-r1",
    "python-single-r1", "udev", "linux-info", "pam",
    "optfeature", "unpacker", "tmpfiles", "distutils-r1", "cargo", "go-module", "fish-completion",
)
PHASE_CHOICES = ("src_prepare", "src_configure", "src_compile", "src_install")


def _emit(data, fmt: str, output: str | None = None, lang: str = "en") -> None:
    if fmt == "json":
        rendered = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    elif fmt == "markdown" and isinstance(data, str):
        rendered = data
    else:
        rendered = str(data)
    if output:
        Path(output).write_text(rendered, encoding="utf-8")
        print(t("report_written", lang, path=output))
    else:
        sys.stdout.write(rendered)


def build_parser(lang: str | None = None) -> argparse.ArgumentParser:
    selected_lang = lang or detect_language()
    parser = argparse.ArgumentParser(
        prog="gto",
        description=t("parser_description", selected_lang),
    )
    parser.add_argument("--lang", choices=("en", "zh"), default=selected_lang, help=t("lang_help", selected_lang))
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    plan = sub.add_parser("plan", help=t("plan_help", selected_lang))
    plan.add_argument("input", help=t("plan_input_help", selected_lang))
    plan.add_argument("--format", choices=("text", "markdown", "json"), default="text", help=t("format_help", selected_lang))
    plan.add_argument("--output", help=t("output_help", selected_lang))

    overlay = sub.add_parser("overlay", help=t("overlay_help", selected_lang))
    overlay_sub = overlay.add_subparsers(dest="overlay_command", required=True)
    check = overlay_sub.add_parser("check", help=t("overlay_check_help", selected_lang))
    check.add_argument("path", help=t("overlay_path_help", selected_lang))
    check.add_argument("--format", choices=("text", "json"), default="text", help=t("format_help", selected_lang))

    doctor = sub.add_parser("doctor", help=t("doctor_help", selected_lang))
    doctor.add_argument("--root", default="/", help=t("root_help", selected_lang))
    doctor.add_argument("--format", choices=("text", "json"), default="text", help=t("format_help", selected_lang))

    ebuild = sub.add_parser("ebuild", help=t("ebuild_help", selected_lang))
    ebuild_sub = ebuild.add_subparsers(dest="ebuild_command", required=True)
    create = ebuild_sub.add_parser("create", help=t("ebuild_create_help", selected_lang))
    create.add_argument("--overlay", default=".", help=t("overlay_root_help", selected_lang))
    create.add_argument("--spec", help=t("spec_help", selected_lang))
    create.add_argument("--output", help=t("output_help", selected_lang))
    create.add_argument("--dry-run", action="store_true", help=t("dry_run_help", selected_lang))
    create.add_argument("--force", action="store_true", help=t("force_help", selected_lang))
    create.add_argument("--metadata", action="store_true", help=t("metadata_help", selected_lang))

    manifest = ebuild_sub.add_parser("manifest", help=t("manifest_help", selected_lang))
    manifest.add_argument("path", help=t("manifest_path_help", selected_lang))
    manifest.add_argument("--dry-run", action="store_true", help=t("dry_run_help", selected_lang))

    qa = sub.add_parser("qa", help=t("qa_help", selected_lang))
    qa.add_argument("--repo", required=True, help=t("qa_repo_help", selected_lang))
    qa.add_argument("--target", action="append", default=[], help=t("qa_target_help", selected_lang))
    qa.add_argument("--dry-run", action="store_true", help=t("dry_run_help", selected_lang))

    sub.add_parser("interactive", help=t("interactive_help", selected_lang))
    completion = sub.add_parser("completion", help=t("completion_help", selected_lang))
    completion.add_argument("shell", choices=("fish", "zsh"))
    return parser


def _print_plan(input_path: str, fmt: str, output: str | None, lang: str) -> int:
    report = parse_plan(load_plan(input_path), lang)
    if fmt == "markdown":
        _emit(render_markdown(report, lang), "markdown", output, lang)
    elif fmt == "json":
        _emit(report.to_dict(), "json", output, lang)
    else:
        summary = report.summary
        lines = [
            f"{t('packages', lang)}: {summary['packages']} ({t('new', lang)} {summary['new']}, {t('upgrades', lang)} {summary['upgrades']}, {t('rebuilds', lang)} {summary['rebuilds']})",
            f"{t('binary_source', lang)}: {summary['binary']}/{summary['source']}",
            f"{t('parsed_download_size', lang)}: {summary['download_mib']} MiB",
        ]
        for label, items in (
            (t("masked", lang), report.masked),
            (t("skipped", lang), report.skipped),
            (t("blockers", lang), report.blockers),
            (t("unsatisfied", lang), report.unsatisfied),
            (t("use_mismatches", lang), report.use_mismatches),
            (t("notes", lang), report.warnings),
        ):
            if items:
                lines.append(f"\n{label}:")
                lines.extend(f"  - {item}" for item in items)
        _emit("\n".join(lines) + "\n", "text", output, lang)
    return 0 if report.packages else 1


def _print_overlay(path: str, fmt: str, lang: str) -> int:
    findings = check_overlay(path, lang)
    if fmt == "json":
        _emit(findings_as_dict(findings), "json", lang=lang)
    elif findings:
        for item in findings:
            print(f"{item.level.upper():7} {item.path}: {item.message}")
        print(f"\n{len(findings)} {t('findings', lang)}")
    else:
        print(t("no_findings", lang))
    return 1 if any(item.level == "error" for item in findings) else 0


def _print_doctor(root: str, fmt: str, lang: str) -> int:
    result = inspect_environment(root)
    if fmt == "json":
        _emit(result, "json", lang=lang)
    else:
        print(f"{t('root', lang)}: {result['root']}")
        print(f"\n{t('tools', lang)}:")
        for name, path in result["tools"].items():
            state = f"{t('found', lang)} {path}" if path else t("missing", lang)
            if not path and name in result["optional_tools"]:
                state += f" ({t('optional', lang)})"
            print(f"  {state:30} {name}")
        print(f"\n{t('portage_paths', lang)}:")
        for path, exists in result["paths"].items():
            print(f"  {t('present', lang) if exists else t('missing', lang):10} {path}")
    return 0


def _ask(key: str, lang: str, default: str | None = None, required: bool = False) -> str:
    while True:
        suffix = f" [{default}]" if default not in (None, "") else ""
        value = input(f"{t(key, lang)}{suffix}: ").strip()
        if not value and default is not None:
            value = default
        if required and not value:
            print(t("required", lang))
            continue
        return value


def _choose(key: str, options: list[tuple[str, str]], lang: str) -> str:
    print(f"\n{t(key, lang)}:")
    for index, (value, label_key) in enumerate(options, 1):
        print(f"  {index}. {t(label_key, lang)}")
    while True:
        choice = input("> ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1][0]
        print(t("invalid_choice", lang))


def _collect_numbered_choices(title_key: str, choices: tuple[str, ...], lang: str) -> list[str]:
    print(f"\n{t(title_key, lang)}")
    for index, value in enumerate(choices, 1):
        print(f"  {index}. {value}")
    while True:
        raw = _ask("selection_numbers", lang)
        if not raw:
            return []
        try:
            indexes = [int(part.strip()) for part in raw.split(",")]
        except ValueError:
            print(t("invalid_choice", lang))
            continue
        if any(index < 1 or index > len(choices) for index in indexes):
            print(t("invalid_choice", lang))
            continue
        return list(dict.fromkeys(choices[index - 1] for index in indexes))


def _collect_iuse(lang: str) -> str:
    print(f"\n{t('iuse_intro', lang)}")
    flags: list[str] = []
    while True:
        name = _ask("prompt_iuse_flag", lang)
        if not name:
            break
        default = _choose("prompt_iuse_default", [
            ("+", "iuse_default_on"),
            ("-", "iuse_default_off"),
            ("", "iuse_default_none"),
        ], lang)
        flags.append(default + name)
    result = " ".join(flags)
    if result:
        print(t("iuse_preview", lang, value=result))
    return result


def _collect_eclasses(lang: str) -> list[str]:
    selected = _collect_numbered_choices("eclass_catalog", ECLASS_CHOICES, lang)
    custom = _ask("prompt_custom_eclasses", lang)
    if custom:
        selected.extend(part.strip() for part in custom.split(",") if part.strip())
    return list(dict.fromkeys(selected))


def _collect_phases(lang: str) -> list[str]:
    return _collect_numbered_choices("phase_catalog", PHASE_CHOICES, lang)


def _collect_dependencies(scope: str, lang: str) -> list[dict | str]:
    print(f"\n{t('dependency_scope_intro', lang, scope=scope)}")
    entries: list[dict | str] = []
    while True:
        atom = _ask("dependency_atom", lang)
        if not atom:
            break
        condition = _choose("dependency_condition", [
            ("always", "dependency_always"),
            ("enabled", "dependency_use_enabled"),
            ("disabled", "dependency_use_disabled"),
        ], lang)
        if condition == "always":
            entries.append(atom)
        else:
            flag = _ask("dependency_use_flag", lang, required=True)
            entries.append({"atom": atom, "use": flag, "when": condition})
    return entries


def _collect_spec(lang: str) -> dict:
    print(f"\n{t('wizard_start', lang)}")
    spec: dict = {}
    spec["category"] = _ask("prompt_category", lang, required=True)
    spec["package"] = _ask("prompt_package", lang, required=True)
    spec["source"] = _choose("prompt_source", [
        ("distfile", "source_tarball"),
        ("git", "source_git"),
    ], lang)
    spec["version"] = _ask("prompt_version", lang, default="9999" if spec["source"] == "git" else "1.0.0", required=True)
    spec["build_system"] = _choose("prompt_build", [
        ("manual", "build_manual"),
        ("cmake", "build_cmake"),
        ("meson", "build_meson"),
        ("python", "build_python"),
    ], lang)
    if spec["build_system"] == "python":
        backend = _choose("python_backend", [(name, name) for name in (
            "setuptools", "hatchling", "flit-core", "poetry-core", "pdm-backend",
            "meson-python", "scikit-build-core", "uv-build")], lang)
        single = _choose("python_impl", [("single", "python_single"), ("multi", "python_multi")], lang)
        compat = _ask("python_compat", lang, default="python3_11 python3_12 python3_13 python3_14", required=True)
        tests = _choose("python_tests", [(name, name) for name in ("none", "unittest", "pytest")], lang)
        directory = _ask("python_test_dir", lang) if tests == "unittest" else ""
        spec["python"] = {"backend": backend, "single_impl": single == "single",
                          "compat": compat.split(), "tests": tests, "test_dir": directory}
    spec["eapi"] = _ask("prompt_eapi", lang, default="8", required=True)
    spec["description"] = _ask("prompt_description", lang, required=True)
    spec["homepage"] = _ask("prompt_homepage", lang, required=True)
    spec["license"] = _ask("prompt_license", lang, required=True)

    if spec["source"] == "distfile":
        spec["src_uri"] = _ask("prompt_src_uri", lang, required=True)
        spec["keywords"] = _ask("prompt_keywords", lang, default="~amd64")
    else:
        spec["egit_repo_uri"] = _ask("prompt_git_uri", lang, required=True)
        spec["egit_branch"] = _ask("prompt_git_branch", lang)
        spec["keywords"] = _ask("prompt_keywords", lang, default="")

    spec["slot"] = _ask("prompt_slot", lang, default="0")
    spec["iuse"] = _collect_iuse(lang)
    spec["required_use"] = _ask("prompt_required_use", lang)
    spec["eclasses"] = _collect_eclasses(lang)
    spec["phases"] = [] if spec["build_system"] == "python" else _collect_phases(lang)
    spec["metadata"] = _ask("prompt_metadata", lang, default="y").lower() in ("y", "yes")
    spec["dependencies"] = {
        scope: _collect_dependencies(scope, lang)
        for scope in ("BDEPEND", "DEPEND", "RDEPEND", "PDEPEND")
    }
    return spec


def _run_ebuild_create(args: argparse.Namespace, lang: str) -> int:
    try:
        if args.spec:
            try:
                spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                print(t("cannot_read_spec", lang, reason=exc), file=sys.stderr)
                return 2
            print(t("spec_loaded", lang, path=args.spec))
        else:
            if not sys.stdin.isatty():
                print(t("wizard_tty", lang), file=sys.stderr)
                return 2
            spec = _collect_spec(lang)

        if getattr(args, "metadata", False):
            spec["metadata"] = True
        target, content = create_ebuild(
            args.overlay,
            spec,
            output=args.output,
            force=args.force,
            dry_run=args.dry_run,
        )
        if args.dry_run:
            print(t("dry_run", lang))
            sys.stdout.write(content)
            if spec.get("metadata"):
                print("\n--- metadata.xml ---")
                sys.stdout.write(render_metadata(spec))
        else:
            print(t("created", lang, path=target))
            if spec.get("metadata"):
                print(t("metadata_preserved", lang, path=target.parent / "metadata.xml"))
            print(t("next_manifest", lang, path=target))
            print(t("next_qa", lang))
        return 0
    except FileExistsError as exc:
        print(t("target_exists", lang, path=exc.filename or exc), file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(t("invalid_spec", lang, reason=exc), file=sys.stderr)
        return 2
    except (EOFError, KeyboardInterrupt):
        print(f"\n{t('wizard_cancelled', lang)}")
        return 130


def _run_manifest(path: str, dry_run: bool, lang: str) -> int:
    try:
        executable = shutil.which("ebuild")
        command = manifest_argv(path, executable=executable or ("ebuild" if dry_run else None))
        if dry_run:
            print(t("manifest_dry_run", lang, command=shlex.join(command)))
            return 0
        print(t("manifest_running", lang, path=path))
        result = subprocess.run(command, check=False)
        if result.returncode == 0:
            print(t("manifest_success", lang))
        else:
            print(t("manifest_exit", lang, code=result.returncode))
        return result.returncode
    except (ValueError, OSError) as exc:
        print(t("command_error", lang, reason=exc), file=sys.stderr)
        return 2


def _run_pkgcheck(repo: str, targets: list[str], dry_run: bool, lang: str) -> int:
    try:
        executable = shutil.which("pkgcheck")
        command = pkgcheck_argv(repo, targets, executable=executable or ("pkgcheck" if dry_run else None))
        if dry_run:
            print(t("qa_dry_run", lang, command=shlex.join(command)))
            return 0
        print(t("qa_running", lang, repo=repo))
        result = subprocess.run(command, check=False)
        print(t("qa_exit", lang, code=result.returncode))
        return result.returncode
    except (ValueError, OSError) as exc:
        print(t("command_error", lang, reason=exc), file=sys.stderr)
        return 2


def _interactive_menu(lang: str) -> int:
    while True:
        print(f"\n=== {t('menu_title', lang)} ===")
        print(f"  1. {t('menu_create', lang)}")
        print(f"  2. {t('menu_manifest', lang)}")
        print(f"  3. {t('menu_qa', lang)}")
        print(f"  4. {t('menu_overlay', lang)}")
        print(f"  5. {t('menu_doctor', lang)}")
        print(f"  6. {t('menu_plan', lang)}")
        print(f"  0. {t('menu_exit', lang)}")
        choice = input(f"\n{t('menu_choose', lang)}: ").strip()
        if choice == "1":
            overlay_path = _ask("menu_overlay_path", lang, default=".")
            args = argparse.Namespace(spec=None, overlay=overlay_path, output=None, dry_run=False, force=False)
            _run_ebuild_create(args, lang)
        elif choice == "2":
            path = _ask("manifest_path_help", lang, required=True)
            _run_manifest(path, False, lang)
        elif choice == "3":
            repo = _ask("qa_repo_help", lang, required=True)
            raw_targets = _ask("prompt_targets", lang)
            targets = [part.strip() for part in raw_targets.split(",") if part.strip()]
            _run_pkgcheck(repo, targets, False, lang)
        elif choice == "4":
            path = _ask("menu_overlay_path", lang, default=".")
            _print_overlay(path, "text", lang)
        elif choice == "5":
            root = _ask("root_help", lang, default="/")
            _print_doctor(root, "text", lang)
        elif choice == "6":
            path = _ask("menu_plan_path", lang, required=True)
            try:
                _print_plan(path, "text", None, lang)
            except OSError as exc:
                print(t("invalid_spec", lang, reason=exc), file=sys.stderr)
        elif choice == "0":
            print(t("goodbye", lang))
            return 0
        else:
            print(t("invalid_choice", lang))


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:2] == ["_complete", "--"]:
        for value in candidates(build_parser("en"), arguments[2:]):
            print(value)
        return 0
    requested_lang = None
    for index, item in enumerate(arguments):
        if item == "--lang" and index + 1 < len(arguments):
            requested_lang = arguments[index + 1]
            break
        if item.startswith("--lang="):
            requested_lang = item.split("=", 1)[1]
            break
    parser = build_parser(requested_lang)
    args = parser.parse_args(arguments)
    lang = args.lang

    if args.command is None or args.command == "interactive":
        if args.command is None and not sys.stdin.isatty():
            parser.print_help()
            return 0
        try:
            return _interactive_menu(lang)
        except (EOFError, KeyboardInterrupt):
            print(f"\n{t('goodbye', lang)}")
            return 130

    if args.command == "completion":
        sys.stdout.write(shell_script(args.shell))
        return 0
    if args.command == "plan":
        return _print_plan(args.input, args.format, args.output, lang)
    if args.command == "overlay":
        return _print_overlay(args.path, args.format, lang)
    if args.command == "doctor":
        return _print_doctor(args.root, args.format, lang)
    if args.command == "ebuild" and args.ebuild_command == "create":
        return _run_ebuild_create(args, lang)
    if args.command == "ebuild" and args.ebuild_command == "manifest":
        return _run_manifest(args.path, args.dry_run, lang)
    if args.command == "qa":
        return _run_pkgcheck(args.repo, args.target, args.dry_run, lang)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
