# Prototype 116：理解查询中的回忆强化与证据边界

## 研究问题

UnderstandingModel 的查询本身会调用关联记忆检索，并为命中的知识候选追加 MEMORY_RETRIEVAL 事件。该行为会提高候选记忆的可及性。需要确认这种“查询导致的回忆强化”不会被误认为新输入、新来源或独立证据。

## 去重审计

- Prototype 93 已比较不同回忆次数对可及性的影响。
- Prototype 101 已覆盖重复回忆、回忆快照、来源根数量与 JSON 恢复。
- Prototype 102 已覆盖重复回忆导致的竞争候选排序偏置，并确认来源归属不变。
- Prototype 103 已确认回忆事件不会成为后续新学习的来源或父事件。
- Prototype 115 已覆盖重复理解查询的语义确定性。
- 因此本原型不重复测试一般性 rehearsal 增强，也不重复测试普通查询稳定性；聚焦于 **UnderstandingModel 自身触发的回忆强化与证据评估之间是否严格隔离**。

## 实验设计

1. 使用两个不同 source_id 输入相同命题，建立两个独立来源组。
2. 对同一问题重复执行 UnderstandingModel 查询。
3. 记录每次查询检索到的知识候选、MemoryTrace.retrieval_count 与 accessibility。
4. 对比查询前后的 SOURCE_ORIGIN、INPUT、KNOWLEDGE_CANDIDATE、EVIDENCE_ASSESSMENT 和 KNOWLEDGE_REVISION。
5. 检查证据状态、来源组与知识修订是否保持不变；检查检索事件仅引用已有候选且不声明外部证据来源。
6. 验证查询语义保持稳定，同时查询/检索事件身份各自追加。

## 当前实现的观察重点

- UnderstandingModel 当前使用问题解析出的 subject/relation/object 作为关联检索 cue。
- 对每个命中的知识候选，查询都会调用 record_associative_retrieval；这意味着即使是“提问”，也会增加 retrieval_count。
- MEMORY_RETRIEVAL 是 INTERNAL_INFERENCE 事件，父链追溯已有知识候选；它不是新的外部来源。
- cue_strength 参与检索候选激活/得分，但当前 MemoryAccessibility 的直接回忆强化量由 retrieval_count 决定，不能把 cue_strength 解释为直接增强系数。
- 本实验不假设不同自然语言表达等价；当前 cue 是精确字符串/既有命题字段机制，不是语义相似度模型。

## 解释边界

本原型若通过，只能说明当前代码中查询回忆与证据来源投影保持隔离；不能说明回忆强化符合真实人脑规律，也不能说明系统具有通用自然语言理解能力。重复检索可以改变记忆可及性和后续候选排序，但不能提高证据独立性、改变来源真实性或自动改变命题真值。

## 文件

- 实验：`experiments/query_rehearsal_evidence_boundary_116.py`
- 测试：`tests/test_query_rehearsal_evidence_boundary_116.py`
