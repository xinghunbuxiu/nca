# MemoryAccessibility 时间维度与可及性审计 01

**日期：** 2026-12-15  
**分支：** `research/nca-cognition-learning-regression`  
**范围：** 只审计既有 `MemoryAccessibility`、`EpisodeLedger` 与 Learning/Understanding 集成；本记录不宣称模拟了人类遗忘。

## 结论摘要

当前代码已经具备记忆编码、随 tick 衰减、回忆强化、线索检索、联想扩散和可追溯检索事件。不能再把这些能力当作待从零实现的功能。

但当前有一个明确的建模边界：**同一个 tick 在不同调用位置被赋予了事件序号语义，衰减公式却把它当作经过时间。** 这使得事件数量可能被误读为时间流逝。

## 代码现状

文件：`nca/memory_accessibility.py`

- `MemoryTrace.encoding_tick` 和 `last_retrieval_tick` 保存整数 tick。
- `accessibility(event_id, tick)` 使用
  `exp(-decay_rate * (tick - encoding_tick))` 计算衰减。
- 回忆强化使用
  `1 - exp(-rehearsal_gain * retrieval_count)`，再与衰减后的初始强度组合。
- `recall()` 与 `record_associative_retrieval()` 追加 `MEMORY_RETRIEVAL` 事件，保留回忆线索、tick、次数及关联路径。
- `cue_strength` 被记录在回忆事件中，但当前不参与 rehearsal gain；回忆强化只依赖次数。
- 低可及性不会删除 EpisodeLedger 中的经历；强匹配线索仍可检索低可及性记忆。
- 联想边来自同一 episode 的 cue 共现，不代表语义相似、因果或真实性。

## 已发现的集成风险

文件：`nca/learning_understanding.py`，`UnderstandingModel.answer_question()`

当前设置：

```python
retrieval_tick = len(self.ledger.events)
```

因此，每次查询、输入、评估、推理或其他追加事件都会改变后续查询使用的 tick。衰减函数本身并不知道现实时间；它只看到 tick 差值。

这带来一个明确风险：两个经历之间即使没有经过更多现实时间，只要账本追加了更多事件，后续检索就会表现为“记忆变旧”。反过来，如果长时间没有任何事件，tick 不变，模型也不会表现出随现实时间流逝的衰减。

所以当前 tick 是事件序号代理，不是心理时间、现实秒数或自然日数。现阶段的衰减实验只能解释为**离散事件步长下的参数行为**。

## 时间与记忆需要分开的维度

| 维度 | 应表达的含义 | 当前状态 |
|---|---|---|
| 事件序号 | 账本中发生的先后顺序 | 已有，连续 sequence |
| 编码时刻 | 某条经历进入可及性模型时的 tick | 已有，但 tick 单位未定义 |
| 回忆时刻 | 某次检索发生时的 tick | 已有，但 tick 单位未定义 |
| 经过时间 | 两次认知活动之间真实或实验设定的时间间隔 | 尚未建模 |
| 可及性 | 给定线索下记忆被检索到的难易 | 已有确定性代理公式 |
| 证据状态 | 当前来源对命题的支持/反驳状态 | 独立存在，不应受回忆次数影响 |
| 经历历史 | 个体实际记录过的输入/感知/事件 | 追加式账本保存，不应因低可及性删除 |

## 需要避免的概念混淆

1. 回忆次数增加，不代表来源数量增加，也不代表事实更真实。
2. 可及性下降，不代表经历被删除或知识必然消失。
3. 线索强度、编码强度、情绪显著性和回忆强化不是同一个变量。
4. 当前 `cue_strength` 是检索时输入参数，不等于回忆后的强化幅度；代码现在只记录它，没有让它调节强化。
5. 事件序号可以用于重放和排序，但不能未经定义就换算成小时、天或生物学遗忘速率。

## 下一轮实验建议

先保持生产代码不变，建立可重复的分离实验：

- **E1：事件量控制。** 固定显式 tick，只增加无关账本事件；验证可及性不变。该实验确认账本事件数量本身不属于 MemoryAccessibility 的输入。
- **E2：步长控制。** 固定账本内容，分别增加显式 tick；测量可及性曲线，明确这是模型步长效应，不冒充真实时间。
- **E3：回忆次数控制。** 固定编码强度和 tick，逐次回忆，测量强化曲线及饱和速度。
- **E4：线索强度控制。** 对比不同 cue_strength；当前实现预期只改变事件记录，不改变强化曲线。先把这一点作为基线结果，再决定 cue_strength 是否应该影响检索成功率或强化。
- **E5：证据隔离。** 重复检索同一条经历，不应改变 EvidenceAssessment、KnowledgeRevision、evidence origin 或独立来源组数。
- **E6：竞争与线索恢复。** 引入相互竞争的候选和不同线索，检查低可及性旧记忆是否仍可被特定线索唤起，以及 top-k 是否造成检索遗漏。

## 实施决策与 E1/E2 第一版结果

2026-12-15 已在研究分支实现第一版显式认知时间轴：

- 新增 `EpisodeEventType.COGNITIVE_TIME_ADVANCED`，时间推进作为追加事件进入同一 EpisodeLedger。
- 在 `nca/memory_accessibility.py` 新增 `CognitiveTime`，当前 tick 从时间推进事件重放得到；初始 tick 为 0。
- 只有显式调用 `system.cognitive_time.advance(steps)` 才推进认知 tick。steps 必须为正整数。
- 时间单位固定标记为 `MODEL_STEP`，是实验抽象步长，不代表秒、分钟、自然日或人类主观时间。
- 普通输入、解析、知识编码、提问、检索和推理事件均不会自动推进认知时间。
- LearningModel 编码时和 UnderstandingModel 检索时读取同一个 CognitiveTime。
- 完整性校验逐事件重放时间推进，要求编码和检索事件记录的 tick 等于当时有效的认知 tick。
- 持久化仍以 EpisodeLedger 为唯一来源；恢复时由时间推进事件重建当前 tick。

接口示例：

```python
system = LearningUnderstandingSystem(individual_id="person-A")
system.learning.learn("猫属于动物。", source_id="lesson-1")

# 普通账本事件不推进时间；当前 tick 仍为 0。
system.cognitive_time.advance(steps=10)

# 后续检索读取 tick=10。
answer = system.understanding.answer_question("猫属于动物吗？")
restored = LearningUnderstandingSystem.from_json(
    system.to_json(), individual_id="person-A"
)
assert restored.cognitive_time.current_tick == 10
```

新增回归覆盖普通事件不推进认知 tick、显式步长控制、JSON 恢复、非法步长拒绝，以及完整性校验对编码/检索 tick 的一致性检查。E1/E2 已从独立 MemoryAccessibility 单元测试扩展到 Learning/Understanding 集成层。

**边界：** 这解决的是事件序号与实验认知步长混用的问题，不代表已获得真实心理时间模型。下一阶段仍需校准一个 model step 对应何种学习/经历间隔，并研究 cue_strength 与 rehearsal gain 的关系。当前没有使用系统时钟，也没有删除或重写经历历史。

原始经历、来源链和历史知识版本始终保留；“遗忘”首先作为可及性/检索现象研究，不以删除历史记录实现。
