# Prototype 99：回忆内容来源链的账本级验证

## 审计问题

Prototype 98 的 `_validate_record()` 检查字段形状与内容类型约束，但它没有证明记录中的 source_event_ids 真正来自 RecallReport 或 EpisodeLedger。结构合法的记录仍可能携带伪造、过期或错误拼接的来源链。

## 本轮方法

新增独立审计函数 `validate_record_lineage(record, ledger, report)`，不修改生产记忆 API：

- RECOLLECTED：每个 supporting_signal_id 必须存在于 RecallReport；记录来源必须等于这些信号实际来源的交集。
- INFERRED：来源必须等于所有推理前提实际来源的交集，不能用并集扩大证据范围。
- EXPECTED：expectation_event_id 必须真实存在、事件类型必须是 TEMPORAL_EXPECTATION；内容值必须与事件 payload 一致；来源必须等于账本解析出的历史 evidence origins。
- 所有本地 source event ID 必须能在账本中解析。

## 回归覆盖

新增 7 项测试：合法记录通过；直接回忆伪造来源、缺失来源被拒绝；推理把来源交集伪造成并集被拒绝；预期把当前经历冒充历史依据被拒绝；错误事件类型和内容值不匹配被拒绝。

## 研究边界

这是对 Prototype 98 数据结构的账本级来源审计，不是自然语言回忆重建，也没有修改 LearningModel、UnderstandingModel、EpisodeLedger 或 MemoryAccessibility。当前实验仍使用人工信号与人工推理规则。

## 预期结论

只有字段结构校验不足以保证来源真实性；必须把回忆记录绑定到权威报告和追加式事件账本。来源归属推断（attribution）仍与真实证据来源（lineage）分开保存。


## 二次审计修正

初版夹具中 RecallReport 与实验记录来自两个独立创建的场景；虽然事件 ID 确定，但推理事件没有进入被审计账本。这使“记录对应账本推理事件”无法成立。现已在被审计账本中追加同一条推理事件，并验证其前提信号与证据来源闭包。

另增加两类拒绝条件：直接回忆内容必须与支持线索相同；推理内容必须唯一对应账本中的 INFERENCE 事件。总计 11 项回归测试。CI Run #2573（commit `7babcb00cee28a75cf834338304a32156d4a2487`）已完成：标准库测试 913 项通过，完整工作流 93/93 步骤成功。早期递归错误 Run #2567 保留为失败记录，后续修复通过 Run #2573。
