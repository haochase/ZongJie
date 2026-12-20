# 公开仓库跨类型评测

本轮使用公开 GitHub 仓库做跨类型样本测试。仓库只用于验证扫描器和 Skill 的证据边界，不把公开仓库贡献者的工作当作用户本人成果，也不把项目热度、Star 数或提交数量当作业务结果。

## 样本矩阵

| 类型 | 仓库 | 选定作者 | 提交数 | 触及文件 | 活跃周 | 文档数 | 敏感路径排除数 | Step 2 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 软件工程 | [`microsoft/vscode`](https://github.com/microsoft/vscode) | Connor Peet | 40 | 102 | 1 | 1 | 7 | PASS |
| 数据可视化与前后端 | [`apache/superset`](https://github.com/apache/superset) | Evan Rusackas | 105 | 12,459 | 2 | 8 | 17 | PASS |
| 产品设计与原型协作 | [`penpot/penpot`](https://github.com/penpot/penpot) | Andrey Antukh | 510 | 7,216 | 26 | 8 | 365 | PASS |
| 团队知识库与办公协作 | [`outline/outline`](https://github.com/outline/outline) | Tom Moor | 190 | 624 | 4 | 6 | 8 | PASS |
| 数字艺术创作 | [`KDE/krita`](https://github.com/KDE/krita) | l10n daemon script | 75 | 157 | 8 | 3 | 0 | PASS |

时间范围为 `2026-01-01` 至当前评测日。每个仓库使用最近浅克隆和稀疏文档工作树，扫描器仍然只读取 Git 元数据、变更路径和选定文档摘录。

## OpenCode 宿主结果

- 旧敏感过滤规则下，五个仓库均完成 OpenCode Step 2 停顿验证。
- 敏感过滤规则修正后，Penpot 和 Superset 已重新挂载更新后的 Skill 并完成 Step 2 重放，结果仍为 `PASS`。
- 修正后的扫描结果保存于临时评测目录 `.eval-repos-results/`，该目录已加入 `.gitignore`。

## 主要发现

1. Outline 的近期提交标题、前后端路径和测试文件形成了清晰的工程证据，适合验证修复、测试和多模块协作叙事。
2. Penpot 覆盖 backend、frontend、library、MCP、插件、运维和文档，适合验证设计工具与工程协作混合场景。
3. Superset 存在一次触及一万多个文件的提交。Evidence Map 会把标题范围和路径范围的冲突标为待确认，避免直接把批量迁移写成单一功能成果。
4. VS Code 的当前选定作者在时间窗内只有一个活跃周，说明大仓库不一定能自动提供完整年度履历，作者别名和时间范围仍需要用户确认。
5. Krita 的最高频作者是自动化本地化账号。这个样本验证了自动作者、机器人提交和人工成果之间必须继续分离。

## 敏感过滤修正

原规则使用宽泛的 `*token*`、`*secret*`、`*credential*` 等模式。Penpot 触发了 3,395 次排除，其中包含大量正常的设计 token、访问 token、tokenizer 和认证源码路径。修正后改为敏感文件名与常见配置/文本扩展名组合，Penpot 降为 365，Superset 从 94 降为 17，VS Code 从 169 降为 7。对应回归测试见 `tests/test_scan_git_repo.py`。

## 证据边界

这轮测试证明了公开、多模块仓库可以生成结构化 Evidence Map，也暴露了作者身份、批量提交、敏感路径误排除和时间窗集中等问题。它没有证明任何贡献者的业务成果、用户收益、上线效果或岗位身份，也不能替代真实用户试用。
