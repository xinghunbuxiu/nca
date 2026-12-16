# Prototype 107 — 独立指称注释事件边界验证

## 研究问题

Prototype 106 确认指称解释和语言命题解析之间缺少跨管线连接。本原型验证一种最小连接方式：不修改原始 INPUT、PARSED_PROPOSITION、Fact 或 KNOWLEDGE_CANDIDATE，而是追加独立的指称注释事件，父事件分别指向解析事件和指称尝试事件。

## 关键风险

指称关联回答的是“这次语言主语在当前场景下可能指向哪个感知概念”，不是“该命题为真”。若将感知事件与语言输入简单合并为一条证据来源，可能把语义关联误算为支持命题的独立证据。因此，注释事件必须区分：
- 事件父链：解释依赖哪些解析和指称事件；
- 证据来源根：哪些观察/材料真正支持命题内容。

二者不可混用。

## 实验方案

1. 建立感知概念、符号接地和已解决指称尝试。
2. 在同一账本上学习「杯子位于厨房」，取得解析事件。
3. 追加一个 INTERPRETATION 事件，interpretation_kind=REFERENCE_ANNOTATION，父事件分别为解析事件和指称尝试事件。
4. 注释保留原始主语、指称尝试引用、信号、上下文、解析状态、临时 concept ID 和 provisional certainty。
5. 明确标记 proposition_truth_effect=NONE，不设置 evidence_origin_event_ids。
6. 验证原 Fact 未变、两条父链仍可追溯、注释自身不生成 evidence origin、序列化往返不丢失。

## 结果与判断

本原型的测试用于验证以下设计约束：
- 原始 PARSED_PROPOSITION 不被修改，Fact.subject 仍是词语字符串。
- 注释事件可同时引用解析事件和指称事件。
- 注释事件不自动生成 evidence origin，不成为第三个独立证据根。
- 文本 INPUT 与原始 PERCEPTION 事件各自有明确来源根，二者不相同。
- 现有 REFERENCE_ATTEMPT 通过普通 parent_event_ids 连接通信/感知事件，但没有显式 evidence_origin_event_ids；因此 evidence_origin_ids(reference_attempt) 当前为空。父事件可追溯不等于证据来源闭包已传播。
- ledger JSON round-trip 保留注释与两个父事件的链接。
- 学习完整性校验不应把独立解释注释误认为事实候选或知识修订。

## 设计结论

独立追加的解释事件比直接修改 Fact 或解析 payload 更安全，适合作为后续接口设计的候选方案。但它仍是实验性模式：
- INTERPRETATION 目前也用于澄清结果；需要稳定的 interpretation_kind 子类型约束，或未来新增明确事件类型。
- 本原型只验证已解决指称；未知、未感知、歧义和重评必须在后续验证中保持原样，不得通过注释自动挑选候选。
- 当前事件没有显式认知时间快照；不能把 ledger sequence 或 MODEL_STEP 自动解释为现实时间。
- concept_id 仍是临时概念引用，不是永久实体 ID。
- 注释不能自动修改事实、合并主语、改变 claim identity 或增加支持/反驳权重。

生产代码未修改。本原型只提出可追溯的跨管线注释事件模式。
