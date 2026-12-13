# Gentoo Overlay Tools（GTO）

[English](README.md) | [简体中文](README.zh-CN.md)

[![CI](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)

**[打开中英文使用手册](https://repo.weearc.top/gentoo-overlay-tools/guide.html) · [项目网站](https://repo.weearc.top/gentoo-overlay-tools/)**

**用于交互式创建 Ebuild 和维护 Gentoo Overlay 的工具箱。**

GTO 将交互式 Ebuild 向导与 Portage 更新报告、Overlay 结构检查、环境诊断、Manifest 生成和 pkgcheck 集成放在一起。软件包元数据和写入操作都由使用者明确决定：GTO 不会猜测上游下载地址，也不会擅自执行 Portage 命令。

## 环境要求与安装

- Python 3.11 或更新版本。
- 没有第三方 Python 运行时依赖。
- 只有在使用对应功能时才需要 ebuild、pkgcheck 等 Gentoo 命令。

建议安装到独立虚拟环境：

~~~sh
git clone https://github.com/weearc/gentoo-overlay-tools.git
cd gentoo-overlay-tools
python -m venv .venv
. .venv/bin/activate
python -m pip install .
gto --help
~~~

启动交互式菜单：

~~~sh
gto
gto --lang zh interactive
~~~

CLI 默认根据系统 locale 选择语言。也可以在子命令前使用 --lang en 或 --lang zh，或者设置 GTO_LANG=zh。

## 功能使用手册

### 1. 交互式 Ebuild 创建器

在标准的 category/package/package-version.ebuild 路径下创建 Ebuild：

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay
~~~

向导会依次询问：

- Category、软件包名称、版本、EAPI、描述、主页、许可证、SLOT 和 KEYWORDS。
- 源码压缩包（SRC_URI）或实时 Git（git-r3，版本必须为 9999）。
- 手动构建、CMake 或 Meson。
- IUSE 标记，并为每个标记选择默认启用（+flag）、默认关闭（-flag）或不指定默认状态。
- 从常见列表中选择额外 eclass，也可以输入自定义 eclass 名称。
- 是否生成 src_prepare、src_configure、src_compile、src_install 阶段模板。
- BDEPEND、DEPEND、RDEPEND、PDEPEND 依赖 atom，并可设置 USE 条件。

对于 USE 条件依赖，可以选择仅在某个 USE 标记启用或关闭时生效。例如：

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

选择 CMake 或 Meson 时会自动继承对应 eclass；实时 Git 会自动继承 git-r3。额外 eclass 只会加入 inherit，GTO 不会猜测其所需变量和依赖。使用前请查阅对应 eclass 文档并补全 Ebuild。

只预览，不写入文件：

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay --dry-run
~~~

使用 JSON 规格文件生成：

~~~sh
gto ebuild create --overlay /var/db/repos/my-overlay --spec examples/ebuild-spec.json --dry-run
~~~

JSON 规格支持 eclasses、phases 和 dependencies。每个依赖作用域可以填写普通 atom，也可以使用对象：

~~~json
{"atom": "dev-libs/libfoo", "use": "gui", "when": "enabled"}
~~~

其中 when 可选 enabled 或 disabled。如果需要更复杂的 Portage 表达式，也可以直接把依赖作用域写成原始字符串。完整示例见 examples/ebuild-spec.json。

生成结果示例（已省略部分内容）：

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

生成的只是初始模板，并不代表软件包已经通过 Gentoo QA。提交前请检查元数据、eclass 专属变量、依赖 atom、补丁、构建阶段和关键字策略。默认不会覆盖已有 Ebuild，只有显式传入 --force 才允许覆盖。

### 2. Manifest 生成

检查 Ebuild 后，显式调用 Portage 生成或更新软件包目录下的 Manifest：

~~~sh
gto ebuild manifest /var/db/repos/my-overlay/app-misc/example/example-1.0.0.ebuild
~~~

只查看将执行的命令，不实际运行：

~~~sh
gto ebuild manifest /var/db/repos/my-overlay/app-misc/example/example-1.0.0.ebuild --dry-run
~~~

实际调用相当于：

~~~sh
ebuild /absolute/path/to/example-1.0.0.ebuild manifest
~~~

Portage 可能需要下载源码压缩包才能计算摘要。GTO 不会在创建 Ebuild 时自动生成 Manifest；只有明确执行此命令才会调用 Portage。

### 3. pkgcheck 集成

对已经在 Portage 中配置的仓库运行 pkgcheck（例如已写入 /etc/portage/repos.conf）：

~~~sh
gto qa --repo my-overlay
~~~

仅检查一个或多个软件包：

~~~sh
gto qa --repo my-overlay --target app-misc/example
gto qa --repo my-overlay --target app-misc/example --target dev-libs/libfoo
gto qa --repo my-overlay --target app-misc/example --dry-run
~~~

GTO 执行 pkgcheck scan --repo REPO_NAME [TARGET ...]，并保留 pkgcheck 自身的输出和退出状态。--repo 接受 Portage 中配置的仓库名称，而不是文件系统路径。GTO 不会自动修改或修复 QA 结果。

### 4. Overlay 结构检查

~~~sh
gto overlay check /var/db/repos/my-overlay
gto overlay check /var/db/repos/my-overlay --format json
~~~

检查内容包括 metadata/layout.conf、profiles/repo_name、根目录 metadata.xml 的 XML 格式、Ebuild 目录深度、EAPI 声明，以及软件包目录中的 Manifest。

结构正常时的输出：

~~~text
没有发现问题，Overlay 结构看起来正常。
~~~

这只是轻量级结构检查，不能替代 pkgcheck、repoman 或实际构建。

### 5. Portage 更新计划报告

先保存一次 pretend 结果，不要直接进行系统变更：

~~~sh
emerge --pretend --verbose --tree --with-bdeps=y @world > emerge-plan.txt
~~~

分析报告并导出 Markdown 或 JSON：

~~~sh
gto plan emerge-plan.txt
gto plan emerge-plan.txt --format markdown --output update-report.md
gto plan emerge-plan.txt --format json --output update-report.json
emerge --pretend --verbose @world | gto plan -
~~~

文本报告示例：

~~~text
软件包: 12 (新增 2, 升级 8, 重编译 2)
二进制/源码构建: 5/7
解析到的下载大小: 38.4 MiB
~~~

Portage 输出面向人类且可能随版本变化，因此解析器采用启发式规则。决策前请对照原始输出。没有检测到警告不代表更新一定安全。

### 6. 系统环境诊断

~~~sh
gto doctor
gto doctor --format json
~~~

会检查 emerge、ebuild、pkgcheck、pkgdev、git、snapper 等工具是否可用，以及重要 Portage 配置路径是否存在。不会读取或输出配置文件内容。

输出示例（具体路径取决于系统）：

~~~text
Root: /
Tools:
  found /usr/bin/emerge       emerge
  found /usr/bin/ebuild       ebuild
  found /usr/bin/pkgcheck     pkgcheck
  missing                     pkgdev
~~~

## 语言设置

~~~sh
gto --lang en doctor
gto --lang zh doctor
export GTO_LANG=zh
~~~

CLI 默认跟随系统语言。网站提供 EN / 中文切换，并会在浏览器中记住选择。

## GitHub Pages 与 HTTPS

自定义域名 repo.weearc.top 由用户站点仓库 weearc/weearc.github.io 持有。GitHub Pages 会默认把用户站点的自定义域名应用到同一账户下的公开项目站点，因此本项目地址为：

~~~text
https://repo.weearc.top/gentoo-overlay-tools/
~~~

请保留用户站点仓库中的 repo.weearc.top CNAME，并让 DNS 记录直接指向 weearc.github.io。不要在本项目仓库中再次单独绑定同一个域名。本项目通过 GitHub Actions 发布，因此不需要 docs/CNAME 文件。

如果 HTTPS 尚不可用，可以按下面顺序检查：

1. 确认 DNS 中 repo.weearc.top 的 CNAME 直接指向 weearc.github.io，不要指向 repo.weearc.top 自身，也不要附加仓库路径。
2. 检查 repo.weearc.top 或父级 weearc.top 是否配置了 CAA 记录。如果设置了 CAA 限制，必须允许 letsencrypt.org。
3. 打开用户站点仓库 weearc/weearc.github.io 的 Settings → Pages，确认 Custom domain 为 repo.weearc.top，然后等待 GitHub 完成证书检查。DNS 变更传播可能需要最多 24 小时。
4. 如果 DNS 正确但 GitHub 一直显示“Certificate not yet created”，可以在同一个用户站点 Pages 设置中移除并重新添加自定义域名，以重新触发证书签发。等 Enforce HTTPS 可用后再启用。

可以在终端执行以下命令检查：

~~~sh
dig +noall +answer CNAME repo.weearc.top
dig +noall +answer CAA repo.weearc.top
dig +noall +answer CAA weearc.top
curl -I -L https://repo.weearc.top/gentoo-overlay-tools/guide.html
~~~

项目仓库继承用户站点域名，不应再单独申请同一个域名。

如果 Cloudflare 对 repo 记录启用了代理（橙色云朵），公网 DNS 查询会返回 Cloudflare 的 A/AAAA 地址，而不是显示 CNAME 目标。响应中出现 cf-mitigated: challenge，说明请求在到达网页之前就被 Cloudflare 挑战了。最简单的 GitHub Pages 配置是只把 repo 这条记录切换为 DNS-only（灰色云朵），CNAME 目标仍保持 weearc.github.io。这会关闭该主机名的 Cloudflare 代理功能，但不会影响其他子域名。如果希望保留代理，请在 Cloudflare Security Events 中确认触发规则，再为 repo.weearc.top 添加范围尽可能小的例外。自定义 Skip 规则可以跳过 Super Bot Fight Mode 或 WAF 规则，但 Free 计划的 Bot Fight Mode 无法通过自定义规则绕过。

## 安全边界与限制

- 只有明确执行创建命令时才会写入 Ebuild；--dry-run 不写文件。
- 默认保护已有 Ebuild，除非显式传入 --force。
- Manifest 生成和 pkgcheck 是独立的显式命令。
- GTO 不会运行 emerge、安装或卸载软件包、修改 make.conf、改变 USE/KEYWORDS 策略，也不会自动修复 QA 问题。
- 继承 eclass 不会自动配置其专属变量或依赖。
- 更新计划解析和 Overlay 检查属于辅助功能。生成结果必须经过人工审查，并使用 Gentoo 工具验证。

## 许可证

MIT，详见 LICENSE。
