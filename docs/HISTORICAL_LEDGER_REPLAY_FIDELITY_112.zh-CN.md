# Prototype 112：历史账本前缀重放保真度审计

## 研究问题

Prototype 109–111 通过复制 `EpisodeEvent` 的字段并重新追加到新账本来构造历史视图。本原型审计这种手工重建是否完整保留事件持久化契约，避免未来新增字段时，测试夹具继续运行却悄悄丢失历史信息。

## 去重与代码审计

`EpisodeEvent` 当前持久化字段为：

- `event_id`、`sequence`；
- `event_type`、`source`；
- `parent_event_ids`；
- JSON payload；
- 账本级 `schema_version` 与 `origin_namespace`。

`EpisodeLedger.to_json()/from_json()` 已提供规范序列化路径。Prototype 109–111 的 helper 手工复制事件字段，当前字段集下可以重建相同事件，但它复制的是实现字段列表，而不是明确依赖持久化 schema。若未来新增持久化字段，helper 可能遗漏而不报错。

## 实验设计

1. 创建两个独立来源支持同一命题。
2. 依次推进 CognitiveTime、撤回来源、再恢复来源，取得三个事件前缀。
3. 从规范账本 JSON 中截取事件数组前缀，保留 schema version 和 origin namespace，再通过 `EpisodeLedger.from_json()` 重放。
4. 对比原始前缀与重放结果的全部事件字段、payload、父链及每个事件的 evidence-origin closure。
5. 比较三个历史截面的来源证据状态、CognitiveTime 与 integrity audit。
6. 对完整账本执行 JSON 往返，检查规范序列化稳定性，并验证非法前缀边界被拒绝。

## 当前结果应如何解释

本原型只证明当前 schema 下，规范序列化/恢复路径是否保留历史事件。它不证明所有未来 schema 版本都能无损迁移，也不提供按认知时间查询的公共快照 API。

事件 `sequence` 是账本追加序号；CognitiveTime 仍由显式 `COGNITIVE_TIME_ADVANCED` 事件表达。不能从事件数或时间戳推导个体认知时刻。

## 生产代码边界

不修改生产代码，不新增快照服务，不改变事件 schema。只新增实验、专项测试和研究文档，并更新测试索引与研发日志。

## 回归测试

`tests/test_historical_ledger_replay_fidelity_112.py` 检查：

- 三个历史前缀的事件字段与来源闭包逐项一致；
- 来源 ACTIVE → WITHDRAWN → ACTIVE 的历史证据投影及认知步数；
- 完整账本 JSON 往返稳定；
- 非法前缀边界拒绝。
