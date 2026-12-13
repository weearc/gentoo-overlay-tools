"""Read-only completion candidates derived from the CLI parser."""
import argparse
from importlib.resources import files
from pathlib import Path
import subprocess


def shell_script(shell: str) -> str:
    return files("gto").joinpath("completions", {"fish": "gto.fish", "zsh": "_gto"}[shell]).read_text(encoding="utf-8")


def _portageq(*args: str) -> str:
    try:
        return subprocess.run(["portageq", *args], capture_output=True, text=True, timeout=2, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _repos() -> list[str]:
    result = _portageq("get_repos", "/").split()
    if result:
        return result
    names = []
    for path in Path("/var/db/repos").glob("*/profiles/repo_name"):
        try:
            names.append(path.read_text(encoding="utf-8").strip())
        except OSError:
            pass
    return names


def _targets(repo: str) -> list[str]:
    if not repo or repo not in _repos():
        return []
    location = _portageq("get_repo_path", "/", repo)
    if not location:
        return []
    root = Path(location)
    return sorted({f"{p.parent.parent.name}/{p.parent.name}" for p in root.glob("*/*/*.ebuild")})


def candidates(parser: argparse.ArgumentParser, words: list[str]) -> list[str]:
    current = words[-1] if words else ""
    previous = words[:-1]
    pending = None
    repo = ""
    for token in previous:
        if pending is not None:
            if "--repo" in pending.option_strings:
                repo = token
            pending = None
            continue
        if token.startswith("-"):
            name, sep, value = token.partition("=")
            action = parser._option_string_actions.get(name)
            if action and action.nargs != 0:
                if sep:
                    if name == "--repo":
                        repo = value
                else:
                    pending = action
            continue
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction) and token in action.choices:
                parser = action.choices[token]
                break
    prefix = ""
    if pending is None and current.startswith("--") and "=" in current:
        name, _, current = current.partition("=")
        pending = parser._option_string_actions.get(name)
        prefix = name + "="
    values = []
    if pending is not None:
        if pending.choices:
            values = list(pending.choices)
        elif "--repo" in pending.option_strings:
            values = _repos()
        elif "--target" in pending.option_strings:
            values = _targets(repo)
    else:
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction) or not action.option_strings and action.choices:
                values.extend(action.choices)
            if current.startswith("-"):
                values.extend(action.option_strings)
    return sorted({prefix + value for value in values if value.startswith(current)})
