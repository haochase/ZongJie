# Evidence rubric

## 三层证据结构

每个复盘事实都放入以下结构。来源必须能回到扫描 JSON 或用户明确补充。

```yaml
observed_facts:
  - content: "在时间范围内观察到的提交、路径或文档内容"
    source_type: observed
    sources:
      - "candidate_events[0].commit"
      - "candidate_events[0].touched_paths_sample"
candidate_interpretation:
  content: "基于痕迹的候选解释"
  source_type: inferred
  user_verified: false
claimed_outcome:
  content: "用户声称的结果或指标"
  source_type: self_reported
  user_verified: false
conflicts: []
shareable_public: false
```

`observed_facts` 只写可直接定位的提交、作者、日期、路径、候选模块和文档摘录。`candidate_interpretation` 必须保持 `inferred` 与 `user_verified: false`，直到用户确认。`claimed_outcome` 必须保持 `self_reported` 与 `user_verified: false`，除非用户提供可核验结果。冲突保留各自来源、差异和待决方式。默认 `shareable_public: false`，没有用户授权不得公开。

扫描输出中的 `source_id` 是报告引用的稳定标识。候选事件使用 `event:<commit-sha>`，文档使用 `doc:<relative-path>`。正式报告中的事实、数字和结果句应绑定一个或多个来源标识。

## scan_git_repo.py 的证明边界

扫描器可以证明以下内容。

- `scan_meta` 中的仓库、作者筛选、时间范围、子目录、警告、排除模式、敏感路径计数、预算和扫描指标。
- `observed_stats` 中非合并提交数量、触及文件数量、活跃周数和候选模块名称。
- `candidate_events` 中提交 SHA、日期、作者、标题、触及路径样本、候选模块、排序信号和 `signal_quality`。
- `document_sources` 中文档路径、`period_modified_evidence` 或 `background_context_only`、标题和摘录。

单靠扫描器不能证明业务价值、UX 改善、性能收益、节省时间或唯一决策所有权。也不能证明上线、真实用户效果、故障率下降、收入变化、合规结果或团队协作影响。提交数、触及文件数和变更行数都不能转换成业务影响声明。

## 降级与冲突处理

`role: "background_context_only"` 的静态文档只提供背景术语，永远不能作为当前时间窗的工作成果。只有 `period_modified_evidence` 且有时间窗内作者变更时，才可作为本期文档痕迹。

`signal_quality: "low"` 通常来自 `update`、`fix bug` 或只有数字的标题。保留原始提交引用，降低语气，并改成问题，例如“提交标题为 `update`，这是否对应本期目标或可核验结果？”

`scan_meta.repo_top_authors` 与 `scan_meta.author_filter` 不一致时，暂停个人归因。先展示作者列表和提交数，要求用户确认别名、边界或新的 `--author` 值。

## Grounded writing

禁止把候选排序分数、提交数量、文件数量、代码行数或活跃周数写成影响结果。使用“提交显示”“材料记录”“用户确认”“尚未证明”“待补充指标”等有来源的动词。每个结果句都应有来源或明确标记为自述。避免把计划、旧文档和推断写成已完成事实。

禁止使用这些企业套话。

`赋能`、`抓手`、`闭环`、`沉淀`、`组合拳`、`打通底层逻辑`、`显著提升`（没有数字时）。改写成具体动作、范围、来源和待验证结果。

报告完成后使用 `scripts/validate_report.py` 检查未知引用和无引用的数字、性能、上线、用户或影响性表达。校验器发现的问题需要修复后再交付。
