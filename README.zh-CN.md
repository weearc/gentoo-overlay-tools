# Gentoo Overlay Tools（GTO）

[English](README.md) | [简体中文](README.zh-CN.md)

[![CI](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/weearc/gentoo-overlay-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)

[Project website](https://repo.weearc.top/gentoo-overlay-tools/)

**面向 Gentoo Overlay、Ebuild 创建与系统维护的交互式工具箱。**

GTO 帮助 Gentoo 用户理解 Portage 更新计划，通过交互式向导创建 ebuild 初始模板，并维护自己的 Overlay。它面向希望自行掌控软件来源、关键字、USE 标记、SLOT 和更新策略的用户。

## 功能

- **Ebuild 助手**：通过交互式 CLI 向导或 JSON 规格文件创建 ebuild。支持源码压缩包或实时 Git 源码，选择 CMake、Meson 或手动构建方式，并填写 LICENSE、SLOT、KEYWORDS、IUSE、REQUIRED_USE 和依赖字段。
- **Portage 更新报告**：将保存的 emerge --pretend 输出整理为文本、Markdown 或 JSON，包含软件包操作、二进制/源码构建、下载大小、屏蔽项、阻塞项、跳过的更新和 USE 不匹配。
- **Overlay 检查**：检查仓库元数据、ebuild 目录结构、EAPI 声明、Manifest 和 metadata XML。
- **环境诊断**：检查常见 Gentoo 工具和重要 Portage 路径，不会输出配置文件内容。
- **中英文界面**：CLI 支持 --lang 或 GTO_LANG 切换；网站和 README 同样提供中文、英文版本。

## 快速开始

需要 Python 3.11 或更新版本。GTO 没有第三方运行时依赖。

    git clone https://github.com/weearc/gentoo-overlay-tools.git
    cd gentoo-overlay-tools
    python -m pip install .
    gto --help

启动交互式菜单：

    gto
    # 或
    gto --lang zh interactive

使用向导创建 ebuild：

    gto ebuild create --overlay /var/db/repos/my-overlay

只预览生成结果，不写入文件：

    gto ebuild create --overlay /var/db/repos/my-overlay --dry-run

如果需要重复执行或脚本化生成，可以使用仓库附带的 JSON 示例：

    gto ebuild create --overlay /var/db/repos/my-overlay --spec examples/ebuild-spec.json --dry-run

只有明确需要覆盖已有 ebuild 时才使用 --force。

## 常见工作流

### 创建 Ebuild

向导会询问 category、软件包名称、版本、源码类型、构建系统、主页、许可证、关键字和依赖元数据。USE 相关字段采用交互式输入：逐个添加 IUSE 标记，为每个标记选择默认启用、默认关闭或不指定默认状态，然后填写 REQUIRED_USE 表达式，以及 BDEPEND、DEPEND、RDEPEND 依赖 atom 或 USE 条件表达式。

对于实时 Git ebuild，GTO 使用 git-r3，并要求版本为 9999。对于源码压缩包，需要由用户提供 SRC_URI；GTO 不会猜测上游下载地址或许可证标识符。

生成的文件是待完善的初始模板，不代表软件包已经可以进入 Gentoo 仓库。提交前需要检查源码目录、补丁、构建阶段、依赖和关键字策略。GTO 不会自动生成 Manifest；检查完成后执行：

    ebuild category/package/package-version.ebuild manifest

### 分析 Portage 更新计划

    emerge --pretend --verbose --tree --with-bdeps=y @world > emerge-plan.txt
    gto plan emerge-plan.txt
    gto plan emerge-plan.txt --format markdown --output update-report.md
    gto plan emerge-plan.txt --format json --output update-report.json

由于 Portage 输出面向人类且可能随版本变化，解析器采用启发式规则。请始终对照原始 emerge 输出核验报告。

### 检查 Overlay 与系统环境

    gto overlay check /var/db/repos/my-overlay
    gto doctor
    gto doctor --format json

## 语言设置

CLI 默认根据系统 locale 选择语言，也可以在单次调用时指定：

    gto --lang zh doctor
    gto --lang en doctor

也可以在 Shell 环境中设置 GTO_LANG=zh。文档网站提供 English / 简体中文切换。

## 设计与安全

只有在用户明确运行创建向导时，GTO 才会写入 ebuild。它不会运行 emerge、安装或卸载软件包、修改 make.conf 或 package.use、改变关键字策略，也不会静默修改已有 ebuild。默认禁止覆盖已有文件，除非显式使用 --force。

Ebuild 生成遵循保守原则：必要的软件包元数据来自用户输入，而不是工具猜测。使用前请检查生成内容，并使用 pkgcheck 等 Gentoo 常规 QA 工具进行验证。结构检查通过并不意味着 ebuild 一定能够成功构建或正确运行。

## 许可证

MIT，详见 LICENSE。
