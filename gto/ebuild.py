"""Guided ebuild scaffolding with conservative validation."""
from __future__ import annotations

from pathlib import Path
import re


DOLLAR = chr(36)
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+_.-]*$")
_VERSION = re.compile(r"^[0-9][A-Za-z0-9+_.-]*$")
_SLOT = re.compile(r"^[A-Za-z0-9+_.-]+(?:/[A-Za-z0-9+_.-]+)?$")
_ECLASS = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_USE_FLAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+_-]*$")
_DEPENDENCY_SCOPES = ("BDEPEND", "DEPEND", "RDEPEND", "PDEPEND")
_PHASES = ("src_prepare", "src_configure", "src_compile", "src_install")


def _single_line(name: str, value: str, required: bool = False) -> None:
    if required and not value.strip():
        raise ValueError(f"{name} is required")
    if any(char in value for char in ('"', "\n", "\r", "\0")):
        raise ValueError(f"{name} must be a single line and must not contain double quotes")


def _multiline_expression(name: str, value: str) -> str:
    if '"' in value or "\0" in value:
        raise ValueError(f"{name} must not contain double quotes or NUL characters")
    return value.strip()


def _normalize_dependency_entries(scope: str, value):
    if isinstance(value, str):
        return _multiline_expression(scope, value)
    if not isinstance(value, list):
        raise ValueError(f"{scope} dependencies must be a string or a list")

    normalized = []
    for index, item in enumerate(value, 1):
        if isinstance(item, str):
            atom = item.strip()
            use = None
            when = "enabled"
        elif isinstance(item, dict):
            atom = str(item.get("atom", "")).strip()
            use = item.get("use")
            when = str(item.get("when", "enabled")).strip()
            if use is not None:
                use = str(use).strip()
        else:
            raise ValueError(f"{scope} dependency #{index} must be a string or object")

        if not atom:
            raise ValueError(f"{scope} dependency #{index} has an empty atom")
        if any(char.isspace() for char in atom) or '"' in atom or "\0" in atom:
            raise ValueError(f"{scope} dependency #{index} must be one atom without whitespace or quotes")
        if use is None:
            if isinstance(item, dict) and "when" in item:
                raise ValueError(f"{scope} dependency #{index}: when requires a USE flag")
            when = "enabled"
        else:
            if not _USE_FLAG.fullmatch(use):
                raise ValueError(f"{scope} dependency #{index} has an invalid USE flag: {use}")
            if when not in ("enabled", "disabled"):
                raise ValueError(f"{scope} dependency #{index}: when must be enabled or disabled")
        normalized.append({"atom": atom, "use": use, "when": when})
    return normalized


def validate_spec(spec: dict) -> None:
    if not isinstance(spec, dict):
        raise ValueError("the JSON specification must be an object")

    for key in (
        "category", "package", "version", "description", "homepage", "license",
        "slot", "keywords", "src_uri", "egit_repo_uri", "egit_branch", "iuse",
        "required_use",
    ):
        value = spec.get(key, "")
        spec[key] = "" if value is None else str(value).strip()

    spec["eapi"] = str(spec.get("eapi", "8")).strip()
    spec["source"] = str(spec.get("source", "distfile")).strip()
    spec["build_system"] = str(spec.get("build_system", "manual")).strip()
    spec["slot"] = spec["slot"] or "0"

    if not _IDENTIFIER.fullmatch(spec["category"]):
        raise ValueError("category contains invalid characters")
    if not _IDENTIFIER.fullmatch(spec["package"]):
        raise ValueError("package name contains invalid characters")
    if not _VERSION.fullmatch(spec["version"]):
        raise ValueError("version must start with a digit and contain only valid version characters")
    if not spec["eapi"].isdigit():
        raise ValueError("EAPI must be numeric")

    for key in ("description", "homepage", "license", "slot", "keywords", "src_uri", "egit_repo_uri", "egit_branch", "required_use"):
        _single_line(key, spec[key])
    for key in ("description", "homepage", "license"):
        _single_line(key, spec[key], required=True)

    if not _SLOT.fullmatch(spec["slot"]):
        raise ValueError("SLOT has an invalid format")
    if spec["source"] not in ("distfile", "git"):
        raise ValueError("source must be distfile or git")
    if spec["build_system"] not in ("manual", "cmake", "meson"):
        raise ValueError("build_system must be manual, cmake, or meson")

    if spec["source"] == "distfile":
        _single_line("src_uri", spec["src_uri"], required=True)
    else:
        _single_line("egit_repo_uri", spec["egit_repo_uri"], required=True)
        if spec["version"] != "9999":
            raise ValueError("live Git ebuilds must use version 9999")

    for token in spec["iuse"].split():
        flag = token[1:] if token[:1] in ("+", "-") else token
        if not _USE_FLAG.fullmatch(flag):
            raise ValueError(f"invalid IUSE flag: {token}")

    eclasses = spec.get("eclasses", [])
    if isinstance(eclasses, str):
        eclasses = eclasses.split()
    if not isinstance(eclasses, list):
        raise ValueError("eclasses must be a list of names")
    normalized_eclasses = []
    for name in eclasses:
        name = str(name).strip()
        if not _ECLASS.fullmatch(name):
            raise ValueError(f"invalid eclass name: {name}")
        if name not in normalized_eclasses:
            normalized_eclasses.append(name)
    spec["eclasses"] = normalized_eclasses

    phases = spec.get("phases", [])
    if isinstance(phases, str):
        phases = [part.strip() for part in phases.split(",") if part.strip()]
    if not isinstance(phases, list):
        raise ValueError("phases must be a list")
    normalized_phases = []
    for phase in phases:
        phase = str(phase).strip()
        if phase not in _PHASES:
            raise ValueError(f"unsupported phase template: {phase}")
        if phase not in normalized_phases:
            normalized_phases.append(phase)
    spec["phases"] = normalized_phases

    supplied = spec.get("dependencies")
    if supplied is None:
        supplied = {}
    if not isinstance(supplied, dict):
        raise ValueError("dependencies must be an object keyed by BDEPEND, DEPEND, RDEPEND, or PDEPEND")
    normalized_dependencies = {}
    for raw_scope, value in supplied.items():
        scope = str(raw_scope).upper()
        if scope not in _DEPENDENCY_SCOPES:
            raise ValueError(f"unsupported dependency scope: {raw_scope}")
        normalized_dependencies[scope] = _normalize_dependency_entries(scope, value)

    # Preserve the original simple-string JSON fields for backwards compatibility.
    for scope in _DEPENDENCY_SCOPES:
        if scope not in normalized_dependencies:
            legacy_value = spec.get(scope.lower(), "")
            if legacy_value:
                normalized_dependencies[scope] = _normalize_dependency_entries(scope, str(legacy_value))
    spec["dependencies"] = normalized_dependencies


def _render_dependency_scope(scope: str, value, default: str | None = None) -> list[str]:
    if value is None or value == [] or value == "":
        value = default or ""
    if isinstance(value, str):
        if not value.strip():
            return [f'{scope}=""']
        body = [f"    {line}" if line else "" for line in value.strip().splitlines()]
        return [f'{scope}="', *body, '"']

    unconditional = []
    conditional: dict[str, list[str]] = {}
    for entry in value:
        atom = entry["atom"]
        use = entry["use"]
        if use is None:
            unconditional.append(atom)
        else:
            expression = f"{'' if entry['when'] == 'enabled' else '!'}{use}?"
            conditional.setdefault(expression, []).append(atom)

    lines = [f'{scope}="']
    lines.extend(f"    {atom}" for atom in unconditional)
    for expression, atoms in conditional.items():
        lines.append(f"    {expression} (")
        lines.extend(f"        {atom}" for atom in atoms)
        lines.append("    )")
    lines.append('"')
    return lines


def _render_phase(phase: str, build_system: str) -> list[str]:
    delegates = {
        "cmake": {
            "src_configure": "cmake_src_configure",
            "src_compile": "cmake_src_compile",
            "src_install": "cmake_src_install",
        },
        "meson": {
            "src_configure": "meson_src_configure",
            "src_compile": "meson_src_compile",
            "src_install": "meson_src_install",
        },
    }
    lines = [f"{phase}() {{"]
    if phase == "src_prepare":
        lines += ["    default", "    # TODO: Add package-specific patches or preparation steps."]
    elif phase in delegates.get(build_system, {}):
        if phase == "src_configure":
            lines.append("    # TODO: Set package-specific build arguments before configuring.")
        lines.append(f"    {delegates[build_system][phase]}")
        if phase != "src_configure":
            lines.append("    # TODO: Add package-specific handling if needed.")
    else:
        lines.append("    # TODO: Implement this phase for the upstream build system.")
    lines.append("}")
    return lines


def render_ebuild(spec: dict) -> str:
    validate_spec(spec)
    source = spec["source"]
    build_system = spec["build_system"]
    inherits = []
    if source == "git":
        inherits.append("git-r3")
    if build_system in ("cmake", "meson"):
        inherits.append(build_system)
    for eclass in spec["eclasses"]:
        if eclass not in inherits:
            inherits.append(eclass)

    lines = [
        "# Generated by Gentoo Overlay Tools (GTO).",
        "# Review metadata, eclass requirements, dependencies, and phases before committing.",
        f"EAPI={spec['eapi']}",
    ]
    if inherits:
        lines += ["", f"inherit {' '.join(inherits)}"]

    lines += [
        "",
        f'DESCRIPTION="{spec["description"]}"',
        f'HOMEPAGE="{spec["homepage"]}"',
    ]
    if source == "distfile":
        lines.append(f'SRC_URI="{spec["src_uri"]}"')
    else:
        lines.append(f'EGIT_REPO_URI="{spec["egit_repo_uri"]}"')
        if spec["egit_branch"]:
            lines.append(f'EGIT_BRANCH="{spec["egit_branch"]}"')

    lines += [
        f'SLOT="{spec["slot"]}"',
        f'LICENSE="{spec["license"]}"',
        f'KEYWORDS="{spec["keywords"]}"',
    ]
    if spec["iuse"]:
        lines.append(f'IUSE="{spec["iuse"]}"')
    if spec["required_use"]:
        lines.append(f'REQUIRED_USE="{spec["required_use"]}"')

    dependencies = spec["dependencies"]
    for scope in ("BDEPEND", "DEPEND", "RDEPEND"):
        default = f'{DOLLAR}{{DEPEND}}' if scope == "RDEPEND" else None
        lines += _render_dependency_scope(scope, dependencies.get(scope), default)
    if "PDEPEND" in dependencies and dependencies["PDEPEND"] not in ("", []):
        lines += _render_dependency_scope("PDEPEND", dependencies["PDEPEND"])

    for phase in spec["phases"]:
        lines += ["", *_render_phase(phase, build_system)]
    return "\n".join(lines).rstrip() + "\n"


def create_ebuild(
    overlay_root: str | Path,
    spec: dict,
    output: str | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> tuple[Path, str]:
    validate_spec(spec)
    root = Path(overlay_root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"overlay directory does not exist: {root}")

    if output:
        relative = Path(output).expanduser()
    else:
        relative = Path(spec["category"]) / spec["package"] / f'{spec["package"]}-{spec["version"]}.ebuild'

    if relative.is_absolute():
        raise ValueError("output path must be relative to the overlay root")
    target = (root / relative).resolve()
    if not target.is_relative_to(root) or target.suffix != ".ebuild":
        raise ValueError("output path must stay inside the overlay and end in .ebuild")

    content = render_ebuild(spec)
    if dry_run:
        return target, content

    target.parent.mkdir(parents=True, exist_ok=True)
    if force:
        target.write_text(content, encoding="utf-8")
    else:
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    return target, content
