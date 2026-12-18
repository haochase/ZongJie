# 可选的脱敏调试对话

> **开发者**：refresh-token 并发刷新时，先试了 Redis distributed lock。跨实例锁的续租和超时处理让失败路径更复杂，本地并发检查里还出现过锁过期后的重复刷新。
>
> **同事**：所以改成进程内 singleflight，再加一个 grace window？
>
> **开发者**：对。同一进程只让一个刷新请求执行，其余请求等待结果，短 grace window 用来吸收刚完成刷新后的重复请求。`CHANGELOG.md` 只记录了“Redis lock experiment was dropped after local concurrency checks”，代码提交 `4fae7d9a8f03e0985b311a826da4c3a5b945d212` 的标题是 `update`，具体原因还要结合测试记录确认。
>
> **同事**：异常率好像降到了 0，延迟大概降了 40%？
>
> **开发者**：这个数字我没有线上报表。`docs/auth-rollout.md` 写的是 25% lower latency，先按 25% 作为待核对材料，40% 保留为冲突的口头说法。异常率为 0 也没有可引用的基线、样本或时间窗口。
