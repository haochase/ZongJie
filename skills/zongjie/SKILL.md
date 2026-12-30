---
name: zongjie
description: 用于自动整理工程目录中的 Git 提交、需求变更/设计文档、脱敏 Agent 聊天记录、开发测试日志与截图素材，先生成可按模块微操筛选的结构化工作摘要，再按用户指定文风输出带证据资源的年终汇报、阶段复盘、周报和作品说明。 Use for annual reviews, year-end reports, stage retrospectives, weekly updates, and deliverable summaries: auto-organizes workspace traces by module, supports interactive curation to exclude out-of-scope items, and drafts style-matched reports with linked logs and visual assets.
---

# zongjie

面向真实用户的三段式证据化工作总结 Skill：**自动整理工程痕迹 → 分模块微操筛选 → 按指定文风生成带证据资源的完整汇报**。

默认只读、默认严格隐私（`--privacy strict`）、零第三方 Python 依赖；先核对证据摘要，再动笔写完整汇报。

## 开箱即用原则（Zero-Friction First Use）

当用户刚安装完本 Skill 或直接提出“帮我总结这个项目这一年/这一阶段的工作，写一份年终汇报/周报”时：
- **不要抛出一堆命令行参数或技术术语考用户**（不要默认问 budget、JSON 字段或模式文件名）。
- 用 **最多 1 轮极简大白话确认**（如果用户已经说过，直接跳过进入扫描）：
  1. **范围与归属**：统计哪个时间段（例如全年 / 最近一季度 / 本周）？是否只看你自己负责的提交（或告诉我你的 Git 名字/邮箱）？是否有额外的聊天记录导出或测试日志/截图文件夹想一起纳入？
  2. **读者与文风**：这份汇报给谁看（如技术总监/老板/团队/老师），希望什么风格（如管理述职风、硬核技术风、通俗业务风、PPT 分页大纲风，或你的自定义要求）？

## 工作模式路由

根据用户目标自动选择对应模式契约（无需用户记模式名）：

- **年终汇报 / 述职答辩（`annual-report`）**：加载 `references/modes/annual-report.md` + `references/style-guide.md`。面向一整年或大阶段成果，按模块完整展开并挂载测试日志与截图资源。
- **每周同步（`weekly`）**：加载 `references/modes/weekly.md`。紧凑短周报，适合高频日常留痕。
- **项目/模块复盘（`retrospective`）**：加载 `references/modes/retrospective.md`。突出背景、关键决策、验证与遗留风险。
- **成果/作品说明（`portfolio`）**：加载 `references/modes/portfolio.md`。适合客户、面试官或公开作品集。
- **显式公开分享（`share`）**：加载 `references/modes/share.md`。仅处理已人工确认 `shareable_public: true` 的本地快照。
- **本地无风险演示（`demo`）**：运行 `python "<skill-dir>/scripts/demo.py"`（不读用户文件、不调模型），`--confirmed` 展示确认后的紧凑周报。

## 三段式状态机（严禁跳步）

设 `<skill-dir>` 为当前 `SKILL.md` 所在目录。按顺序执行三步，**在用户完成 Step 2 摘要微操并确认之前，严禁生成最终完整汇报稿件**。

### Step 1: 自动全痕迹采集与分模块整理

优先调用统一工程扫描器 `scripts/scan_workspace.py`，一键自动探测当前工程目录（兼容 Git 仓库与无 Git 纯文档目录），按模块（`M1`、`M2`…）与功能点（`M1-F1`…）聚类以下 5 类痕迹：
1. Git 提交历史（`event:<sha>`，自动 `--no-merges` 并标注作者归属）
2. 需求变更、架构设计、评审纪要与项目文档（`doc:<path>`）
3. 工程内脱敏聊天导出目录、用户 `--chat`/`--chat-dir` 指定的对话文件，以及**经用户两步明确授权后**导入的本机当前项目 Agent 会话摘要（`chat:<path>`）
4. 开发测试日志与验收报告（`log:<path>`，自动提取通过数/关键摘要）
5. 截图、流程图与演示素材（`asset:<path>`，供最终汇报直接配图）

**本机项目级 Agent 会话两步授权流程（可选增强）**：
- 如用户希望纳入平时在 Codex CLI、Claude Code、OpenCode 中针对**当前工程目录**的本地对话痕迹，先运行元数据探测（**只列文件数、Agent 类型和日期，绝不读取正文，绝不碰其他项目**）：
  ```powershell
  python "<skill-dir>/scripts/discover_agent_chats.py" --workspace <project-dir>
  ```
- 将探测到的条数与时间范围告知用户，**只有在用户明确同意后**，才在下方 `scan_workspace.py` 命令中追加 `--include-local-chats`（只读提取脱敏后的任务主题与阶段结论，绝不导出完整原始日志）。

推荐调用方式（输出 JSON 写到目标工程之外的临时目录，保持对工程严格只读）：

```powershell
python "<skill-dir>/scripts/scan_workspace.py" `
  --workspace <project-dir> `
  [--since YYYY-MM-DD] [--until YYYY-MM-DD] `
  [--author <name-or-email>] `
  [--include-local-chats] [--chat-dir <exported-dir>] `
  [--chat <exported-chat-file>] [--log <test-log-file>] [--asset <screenshot-file>] `
  --budget annual `
  --privacy strict `
  --out-file <outside-dir>\zongjie-workspace.json
```

- 扫描前向用户简短汇报读取目录、时间范围、作者筛选与默认排除规则（自动过滤 `.env`/密钥等敏感文件与 `.opencode`/`.claude`/`.codex`/`.agents` 运行目录）。
- 若只需单独扫单仓库 Git 或指定文档，仍可调用 `scripts/scan_git_repo.py` 或 `scripts/scan_documents.py`（均默认 `--privacy strict`）。
- 若当前宿主不支持自动执行 Python，提示用户运行 `git log --author="<name>" --since="YYYY-MM-DD" --stat --no-merges` 或粘贴脱敏材料；降级模式禁止声称已扫描本地目录。

### Step 2: 分模块摘要微操与硬停顿（`EVIDENCE_REVIEW_REQUIRED`）

先加载 `references/evidence-rubric.md`。**HARD RULE**：在用户确认微操结果前，禁止生成完整年终汇报或加载 `references/profiles/developer.md`。

1. 调用 `scripts/curate_summary.py` 把扫描结果渲染为带编号的结构化分模块摘要，并保存微操工作单：
   ```powershell
   python "<skill-dir>/scripts/curate_summary.py" `
     --input <outside-dir>\zongjie-workspace.json `
     [--style executive|technical|business|ppt-outline|oral-script] `
     [--custom-style "<用户自定义文风>"] `
     [--audience "<目标读者>"] `
     --plan-out <outside-dir>\zongjie-plan.json
   ```
2. 向用户展示摘要，**首行必须是精确 token `EVIDENCE_REVIEW_REQUIRED`**，内容必须清晰呈现：
   - 每个模块编号（`M1`、`M2`…）与功能编号（`M1-F1`…）、涉及作者及对应来源；
   - 每个模块关联的测试日志（`[[log:...]]`）与可附截图素材（`[[asset:...]]`）；
   - 「尚未证明的结果、作者归属疑问与待确认指标」清单；
   - **直观的微操引导**：告诉用户可以直接用自然语言做任意微操（可连续多轮）：
     - 排除非本人范围或不适合汇报的模块/功能（映射至 `--exclude-module` / `--exclude-item` / `--keep-author`）；
     - 合并或重命名模块（映射至 `--merge M1,M2=新模块名` / `--rename M1=新名称`）；
     - 为指定模块补充真实业务指标或修改汇报文风（映射至 `--add-note` / `--style` / `--custom-style`）。
3. **STOP IMMEDIATELY**：等待用户回复微操指令或确认。每当用户提出增删改要求时，重新调用 `curate_summary.py` 更新 `zongjie-plan.json` 并展示更新后的摘要；直到用户明确同意生成最终汇报时，调用 `curate_summary.py --input <outside-dir>\zongjie-plan.json --confirm --plan-out <outside-dir>\zongjie-confirmed.json` **物理裁剪已排除项**，再进入 Step 3。

### Step 3: 生成完整汇报稿件、挂载证据并严格校验

只有在用户完成微操确认（或明确跳过）后，才加载目标模式契约（年终场景为 `references/modes/annual-report.md`）与 `references/style-guide.md`（若为单仓工程复盘可配合 `references/profiles/developer.md`）：

1. **只使用确认裁剪后的剩余模块与来源**（严禁复活任何已排除的模块或功能点）。
2. **严格对齐用户文风**：按用户在 Step 1/Step 2 提出的语气、结构、读者偏好写作。
3. **绑定全量证据与素材**：关键事实、数字和结果使用 `[[event:<sha>]]`、`[[doc:<path>]]`、`[[chat:<path>]]`、`[[log:<path>]]`、`[[asset:<path>]]` 绑定来源；每个核心模块附带对应的测试日志摘要与推荐插入汇报/PPT 的截图资源路径。
4. **自动严格校验**：生成后优先运行校验器，修正未知引用，将无依据数字补齐来源或改为待确认表述：
   ```powershell
   python "<skill-dir>/scripts/validate_report.py" `
     --report <report.md> `
     --evidence <outside-dir>\zongjie-confirmed.json `
     --strict
   ```

## 跨宿主降级与阶段沉淀

- **跨宿主工作包**：当目标 AI 不能自动发现 Skill 时，运行 `python "<skill-dir>/scripts/prepare_prompt.py" --workspace <project-dir> --mode annual-report --style "<文风>" --out-file <outside-dir>\zongjie-prompt.md`，把生成的 Markdown 粘贴给任意模型即可。
- **阶段快照沉淀**：报告确认后，可选用 `scripts/save_checkpoint.py --confirmed` 存入 `.zongjie/checkpoints/`（默认 `shareable_public: false`），后续用 `scripts/rollup_checkpoints.py` 跨周期去重汇总；仅当用户人工复核脱敏并显式改为 `shareable_public: true` 后，才可用 `scripts/render_share_card.py` 生成单文件 HTML 分享卡。

## 隐私与诚信底线

- 默认只读、不联网、不读业务源码全文、默认 `--privacy strict`；绝不自动抓取全局私人聊天记录，仅处理工程内显式导出或用户提供的脱敏对话文件。
- 文件名与正则脱敏属尽力而为，不能宣称 100% 自动脱敏；进入 AI 对话的摘要仍会发往用户配置的模型服务。
- 严禁把提交数、文件数、代码行数改写成业务成果；严禁编造未经用户确认的性能/业务收益指标。
