<div align="center">

# 🧾 zongjie

### 把零散的工作痕迹整理得更清晰，把阶段成果总结得更准确，让 AI 更懂你做过什么

`zongjie` 是一个面向 AI 工作流的阶段总结与成果汇编 Skill。

<p>
  <a href="https://github.com/haochase/ZongJie/stargazers"><img src="https://img.shields.io/github/stars/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub stars"></a>
  <a href="https://github.com/haochase/ZongJie/network/members"><img src="https://img.shields.io/github/forks/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub forks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.8%2B-blue.svg?style=flat-square" alt="Python 3.8+"></a>
  <a href="RELEASE-CHECKLIST.md"><img src="https://img.shields.io/badge/status-v0.1.0--alpha-orange.svg?style=flat-square" alt="Alpha status"></a>
</p>

<p>
  <a href="#-快速开始">🚀 快速开始</a> ·
  <a href="#-你会得到什么">📦 输出内容</a> ·
  <a href="#-示例评测与开发检查">🧪 示例评测</a> ·
  <a href="CONTRIBUTING.md">🤝 参与贡献</a>
</p>

</div>

## 🎯 项目介绍

很多人到了周报、项目复盘、年度总结或成果汇编时，才发现真正困难的是回忆和整理。重要的工作散落在代码提交、项目文档、测试记录和 AI 对话里，直接让 AI 写总结又容易漏掉事实、混淆归因或补出没有依据的数字。

`zongjie` 将总结过程拆成两个阶段。

1. 从用户指定的范围中提取可回溯的工作痕迹，生成 Evidence Map。
2. 在用户确认、补充或跳过待确认项后，生成阶段复盘、周报摘要或成果汇编草稿。

它把观察到的事实、模型推断和用户自述结果分开记录。提交数量、文件数量和代码统计不会被直接改写成业务收益。

## 🚀 快速开始

### 安装 Skill

仓库内的安装脚本支持项目级 Codex 和 OpenCode Skill 目录。

```powershell
.\scripts\install-skill.ps1 -TargetHost codex -ProjectPath C:\work\your-project
.\scripts\install-skill.ps1 -TargetHost opencode -ProjectPath C:\work\your-project
```

也可以手动复制 `skills/zongjie` 到目标项目的 `.agents/skills/zongjie` 或 `.opencode/skills/zongjie`。

### 运行总结流程

在目标项目中调用 `/zongjie` 或宿主支持的 Skill 调用方式，然后提供仓库路径、时间范围、子目录和作者边界。Skill 会先输出以 `EVIDENCE_REVIEW_REQUIRED` 开头的 Evidence Map，并停在确认点。

确认、补充或跳过待确认项后，Skill 才会生成阶段复盘草稿和不超过 300 字的摘要。

### 直接运行扫描器

扫描器只依赖 Python 3.8+ 标准库和本地 Git，不需要安装第三方包。

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo "C:\work\payments-api" `
  --author "Backend Dev <backend.dev@example.test>" `
  --since 2026-10-01 `
  --until 2026-12-15 `
  --subpath src/auth `
  --doc docs/auth-rollout.md `
  --budget detailed
```

查看完整参数：

```powershell
python skills/zongjie/scripts/scan_git_repo.py --help
```

高敏场景可以使用仓库外的 `--out-file`。标准输出只返回状态、文件路径和计数摘要，用户可以先在本地检查预览文件，再决定是否交给宿主模型读取。

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo "C:\work\payments-api" `
  --since 2026-10-01 `
  --until 2026-12-15 `
  --budget detailed `
  --out-file "C:\work\stage-preview.json"
```

## 📦 你会得到什么

| 阶段 | 输出 | 用途 |
| --- | --- | --- |
| Step 1 | 扫描范围和隐私边界 | 确认读取哪些仓库、时间、子目录、作者和文档 |
| Step 2 | Evidence Map 和待确认清单 | 查看提交、路径、文档来源、作者冲突和未证明结果 |
| Step 3 | 阶段复盘和精简摘要 | 生成项目复盘、周报口头稿或成果汇编初稿 |
| 校验 | 来源引用检查结果 | 检查报告中的事实、数字和结果句是否绑定来源 |

报告可以使用以下来源标识：

```text
[[event:<commit-sha>]]
[[doc:<relative-path>]]
```

生成报告后，可以运行严格校验：

```powershell
python skills/zongjie/scripts/validate_report.py `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --strict
```

## 🧩 适用场景

- AI 辅助开发后的周报、模块复盘和项目阶段总结
- 多次排障、重构和方案试错后的过程整理
- 课程实验、科研项目和代码型成果的阶段记录
- 年度工作盘点和成果汇编的材料准备
- 需要保留来源、区分事实和推断的技术总结

当前版本首先验证本地 Git 项目的核心闭环。后续会继续扩展多仓库聚合、阶段快照、日常快速总结、学生项目模板和办公文档输入。

## 🌐 当前宿主状态

`zongjie` 的设计目标是适配不同的 AI Agent、Skill 系统和本地工作流。宿主只负责调用流程和生成文本，证据提取、来源绑定和隐私边界由仓库内的脚本与 Skill 规则负责。

| 宿主 | 当前状态 |
| --- | --- |
| Codex CLI | Alpha 流程已实测 |
| OpenCode Terminal CLI | Beta 流程已实测 |
| 其他支持本地 Skill 或命令的宿主 | 可按通用 Skill 文档接入，等待独立实测 |
| 不支持本地命令的宿主 | 可使用扫描结果和用户确认后的摘要进行手动粘贴降级 |

## 🧪 示例、评测与开发检查

- [后端认证与限流复盘示例](examples/dev-backend-refactor/)
- [公开仓库跨类型评测](evals/public-repos/README.md)
- [OpenCode Beta 重放记录](evals/opencode/replay-record.md)
- [用户试用协议和反馈模板](evals/user-trial/)
- [发布检查清单](RELEASE-CHECKLIST.md)

本地运行完整检查：

```powershell
.\scripts\check-release.ps1
```

当前测试基线为 20/20。检查内容包括单元测试、Python 编译、CLI 帮助、差异格式和公开发布目录中的临时文件检查。

## 🔒 隐私与证据边界

- 扫描器默认只读，不主动联网，不读取业务源码全文。
- 用户可以显式指定仓库、时间范围、子目录、作者和文档。
- 常见密钥文件名和敏感配置路径会被尽力过滤，但不能保证发现所有敏感信息。
- 进入宿主会话的内容会发送给用户配置的模型服务，可能是云端 API 或本地模型。
- Git 提交和文档痕迹不能单独证明业务收益、用户效果、性能改善或绩效结果。

完整数据流和漏洞报告方式见 [SECURITY.md](SECURITY.md)。

## 🛣️ 发展路线

### V0.1 Alpha

完成单仓库扫描、Evidence Map、用户确认停顿、阶段复盘草稿、来源引用和本地隐私预览。

### V0.1.1 Beta

扩展宿主验证，进行原生模型对照评测，并收集真实程序员试用反馈。

### V0.2

支持多仓库盘点、阶段快照、跨周期聚合和快速周报模式。

### V0.3+

扩展学生项目模板、办公文档输入和更多 AI Agent 宿主适配。

## 🤝 参与贡献

欢迎阅读 [贡献指南](CONTRIBUTING.md)，通过 Issue 和 Pull Request 参与改进。

- 报告扫描器误判、来源绑定问题和隐私边界问题
- 提交新的脱敏样例和跨宿主验证记录
- 改进不同岗位和不同项目类型的复盘模板
- 补充文档、测试和本地运行说明

提交改动前请运行：

```powershell
.\scripts\check-release.ps1
```

## 📜 许可证

本项目使用 [MIT License](LICENSE)。

## English

`zongjie` is an evidence-first stage summary Skill for AI workflows. It recovers work traces from project files, Git history, documentation, and optional agent records, then produces a reviewable Evidence Map and source-linked project recap.
