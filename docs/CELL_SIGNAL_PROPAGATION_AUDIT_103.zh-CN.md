# 原型103：细胞信号传播机制审计与路径汇合验证

## 目的
审查现有细胞间传播实现，避免重复开发。区分即时单跳传播与离散时间逐跳传播，并检查路径来源、分支汇合和信号强度。

## 现有实现
1. `nca.cellular_sensation.CellSignalNetwork`：无向显式连接；一次 `propagate` 只返回直接邻居副本，不保存待传递队列。
2. `nca.temporal_cell_signals.TemporalCellSignalNetwork`：每次 `advance` 推进一个抽象 tick；到达事件下一 tick 沿连接继续传播。每个事件保留 `source_cell` 与完整 `path`。
3. `AdaptiveCellularTouchSensor`：使用相邻扇区、同通道的即时单跳网络；传播副本保存在 `propagated_signals`，而 `touch_signals()` 只导出原始受体响应，因此传播副本不会自动进入注意输入。

## 本轮验证
- 分叉路径分别传播，在同一 junction 汇合时仍保留两条独立事件路径。
- 两条路径幅度分别衰减；活动读数对目标节点事件幅度求和并截断到 1.0，`event_count` 仍记录事件数量。
- 原始 `source_cell` 多跳后保持不变；路径记录经过的节点。
- transmission 为 0 时不会生成下一跳事件。
- 既有测试继续验证每 tick 一跳、空间通道分离、持续/瞬态输入差异和环路防回访。

## 审计发现与未解决问题
- 传播必须沿显式连接发生；空间相邻本身不会自动产生传播。
- 时间网络按事件路径防回访，单个事件不会沿环路无限循环。
- 分支到达同一节点时，事件仍独立保留；活动汇总值是有界求和读数，不是新的独立刺激。
- `source_cell` 只能标识来源细胞，不能区分同一细胞在不同 tick 产生的两次独立刺激；当前没有唯一原始刺激 event ID。
- `CellActivity.amplitude` 是多事件求和后截断的节点活动摘要，不能反向恢复每条事件幅度。
- 连接是无向的，不能表达方向性、不同发送/接收端或动态连接。
- 时间网络尚未接入触觉适应传感器；当前触觉链路仍使用即时单跳网络。
- tick 不是毫秒，没有传导速度、膜电位、突触延迟等生理标定。
- transmission、拓扑和节点身份均为实验构造，不能据此推断人体真实连接图。

## 当前结论
不新增第三套传播机制。下一阶段优先补足原始刺激事件身份，并明确“单次刺激的传播事件”与“节点某 tick 的汇总活动”两种数据对象。完成来源追踪前，不将传播活动接入注意、记忆或语义解释。

## 复现
```bash
python -m unittest tests.test_cellular_sensation tests.test_cellular_touch_adaptation tests.test_temporal_cell_signals -v
```
