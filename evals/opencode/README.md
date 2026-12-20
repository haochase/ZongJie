# OpenCode Beta 验证记录

本目录记录 `zongjie` 在 OpenCode Terminal CLI 上的可重放验证。记录中的模型调用使用本机已配置的 Provider，凭据不写入仓库。

当前记录覆盖以下内容：

- Skill 自动发现
- Step 2 首行固定为 `EVIDENCE_REVIEW_REQUIRED`
- Step 2 停顿后不生成 Step 3
- 用户确认后才读取 `references/profiles/developer.md`
- 继续生成约 800 字复盘和不超过 300 字摘要
- 同一模型的原生总结对照试运行

对照试运行只使用一个仓库和一次提示，不能替代多项目盲测或真实用户评估。
