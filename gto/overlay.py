"""Structural checks for a local Gentoo overlay."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .i18n import t


@dataclass
class Finding:
    level: str
    path: str
    message: str


def check_overlay(root: str | Path, lang: str = "en") -> list[Finding]:
    base = Path(root).expanduser()
    findings: list[Finding] = []
    if not base.exists() or not base.is_dir():
        return [Finding("error", str(base), t("overlay_path_invalid", lang))]

    layout = base / "metadata/layout.conf"
    repo_name_file = base / "profiles/repo_name"
    if not layout.is_file():
        findings.append(Finding("warning", "metadata/layout.conf", t("missing_layout", lang)))
    if not repo_name_file.is_file():
        findings.append(Finding("error", "profiles/repo_name", t("missing_repo_name", lang)))

    if repo_name_file.is_file():
        repo_name = repo_name_file.read_text(encoding="utf-8", errors="replace").strip()
        if not repo_name or not re.fullmatch(r"[A-Za-z0-9_.+-]+", repo_name):
            findings.append(Finding("error", "profiles/repo_name", t("invalid_repo_name", lang)))

    metadata_xml = base / "metadata.xml"
    if metadata_xml.is_file():
        try:
            ET.parse(metadata_xml)
        except ET.ParseError as exc:
            findings.append(Finding("error", "metadata.xml", t("invalid_xml", lang, reason=exc)))

    ebuilds = list(base.glob("*/*/*.ebuild"))
    for ebuild in ebuilds:
        rel = ebuild.relative_to(base)
        if rel.parts[1] != ebuild.parent.name:
            findings.append(Finding("error", str(rel), t("ebuild_layout", lang)))
        try:
            head = ebuild.read_text(encoding="utf-8", errors="replace")[:8192]
        except OSError as exc:
            findings.append(Finding("error", str(rel), t("cannot_read_ebuild", lang, reason=exc)))
            continue
        if not re.search(r"^EAPI\s*=", head, re.M):
            findings.append(Finding("warning", str(rel), t("missing_eapi", lang)))
        if not (ebuild.parent / "Manifest").is_file():
            findings.append(Finding("warning", str(rel.parent / "Manifest"), t("missing_manifest", lang)))

    if not ebuilds:
        findings.append(Finding("info", ".", t("no_ebuilds", lang)))
    return findings


def findings_as_dict(findings: list[Finding]) -> list[dict]:
    return [asdict(item) for item in findings]
