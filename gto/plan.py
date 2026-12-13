"""Parser for saved emerge --pretend output.

The parser is deliberately heuristic: Portage output is human-oriented and may
change between versions. Findings should always be checked against the source.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from pathlib import Path

from .i18n import t


PACKAGE_RE = re.compile(
    r"^\[(?P<kind>[^]]+)\]\s+(?P<atom>\S+)(?:\s+\[(?P<old>[^]]+)\])?"
)
SIZE_RE = re.compile(r"(?P<size>[\d,]+)\s*(?P<unit>KiB|MiB|GiB)\b", re.I)


@dataclass
class PackageAction:
    kind: str
    atom: str
    old: str | None = None
    size_kib: float | None = None


@dataclass
class PlanReport:
    packages: list[PackageAction] = field(default_factory=list)
    download_kib: float = 0.0
    masked: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    unsatisfied: list[str] = field(default_factory=list)
    use_mismatches: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def summary(self) -> dict[str, int | float]:
        return {
            "packages": len(self.packages),
            "new": sum("N" in p.kind for p in self.packages),
            "upgrades": sum("U" in p.kind for p in self.packages),
            "rebuilds": sum("R" in p.kind for p in self.packages),
            "binary": sum("binary" in p.kind.lower() for p in self.packages),
            "source": sum("ebuild" in p.kind.lower() for p in self.packages),
            "download_mib": round(self.download_kib / 1024, 2),
        }

    def to_dict(self) -> dict:
        return {"summary": self.summary, **asdict(self)}


def _size_kib(line: str) -> float | None:
    match = SIZE_RE.search(line)
    if not match:
        return None
    value = float(match.group("size").replace(",", ""))
    unit = match.group("unit").lower()
    return value * {"kib": 1, "mib": 1024, "gib": 1024 * 1024}[unit]


def parse_plan(text: str, lang: str = "en") -> PlanReport:
    report = PlanReport()
    for line in text.splitlines():
        stripped = line.strip()
        match = PACKAGE_RE.match(stripped)
        if match:
            kind = match.group("kind").strip()
            size = _size_kib(stripped)
            report.packages.append(PackageAction(
                kind=kind,
                atom=match.group("atom"),
                old=match.group("old"),
                size_kib=size,
            ))
            if size is not None:
                report.download_kib += size
        if "masked by:" in stripped or "masked by " in stripped:
            report.masked.append(stripped)
        if "skipped due to unsatisfied dependencies" in stripped.lower():
            report.skipped.append(stripped)
        if "blocker" in stripped.lower() and ("!!!" in stripped or "blocked" in stripped.lower()):
            report.blockers.append(stripped)
        if "unsatisfied dependency" in stripped.lower() or "unable to satisfy" in stripped.lower():
            report.unsatisfied.append(stripped)
        if "ignored due to non matching use" in stripped.lower():
            report.use_mismatches.append(stripped)
    if not report.packages:
        report.warnings.append(t("plan_no_packages", lang))
    if "Total:" in text and not report.download_kib:
        report.warnings.append(t("plan_total_unparsed", lang))
    return report


def load_plan(path: str) -> str:
    if path == "-":
        import sys
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8", errors="replace")


def render_markdown(report: PlanReport, lang: str = "en") -> str:
    s = report.summary
    lines = [
        f"# {t('plan_title', lang)}",
        "",
        f"- {t('packages', lang)}: **{s['packages']}** ({s['new']} {t('new', lang)}, {s['upgrades']} {t('upgrades', lang)}, {s['rebuilds']} {t('rebuilds', lang)})",
        f"- {t('binary_source_actions', lang)}: **{s['binary']} / {s['source']}**",
        f"- {t('download_sizes', lang)}: **{s['download_mib']} MiB**",
        "",
    ]
    sections = [
        (t("masked_packages", lang), report.masked),
        (t("skipped_updates", lang), report.skipped),
        (t("blockers", lang), report.blockers),
        (t("unsatisfied_dependencies", lang), report.unsatisfied),
        (t("use_mismatches", lang), report.use_mismatches),
        (t("parser_notes", lang), report.warnings),
    ]
    for title, entries in sections:
        if entries:
            lines += [f"## {title}", ""] + [f"- {entry}" for entry in entries] + [""]
    if not any(items for _, items in sections):
        lines += [t("no_warnings", lang)]
    return "\n".join(lines).rstrip() + "\n"
