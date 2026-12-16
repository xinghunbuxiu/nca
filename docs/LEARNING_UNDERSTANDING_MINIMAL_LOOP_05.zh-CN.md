# NCA 学习—理解最小闭环 05：端到端事件链完整性审计

日期：2026-12-15
状态：代码提交 48c3a1439ca6dd6c6da09dc583f604cc411481cc 对应 PR CI #2440 完整成功。

## 1. 新增验收接口

LearningUnderstandingSystem.validate_integrity() 对当前个体的完整事件链执行结构性审计。成功时返回计数摘要；发现无效引用或状态不一致时抛出 ValueError。

检查范围：

- SOURCE_ORIGIN 与 INPUT：来源身份、来源事件类型、个体归属、重复输入根和 parent 关系。
- PARSED_PROPOSITION 与 KNOWLEDGE_CANDIDATE：输入来源、解析父事件、Fact.source 的一致性。
- EVIDENCE_ASSESSMENT：被评估候选存在且为 parent。
- MEMORY_ENCODING：被编码候选存在、cue 合法、encoding_tick 与事件序号一致。
- MEMORY_RETRIEVAL：目标候选和关联路径候选存在且为 parent；检索计数连续。
- KNOWLEDGE_REVISION：版本连续、上一版本和评估事件存在、评估状态一致、候选集合有效。
- INFERENCE / INTERPRETATION：查询、知识候选、检索事件和知识版本引用存在且位于 parent 链。
- 所有声明的 evidence_origin_event_ids 都能沿本地事件链解析。
- MemoryAccessibility 的 trace 集合和检索计数与 ledger 事件一致。
- FactMemory 中事实数量与 added_to_knowledge=true 的知识候选数量一致。

## 2. 发现并修复的问题

首次运行完整性审计时，发现 EVIDENCE_ASSESSMENT 的 evidence_origin_event_ids 保存了带 namespace 的解析结果，而不是 ledger 内实际 SOURCE_ORIGIN 事件 ID。这样人类可读的来源标识看似正确，但再次沿事件 ID 解析时无法找到对应事件。

修正为保存本地 SOURCE_ORIGIN 事件 ID，由 EpisodeLedger.evidence_origin_ids 统一解析 namespace。此修正保证所有引用字段使用同一套事件 ID 语义。

## 3. 回归测试

- 完整学习、证据评估、记忆编码、关联检索、推断、知识版本链通过 validate_integrity。
- 序列化恢复后再次运行审计，计数摘要完全一致；from_json 现在会在恢复时自动执行完整性审计，无效事件链不能被静默加载。
- 故意追加指向不存在 query 的理解结果，审计必须拒绝。
- 结构完整性验证不代表来源真实、事实正确或模型具备通用理解能力。

## 4. 验证结果

PR CI #2440：完整 success；标准库测试 856 项通过，后续全部现有受控实验步骤通过。

运行记录：https://github.com/xinghunbuxiu/nca/actions/runs/49468217575

## 5. 用户验收入口

    from nca.learning_understanding import LearningUnderstandingSystem

    system = LearningUnderstandingSystem(individual_id="person-A")
    system.learning.learn("猫属于动物。", source_id="book-A")
    system.learning.learn("动物需要水。", source_id="book-B")

    answer = system.understanding.answer_question("猫需要水吗？")
    print(answer)
    print(system.validate_integrity())

建议重点查看：
- answer["retrieved_knowledge_event_ids"]
- answer["retrieval_event_ids"]
- answer["knowledge_revision"]
- answer["result_event_id"]
- system.validate_integrity()

## 6. 下一阶段

当前最小闭环已具备结构性自检能力。下一步进行系统级验收和参数敏感性实验，随后才交付用户验证。跨个体知识传播、一般语言理解、自动来源撤回和人类认知有效性仍未实现。
