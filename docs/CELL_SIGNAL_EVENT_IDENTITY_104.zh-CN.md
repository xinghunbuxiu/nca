# 原型104：刺激事件身份与传播路径身份

## 研究问题
同一个来源细胞在不同 tick 受到的两次刺激，能否保持为两个独立事件？同一次刺激经分叉后到达同一节点，能否保留共同刺激来源，同时区分不同传播路径？节点活动汇总是否会与事件级记录混淆？

## 契约
- 每次原始刺激必须由调用方提供非空且在当前网络实例生命周期内唯一的 `stimulus_event_id`。
- `advance` 的刺激输入统一为 `(stimulus_event_id, cell_id, amplitude)` 三元组；不再用来源细胞 ID 代替刺激身份。
- `TemporalSignal` 保留 `stimulus_event_id`、原始 `source_cell`、当前 `target_cell`、幅度和完整路径。
- 一条传播事件的身份是复合键 `(stimulus_event_id, path)`。同一刺激的不同分支共享刺激 ID，但路径不同；不同刺激即使来自同一细胞且经过相同路径，也有不同刺激 ID。
- 网络拒绝重复使用刺激 ID，包括同一批次重复和后续 tick 重用。调用方负责生成并持久化稳定 ID。
- `CellActivity` 只是节点某 tick 的派生活动摘要：`event_count` 统计到达路径事件数，`stimulus_count` 统计不同原始刺激数，`amplitude` 是到达幅度的求和并截断到 1.0。它不能替代或反向还原事件明细。

## 验证
- 同一 source cell 在两个不同 tick 接受不同刺激 ID，之后在相同目标节点的到达仍能区分。
- 同一刺激分叉后到达 junction，保留相同刺激 ID和不同 path；节点摘要显示两个路径事件、一个原始刺激。
- 同一网络内重复刺激 ID 被拒绝；批次校验失败不推进 tick，也不部分占用 ID。
- 既有逐 tick 单跳、幅度衰减、路径防回访、零传输和空间通道隔离测试继续保留。

## 边界
- ID 的唯一性只由当前网络实例维护；跨进程恢复、分布式生成和持久化尚未实现。调用方不能把 tick+cell 简单视为全局唯一身份。
- `(stimulus_event_id, path)` 是当前无向简单路径模型中的传播身份；未来若允许同一节点间多条平行连接、同一路径重复传输或动态重路由，还需要显式连接/传输实例 ID。
- 节点活动求和截断仍然丢失幅度分布；原始 `delivered` 事件列表才是事件级记录。
- 本轮没有接入 AdaptiveCellularTouchSensor、注意或记忆；没有新增传播模型。
- tick、拓扑、幅度与 transmission 都是实验抽象，不是毫秒、真实神经传导或人体连接图。

## 复现
```bash
python -m unittest tests.test_temporal_cell_signals -v
```
