# v0.1.0-alpha 发布检查

本文记录当前仓库在公开 Alpha 邀请前可以由本地自动化完成的检查，以及仍然需要外部动作的事项。

## 当前已完成

- `python -m unittest discover -s tests -v` 通过 31/31 项测试。
- `python -m py_compile` 通过扫描器和报告校验器。
- `scan_git_repo.py --help` 可用，脚本不依赖第三方 Python 包。
- 本地 `demo.py` 可以在不读取用户文件、不联网和不调用模型的情况下展示 Evidence Map 与紧凑周报。
- Git 和独立文档扫描器支持 `--privacy strict`，隐藏本机路径和作者邮箱。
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
