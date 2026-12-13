# Gentoo Overlay Tools

[![CI](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)

**A small, read-only toolkit for understanding Gentoo updates and keeping personal overlays tidy.**

Gentoo gives you a lot of control. It also gives you a lot of terminal output. Gentoo Overlay Tools (GTO) turns some of that output into useful reports and performs lightweight checks on local overlays—without silently changing your system.

> Status: early development. The first release focuses on emerge-plan reports, overlay structure checks, and environment diagnostics.

## What it does

- **Emerge plan reports** — summarize package actions, binary/source builds, download size, slot changes, masked dependencies, skipped updates, and USE mismatches from saved `emerge --pretend` output.
- **Overlay checks** — inspect repository metadata, `profiles/repo_name`, ebuild paths, EAPI declarations, package Manifests, and XML metadata.
- **Environment diagnostics** — show whether common Gentoo maintenance tools are installed and whether key Portage configuration paths exist.

GTO is intentionally conservative: it reads files and command output, but does not run `emerge`, edit Portage configuration, generate Manifests, or modify an overlay.

## Quick start

Requirements: Python 3.11 or newer.

Install from a clone with [pipx](https://pipx.pypa.io/):

```bash
git clone https://github.com/weearc/gentoo-overlay-tools.git
cd gentoo-overlay-tools
pipx install .
```

Or install into the active Python environment:

```bash
python -m pip install .
```

Check that the command is available:

```bash
gto --help
gto doctor
```

## Usage

### 1. Review an emerge update plan

Generate a pretend plan using your normal Portage options, then pass the saved output to GTO:

```bash
emerge --pretend --verbose --tree --with-bdeps=y @world > emerge-plan.txt
gto plan emerge-plan.txt
```

You can also pipe the output directly:

```bash
emerge --pretend --verbose --tree --with-bdeps=y @world | gto plan -
```

Choose a report format:

```bash
gto plan emerge-plan.txt --format markdown --output update-report.md
gto plan emerge-plan.txt --format json --output update-report.json
```

The report highlights signals worth reviewing, including masked dependencies, unsatisfied dependencies, skipped updates, blockers, and binary packages ignored because of USE-flag differences. It does not decide whether a proposed update is safe; always review the original Portage output before proceeding.

### 2. Check a personal overlay

```bash
gto overlay check /var/db/repos/my-overlay
```

The checker looks for common repository-structure problems:

- missing `metadata/layout.conf` or `profiles/repo_name`;
- inconsistent repository names;
- invalid repository-level XML metadata;
- ebuilds outside the expected `category/package/package-version.ebuild` layout;
- ebuilds without an explicit `EAPI=` declaration;
- package directories without a `Manifest`.

This is a lightweight structural check, not a replacement for Gentoo's `pkgcheck` or other package QA tools.

### 3. Inspect the local environment

```bash
gto doctor
gto doctor --root /mnt/gentoo
gto doctor --format json
```

The diagnostic command checks for common tools such as `emerge`, `emaint`, `pkgcheck`, `git`, `snapper`, and `btrfs`, plus the presence of important Portage configuration paths. It does not read or print configuration values.

## Documentation site

The documentation website is published from `docs/` using GitHub Actions.

To enable it:

1. Open the repository on GitHub.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Under **Custom domain**, enter `repo.weearc.top` and save.
5. Keep the DNS record at your DNS provider as a CNAME: `repo` → `weearc.github.io`.
6. Once GitHub verifies the DNS record and HTTPS is ready, enable **Enforce HTTPS**.

The published `docs/CNAME` file preserves the custom domain across deployments. If the domain is still attached to another GitHub Pages repository, detach it there before assigning it to this repository.

## Development

Run the test suite with the Python standard library:

```bash
python -m unittest discover -s tests -v
```

Install the project in editable mode while developing:

```bash
python -m pip install -e .
```

## Scope and safety

GTO is designed as an inspection and reporting tool. It will not:

- run package installation or removal commands;
- change `make.conf`, `package.use`, `package.accept_keywords`, masks, or repository configuration;
- create or rewrite ebuilds, Manifests, or repository metadata;
- automatically unmask packages or change keyword policy.

Portage output and overlay metadata can vary across systems. Treat reports as review aids, not as a substitute for reading the original output or running the official QA tools.

## License

MIT. See [LICENSE](LICENSE).
