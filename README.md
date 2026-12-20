<div align="center">

# 🧾 zongjie

### 让 AI 帮你记住做过的事，把每次工作变成可复用的成果

`zongjie` 是一个跨 Agent 的工作总结 Skill，帮助你整理阶段记录、周报、项目复盘、成果汇编和下一步计划。

<p>
  <a href="https://github.com/haochase/ZongJie/stargazers"><img src="https://img.shields.io/github/stars/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub stars"></a>
  <a href="https://github.com/haochase/ZongJie/network/members"><img src="https://img.shields.io/github/forks/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub forks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.8%2B-blue.svg?style=flat-square" alt="Python 3.8+"></a>
  <a href="RELEASE-CHECKLIST.md"><img src="https://img.shields.io/badge/status-v0.1.0--alpha-orange.svg?style=flat-square" alt="Alpha status"></a>
</p>

<p>
  <a href="#-快速开始">🚀 快速开始</a> ·
  <a href="#-你可以用它做什么">✨ 使用场景</a> ·
  <a href="#-它如何工作">🧭 工作方式</a> ·
  <a href="CONTRIBUTING.md">🤝 参与贡献</a>
</p>

</div>

## 🎯 项目介绍

AI 可以帮你完成很多工作，也可以帮你把这些工作整理成下一份可交付成果。`zongjie` 把项目文件、Git 历史、文档、任务记录和可选的 AI 协作片段组织起来，让你快速得到一份可以继续编辑、核对和分享的总结。

你可以在工作结束时说：

> 根据这次工作的材料，整理完成内容、关键取舍、待确认问题和下一步计划。

`zongjie` 会先整理工作痕迹，再生成总结草稿。你可以选择周报、阶段复盘、项目回顾、方案演进、成果汇编或其他适合读者的版本。

## 🚀 快速开始

### 一行命令安装

`zongjie` 遵循 [Agent Skills 开放规范](https://agentskills.io/) 和 [skills CLI](https://github.com/vercel-labs/skills)，可以安装到支持该生态的 Agent。

```bash
npx skills add haochase/ZongJie --skill zongjie
```

查看可用技能：

```bash
npx skills add haochase/ZongJie --list
```

当前仓库也提供项目级安装脚本：

```powershell
.\scripts\install-skill.ps1 -TargetHost codex -ProjectPath C:\work\your-project
.\scripts\install-skill.ps1 -TargetHost opencode -ProjectPath C:\work\your-project
```

支持本地 Skill 目录的其他 Agent 可以复制 `skills/zongjie`，或使用它们提供的 GitHub/Skill 安装入口。

### 第一次使用

在你的 Agent 中输入：

```text
帮我总结这段时间的工作，整理完成内容、关键决策、未解决问题和下一步计划。
```

如果使用本地项目材料，请补充仓库或工作目录、时间范围、目标读者和希望的输出类型。当前版本对本地 Git 项目和 Markdown/TXT 文档提供最完整的支持，也接受用户直接粘贴的工作材料。

## ✨ 你可以用它做什么

| 你正在做的事 | 你可以得到的产物 |
| --- | --- |
| 完成一个任务或模块 | 阶段记录、完成事项、遗留问题和下一步 |
| 每周结束整理工作 | 周报草稿、进展摘要和下周计划 |
| 推进产品或设计方案 | 方案演进、决策依据、评审问题和交付说明 |
| 处理工程、测试或研究工作 | 工作过程、验证结果、风险和待补材料 |
| 结束一个项目或专项 | 项目复盘、成果汇编和不同读者版本 |
| 准备月度或年度盘点 | 可核对的时间线、阶段成果和后续方向 |

适合工程、产品、设计、测试、运营、研究、教育、咨询、管理以及其他使用 AI 辅助工作的角色。

## 🧭 它如何工作

```text
工作材料
   ↓
Evidence Map：工作痕迹、来源、冲突和待确认项
   ↓ 你确认、补充或跳过问题
总结草稿：周报、复盘、成果摘要或下一步计划
```

`zongjie` 把观察到的事实、可以讨论的解释和用户自述结果分开整理。重要数字和结果可以绑定到来源，便于你继续核对和修改。

### 主要输出

- 工作范围与材料清单
- 可回溯的 Evidence Map
- 完成痕迹、关键决策和候选解释
- 未证明结果、冲突和需要补充的信息
- 阶段总结、周报摘要或成果汇编草稿
- 可选的下一步计划

### 来源引用

报告可以使用以下来源标识：

```text
[[event:<commit-sha>]]
[[doc:<relative-path>]]
```

生成报告后可以运行严格校验：

```powershell
python skills/zongjie/scripts/validate_report.py `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --strict
```

## 🧩 快速示例

### 工程项目

```text
根据这个项目最近两周的工作，生成一份给团队同步的周报。
重点说明完成内容、技术取舍、测试情况、风险和下周计划。
```

### 产品或设计工作

```text
整理这组方案和评审记录，输出方案演进、关键决策、仍需确认的问题，
并生成一段适合发给项目负责人的阶段摘要。
```

### 研究或课程项目

```text
把这些实验记录和阶段笔记整理成项目进展总结，
区分已经记录的结果、需要补充的数据和下一步实验计划。
```

### 日常工作

```text
根据今天的工作材料，生成一份简短的工作记录，
保留完成事项、阻塞点和明天最重要的三件事。
```

## 🌐 适配不同 Agent

`zongjie` 的产品逻辑与具体 Agent 分离，目标是让同一份 Skill 能在不同的 AI 工作流中复用。当前 Codex CLI 和 OpenCode Terminal CLI 已完成流程验证，其他支持 Agent Skills 或本地命令的宿主可以按通用目录接入。

| 接入方式 | 适合的使用方式 |
| --- | --- |
| 通用 `skills` CLI | 一条命令安装到多个支持的 Agent |
| 宿主 Skill 目录 | 复制 `skills/zongjie` 后由宿主自动发现 |
| 本地命令 | 直接运行扫描器，再把结果交给任意模型 |
| 手动粘贴 | 在无法运行本地命令的环境中粘贴工作材料或扫描结果 |

当前版本重点验证 Git 项目和文档材料。产品设计会继续扩展普通文件、AI 对话导出、任务记录和更多工作输入。

没有 Git 仓库时，可以直接扫描用户选定的 Markdown/TXT 材料：

```powershell
python skills/zongjie/scripts/scan_documents.py `
  --root "C:\work\project-notes" `
  --pattern "**/*.md" `
  --budget detailed
```

## 🔒 隐私与证据边界

- 扫描器默认只读，不主动联网，不读取业务源码全文。
- 用户可以显式指定读取范围、时间、子目录、作者和文档。
- 常见敏感文件名和配置路径会被尽力过滤。
- 高敏场景可以将预览写到仓库外，在本地检查后再交给模型。
- 进入宿主会话的内容会发送到用户配置的模型服务，可能是云端 API 或本地模型。
- Git 和文档材料可以帮助定位工作痕迹，业务收益、用户效果和性能结果仍需要相应证据或用户确认。

完整数据流和漏洞报告方式见 [SECURITY.md](SECURITY.md)。

## 🧪 示例、评测与开发检查

- [后端认证与限流复盘示例](examples/dev-backend-refactor/)
- [工程、产品、设计、研究、运营五类样例](examples/role-samples/)
- [公开仓库跨类型评测](evals/public-repos/README.md)
- [OpenCode Beta 重放记录](evals/opencode/replay-record.md)
- [通用安装器冒烟验证](evals/host-install/README.md)
- [用户试用协议和反馈模板](evals/user-trial/)
- [产品定位与增长重构研究](docs/research/08-通用定位与增长重构.md)
- [发布检查清单](RELEASE-CHECKLIST.md)

运行完整检查：

```powershell
.\scripts\check-release.ps1
```

当前测试基线为 27/27。

快速记录模式已经提供本地阶段快照脚本。报告完成并确认后，可以保存到 `.zongjie/checkpoints/`：

```powershell
python skills/zongjie/scripts/save_checkpoint.py `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --title "支付重试阶段" `
  --period "2026-W52" `
  --confirmed
```

后续可以汇总已确认快照：

```powershell
python skills/zongjie/scripts/rollup_checkpoints.py `
  --checkpoints-dir .\.zongjie\checkpoints `
  --out-file .\stage-rollup.md
```

如果确认某份快照可以公开分享，可以显式设置 `shareable_public: true` 后生成单文件 HTML 分享卡：

```powershell
python skills/zongjie/scripts/render_share_card.py `
  --checkpoint .\.zongjie\checkpoints\public-stage.json `
  --out-file .\public-stage-card.html
```

## 🛣️ 发展路线

### V0.1 Alpha

完成单仓库和文档材料扫描、Evidence Map、用户确认停顿、总结草稿、来源引用和本地隐私预览。

### V0.1.1 Beta

扩展通用安装和宿主验证，增加工程、产品、设计、研究、运营五类脱敏样例，记录输出质量和用户修改成本。

### V0.2

增加快速记录、阶段快照、跨周期聚合，以及面向不同读者的总结版本。当前版本已经提供本地快照和基础汇总脚本，后续继续完善宿主内快捷调用和多仓聚合。

### V0.3+

扩展更多本地文件、AI 对话导出、岗位模板、分享卡和社区案例目录。Markdown/TXT 独立扫描与本地 HTML 分享卡已经提供，后续继续增加任务记录和 Office 文件输入。

## 🤝 参与贡献

欢迎阅读 [贡献指南](CONTRIBUTING.md)，通过 Issue 和 Pull Request 参与改进。

- 提交脱敏后的工作材料和前后输出示例
- 提交产品、设计、研究、运营等岗位的模板建议
- 补充宿主安装和兼容性验证记录
- 报告来源绑定、隐私过滤和触发问题
- 改进测试、文档和本地运行说明

提交改动前请运行：

```powershell
.\scripts\check-release.ps1
```

## 📜 许可证

本项目使用 [MIT License](LICENSE)。

## English

`zongjie` is an agent-agnostic work recap Skill. It turns scattered project materials, documents, task notes, and optional agent traces into reviewable stage updates, project retrospectives, deliverable summaries, and next-step plans.
