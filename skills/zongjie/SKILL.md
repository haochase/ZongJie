---
name: zongjie
description: 用于把用户选定的 Git、Markdown/TXT 或粘贴材料整理成有来源的周报、项目复盘、述职摘要和下一步计划。先展示可核对的 evidence map，等待用户确认后生成紧凑或详细草稿。适用于工程、产品、设计、研究、运营、教育和其他 AI 辅助工作。 Use for source-linked weekly updates, project retrospectives, work summaries, and next-step plans from user-selected Git or Markdown/TXT materials.
---

# zongjie

把用户提供的工作材料整理成可核验的阶段总结。当前版本优先读取本地 Git 提交、独立 Markdown/TXT 材料和用户提供的 AI 协作片段，也可以处理用户直接粘贴的材料。默认只读、先证据地图后写报告。宿主可以是任意支持 Agent Skills 或本地命令的 AI 工作流。

## Product modes

先根据用户意图选择最小工作模式：

- **demo**：使用仓库内的虚构材料理解完整流程，不读取用户文件，也不调用模型。
- **weekly**：优先生成短周报，保留完成事项、未验证结果、风险和下一步。
- **retrospective**：生成完整项目或阶段复盘。
- **portfolio**：生成作品说明、成果摘要或面向指定读者的版本。
- **share**：只处理用户明确确认、允许公开的阶段快照。

第一次真实使用优先使用 `weekly`。先完成 Evidence Map 确认，再生成紧凑版本，用户需要更完整内容时再扩展为详细复盘。

仓库内的本地演示命令是 `python "<skill-dir>/scripts/demo.py"`。它只展示虚构材料，默认停在 Evidence Map。加上 `--confirmed` 可以查看紧凑周报示例。演示模式不读取用户文件，也不代表真实项目结果。

## State machine

按顺序执行三个步骤。每一步结束条件都必须满足，不能在 Step 2 同一轮生成报告。

### Step 1: Scope & Privacy Check

缺少信息时最多问三个简短问题。

1. 目标仓库路径、时间范围，或要看的子目录是什么？
2. 你的角色与负责边界是什么，读者是谁？
3. 是否补充项目文档或 Agent 对话片段？是否需要高敏 `--out-file` 空气隔离预览？

扫描前先展示以下清单，让用户能复核。

- read scope：`--repo`、`--since`、`--until`、`--subpath` 与可选 `--doc`
- author filter：显式 `--author`，或脚本选出的 `scan_meta.author_filter`
- exclusion rules：`scan_meta.excluded_patterns`、敏感路径计数与警告

仓库在当前工作区之外，或需要写入任何文件时，展示目标路径和写入文件清单，并等待用户明确确认。`scan_git_repo.py` 默认只读。高敏预览使用工作区外的 `--out-file`，只把脱敏后的统计摘要写到 stdout。

扫描命令调用本技能目录下的 `scripts/scan_git_repo.py`（设 `<skill-dir>` 为当前 `SKILL.md` 所在目录）：`python "<skill-dir>/scripts/scan_git_repo.py" --repo <path> [--author <name-or-email>] [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--subpath path] [--doc <relative-doc-path>] [--budget compact|standard|detailed] [--privacy standard|strict] [--out-file <preview-json-path>]`。

高敏项目使用 `--privacy strict`，隐藏扫描输出中的本机仓库路径和作者邮箱。`--out-file` 仍应写到仓库外，并在交给模型前人工检查内容。

没有 Git 仓库时，可以调用 `scripts/scan_documents.py --file <path> [--file <path>]` 或 `scripts/scan_documents.py --root <directory> --pattern "**/*.md" --privacy strict` 读取用户显式选择的 Markdown/TXT 材料。该脚本同样只读，并提供 `source_id` 供报告引用。

若 Python 不可用，提供这个只读降级命令或请用户粘贴结果。

```bash
git log --author="<name-or-email>" --since="YYYY-MM-DD" --until="YYYY-MM-DD" --stat --no-merges
```

降级模式只能处理用户提供的文本。禁止声称已经访问本地目录、读取文件或完成扫描。

### Step 2: Evidence Map Hard Stop

先加载 `references/evidence-rubric.md` 与 `references/modes/milestone-project.md`。**HARD RULE**：在用户回复本步骤前，禁止读取 `references/profiles/developer.md`。

输出第一行必须是精确 token `EVIDENCE_REVIEW_REQUIRED`。使用两栏结构。

| 已完成的工作痕迹 (Observed Traces) | 尚未证明的结果与待确认项 (Unproven Outcomes, Inferences & Conflicts) |
| --- | --- |
| 逐条引用 `candidate_events[].commit`、`date`、`title`、`touched_paths_sample`、`candidate_modules`、`source_type`，以及 `document_sources[].path`、`role`、`headings`、`excerpt` | 标注 `candidate_interpretation`、`claimed_outcome`、缺失指标、作者冲突、`scan_meta.warnings` 与 `repo_top_authors` |

同时列出扫描范围、`observed_stats`、候选事件排序信号和每条来源路径。`background_context_only` 只能作为术语背景。`signal_quality: "low"` 只能降低确定性并转成问题。

只问 1–3 个能改变结果的补充问题。提醒用户可以删除敏感条目，也可以直接跳过问题进入草稿。**STOP IMMEDIATELY (end turn without writing the 800-word report)**，不能写口头摘要或读取 developer profile。

### Step 3: Report Generation

只有用户确认、补充或明确跳过 Step 2 问题后，才加载 `references/profiles/developer.md`。按该模板生成约 800 字项目阶段复盘和不超过 300 字的口头/周报摘要。关键事实、数字、结果和影响性表达必须使用 `[[event:<commit-sha>]]` 或 `[[doc:<relative-path>]]` 绑定来源。保留来源、限制、冲突和未验证状态。跳过问题时使用有边界的表述，例如“材料显示完成了相关开发，具体线上效果待补充”。

## JSON citation contract

只引用扫描器实际输出的键。顶层键是 `scan_meta`、`observed_stats`、`candidate_events`、`document_sources`。扫描元数据包括 `repo`、`author_filter`、`author_filter_classification`、`time_range`、`subpath`、`warnings`、`repo_top_authors`、`excluded_patterns`、`excluded_sensitive_count`、`budget`、`release_markers`、`metrics`。统计键包括 `commits_scanned`、`files_touched`、`active_weeks`、`candidate_modules`、`candidate_events_total`、`candidate_events_returned`、`candidate_events_omitted`。

候选事件键包括 `source_id`、`source_refs`、`commit`、`date`、`author`、`author_classification`、`title`、`files_touched`、`source_type`、`touched_paths_sample`、`candidate_modules`、`signal_quality`、`signals`、`rank_score`。文档来源键包括 `source_id`、`source_refs`、`path`、`role`、`headings`、`excerpt`、`line_count`、`excerpt_line_start`、`excerpt_line_end`。不要把统计数量写成业务结果。

扫描器也会为候选事件和文档提供稳定的 `source_id`。报告中的事实、数字和结果句使用 `[[event:<commit-sha>]]` 或 `[[doc:<relative-path>]]` 引用来源。可以使用 `python "<skill-dir>/scripts/validate_report.py" --report <report.md> --evidence <scan.json> --strict` 检查引用是否存在，以及是否有无引用的数字或结果性表达。

Step 3 生成完成后，优先运行报告校验器。发现未知引用时必须修正。发现无引用的数字、性能、用户、上线或影响性表达时，补来源或改成待确认表述。

### Flash and checkpoint reuse

用户确认报告后，如果希望在后续周报或项目汇总中复用，可以加载 `references/modes/flash.md`，使用本技能目录下的 `scripts/save_checkpoint.py` 保存阶段快照：

```powershell
python "<skill-dir>/scripts/save_checkpoint.py" `
  --report .\stage-report.md `
  --evidence .\stage-preview.json `
  --title "支付重试阶段" `
  --period "2026-W52" `
  --confirmed
```

多个已确认快照可以使用 `scripts/rollup_checkpoints.py` 汇总。快照默认写入 `.zongjie/checkpoints/`，并标记 `shareable_public: false`。

### Audience variants

当用户指定团队、负责人、客户、作品集或个人成长等读者时，加载 `references/modes/audience-variants.md` 调整结构和语气。所有版本继续复用同一组来源、事实、冲突和未验证边界。

## Privacy and writing boundary

默认不读源码全文，不联网，不改业务目录。敏感信息先从证据地图删除或降级，再进入 Step 3。事实、推断和自述结果必须分层。不得使用未经核验的指标、代码行数炫耀或企业套话。
