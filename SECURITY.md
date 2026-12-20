# Security Policy

`zongjie` 的 `v0.1.0-alpha` 只承诺对数据流和证据边界作透明说明。使用者应把本地扫描、预览过滤和宿主模型视为三个相互连接的层，并根据自己的仓库内容选择运行方式。

## Three-Layer Data Flow & Dual-Track Desensitization

### 1. Script Layer

`skills/zongjie/scripts/scan_git_repo.py` 具有以下运行边界：

- 支持 Python 3.8+，只使用 Python 标准库，不要求安装第三方包。
- 通过 `subprocess.run([...], shell=False)` 调用 Git。
- 对 `--repo` 指向的目标仓库默认只读，不修改业务文件，不主动联网。
- 读取 Git 提交元数据、变更路径，以及用户指定或自动发现的 Markdown/TXT 文档标题和受预算限制的摘录。脚本忽略业务源代码文件全文。
- 按文件名或路径段过滤常见敏感材料，包括 `.env*`、`*.pem`、`*.key`、`*.p12`、`*.pfx`、`id_rsa*`、`id_ed25519*`、明确的 `secret`、`token`、`password`、`credential` 文件名，以及这些词与 `.env`、`.txt`、`.json`、`.yaml`、`.yml` 组合的文件名、`*.secret`、`*.token`、`*.password`、`*.credential`、`.npmrc`、`.pypirc` 和 `.netrc`。

这些模式过滤是尽力而为，不能保证 100% 发现或删除所有密钥、个人信息、客户信息或其他敏感内容。被过滤的路径只会记录为排除计数或警告，脚本不会读取其文件正文。

### 2. Preview & Filtering Layer

`zongjie` 提供两条数据路径。

**Default Direct Mode**

未指定 `--out-file` 时，脚本把完整 JSON 返回到 `stdout`。当宿主捕获该输出时，JSON 会进入当前宿主 Agent 会话，用于生成 Step 2 Evidence Map。Step 2 首行是 `EVIDENCE_REVIEW_REQUIRED`。用户可以逐条删除敏感项、纠正归因、补充结果或跳过问题。被用户删除的条目不会进入最终复盘草稿。

**High-Sensitivity Air-Gap Mode**

指定 `--out-file <path>` 时，完整 JSON 写入本地文件，且文件必须位于 `--repo` 之外。`stdout` 只打印状态、输出文件路径和计数摘要，不打印仓库路径、提交标题或文档摘录。用户应在本地编辑器中先检查、删敏和保存文件，再明确授权宿主 Agent 读取该文件。此模式只把预览文件与模型会话之间的授权步骤推迟到人工检查之后。

### 3. Host & Model Layer

任何被读入宿主 Agent 会话的 Evidence Map、摘要或用户补充内容，都会发送到用户配置的模型提供方。提供方可能是云端 API，也可能是本地模型服务。脚本层的本地执行和零网络调用，不代表整个 LLM 工作流始终离线，也不代表模型提供方不会保留或处理会话内容。请根据所用宿主和模型提供方的隐私设置作出选择。

## User responsibilities

使用前请确认 `--repo`、时间范围、子目录、作者筛选和可选文档的读取范围。请检查 `scan_meta.warnings`、`excluded_patterns`、`excluded_sensitive_count` 和每条来源路径。默认直连模式下，请在 Evidence Map 阶段删除不应进入最终报告的内容（若需防止敏感元数据进入宿主会话，请改用 `--out-file` 模式）。高敏场景请使用 `--out-file`，在本地编辑器中手工删敏后再授权宿主读取。

不要把提交数、文件数、代码行数或模型推断当作业务结果。业务指标、用户反馈、生产数据、绩效结果和课程成绩需要由用户提供并确认。仓库中可能存在未命中的秘密、嵌入文档的个人信息或宿主日志，因此发布或分享前仍需进行人工审查。

## Vulnerability reporting

请不要在公开 Issue、提交信息或聊天中粘贴密钥、令牌、私钥、客户数据或完整敏感扫描输出。发现潜在安全漏洞时，请通过项目维护者已公布的私密安全联系方式提交，内容包括受影响版本、复现步骤、影响范围和建议的临时缓解措施。若仓库尚未公布私密联系方式，请先通过维护者的私密渠道索取，不要公开披露细节。

本仓库当前是 Alpha 项目。安全报告中请明确说明问题属于脚本层、预览过滤层、宿主配置层还是模型提供方，以便区分可由项目修复的行为和外部服务策略。
