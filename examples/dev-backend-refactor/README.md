# 开发阶段示例：后端认证与限流重构

这个脱敏示例描述一名后端开发者在多作者仓库中复核 Q4 的 refresh-token 轮换与 account rate-limit 工作。扫描范围是 2026-10-01 至 2026-12-15，脚本使用本地 Git 身份筛选 `Backend Dev <backend.dev@example.test>`。仓库同时有 `Platform Writer` 的提交，因此扫描输出保留了多作者警告。根目录 `README.md` 只用于旧背景，期间修改的 `CHANGELOG.md` 和 `docs/auth-rollout.md` 才是本期文档痕迹。

示例刻意保留两类待确认信息。可选的脱敏调试对话说异常率“好像降到了 0”，延迟“降了 40%？”，而测试文档写的是 25%。这些话没有被改写成已证实结果。`update` 和 `fix bug` 两个提交也保留为低信号事件，便于演示 Step 2 如何降低确定性并提出问题。

默认扫描命令如下。它只把完整 JSON 写到标准输出。

```powershell
python skills/zongjie/scripts/scan_git_repo.py --repo "C:\work\payments-api" --since 2026-10-01 --until 2026-12-15 --budget detailed
```

高敏场景使用工作区外的 `--out-file`。标准输出只包含状态和计数，完整内容写入指定预览文件。

```powershell
python skills/zongjie/scripts/scan_git_repo.py --repo "C:\work\payments-api" --since 2026-10-01 --until 2026-12-15 --budget detailed --out-file "C:\work\stage3-preview.json"
```

`01-scan-output.json` 是上述默认命令对临时 Git fixture 的实际结果。fixture 包含旧的静态 README、期间修改的 CHANGELOG、多作者提交、`update`/`fix bug` 低信号提交，以及 `.env.example`、`config/service_token.txt`、`cert.pem` 三类被排除的敏感路径。
