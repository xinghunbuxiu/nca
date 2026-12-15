# Prototype 106 — 指称事件与语言命题学习管线边界审计

## 研究问题

系统已经具备事件级指称尝试、澄清、重评和来源链。接下来真正需要确认的不是“是否应该再造一个指称绑定表”，而是：这些指称结果能否进入另一条语言输入—解析—知识候选管线，并在事实主语中保留对象区分？

## 先行去重审计

本原型先检查并复用已有机制：

- Prototype 59 SymbolGroundingLearner：信号与个体临时概念之间的跨上下文关联；同一信号关联多个概念时保留歧义。
- Prototype 60 ReferentialInterpreter：将已学习信号与当前候选概念匹配，支持未知、未感知、歧义和已解决状态；可重评旧尝试。
- Prototype 61 ClarificationProtocol：将接收者实际观察到的指示动作作为有噪声的新证据，不读取说话者私有意图。
- Prototype 63 CognitiveInteractionSession：已把感知、符号接收、指称尝试、澄清请求、手势观察、解释和重评写入 append-only EpisodeLedger；已有集成测试验证原始事件不被覆盖。
- Prototype 105：确认 Fact.subject 仍是字面字符串，语言事实解析器没有直接使用上述指称结果。

因此，“事件级指称绑定假设”本身并不是新缺口；Prototype 60/63 已经实现了一个受限版本。再次实现相同的候选绑定/澄清/重评机制会造成重复。

## 实验设计

1. 建立一个临时感知概念并记录感知事件。
2. 在三个不同上下文中，将一个符号信号关联到该概念。
3. 通过 CognitiveInteractionSession.interpret_reference 得到 RESOLVED 指称结果及 REFERENCE_ATTEMPT 事件。
4. 在同一个 EpisodeLedger 上运行 LearningUnderstandingSystem.learning.learn("杯子位于厨房")。
5. 检查 INPUT、PARSED_PROPOSITION、KNOWLEDGE_CANDIDATE 的父事件、payload 和 Fact 主语。
6. 对同一临时概念使用两个不同信号分别学习和解析，验证符号层允许多描述关联，但不推断它们是永久世界身份。

## 观察结果

- 事件账本可以同时保存两条管线的事件，但共享账本不等于两条管线已经连接。
- REFERENCE_ATTEMPT 记录信号、上下文、候选 concept ID 和解析状态；其来源父事件包括符号交流事件与感知事件。
- LearningModel.learn 只接收原始文本、来源信息和可选推理父事件；它不会接收 ReferenceResolution 或 reference event ID。
- 语言解析产物 Fact 仍只有字面 subject/relation/object/polarity/evidence/source；PARSED_PROPOSITION 与 KNOWLEDGE_CANDIDATE 没有 concept/entity reference。
- 文本 INPUT 的来源链连接来源根，不连接先前的指称尝试；知识候选只连接解析事件。
- 符号层允许两个不同信号各自指向同一个临时概念，但这只是局部学习关联，不足以证明两个描述在所有上下文中同义，更不能证明永久实体身份。

## 结论

当前缺口不是缺少事件级指称记录，而是**指称解释与语言命题解析之间缺少受控的跨管线接口**。

下一步不应把 concept_id 直接塞进 Fact.subject，也不应创建全局实体注册表。需要先定义一个可审计的中间表示：原始语言主语保持不变；指称解释作为独立、带来源与上下文的候选注释附着于解析事件；只有在显式、局部且证据充分的条件下，后续推理才可选择使用该注释。未解决、歧义、未感知和重评状态必须保持可区分。

## 限制

- 该实验只验证两个现有子系统在共享账本中的数据连接边界，不验证通用自然语言理解。
- concept ID 仍是个体内部临时感知标签，不是永久世界实体身份。
- 两个信号指向同一 concept 不等于它们语义完全等价。
- 不修改生产代码，不改变 Fact schema，不引入自动合并、实体追踪或 latest-wins。
