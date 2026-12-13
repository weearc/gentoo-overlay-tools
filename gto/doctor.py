"""Non-invasive Gentoo environment diagnostics."""
from __future__ import annotations

from pathlib import Path
import shutil


TOOLS = ("emerge", "ebuild", "emaint", "pkgcheck", "pkgdev", "repoman", "git", "snapper", "btrfs", "eselect")


def inspect_environment(root: str = "/") -> dict:
    base = Path(root).expanduser()
    paths = (
        "etc/portage/make.conf",
        "etc/portage/package.use",
        "etc/portage/package.accept_keywords",
        "etc/portage/repos.conf",
        "var/db/repos",
    )
    return {
        "root": str(base),
        "tools": {name: shutil.which(name) for name in TOOLS},
        "paths": {path: (base / path).exists() for path in paths},
    }
