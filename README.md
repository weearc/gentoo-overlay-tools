# Gentoo Overlay Tools (GTO)

[English](README.md) | [简体中文](README.zh-CN.md)

[![CI](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)

[Project website](https://repo.weearc.top/gentoo-overlay-tools/)

**An interactive workbench for Gentoo overlays, ebuild creation, and system maintenance.**

GTO helps Gentoo users understand Portage update plans, create ebuild scaffolds through a guided workflow, and keep personal overlays maintainable. It is designed for people who want control over their own package sources, keywords, USE flags, slots, and update policy.

## Features

- **Ebuild assistant** — create a package ebuild through an interactive CLI wizard or a JSON specification. Choose distfile or live Git sources, select CMake/Meson/manual build handling, and fill in LICENSE, SLOT, KEYWORDS, IUSE, REQUIRED_USE, and dependency fields.
- **Portage plan reports** — turn saved emerge --pretend output into concise text, Markdown, or JSON summaries, including package actions, binary/source builds, download sizes, masks, blockers, skipped updates, and USE mismatches.
- **Overlay checks** — inspect repository metadata, ebuild layout, EAPI declarations, Manifests, and metadata XML.
- **Environment diagnostics** — check common Gentoo tools and important Portage paths without dumping configuration values.
- **English and Simplified Chinese** — switch the CLI language with --lang or GTO_LANG; the website and README are bilingual too.

## Quick start

Python 3.11 or newer is required. GTO has no third-party runtime dependencies.

    git clone https://github.com/weearc/gentoo-overlay-tools.git
    cd gentoo-overlay-tools
    python -m pip install .
    gto --help

Launch the interactive menu:

    gto
    # or
    gto --lang zh interactive

Create an ebuild with the guided wizard:

    gto ebuild create --overlay /var/db/repos/my-overlay

Preview the generated ebuild without writing it:

    gto ebuild create --overlay /var/db/repos/my-overlay --dry-run

For repeatable or scripted generation, use the included JSON example:

    gto ebuild create --overlay /var/db/repos/my-overlay --spec examples/ebuild-spec.json --dry-run

Use --force only when you explicitly intend to replace an existing ebuild.

## Typical workflows

### Create an ebuild

The wizard asks for the category, package name, version, source type, build system, homepage, license, and dependency metadata. USE-related fields are intentionally interactive: add IUSE flags one by one, choose whether each flag is enabled by default, then enter REQUIRED_USE expressions and BDEPEND, DEPEND, and RDEPEND atoms or USE conditionals.

For a live Git ebuild, GTO uses git-r3 and requires version 9999. For distfiles, you provide the SRC_URI; GTO does not guess upstream download URLs or license identifiers.

The generated file is a starting scaffold, not a claim that the package is ready for the tree. Review the source layout, patches, build phases, dependencies, and keyword policy. GTO does not generate a Manifest automatically; after review, run:

    ebuild category/package/package-version.ebuild manifest

### Review an emerge update plan

    emerge --pretend --verbose --tree --with-bdeps=y @world > emerge-plan.txt
    gto plan emerge-plan.txt
    gto plan emerge-plan.txt --format markdown --output update-report.md
    gto plan emerge-plan.txt --format json --output update-report.json

The parser is heuristic because Portage output is human-oriented and may change. Always compare its report with the original emerge output.

### Check an overlay and the local environment

    gto overlay check /var/db/repos/my-overlay
    gto doctor
    gto doctor --format json

## Language

The CLI detects the system locale by default. You can override it per invocation:

    gto --lang en doctor
    gto --lang zh doctor

Or set GTO_LANG=zh in your shell environment. The documentation site provides an English / 简体中文 switch.

## Design and safety

GTO can write an ebuild only when you explicitly run the creator. It does not run emerge, install or remove packages, edit make.conf or package.use, change keyword policy, or silently modify an existing ebuild. Existing files are protected unless --force is supplied.

Ebuild generation is intentionally conservative: required package metadata comes from your answers, not guessed values. Review generated content and run Gentoo's normal QA tools, such as pkgcheck, before relying on an ebuild. A successful structural check is not a guarantee that an ebuild builds or behaves correctly.

## License

MIT. See LICENSE.
