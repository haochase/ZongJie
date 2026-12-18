# zongjie

`zongjie`（调用指令 `/zongjie`）是一个**有据可查的项目阶段复盘 Skill**，当前版本为 `v0.1.0-alpha`。它从已有的本地 Git 仓库、项目 Markdown/TXT 文档，以及可选的 Agent 对话片段中整理可核验的工作痕迹，先生成 Evidence Map，再生成带边界说明的项目阶段复盘草稿。

首次使用不需要历史快照。Git 能证明提交、变更路径和文档痕迹，不能单独证明业务指标、用户收益、性能改善、绩效结果或课程成绩。没有来源的结果会保留为待确认、自述或冲突项。

## Alpha 状态

`v0.1.0-alpha` 的首发基准宿主是本机 **Codex CLI**，并已按本仓库的 Alpha 流程实测。其他宿主的状态见下表。跨宿主、原生模型盲测和真实用户试用属于后续验证工作。

| 宿主 | 状态 | 使用方式 |
| --- | --- | --- |
| Codex CLI | 已实测 (Alpha Verified) | 安装 Skill 后使用 `/zongjie`，或直接运行扫描脚本 |
| Claude Code | 文档支持（待 Beta 实测） | 按 Skill 文档手动执行三步流程 |
| OpenCode | 文档支持（待 Beta 实测） | 按 Skill 文档手动执行三步流程 |
| Cursor | 手动粘贴摘要降级 | 运行脚本后，将用户确认的摘要或 Evidence Map 粘贴到会话 |
| TRAE | 手动粘贴摘要降级 | 运行脚本后，将用户确认的摘要或 Evidence Map 粘贴到会话 |
| Kimi | 手动粘贴摘要降级 | 运行脚本后，将用户确认的摘要或 Evidence Map 粘贴到会话 |
| 其他宿主 | 文档支持或手动粘贴摘要降级 | 能执行 Python 时按脚本流程，否则只处理用户提供的文本 |

## 30 秒上手

### Codex CLI Skill

将本仓库的 `skills/zongjie` 目录复制到 Codex CLI 能发现的任一 Skill 目录，保留目录名 `zongjie`。

```powershell
Copy-Item -Recurse .\skills\zongjie .\.agents\skills\zongjie
# 或复制到 .\.codex\skills\zongjie
```

在目标项目中调用：

```text
$zongjie
# 或 /zongjie（依宿主斜杠/技能调用语法而定）
```

按 Step 1 提供仓库路径、时间范围或子目录、作者边界，以及可选的 Markdown/TXT 文档或 Agent 对话片段。Skill 会先输出 `EVIDENCE_REVIEW_REQUIRED` 和来源明确的 Evidence Map。你可以删除敏感条目、补充结果或跳过问题，之后再生成约 800 字的阶段复盘和不超过 300 字的摘要。

### 直接运行扫描脚本

脚本只依赖 Python 3.8+ 标准库和本地 Git，不需要 `pip install`。查看实际参数：

```powershell
python skills/zongjie/scripts/scan_git_repo.py --help
```

当前 CLI 帮助中的参数如下，名称和取值与脚本一致：

```text
usage: scan_git_repo.py [-h] --repo REPO [--author AUTHOR] [--since SINCE]
                        [--until UNTIL] [--subpath SUBPATH] [--doc DOC]
                        [--budget {compact,detailed,standard}]
                        [--out-file OUT_FILE]
```

常用扫描示例：

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo "C:\work\payments-api" `
  --author "Backend Dev <backend.dev@example.test>" `
  --since 2026-10-01 `
  --until 2026-12-15 `
  --subpath src/auth `
  --doc docs/auth-rollout.md `
  --budget detailed
```

省略 `--out-file` 时，完整 JSON 会写入 `stdout`，供当前宿主会话生成 Step 2 Evidence Map。高敏场景可以把完整 JSON 写到仓库外的本地文件：

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo "C:\work\payments-api" `
  --since 2026-10-01 `
  --until 2026-12-15 `
  --budget detailed `
  --out-file "C:\work\stage3-preview.json"
```

此模式的 `stdout` 只返回状态、输出文件路径和计数摘要。请先在本地编辑器检查并删减敏感客户名、接口、路径或文档摘录，再授权宿主读取文件。完整数据流和责任边界见 [`SECURITY.md`](SECURITY.md)。

如果宿主不能执行 Python，使用只读降级命令，并把结果粘贴到会话中：

```bash
git log --author="<name-or-email>" --since="YYYY-MM-DD" --until="YYYY-MM-DD" --stat --no-merges
```

降级流程只能处理你提供的文本，不能声称已经读取本地目录。

## 输入、Evidence Map 与输出

一个具体输入可以是一个本地 Git 仓库、`2026-10-01` 至 `2026-12-15` 的时间范围、`src/auth` 子目录、`Backend Dev <backend.dev@example.test>` 作者筛选、`docs/auth-rollout.md` 文档和一段可选的 Agent 对话。扫描器只提取提交元数据、变更路径、文档标题与受预算限制的摘录，并跳过常见敏感路径。

Step 2 首行固定为 `EVIDENCE_REVIEW_REQUIRED`。Evidence Map 将观察到的提交和文档来源，与推断、用户自述、缺失指标、作者冲突和敏感路径排除分开列出。用户确认、删除或跳过待确认项后，Step 3 才会生成约 800 字的阶段复盘草稿和不超过 300 字的摘要。文档中的提交数、文件数和代码行数不会被改写成业务收益。

完整的输入、扫描 JSON、Evidence Map、用户确认和最终输出示例见 [`examples/dev-backend-refactor/`](examples/dev-backend-refactor/)。其中 [`03-step2-evidence-map.md`](examples/dev-backend-refactor/03-step2-evidence-map.md) 展示了停顿点和待确认冲突，[`04-step3-final-outputs.md`](examples/dev-backend-refactor/04-step3-final-outputs.md) 展示了有边界的复盘草稿与摘要。

## 读取范围与边界

默认扫描一个本地 Git 仓库。脚本不读取业务源码文件全文，不主动联网，不修改目标仓库。常见 `.env*`、密钥、凭据和令牌文件名会被过滤，但文件名模式过滤是尽力而为，不能保证发现所有敏感信息。默认直连模式会把 `stdout` JSON 带入当前宿主会话，因此请先检查 Step 2 Evidence Map。

进入宿主会话的摘要会发送到你配置的模型服务，可能是云端 API 或本地模型。脚本本身零网络调用，不等于整个 LLM 流程都留在本机。完整说明和漏洞报告方式见 [`SECURITY.md`](SECURITY.md)。

## 研究与设计依据

市场研究、证据边界、V0.1 开发计划和后续路线归档在 [`docs/research/README.md`](docs/research/README.md)。这些文档记录设计判断与待验证假设，不能替代当前脚本、测试和 Alpha 宿主实测记录。

## 开发检查

```powershell
python -m unittest discover -s tests -v
python skills/zongjie/scripts/scan_git_repo.py --help
```

## 许可证

本项目使用 [MIT License](LICENSE)。
