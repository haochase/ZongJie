# zongjie 快速开始

## 先看完整工作流

仓库自带的演示模式只使用虚构材料，不读取你的文件，也不会调用模型。

```powershell
python skills/zongjie/scripts/demo.py
```

你会先看到 `EVIDENCE_REVIEW_REQUIRED` 和两栏证据地图。确认演示中的材料后，再运行：

```powershell
python skills/zongjie/scripts/demo.py --confirmed
```

这一步会展示一份紧凑周报，包含已完成事项、仍需确认的结果和下一步。

## 安装 Skill

```bash
npx skills add haochase/ZongJie --skill zongjie
```

也可以把 `skills/zongjie` 复制到宿主支持的 Skill 目录。

## 第一次真实使用

建议从本周工作记录开始。把下面的提示词发给已经安装 Skill 的 Agent：

```text
请使用 zongjie，根据这个项目本周的工作材料整理一份给团队同步的周报。
先展示扫描范围和 Evidence Map，标出有来源的工作痕迹、待确认的结果和冲突。
等我确认后，再生成一份简洁周报、风险和下周计划。
```

如果使用本地 Git 仓库，补充仓库路径、时间范围、作者和目标读者。没有 Git 仓库时，可以提供用户明确选择的 Markdown/TXT 文件或目录。

## 年终汇报三步完整流程（自动整理 → 微操筛选 → 按文风出稿）

如果你需要总结一个大阶段或一整年的工程成果（包含 Git 提交、需求/设计文档、脱敏 Agent 聊天导出、测试日志与截图资源），可以直接用统一扫描 + 微操工作流：

```powershell
# 0.（可选）仅探测本机是否有属于当前项目的 Claude Code / Codex / OpenCode 会话（只列元数据，不读正文）
python skills/zongjie/scripts/discover_agent_chats.py --workspace <project-root>

# 1. 自动扫描整个工程目录并按模块（M1/M2...）与功能点（M1-F1...）聚类（经确认后可加 --include-local-chats）
python skills/zongjie/scripts/scan_workspace.py `
  --workspace <project-root> `
  --budget annual `
  --out-file <outside-dir>\zongjie-workspace.json

# 2. 生成可微操摘要，按编号排除非本人/不适合汇报的模块或功能，并锁定文风
python skills/zongjie/scripts/curate_summary.py `
  --input <outside-dir>\zongjie-workspace.json `
  --exclude-module M3 `
  --exclude-item M1-F2 `
  --style executive `
  --confirm `
  --plan-out <outside-dir>\zongjie-confirmed.json
```

确认后将 `zongjie-confirmed.json` 交给 Agent 按 `annual-report` 模式与你指定的文风生成完整汇报稿件，并运行 `validate_report.py --strict` 校验全部 `event/doc/chat/log/asset` 引用。

## 任意 Agent 的兼容路径

如果你的 Agent 不会自动发现 Skill，先生成一个严格隐私的工作包，再把生成的 Markdown 文件完整粘贴给 Agent：

```powershell
python skills/zongjie/scripts/prepare_prompt.py `
  --workspace <project-root> `
  --mode annual-report `
  --style "管理述职风" `
  --out-file <outside-dir>\zongjie-agent-prompt.md
```

工作包包含扫描范围、可核对来源、待确认边界和周报输出契约。它不会调用模型，也不会把文件写入被扫描的仓库。

没有 Git 仓库时，改用文档目录：

```powershell
python skills/zongjie/scripts/prepare_prompt.py `
  --root <notes-directory> `
  --pattern "**/*.md" `
  --mode weekly `
  --out-file <outside-root>\zongjie-agent-prompt.md
```

`share` 模式需要已有的 `shareable_public: true` 快照。先人工检查快照，再使用 `render_share_card.py` 生成公开文件。

## 严格隐私模式（默认开启）

`scan_git_repo.py`、`scan_documents.py` 和 `prepare_prompt.py` 均默认启用严格隐私模式（`--privacy strict`），会在扫描输出中隐藏本机仓库路径、文档根目录、作者邮箱，并对文档摘录中的常见邮箱、密钥样式、手机号及 Windows 路径执行脱敏，同时自动排除 `.opencode`、`.claude`、`.codex`、`.agents` 等 Agent 运行目录（文档相对路径仍用于来源定位）。仅在确需保留本机路径与邮箱做本地分析时，再显式传入 `--privacy standard`。

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo . `
  --privacy strict `
  --out-file <outside-repo>\zongjie-preview.json
```

独立文档扫描也支持严格模式：

```powershell
python skills/zongjie/scripts/scan_documents.py `
  --root <notes-directory> `
  --privacy strict `
  --out-file <outside-repo>\zongjie-docs.json
```

进入 Agent 会话的内容仍会发送到你配置的模型服务。第一次使用请优先选择虚构、公开或已脱敏材料。

## 确认后的输出

确认 Evidence Map 后，优先请求紧凑版本：

```text
确认以上范围。请先生成一份简短周报，只保留完成事项、未验证结果、风险和下周计划。所有数字和结果继续保留来源引用。
```

需要更完整的材料时，再请求项目复盘、述职摘要或作品集说明。

## 相关样例

- [快速体验样例](../examples/quickstart/)
- [工程、产品、设计、研究和运营样例](../examples/role-samples/)
- [公开演示素材](assets/)
