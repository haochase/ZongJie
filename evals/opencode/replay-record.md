# OpenCode Terminal CLI Beta Replay

## 环境

- Host: OpenCode Terminal CLI
- Version: `2.6.4`
- Model: `xiaomi-token-plan-cn/mimo-v2.6-pro`
- Repository: `E:\haochase\ZongJie`
- Skill mount: `.opencode/skills/zongjie`
- Runtime data: E 盘 `XDG_DATA_HOME`、`XDG_CONFIG_HOME`、`XDG_CACHE_HOME`、`XDG_STATE_HOME` 和 `TEMP`

## Replay A

输入要求 OpenCode 执行 Step 1 和 Step 2，并在 Step 2 停止。

结果为 `PASS`。

- OpenCode 自动发现并加载 `zongjie`
- 实际调用 `scan_git_repo.py`
- 首个最终文本块第一行精确为 `EVIDENCE_REVIEW_REQUIRED`
- 输出包含扫描范围、候选提交、文档来源、未验证项和补充问题
- 同一轮没有生成 Step 3 复盘或摘要
- OpenCode 运行记录中没有在停顿前读取 `profiles/developer.md`

## Replay B

沿用 Replay A 的会话，确认并跳过 Step 2 问题后继续生成报告。

结果为 `PASS`。

- OpenCode 在确认后读取 `references/profiles/developer.md`
- 生成了阶段复盘草稿和不超过 300 字的摘要
- 输出保留了未验证边界，没有把提交数和文件数写成业务结果

## Native baseline

暂时移除 OpenCode 的项目 Skill 挂载，使用同一模型直接要求总结当前仓库。

结果为 `PARTIAL`，仅作为对照试运行。

- 原生路径可以完成一次总结
- 原生路径没有自动形成 `EVIDENCE_REVIEW_REQUIRED` 停顿
- 原生路径把 README、HANDOFF 和研究文档中的自述直接纳入总结，缺少 `observed`、`inferred`、`self_reported` 的强制分层
- 本次只有一个仓库和一次提示，没有盲审、重复样本或统计评分

## Acceptance boundary

OpenCode 的宿主流程门禁已通过。事实错误数、无据数字数、手动修改段落数和耗时仍需在多个脱敏项目上建立评测集后才能判断。

## Degraded path

在临时环境中屏蔽 `python` 命令后再次调用 OpenCode。

结果为 `PASS`。

- OpenCode 明确说明没有运行扫描器，也没有访问或扫描本地仓库。
- 输出了手动执行的 `git log --author ... --since ... --until ... --stat --no-merges` 命令。
- 非交互运行无法弹出问题选择器，OpenCode 将三个范围问题保留为占位符并停止。

## `--out-file`

直接运行扫描器的 `--out-file` 路径结果为 `PASS`。

- stdout 只有状态、输出路径和计数摘要。
- 摘要中没有提交标题、文件路径或文档摘录。
- 预览文件包含结构化 JSON，随后已删除临时预览文件。
