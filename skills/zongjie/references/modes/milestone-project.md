# Milestone project mode

## Step 2 Evidence Map 模板

Step 2 的首行固定为 `EVIDENCE_REVIEW_REQUIRED`。随后按下列顺序输出。

```markdown
## 扫描范围
- repo: scan_meta.repo
- time: scan_meta.time_range.since ~ scan_meta.time_range.until
- subpath: scan_meta.subpath
- author: scan_meta.author_filter
- exclusions: scan_meta.excluded_patterns

## 已完成的工作痕迹 (Observed Traces)
| 提交/文档来源 | 观察到的内容 | 可复核字段 |
| --- | --- | --- |
| candidate_events[].commit | 原始标题、日期、路径样本 | date, title, touched_paths_sample, candidate_modules |
| document_sources[].path | 标题与摘录 | role, headings, excerpt |

## 尚未证明的结果与待确认项 (Unproven Outcomes, Inferences & Conflicts)
| 项目 | 状态 | 需要确认 |
| --- | --- | --- |
| 结果或指标 | inferred / self_reported / unknown | 用户补充来源或确认跳过 |
```

引用必须使用实际 `commit`、路径、标题和文档路径。`rank_score` 和 `signals` 只说明候选排序，不说明价值。

Step 3 的正式报告使用 `[[event:<commit-sha>]]` 和 `[[doc:<relative-path>]]` 绑定来源。若扫描预算截断候选事件，必须展示 `candidate_events_total`、`candidate_events_returned` 和 `candidate_events_omitted`，避免用户误以为候选列表覆盖全部提交。

## 作者不匹配警告

当 `scan_meta.warnings` 含有作者匹配为零，或 `repo_top_authors` 显示多个作者而 `author_filter` 为空时，显示以下警告，并暂停个人归因。

> 作者归因待确认。`scan_meta.repo_top_authors` 显示：`author` 与 `commits`。当前筛选为：`scan_meta.author_filter`。请确认别名、负责边界或新的 `--author` 值。

## 冲突处理表

| 冲突 | 处理 | 报告写法 |
| --- | --- | --- |
| Git 标题与文档叙述不一致 | 并列引用，优先保留可定位痕迹，询问用户 | “提交显示 A，文档记录 B，归因待确认” |
| 多作者或别名不明 | 暂停个人成果归因，确认筛选 | “仓库存在多作者，当前归因未确认” |
| `background_context_only` 与本期事件混淆 | 文档只作背景，不列为本期完成 | “旧文档提供背景术语” |
| `signal_quality: "low"` | 降低确定性并提问 | “提交标题信息不足，具体内容待确认” |
| 用户自述无外部来源 | 标记 `self_reported`，保留 `user_verified: false` | “用户说明……，量化依据待补充” |

## 跳过问题后的 Step 3

用户可以删除敏感条目或直接跳过补充问题。报告仍需保留缺口，例如“材料显示完成了相关开发，具体线上效果待补充”。不得用“已显著提升”“节省了 X 小时”等替用户补齐结果。
