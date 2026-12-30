<div align="center">

# 🧾 zongjie

### 别让 AI 凭空瞎编你的总结——先自动整理全年/阶段工程痕迹并分模块微操，再按你的文风生成带证据的完整汇报

适用于 Claude Code、Codex、OpenCode、Cursor 等支持 Agent Skills 的工具。只读扫描工程目录中的 Git 提交、需求变更/设计文档、脱敏 Agent 聊天记录、开发测试日志与截图素材，先生成带模块编号的可微操「证据摘要」，等你排除非本人范围、调整模块并指定文风后，再生成有据可查的年终汇报、阶段复盘、周报草稿与本地快照。

<p>
  <a href="https://github.com/haochase/ZongJie/stargazers"><img src="https://img.shields.io/github/stars/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub stars"></a>
  <a href="https://github.com/haochase/ZongJie/network/members"><img src="https://img.shields.io/github/forks/haochase/ZongJie?style=flat-square&logo=github" alt="GitHub forks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.8%2B%20Stdlib%20Only-blue.svg?style=flat-square" alt="Python 3.8+ Stdlib Only"></a>
  <a href="RELEASE-CHECKLIST.md"><img src="https://img.shields.io/badge/status-v0.2.0--alpha-orange.svg?style=flat-square" alt="Alpha status"></a>
</p>

<p>
  <strong>中文</strong> · <a href="#english-quickstart">🌐 English Quickstart</a> |
  <a href="#-30-秒看懂流程">⚡ 30 秒看懂流程</a> ·
  <a href="#-快速安装">🚀 快速安装</a> ·
  <a href="#-核心演示与证据地图">🧭 核心流程</a> ·
  <a href="#-隐私与安全审计边界">🔒 隐私边界</a> ·
  <a href="CONTRIBUTING.md">🤝 参与贡献</a>
</p>

</div>

---

## 👀 一眼看懂它解决什么问题

平时用 AI 辅助写代码、推方案干了很多活，到了**项目阶段复盘、年终述职答辩或每周同步**时，记录散落在仓库和笔记里，直接丢给大模型写又容易冒出一堆“性能显著提升、深度赋能”的空话套话，一被追问来源就露馅。

`zongjie` 强制 AI 在动笔前先停下来给你看一张**可核对的证据地图（`EVIDENCE_REVIEW_REQUIRED`）**：

![zongjie 32 秒动态流程演示（脱敏/合成演示样例）](docs/assets/zongjie-demo.gif)

![zongjie 三步工作流：从散碎材料到可核对汇报](docs/assets/workflow-3col.png)

> **为什么它比直接把 `git log` 丢给聊天窗口更稳？**
> 1. **只读且零第三方依赖**：全部扫描与校验脚本仅使用 Python 3.8+ 标准库，不安装任何第三方包，默认不改业务目录、不主动联网、不读源码全文，可直接审计源码。
> 2. **防归因串台与无源瞎编**：支持作者/时间/子目录筛选与 `--no-merges`，生成报告前强制停在两栏 Evidence Map 等你删敏和补数，生成后可用 `validate_report.py --strict` 拦截没有来源的数字和夸大表述。
> 3. **可沉淀的本地快照**：确认后的复盘可存成 `.zongjie/checkpoints/` 快照，月底、结项或年底直接汇总，不再翻一年旧账。

---

## 🚀 快速安装

### 方式一：最省事版（推荐，复制一句话发给你的 AI 自己装）

直接复制下面这句话，发给你正在用的支持安装 Skill / 执行命令的 AI 工具（如 Claude Code、Codex CLI、OpenCode、Cursor 等）：

```text
请帮我安装开源 Skill zongjie（仓库地址：https://github.com/haochase/ZongJie ，安装命令参考：npx skills add haochase/ZongJie --skill zongjie）。如果当前环境无法自动安装，请告诉我手动把 skills/zongjie 放到哪个目录；装好后用三句话告诉我怎么开始第一次试用。
```

### 方式二：自己用一行命令安装

`zongjie` 遵循 [Agent Skills 开放规范](https://agentskills.io/) 和 [skills CLI](https://github.com/vercel-labs/skills)：

- **Windows 用户**：按 `Win` 键搜索打开 **PowerShell**（或“终端”）粘贴回车；
- **macOS / Linux 用户**：打开 **Terminal（终端）**粘贴回车。

```bash
npx skills add haochase/ZongJie --skill zongjie
```

查看可用技能：

```bash
npx skills add haochase/ZongJie --list
```

也可使用仓库自带的项目级安装脚本（或直接复制 `skills/zongjie` 到宿主本地 Skill 目录）：

```powershell
.\scripts\install-skill.ps1 -TargetHost codex -ProjectPath C:\work\your-project
.\scripts\install-skill.ps1 -TargetHost opencode -ProjectPath C:\work\your-project
```

---

## ⚡ 30 秒看懂流程

还不想直接拿自己的工作仓库测试？仓库自带的本地演示不读取你的文件，也不调用模型。先看证据地图：

```powershell
python skills/zongjie/scripts/demo.py
```

确认演示中的材料后，再看紧凑周报：

```powershell
python skills/zongjie/scripts/demo.py --confirmed
```

也可以把下面这段**完全虚构的演示材料**整段复制发给已经安装 Skill 的 Agent，体验真实的停顿流程：

```text
请使用 zongjie 处理下面这段虚构的工作记录，先停在 EVIDENCE_REVIEW_REQUIRED 给我列出两栏“证据地图”（指出哪些是有依据的完成事项、哪些数字缺少证据支撑），等我确认后再生成阶段复盘草稿：

- 12-03 提交 a1b2c3d：重构导出接口队列，拆分同步阻塞逻辑为异步任务
- 12-09 文档 notes/review.md：评审决定暂缓 PDF 渲染，优先保障 CSV 导出稳定性
- 12-15 提交 e4f5g6h：补齐超时重试与 12 个边界单元测试
- 口头印象：导出速度好像快了好几倍，线上客诉应该降了不少（还没拉监控报表确认）
```

> 预期效果：左栏只收录有日期、提交或文档依据的工作痕迹；右栏会把“速度好像快了好几倍、客诉降了不少”单独拎出来标为待确认项并停顿等待你回复。

完整步骤见 [快速开始](docs/quickstart.md)，可浏览的输入和输出见 [快速体验样例](examples/quickstart/)。

---

## 🧩 三个高频场景提示词（复制即用）

### 1. 年终汇报 / 阶段成果完整报告（自动整理 → 微操筛选 → 按文风出稿）

```text
请使用 zongjie，自动整理当前工程目录这一年的工作痕迹（Git 提交、需求/设计文档、聊天导出记录、测试日志和截图素材）。
先按模块和功能编号输出 EVIDENCE_REVIEW_REQUIRED 摘要让我微操（我需要排除非本人负责和不适合汇报的模块），确认后再按「管理述职风」生成带测试日志和截图清单的完整年终汇报。
```

### 2. 每周同步周报 + 顺手存阶段快照

```text
请使用 zongjie，根据这个项目本周的工作材料整理一份给团队同步的周报。
先列出 Evidence Map 让我确认，完成后生成进展摘要、风险与下周计划，并提示我如何保存为本地阶段快照。
```

### 3. 没有 Git 仓库：纯 Markdown / TXT 笔记或工程文件夹整理（产品 / 设计 / 研究 / 运营）

```text
请使用 zongjie 扫描我指定的本地 Markdown/TXT 文档目录（无需 Git），整理方案演进、关键决策、仍需确认的问题与下一步计划。
先输出 Evidence Map 等我删改敏感项后再生成阶段总结。
```

也可以直接运行独立文档扫描脚本：

```powershell
python skills/zongjie/scripts/scan_documents.py `
  --root "C:\work\project-notes" `
  --pattern "**/*.md" `
  --privacy strict `
  --budget detailed
```

---

## 🧭 核心演示与证据地图

Step 2 会强制停顿在 `EVIDENCE_REVIEW_REQUIRED`，把**有来源可查的客观痕迹**与**尚未证明的推断/冲突**左右拆开，用户删敏或补充数据后才进入 Step 3 成稿：

![Step 2 Evidence Map 脱敏演示预览（合成演示样例）](docs/assets/evidence-map-demo.png)

### 来源引用与严格校验

报告中的关键事实、数字、测试结果与配图资源支持绑定 5 类来源标识：

```text
[[event:<commit-sha>]]
[[doc:<relative-path>]]
[[chat:<relative-path>]]
[[log:<relative-path>]]
[[asset:<relative-path>]]
```

也支持命令行分模块整理与微操筛选（排除非本人模块、合并/重命名模块、补充真实指标并锁定文风）：

```powershell
# 1. 自动扫描整个工程目录并按模块聚合（支持全年 annual 预算）
python skills/zongjie/scripts/scan_workspace.py --workspace . --budget annual --out-file ..\workspace-evidence.json

# 2. 渲染带编号摘要并按需微操（例如排除 M3、合并模块、锁定文风）
python skills/zongjie/scripts/curate_summary.py --input ..\workspace-evidence.json --exclude-module M3 --style executive --confirm --plan-out ..\curated-plan.json
```

生成报告后可运行严格校验器，拦截未知引用（包括已被微操排除的条目）以及没有来源支撑的数字/影响性表述：

```powershell
python skills/zongjie/scripts/validate_report.py `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --strict
```

### 阶段快照累计与显式公开分享卡

确认无误的报告可保存到本地 `.zongjie/checkpoints/`（默认 `shareable_public: false`，不会公开）：

```powershell
python skills/zongjie/scripts/save_checkpoint.py `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --title "支付重试阶段" `
  --period "2026-W52" `
  --id pay-retry-w52 `
  --confirmed
```

跨周期汇总已确认快照（自动去重）：

```powershell
python skills/zongjie/scripts/rollup_checkpoints.py `
  --checkpoints-dir .\.zongjie\checkpoints `
  --out-file .\stage-rollup.md
```

仅当你确认某份快照已完全脱敏且手动将 `shareable_public` 改为 `true` 后，才可生成单文件 HTML 分享卡：

```powershell
python skills/zongjie/scripts/render_share_card.py `
  --checkpoint .\.zongjie\checkpoints\pay-retry-w52.json `
  --out-file .\pay-retry-card.html
```

---

## 🌐 宿主兼容与当前真实边界（`v0.2.0-alpha`）

| 维度 | 当前已验证状态 | 尚未验证 / 已知限制 |
| --- | --- | --- |
| **自动化检查** | `.\scripts\check-release.ps1` 与 `.\scripts\check-acceptance.ps1` 基线 **50/50** 项测试通过 | 自动测试仅验证工程逻辑，不代表真实用户长期留存 |
| **宿主验证** | **Codex CLI** 与 **OpenCode Terminal CLI** 完成端到端三步流程验证；通用 `skills` CLI 完成 Codex、Claude Code、Cursor、Gemini CLI、OpenCode 的安装映射冒烟验证 | Claude Code、Cursor、Gemini CLI 的端到端模型对话体验仍在收集真实反馈 |
| **支持材料** | 统一工程扫描（Git 仓库、需求/设计 Markdown/TXT、工程内脱敏聊天导出、**经两步授权导入的本机当前项目 Claude Code/Codex/OpenCode 会话摘要**、测试/开发日志、截图/演示资源）、独立文档扫描、手动粘贴脱敏文本 | 不抓取无本地文件的纯网页云端聊天库，暂不支持直接解析 Word/Excel/PPT 二进制文件 |
| **演示样例** | 仓库内置 [后端重构示例](examples/dev-backend-refactor/) 与 [五类岗位脱敏样例](examples/role-samples/)（工程/产品/设计/研究/运营） | 内置样例均为脱敏或合成演示材料，不代表真实商业收益证明 |

---

## 🔒 隐私与安全审计边界

- **只读与零依赖**：扫描脚本仅依赖 Python 3.8+ 标准库，默认只读、不主动联网、不读取业务源码全文。
- **可控范围与空气隔离预览**：支持显式指定 `--since`、`--until`、`--subpath`、`--author` 与 `--doc`；高敏场景可用 `--out-file` 将扫描 JSON 输出到仓库外，人工检查删敏后再交给模型。
- **严格隐私模式（默认开启）**：Git 与独立文档扫描器及工作包脚本均默认启用 `--privacy strict`，自动隐藏扫描输出中的本机仓库路径、文档根目录、作者邮箱，并对文档摘录中的常见邮箱、密钥样式、手机号与 Windows 路径脱敏，同时默认排除 `.opencode`、`.claude`、`.codex`、`.agents` 等 Agent 运行目录。确需保留本机路径或邮箱时可显式传入 `--privacy standard`；文档相对路径仍用于来源定位。
- **诚实告知云端数据流**：常见敏感文件名和配置路径会被尽力过滤，但**不能保证 100% 自动识别全部秘密**；且**一旦扫描摘要或粘贴文本进入宿主会话，内容仍会发往你所配置的模型服务（云端 API 或本地模型）**。试用前请务必使用公开项目或已脱敏材料。

完整安全策略与数据流说明见 [SECURITY.md](SECURITY.md)。

---

## 🧪 示例、评测与开发检查

- [快速开始与严格隐私模式](docs/quickstart.md)
- [快速体验样例](examples/quickstart/)
- [跨宿主 Agent 工作包](docs/quickstart.md#任意-agent-的兼容路径)
- [自动验收脚本](scripts/check-acceptance.ps1)
- [后端认证与限流复盘示例](examples/dev-backend-refactor/)
- [工程、产品、设计、研究、运营五类脱敏样例](examples/role-samples/)
- [公开仓库跨类型评测](evals/public-repos/README.md)
- [OpenCode Beta 重放记录](evals/opencode/replay-record.md)
- [通用安装器冒烟验证](evals/host-install/README.md)
- [用户试用协议和反馈模板](evals/user-trial/)
- [发布检查清单](RELEASE-CHECKLIST.md)

运行本地完整发布检查：

```powershell
.\scripts\check-release.ps1
```

---

## 🤝 参与贡献与反馈

如果你试用了 `zongjie`，如果它帮你找回哪怕 1 项容易遗忘的工作，欢迎点个 ⭐ **Star** 支持！也欢迎通过 [Issues](https://github.com/haochase/ZongJie/issues) 或 [CONTRIBUTING.md](CONTRIBUTING.md) 参与：

- 提交你在 Claude Code / Cursor / Codex / OpenCode 上的真实踩坑或兼容报告
- 贡献脱敏后的岗位工作流样例与提示词模板
- 报告来源绑定、作者归因或敏感路径过滤问题

---

## 📜 许可证

本项目使用 [MIT License](LICENSE)。

---

<a id="english-quickstart"></a>

## 🌐 English Quickstart

**`zongjie`** (`v0.2.0-alpha`, MIT) is an **agent-agnostic, source-verified work recap & retrospective Skill** for Claude Code, Codex CLI, OpenCode, Cursor, Gemini CLI, and other [Agent Skills](https://agentskills.io/)-compatible agents.

Instead of letting an LLM hallucinate vague achievements or inflated metrics, `zongjie` enforces a **3-step auditable workflow**:

1. **Read-Only Local Scan (Zero Third-Party Dependencies)**: Uses pure Python 3.8+ standard-library scripts to inspect user-selected local Git history (`--no-merges`, author/date/subpath filters) or standalone Markdown/TXT notes without reading full source code or making network calls.
2. **Mandatory Evidence Map Hard-Stop (`EVIDENCE_REVIEW_REQUIRED`)**: Splits verified traces (`[[event:<commit-sha>]]`, `[[doc:<relative-path>]]`) from unproven claims, missing metrics, and conflicts so you can redact sensitive items or add real numbers before drafting.
3. **Source-Linked Drafts, Strict Validation & Local Checkpoints**: Generates editable retrospectives and concise summaries, validates citations with `validate_report.py --strict`, and optionally saves confirmed snapshots to `.zongjie/checkpoints/` for cross-period rollups.

### Install (One Command)

```bash
npx skills add haochase/ZongJie --skill zongjie
```

Or ask your coding agent directly:
> Install the open-source Agent Skill `zongjie` from `https://github.com/haochase/ZongJie` (`npx skills add haochase/ZongJie --skill zongjie`), then guide me through a quick trial on sanitized notes or a public repo.

### Try in 30 Seconds

Ask your agent:
> Use `zongjie` to review the last 30 days of this repository for an engineering retrospective. Show the scan scope first and stop at `EVIDENCE_REVIEW_REQUIRED` with a two-column Evidence Map before writing the final draft.

### Security & Verification Status

- **Auditability**: Zero `pip` dependencies; all scripts under `skills/zongjie/scripts/` use Python 3.8+ stdlib only and support air-gapped `--out-file` JSON preview outside the repo.
- **Privacy Note**: Content sent into your agent chat still goes to your configured LLM provider; always start with public repos or sanitized notes.
- **Verified Baseline**: `50/50` automated checks passing (`.\scripts\check-release.ps1` & `.\scripts\check-acceptance.ps1`); supports unified workspace module scanning (`scan_workspace.py`), opt-in project-scoped local Agent chat discovery (`discover_agent_chats.py`), interactive module/feature curation (`curate_summary.py`), annual report style guide, and 5-type citation validation (`event/doc/chat/log/asset`).
