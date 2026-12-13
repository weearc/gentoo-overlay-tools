"""Minimal package metadata inferred from explicit upstream URLs."""
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, indent, tostring
import re


def remote_id(url: str) -> tuple[str, str] | None:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() != "github.com":
        return None
    parts = parsed.path.strip("/").split("/")
    if len(parts) != 2:
        return None
    owner, name = parts
    name = name.removesuffix(".git")
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in (".", "..") for part in (owner, name)):
        return None
    return "github", f"{owner}/{name}"


def render_metadata(spec: dict) -> str:
    root = Element("pkgmetadata")
    upstream_id = remote_id(spec.get("egit_repo_uri", "") or "") or remote_id(spec.get("homepage", "") or "")
    if upstream_id:
        kind, value = upstream_id
        SubElement(SubElement(root, "upstream"), "remote-id", {"type": kind}).text = value
    indent(root, space="\t")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE pkgmetadata SYSTEM "https://www.gentoo.org/dtd/metadata.dtd">\n' + tostring(root, encoding="unicode") + "\n"
