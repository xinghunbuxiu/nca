## 2026-12-14 — 原型104：刺激事件身份与传播路径身份

- 将原始刺激输入改为 `(stimulus_event_id, cell_id, amplitude)`，不再把来源细胞 ID 当作刺激事件身份。
- 每条传播记录保留 stimulus_event_id、原始 source_cell、当前 target_cell、幅度与路径；传播身份由 `(stimulus_event_id, path)` 组成。
- 同一细胞不同 tick 的两次刺激必须使用不同 ID；同一刺激的分叉路径共享刺激 ID、分别保留路径。
- CellActivity 显式区分路径到达数 event_count 与不同原始刺激数 stimulus_count；幅度仍为有界求和摘要，不可还原事件级分布。
- 增加重复 ID、批次失败原子性、跨 tick 独立刺激与分叉汇合测试。
- 本轮不接入触觉适应、注意或记忆；ID 跨进程/分布式唯一性尚未解决。

