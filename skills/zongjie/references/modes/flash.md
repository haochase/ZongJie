# Flash 模式

Flash 模式用于在一次工作结束后快速沉淀阶段快照。它适合当天记录、周报草稿和小模块进展。

## 使用方式

1. 用户提供当前工作的材料或已生成的总结草稿。
2. Skill 只提取完成事项、关键决策、阻塞点和下一步。
3. 用户确认内容后，使用 `save_checkpoint.py --confirmed` 写入 `.zongjie/checkpoints/`。
4. 后续使用 `rollup_checkpoints.py` 汇总多个已确认快照。

Flash 模式仍然保留来源和未验证边界。没有用户确认的报告不能写入阶段快照，快照默认 `shareable_public: false`。
