# Gentoo Overlay Tools (GTO)

[English](README.md) | [简体中文](README.zh-CN.md)

[![CI](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)

**[Open the bilingual usage guide](https://repo.weearc.top/gentoo-overlay-tools/guide.html) · [Project website](https://repo.weearc.top/gentoo-overlay-tools/)**

**An interactive workbench for creating ebuilds and maintaining Gentoo overlays.**

GTO combines an interactive ebuild authoring wizard with Portage plan reports, overlay structure checks, environment diagnostics, Manifest generation, and pkgcheck integration. Package metadata and write operations remain explicit: GTO does not guess upstream URLs or silently run Portage commands.

## Requirements and installation

- Python 3.11 or newer.
- No third-party Python runtime dependencies.
- Gentoo commands such as ebuild and pkgcheck are needed only for their corresponding integrations.

Install into an isolated virtual environment:

~~~sh
git clone https://github.com/weearc/gentoo-overlay-tools.git
cd gentoo-overlay-tools
python -m venv .venv
. .venv/bin/activate
python -m pip install .
gto --help
~~~

Launch the interactive menu:

~~~sh
gto
gto --lang zh interactive
~~~

Use --lang en or --lang zh before a subcommand to override the detected locale. GTO_LANG=zh can also be set in the environment.

## Feature guide

### 1. Interactive ebuild creator

Create an ebuild in the standard category/package/package-version.ebuild layout:

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay
~~~

The wizard asks for:

- Category, package name, version, EAPI, description, homepage, license, SLOT, and KEYWORDS.
- Distfile (SRC_URI) or live Git (git-r3, version 9999) source.
- Manual, CMake, or Meson build handling.
- IUSE flags, including enabled-by-default (+flag), disabled-by-default (-flag), or no default.
- Optional eclasses selected from a small catalogue, plus custom eclass names.
- Optional src_prepare, src_configure, src_compile, and src_install phase stubs.
- BDEPEND, DEPEND, RDEPEND, and PDEPEND atoms, optionally guarded by a USE flag.

For a USE-conditional dependency, choose whether it applies when the flag is enabled or disabled. For example:

~~~bash
RDEPEND="
    gui? (
        dev-libs/libfoo
        x11-libs/libX11
    )
    !gui? (
        dev-libs/headless-backend
    )
"
~~~

CMake and Meson eclasses are inherited automatically when selected as the build system. git-r3 is inherited automatically for live Git sources. Extra eclasses are added to inherit, but GTO does not guess their required variables or dependencies: consult each eclass's documentation and complete the ebuild yourself.

Preview without writing:

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay --dry-run
~~~

Create from a JSON specification:

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay --spec examples/ebuild-spec.json --dry-run
~~~

The JSON specification supports eclasses, phases, and a dependencies object. Each dependency scope can contain plain atoms or objects such as:

~~~json
{"atom": "dev-libs/libfoo", "use": "gui", "when": "enabled"}
~~~

For advanced Portage expressions, a dependency scope can also be supplied as a raw string. See examples/ebuild-spec.json.

Example generated output (shortened):

~~~bash
EAPI=8
inherit cmake toolchain-funcs flag-o-matic

DESCRIPTION="Example package scaffold"
HOMEPAGE="https://example.invalid/"
SRC_URI="https://example.invalid/example-1.0.0.tar.xz"
SLOT="0"
LICENSE="MIT"
KEYWORDS="~amd64"
IUSE="+gui wayland"
REQUIRED_USE="gui? ( wayland )"

BDEPEND="
    dev-build/cmake
    dev-build/ninja
"

RDEPEND="
    gui? (
        dev-libs/libfoo
        x11-libs/libX11
    )
    !gui? (
        dev-libs/headless-backend
    )
"
~~~

A generated ebuild is a scaffold, not a verified package. Review metadata, eclass-specific variables, dependency atoms, patches, build phases, and keyword policy. Existing ebuilds are not overwritten unless --force is explicitly supplied.

### 2. Manifest generation

After reviewing an ebuild, explicitly ask Portage to generate or update its package Manifest:

~~~sh
gto ebuild manifest /var/db/repos/my-overlay/app-misc/example/example-1.0.0.ebuild
~~~

Preview the exact command without executing it:

~~~sh
gto ebuild manifest /var/db/repos/my-overlay/app-misc/example/example-1.0.0.ebuild --dry-run
~~~

This invokes ebuild /absolute/path/to/example-1.0.0.ebuild manifest. Portage may need to fetch distfiles to calculate their digests. GTO does not generate Manifests during ebuild creation and does not invoke this command unless you explicitly request it.

### 3. pkgcheck integration

Run pkgcheck against a repository already configured in Portage (for example, in /etc/portage/repos.conf):

~~~sh
gto qa --repo my-overlay
~~~

Limit the scan to one or more package atoms:

~~~sh
gto qa --repo my-overlay --target app-misc/example
gto qa --repo my-overlay --target app-misc/example --target dev-libs/libfoo
gto qa --repo my-overlay --target app-misc/example --dry-run
~~~

GTO runs pkgcheck scan --repo REPO_NAME [TARGET ...] and passes through pkgcheck's output and exit status. --repo is the configured repository name, not the filesystem path. GTO does not automatically fix QA findings.

### 4. Overlay structure checks

~~~sh
gto overlay check /var/db/repos/my-overlay
gto overlay check /var/db/repos/my-overlay --format json
~~~

The checker looks for metadata/layout.conf, profiles/repo_name, root metadata.xml validity, expected ebuild directory depth, EAPI declarations, and package Manifests.

Example clean result:

~~~text
No findings. The overlay structure looks clean.
~~~

This is a lightweight structural check, not a replacement for pkgcheck, repoman, or an actual build.

### 5. Portage update-plan reports

Save a pretend run before changing the system:

~~~sh
emerge --pretend --verbose --tree --with-bdeps=y @world > emerge-plan.txt
~~~

Summarize it and export Markdown or JSON:

~~~sh
gto plan emerge-plan.txt
gto plan emerge-plan.txt --format markdown --output update-report.md
gto plan emerge-plan.txt --format json --output update-report.json
emerge --pretend --verbose @world | gto plan -
~~~

Example text summary:

~~~text
Packages: 12 (new 2, upgrades 8, rebuilds 2)
Binary/source actions: 5/7
Parsed download size: 38.4 MiB
~~~

The parser is heuristic because Portage output is human-oriented and can change. Compare the report with the original output before making decisions. A clean report is not a guarantee that an update is safe.

### 6. Environment diagnostics

~~~sh
gto doctor
gto doctor --format json
~~~

The check reports whether commands such as emerge, ebuild, pkgcheck, pkgdev, git, and snapper are available, and whether important Portage configuration paths exist. It does not print configuration file contents.

Example (paths vary by machine):

~~~text
Root: /
Tools:
  found /usr/bin/emerge       emerge
  found /usr/bin/ebuild       ebuild
  found /usr/bin/pkgcheck     pkgcheck
  missing                     pkgdev
~~~

## Language

~~~sh
gto --lang en doctor
gto --lang zh doctor
export GTO_LANG=zh
~~~

The CLI detects the system locale by default. The website has an EN / 中文 switch and remembers the selected language in the browser.

## GitHub Pages and HTTPS

The user site repository weearc/weearc.github.io owns the custom domain repo.weearc.top. GitHub Pages automatically applies a user site's custom domain to public project sites in the same account, so this project is served at:

~~~text
https://repo.weearc.top/gentoo-overlay-tools/
~~~

Keep the repo.weearc.top CNAME on the user-site repository and its DNS record pointed directly to weearc.github.io. Do not assign repo.weearc.top separately to this project repository. With the custom Actions publishing workflow, a docs/CNAME file is not required.

If HTTPS is not yet available:

1. Confirm that the DNS record is a CNAME for repo.weearc.top pointing directly to weearc.github.io. Do not point it to repo.weearc.top itself or to a repository path.
2. Check whether CAA records exist on repo.weearc.top or its parent zone weearc.top. If CAA restrictions are configured, they must allow letsencrypt.org.
3. Open Settings → Pages in weearc/weearc.github.io, confirm the custom domain is repo.weearc.top, and wait for GitHub's certificate check. DNS propagation can take up to 24 hours.
4. If GitHub continues to show "Certificate not yet created" after DNS is correct, remove and re-add the custom domain in that same user-site Pages settings page to restart certificate provisioning. Then enable Enforce HTTPS when the option becomes available.

Useful checks from a terminal:

~~~sh
dig +noall +answer CNAME repo.weearc.top
dig +noall +answer CAA repo.weearc.top
dig +noall +answer CAA weearc.top
curl -I -L https://repo.weearc.top/gentoo-overlay-tools/guide.html
~~~

The project repository inherits the user-site domain; its Pages settings should not claim a second custom domain.

If Cloudflare proxies the repo CNAME (orange cloud), public DNS will show Cloudflare A/AAAA addresses instead of the CNAME target. A Cloudflare response containing cf-mitigated: challenge means Cloudflare challenged the request before it reached the page. The simplest GitHub Pages setup is to set only the repo record to DNS-only (gray cloud), with the CNAME target still set to weearc.github.io. This disables Cloudflare proxy features for that hostname, but does not change other subdomains. If you keep the proxy, inspect Cloudflare Security Events and add a narrowly scoped exception for repo.weearc.top. A custom Skip rule can bypass Super Bot Fight Mode or WAF rules, but Cloudflare Bot Fight Mode on the Free plan cannot be bypassed by custom rules.

## Safety and limitations

- Ebuild creation writes only when explicitly invoked; --dry-run writes nothing.
- Existing ebuilds are protected unless --force is passed.
- Manifest generation and pkgcheck are separate explicit commands.
- GTO does not run emerge, install or remove packages, edit make.conf, change USE/keyword policy, or automatically repair QA findings.
- Eclass inheritance does not automatically configure eclass-specific variables or dependencies.
- The update-plan parser and overlay checker are best-effort helpers. Review generated ebuilds and validate them with Gentoo tooling.

## License

MIT. See LICENSE.
