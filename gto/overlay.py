"""Read-only structural checks for a local Gentoo overlay."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET


@dataclass
class Finding:
    level: str
    path: str
    message: str


def check_overlay(root: str | Path) -> list[Finding]:
    base = Path(root).expanduser()
    findings: list[Finding] = []
    if not base.exists() or not base.is_dir():
        return [Finding("error", str(base), "Overlay path does not exist or is not a directory.")]

    layout = base / "metadata/layout.conf"
    repo_name_file = base / "profiles/repo_name"
    if not layout.is_file():
        findings.append(Finding("warning", "metadata/layout.conf", "Missing repository layout configuration."))
    if not repo_name_file.is_file():
        findings.append(Finding("error", "profiles/repo_name", "Missing repository name file."))

    repo_name = ""
    if repo_name_file.is_file():
        repo_name = repo_name_file.read_text(encoding="utf-8", errors="replace").strip()
        if not repo_name or not re.fullmatch(r"[A-Za-z0-9_.+-]+", repo_name):
            findings.append(Finding("error", "profiles/repo_name", "Repository name is empty or contains unsupported characters."))

    metadata_xml = base / "metadata.xml"
    if metadata_xml.is_file():
        try:
            ET.parse(metadata_xml)
        except ET.ParseError as exc:
            findings.append(Finding("error", "metadata.xml", f"Invalid XML: {exc}"))

    ebuilds = list(base.glob("*/*/*.ebuild"))
    for ebuild in ebuilds:
        rel = ebuild.relative_to(base)
        expected_parent = ebuild.parent.name
        if rel.parts[1] != expected_parent:
            findings.append(Finding("error", str(rel), "Ebuild is not in category/package/package-version.ebuild layout."))
        try:
            head = ebuild.read_text(encoding="utf-8", errors="replace")[:8192]
        except OSError as exc:
            findings.append(Finding("error", str(rel), f"Cannot read ebuild: {exc}"))
            continue
        if not re.search(r"^EAPI\s*=", head, re.M):
            findings.append(Finding("warning", str(rel), "No EAPI declaration found in the first 8 KiB."))
        if not (ebuild.parent / "Manifest").is_file():
            findings.append(Finding("warning", str(rel.parent / "Manifest"), "Package directory has no Manifest."))

    if not ebuilds:
        findings.append(Finding("info", ".", "No ebuilds found at the expected category/package depth."))
    return findings


def findings_as_dict(findings: list[Finding]) -> list[dict]:
    return [asdict(item) for item in findings]
