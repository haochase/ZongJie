# zongjie 快速开始

## 先看完整工作流

仓库自带的演示模式只使用虚构材料，不读取你的文件，也不会调用模型。

```powershell
python skills/zongjie/scripts/demo.py
```

你会先看到 `EVIDENCE_REVIEW_REQUIRED` 和两栏证据地图。确认演示中的材料后，再运行：

```powershell
python skills/zongjie/scripts/demo.py --confirmed
```

这一步会展示一份紧凑周报，包含已完成事项、仍需确认的结果和下一步。

## 安装 Skill

```bash
npx skills add haochase/ZongJie --skill zongjie
```

也可以把 `skills/zongjie` 复制到宿主支持的 Skill 目录。

## 第一次真实使用

建议从本周工作记录开始。把下面的提示词发给已经安装 Skill 的 Agent：

```text
请使用 zongjie，根据这个项目本周的工作材料整理一份给团队同步的周报。
先展示扫描范围和 Evidence Map，标出有来源的工作痕迹、待确认的结果和冲突。
等我确认后，再生成一份简洁周报、风险和下周计划。
```

如果使用本地 Git 仓库，补充仓库路径、时间范围、作者和目标读者。没有 Git 仓库时，可以提供用户明确选择的 Markdown/TXT 文件或目录。

## 严格隐私模式

本地敏感项目建议使用严格隐私模式。它会在扫描输出中隐藏本机仓库路径和作者邮箱，输出中的文档相对路径仍用于来源定位。

```powershell
python skills/zongjie/scripts/scan_git_repo.py `
  --repo . `
  --privacy strict `
  --out-file <outside-repo>\zongjie-preview.json
```

独立文档扫描也支持严格模式：

```powershell
python skills/zongjie/scripts/scan_documents.py `
  --root <notes-directory> `
  --privacy strict `
  --out-file <outside-repo>\zongjie-docs.json
```

进入 Agent 会话的内容仍会发送到你配置的模型服务。第一次使用请优先选择虚构、公开或已脱敏材料。

## 确认后的输出

确认 Evidence Map 后，优先请求紧凑版本：

```text
确认以上范围。请先生成一份简短周报，只保留完成事项、未验证结果、风险和下周计划。所有数字和结果继续保留来源引用。
```

需要更完整的材料时，再请求项目复盘、述职摘要或作品集说明。

## 相关样例

- [快速体验样例](../examples/quickstart/)
- [工程、产品、设计、研究和运营样例](../examples/role-samples/)
- [公开演示素材](assets/)
