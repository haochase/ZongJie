# v0.2.0-alpha 发布检查

本文记录当前仓库在公开 Alpha 邀请前可以由本地自动化完成的检查，以及仍然需要外部动作的事项。

## 当前已完成

- `python -m unittest discover -s tests -v` 通过 50/50 项测试。
- `python -m py_compile` 通过扫描器和报告校验器。
- `scan_git_repo.py --help` 可用，脚本不依赖第三方 Python 包。
- 本地 `demo.py` 可以在不读取用户文件、不联网和不调用模型的情况下展示 Evidence Map 与紧凑周报。
- 新增项目级本地 Agent 会话发现与脱敏摘要脚本 `discover_agent_chats.py`（支持 Claude Code / Codex CLI / OpenCode 与自定义 `--chat-dir`，严格按工程路径隔离、默认仅列元数据，用户显式 `--include-local-chats` 后才只读提取脱敏任务主题与阶段结论，不导出工具输出与完整原始日志）。
- 新增统一工程痕迹扫描器 `scan_workspace.py`（支持全年 `annual` 预算、Git + 需求/设计文档 + 脱敏聊天导出 + 测试日志 + 截图资源按模块自动聚类）与交互式微操脚本 `curate_summary.py`（支持排除模块/功能点、合并重命名、补充确认指标、物理裁剪已排除项与锁定文风）。
- 新增 `annual-report.md` 年终汇报模式契约与 `style-guide.md` 文风体系，`validate_report.py` 与 `save_checkpoint.py` 已扩展支持 `event/doc/chat/log/asset` 五类来源引用。
- Git 和独立文档扫描器及跨宿主工作包脚本均默认启用 `--privacy strict`，隐藏本机路径和作者邮箱，对文档摘录执行内容级脱敏，并统一排除 `.opencode`、`.claude`、`.codex`、`.agents` 等 Agent 运行目录（确需保留完整路径与身份时可显式传入 `--privacy standard`）。
- 跨宿主工作包可以在默认严格隐私下生成，并通过 OpenCode 隔离样例回放验证 Evidence Map 停顿。
- `scripts/check-acceptance.ps1` 已覆盖快速演示、模式契约、严格隐私回归和公开树排除检查。
- `scripts/check-release.ps1` 已把测试、编译、CLI 帮助和 `git diff --check` 串成一次检查。
- Codex CLI 和 OpenCode Terminal CLI 已完成本地 Alpha/Beta 流程验证。
- 五类公开 GitHub 仓库已完成扫描器与 OpenCode Step 2 评测，结果记录在 [`evals/public-repos/README.md`](evals/public-repos/README.md)。
- 敏感路径规则已针对公开仓库误排除问题修正，并有回归测试覆盖。
- 报告引用校验器已支持 `[[event:<sha>]]` 和 `[[doc:<relative-path>]]`，严格模式会拦截无来源的结果性数字与影响性表述。
- 工程、产品、设计、研究和运营五类脱敏样例已纳入自动引用校验。
- 已提供用户确认后的阶段快照保存和基础汇总脚本，并有重复内容去重测试。
- 已提供独立 Markdown/TXT 材料扫描器，并覆盖来源标识和仓库外预览路径测试。
- 已提供仅处理显式公开快照的单文件 HTML 分享卡，并有隐私默认拒绝测试。
- 发布目录不保留原始 OpenCode 会话日志，保留可审阅的重放摘要和评测结论。

## 公开 Alpha 可以使用的范围

使用者可以在一个本地 Git 仓库上指定时间范围、子目录、作者和可选文档，得到带来源定位的 Evidence Map 草稿，并在人工确认后生成阶段复盘草稿和摘要。报告中的提交、路径和文档摘录可以回溯到扫描来源，业务收益、用户反馈和绩效结果仍需要用户确认。

## 仍需外部完成的事项

- 维护者需要在目标 Git 托管平台创建或更新公开仓库、提交未提交改动、创建发布标签，并核对平台上的文件内容。
- 至少一名真实目标用户需要按 [`evals/user-trial/README.md`](evals/user-trial/README.md) 完成一次试用，才能把“可用性”和“用户价值”从 `NOT_RUN` 改成有证据的结果。
- 公开发布文案需要继续使用 Alpha 表述，不承诺自动发现全部敏感信息、自动证明业务收益或完全离线处理。

## 本地复核命令

```powershell
.\scripts\check-release.ps1
.\scripts\install-skill.ps1 -TargetHost codex -ProjectPath C:\work\sample-repo
.\scripts\install-skill.ps1 -TargetHost opencode -ProjectPath C:\work\sample-repo
```
