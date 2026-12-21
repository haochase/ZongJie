# 通用安装器冒烟验证

验证日期：2026-12-20

使用 `skills` CLI 从本地仓库执行以下安装：

```powershell
npx --yes skills add <local-repository-path> `
  --skill zongjie `
  -a codex `
  -a claude-code `
  -a cursor `
  -a gemini-cli `
  -a opencode `
  -y --copy --no-telemetry --no-gitignore --json
```

结果为 `installed`。CLI 在隔离项目中发现并安装了 `zongjie`，目标 Agent 包括 Codex、Claude Code、Cursor、Gemini CLI 和 OpenCode。文件复制到项目级 `.agents/skills/zongjie` 与 `.claude/skills/zongjie`，通用 Agent 目录映射由 CLI 管理。

该结果证明通用安装器能够识别和分发 Skill 文件，不代表每个宿主都已经完成端到端模型流程验证。Codex CLI 和 OpenCode Terminal CLI 的完整流程记录见 [`../opencode/replay-record.md`](../opencode/replay-record.md)。
