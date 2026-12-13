"""Explicit wrappers around Gentoo's Manifest and pkgcheck commands."""
from __future__ import annotations

from pathlib import Path
import re
import shutil


_REPO_NAME = re.compile(r"^[A-Za-z0-9_.+-]+$")


def manifest_argv(ebuild_path: str | Path, executable: str | None = None) -> list[str]:
    target = Path(ebuild_path).expanduser().resolve()
    if target.suffix != ".ebuild":
        raise ValueError("the target must be an .ebuild file")
    if not target.is_file():
        raise FileNotFoundError(f"ebuild file does not exist: {target}")
    command = executable or shutil.which("ebuild")
    if not command:
        raise FileNotFoundError("the ebuild command was not found in PATH")
    return [command, str(target), "manifest"]


def pkgcheck_argv(
    repo: str,
    targets: list[str] | None = None,
    executable: str | None = None,
) -> list[str]:
    repo = repo.strip()
    if not _REPO_NAME.fullmatch(repo):
        raise ValueError("repo must be a configured Portage repository name")
    command = executable or shutil.which("pkgcheck")
    if not command:
        raise FileNotFoundError("pkgcheck was not found in PATH")

    normalized_targets = []
    for target in targets or []:
        target = target.strip()
        if not target or target.startswith("-") or any(char.isspace() for char in target):
            raise ValueError(f"invalid pkgcheck target: {target}")
        normalized_targets.append(target)
    return [command, "scan", "--repo", repo, *normalized_targets]
