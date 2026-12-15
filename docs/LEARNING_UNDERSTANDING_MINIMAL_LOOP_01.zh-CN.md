# NCA 学习—理解最小闭环 01：来源可追踪的命题学习

日期：2026-12-15
分支：`research/nca-cognition-learning-regression`
状态：首个运行时代码原型已提交；等待本分支 PR CI 结果和用户验证。

## 1. 目标与边界

验证两个核心模型能否共享一套认知记忆：

- **LearningModel（输入侧）**：保留输入原文，解析受限命题，生成带来源引用的知识候选。
- **UnderstandingModel（输出侧）**：接收问题，查询共享知识，调用受限推理，并将答案及前提链写回同一事件账本。

两个模型不是两个 Agent，也不维护两份独立知识库。当前实现是确定性、受限中文命题原型，不是通用自然语言理解。

本阶段不接入外部 LLM、不引入身体/感官/环境模拟、不启动多体群体实验。

## 2. 代码变更

- `nca/episode_memory.py`
  - 增加 INPUT、PARSED_PROPOSITION、KNOWLEDGE_CANDIDATE、UNDERSTANDING_QUERY、INFERENCE 事件类型。
  - 增加 USER_INPUT、EXTERNAL_MATERIAL 来源类型。
  - INPUT 事件可作为本地证据来源根节点。
  - 沿用 append-only ledger、父事件校验和 JSON 序列化；schema 结构未改变，旧事件类型仍保留。
- `nca/learning_understanding.py`
  - 新增 LearningModel、UnderstandingModel、LearningUnderstandingSystem。
  - 两个模型共享同一个 EpisodeLedger 和 FactMemory。
  - 原始输入、解析结果、知识候选、问题、推断/解释结果均追加到事件账本。
  - 恢复时从事件账本重建知识视图与来源索引。
  - 每个系统实例绑定一个 individual_id，拒绝跨个体读写。
- `tests/test_learning_understanding.py`
  - 覆盖原文保留、解析失败、输入—解析—知识—查询—推断链、重复来源、独立来源、未知回答、序列化恢复、个体隔离和外部材料来源。

## 3. 当前事件链

声明性输入：

`INPUT → PARSED_PROPOSITION → KNOWLEDGE_CANDIDATE`

理解查询：

`UNDERSTANDING_QUERY → INFERENCE / INTERPRETATION`

推断结果的 parent_event_ids 指向查询事件和使用到的知识候选事件；evidence_origin_event_ids 指向原始输入来源。两种关系不能混为一谈：parent 表示计算/记录依赖，origin 表示证据来源。

## 4. 重复输入与来源处理

- 同一个 source_id、同一规范化文本再次提交：仍记录一次新的输入事件，但沿用最初输入的 origin，不制造第二份独立证据；知识候选不会重复增加事实。
- 不同 source_id 的相同文本：保留为不同输入来源和独立 Fact 记录。
- source_id 必须由调用方显式提供，是去重和来源归属的业务标识，不是密码学认证；当前实验不能证明来源真实。
- 当前只接受 USER_INPUT 与 EXTERNAL_MATERIAL；收到的跨个体通信暂不接入，避免把转述误建成新独立来源。
- 本阶段尚未把 EvidenceAggregator 自动接入 UnderstandingModel，不能把多个来源简单计票或把 Fact 数量当作证据独立性结论。

## 5. 已知限制

1. 只支持 `facts.py` 当前有限句式和 `inference.py` 的 IS_A 传递、REQUIRES 继承。
2. 不是任意文本、文章、经历的自动学习；解析失败时仅保留原文和失败状态。
3. MemoryAccessibility 尚未接入统一学习流程，当前没有自动 cue 编码和语义记忆检索。
4. 解析得到的知识候选状态为 RECORDED_UNVERIFIED；即使推理状态为 DIRECT 或 DERIVED，也只表示在当前知识库中存在直接记录或规则路径，不表示现实事实已被验证。
5. 证据聚合、反例修正/撤回、知识版本生命周期尚未接入该垂直切片。
6. individual_id 目前按每个系统实例隔离；尚未实现跨个体通信、群体知识视图或 100/1000 个体实验。
7. 事件 payload 仍为模块内部约定的 JSON 字段，尚未形成跨版本的严格 schema validator。
8. 这是软件机制验证，不证明人类认知规律，也不证明 NCA 已具备一般理解能力。

## 6. 验收方式

在仓库根目录运行：

```bash
python -m unittest tests.test_learning_understanding -v
python -m unittest discover -s tests -v
```

重点观察：
- 从输出 result_event_id 是否能追溯到 query_event_id、knowledge_event_ids 和 premise_input_event_ids；
- 每个 premise input 是否能继续追溯到不可变原文；
- 重复输入是否共享同一 origin；
- 序列化恢复后知识视图和来源索引是否一致；
- 个体 A 的系统是否拒绝以个体 B 的身份访问。

## 7. 下一步

先根据 CI 失败或用户验证结果修正最小闭环；在此之前不增加第三个模型、不扩展群体调度、不把感官与环境原型重新纳入主线。
