# NCA 学习—理解模型现有代码映射审计

状态：只读代码审计；未修改运行时代码。
分支：research/nca-cognition-learning-regression
审计基线：e02f8d983c3b1933ff87bcab6e09ebc6ac38117e

## 1. 审计结论

当前仓库包含多个可复用的学习、记忆、来源追踪、命题推理和认知交互原型，但尚未形成一个统一的「输入 → 学习 → 共享记忆 → 理解 → 输出」闭环。

最重要的结构性问题不是缺少某一个算法，而是**存在多套彼此独立的数据模型和状态容器**：

- `EpisodeLedger` 保存追加式事件及父事件关系；
- `MemoryAccessibility` 在外部维护记忆痕迹和检索状态；
- `SymbolGroundingLearner`、`ConceptLearner` 等各自维护学习状态；
- `FactMemory` 保存结构化事实；
- `InferenceEngine` 只对 `FactMemory` 中的事实做有限规则推理；
- `RuleLearner` / `IncrementalRuleLearner` 保存另一套带标签样本和规则状态。

审计到的代码没有证明这些存储已被统一身份、统一事件链和统一查询入口贯通。不能把这些局部原型的存在描述成已经实现通用学习模型或理解模型。

## 2. 按目标架构映射

| 目标职责 | 现有实现 | 当前判断 | 主要缺口 |
|---|---|---|---|
| 输入适配 | `facts.parse_sentence/FactMemory.ingest`、`CognitiveInteractionSession` 的专用方法 | 局部适配 | 没有统一输入信封；不同输入类型走不同API |
| 学习模型：形成经验/知识 | `learning.py`、`revision.py`、`symbol_grounding.py`、`concept_formation.py`、`facts.py` | 多个窄任务原型 | 输入要求预结构化或带标签；没有统一学习编排和知识候选生命周期 |
| 原始记忆 | `episode_memory.py:EpisodeLedger` | 可复用核心 | 事件记录通用性较好，但不是所有学习模块的实际底层存储 |
| 记忆检索 | `memory_accessibility.py`、`context_memory_association.py`、recall 系列模块 | 可复用实验组件 | 检索依赖调用者先编码 trace/cue；没有统一 query API 与结果解释契约 |
| 理解模型：命题推理 | `facts.py`、`inference.py` | 窄规则推理原型 | 只支持明确模板和两条规则；事实证据字段没有自动映射到 EpisodeLedger 事件 |
| 理解模型：指称解释 | `referential_interpretation.py`、`cognitive_session.py` | 专用交互流程 | 依赖感知概念候选，不是面向一般问题的理解入口 |
| 证据评估 | `evidence_assessment.py` | 可复用机制 | 能按来源重叠聚合，但状态需要由调用者维护/同步 |
| 输出适配 | `facts.answer_question`、`inference.answer_question` | 极窄输出原型 | 没有统一输出结构，缺少统一证据引用与不确定性字段 |
| 群体知识 | communication lineage 相关 session 方法与测试 | 传播链原型 | 有跨个体来源 token 测试，但未见统一群体知识视图/群体学习调度器 |

## 3. 关键模块审计

### 3.1 EpisodeLedger：保留并作为候选记忆主干

文件：`nca/episode_memory.py`

已具备：
- 追加式事件记录，原始事件不会被后续结论覆盖；
- event ID、序列号、事件类型、来源类型；
- parent event DAG，追加时验证父事件存在；
- JSON 序列化与恢复；
- `evidence_origin_ids` 可递归展开本地来源，并保留跨个体传递的 external origin token；
- 对 hidden world state / speaker private state 等字段进行禁止写入校验。

限制：
- payload 仍是自由 JSON，缺少跨模块统一的输入/推断/知识候选 schema；
- parent 关系表达事件依赖，但不自动等同于证据来源；现有实现已区分二者，后续必须继续保持；
- 来源 token 是应用层来源标识，不是密码学身份认证或内容真实性证明；
- 事件账本本身不提供统一的语义检索、知识状态或跨个体聚合视图。

### 3.2 MemoryAccessibility：作为可及性层，不应取代记忆本体

文件：`nca/memory_accessibility.py`

已具备：
- 记忆 trace 与 EpisodeLedger 事件分离；
- cue 相似度检索、可及性衰减、重复提取后的可及性变化；
- 联想扩散路径保留关联事件 ID；
- 回忆操作追加 MEMORY_RETRIEVAL 事件，父节点指向被提取的事件；
- 持久化与恢复。

限制：
- 必须由调用者显式调用 `encode` 并提供 cue；没有统一学习入口自动完成编码；
- `retrieve` 返回候选，但不会自动完成理解、证据评估或结论生成；
- trace 的状态和 ledger 的事件历史分别持有，跨对象一致性需要明确生命周期约束；
- 当前关联边代表共同出现，不代表语义等价、因果关系或真实性。

### 3.3 Learning / Revision：不能当作通用学习模型

文件：`nca/learning.py`、`nca/revision.py`

`RuleLearner` 需要调用者提供 entity、features 和 label，按单特征支持度/精度提出规则；`IncrementalRuleLearner` 在追加样本后重建规则，并记录确认、撤销、增强、减弱事件。

判断：
- 适合保留为「受控监督规则学习」实验；
- 不负责从任意原始经历中解析信息；
- 不与 EpisodeLedger 建立原生事件引用；
- 当前 precision 是给定训练样本中的经验比例，不是现实世界概率；
- 不应直接作为 NCA 唯一学习模型的实现。

### 3.4 Facts / Inference：存在独立知识存储，必须处理边界

文件：`nca/facts.py`、`nca/inference.py`

已具备：
- 有限中文句式解析；
- Fact 保存 subject/relation/object/polarity/evidence/source；
- 冲突检查；
- IS_A 传递和已知 REQUIRES 继承；
- 推理结果包含事实 proof path，支持 UNKNOWN / DIRECT / DERIVED / CONFLICT。

关键缺口：
- `FactMemory` 与 `EpisodeLedger` 是不同存储；
- Fact 的 `evidence` / `source` 是字符串，不是可校验的事件引用；
- 解析事实时没有把原文作为统一输入事件先写入账本，再让事实候选引用该事件；
- 推理证明路径可定位到 Fact，但还不能保证一路追溯到个体实际接收的原始输入；
- 当前句式解析不是自然语言通用理解，规则也不是一般因果推理。

这部分可作为最小闭环的候选垂直切片，但需要先补足事件引用和统一契约，不宜直接把 FactMemory 宣布为共享认知存储。

### 3.5 CognitiveInteractionSession：专用流程，不是总入口

文件：`nca/cognitive_session.py`

已串接感知记录、符号接收、指称尝试、澄清请求、手势观察、解释、证据记录和通信来源传递；对应测试覆盖歧义保留、重新评估、直接证据反驳、跨个体转述来源继承。

限制：
- session 强依赖 ConceptLearner / PerceptualObservation / GroundingExposure / PointingObservation 等特定感知与指称类型；
- 多个组件状态分别保存，session 内用若干字典做局部关联；
- 这条调用链不是任意文档/文字/问题的统一学习与理解路径；
- 不应继续把所有未来认知能力都塞进该 session。更合适的是将其现有领域流程保留为学习模型可调用的专用机制。

### 3.6 EvidenceAggregator：重要来源依赖机制

文件：`nca/evidence_assessment.py`

已具备：
- 来源集合有交集的证据被合并为依赖组；
- 多路径转述同一来源不会被算成独立证据；
- 来源未知的证据单独进入 insufficient 组；
- 支持、反驳、冲突分别保留。

限制：
- 只对传入的 ClaimEvidence 工作；不会自己从记忆库发现证据；
- 需要调用者正确提供 origin_event_ids；
- minimum_independent_groups 是实验参数，不是普适认知阈值；
- 证据独立性仍依赖来源链完整性，不能把不同 sender 自动当作独立来源。

## 4. 已确认的记忆链断点

当前目标链路应为：

`输入原文/经历`
→ `输入事件（带主体、时间、类型、来源）`
→ `解析/规范化派生事件`
→ `关联已有记忆`
→ `记忆 trace / 索引`
→ `知识候选（引用输入事件）`
→ `评估/修正事件`
→ `理解查询`
→ `检索结果及命中原因`
→ `推断事件（引用所有前提）`
→ `输出（引用推断/知识/原始事件）`

审计发现的主要断点：
1. 没有一个通用的 ingest API 将所有输入先统一写入 EpisodeLedger。
2. 学习器普遍维护自己的状态，未统一引用 ledger event ID。
3. FactMemory 与 EpisodeLedger 没有统一事件身份桥接。
4. MemoryAccessibility 需要手动 encode，没有统一学习过程负责建立 trace。
5. InferenceEngine 的 proof 指向 Fact，而不是可验证的 episode event lineage。
6. 没有统一理解查询入口将 retrieval、evidence assessment、inference 组合起来。
7. 输出格式不统一，无法保证每个结论都返回完整的来源链。
8. 没有看到完整的通用单体学习—理解回归实验；已有 session 测试主要验证特定的感知指称任务。

## 5. 下一阶段最小实现建议

不新建第三个核心模型，也不大规模移动现有文件。先建立两个模型共用的最小契约：

### A. 输入事件契约
最少字段：
- `event_id`、`individual_id`、`sequence`、`timestamp`
- `input_kind`：experience / communication / external_material / question / feedback
- `source_kind`：self_observation / other_person / external_source / internal_inference
- `raw_content` 或不可变内容引用及内容摘要
- `parent_event_ids`、`origin_event_ids`
- `context`、`schema_version`

原始输入先落账本。解析器只能追加派生事件，不能覆盖原始内容。

### B. 学习结果契约
- 输入事件引用；
- 解析状态（parsed / partial / unknown / rejected）；
- 关联记忆 ID 和匹配理由；
- 候选命题/概念；
- 支持与反对证据引用；
- 候选状态（provisional / supported / conflicted / rejected / superseded）；
- 版本和前序候选引用。

### C. 理解结果契约
- 查询事件引用；
- 命中的记忆和排序理由；
- 直接事实与推断事实区分；
- 推断规则/过程标识；
- 前提事件及知识版本引用；
- 证据状态（supported / refuted / conflicted / insufficient / unknown）；
- 输出结论与不确定性；
- 推断事件 ID。

### D. 最小闭环切片
建议优先选现有 `facts.py + inference.py + EpisodeLedger` 做受限文本命题闭环：
1. 输入一条声明，原文先写入 EpisodeLedger；
2. 解析结果追加为派生事件，引用原始输入事件；
3. Fact/知识候选引用解析事件，不再仅保存自由文本 source；
4. 学习模型更新共享知识视图；
5. 理解模型对一个明确支持的问句执行检索与规则推理；
6. 输出直接/推断/未知/冲突状态及完整 event ID 链；
7. 加入反例、重复输入、来源缺失、矛盾输入、撤回/修正、序列化恢复测试。

这只是第一条可验证的通用认知切片，不代表未来认知只限于文本。感官/身体/环境模拟先从主线排除，不继续扩张。

## 6. 需要新增的回归测试

- 原始输入始终可恢复，解析失败也不能丢失原文；
- 同一输入重复提交可识别重复，但不能伪造新的独立来源；
- 同一来源经过多层转述仍保持同一 origin；
- 不同个体的独立观察只有在有独立来源事件时才可分组；
- 解析事件、知识候选、修正事件都能反向追溯到原始输入；
- 推断结论能列出所有前提事件和规则；
- 推断不得伪装为直接经历或直接事实；
- 反例进入后新增修正记录，旧结论历史不被覆盖；
- 缺来源、冲突、未知时不得输出确定结论；
- 序列化/恢复后来源图和查询结果一致；
- 每个输出引用的 event ID 必须存在且可遍历；
- 个体 A 的私有经历不得自动出现在个体 B 的个人经历中。

## 7. 范围与风险控制

- 现有 100+ Python 模块及对应测试中，包含大量感官、身体、环境、物理和分割实验；本轮不审计其全部科学细节，也不把它们纳入当前两模型核心路径。
- 本轮只读抽样覆盖了核心候选模块、相关测试和 CI 配置；这不是全仓库逐行审计。
- CI 工作流定义了标准库单元测试和多项实验步骤，但本次尚未触发或运行本分支 CI，不能宣称审计代码通过 CI。
- 这份文档是结构映射与实施建议，不表示任何运行时代码已修改或闭环已实现。

## 8. 本轮结论

**保留**：EpisodeLedger、来源 DAG、EvidenceAggregator、MemoryAccessibility 的可及性机制、受限命题推理与现有专项学习器。

**隔离为专项机制**：CognitiveInteractionSession、ConceptLearner、SymbolGroundingLearner、身体/感官/环境实验。

**需要统一**：输入事件契约、学习结果/知识候选契约、共享身份与来源引用、检索接口、理解结果契约、推断事件链。

**暂不做**：大规模重命名/搬迁、增加第三个核心模型、扩展更多生理/环境机制、直接启动 100/1000 个体模拟。

下一阶段只实现一条小而完整、可追踪、可反驳的单个体闭环；通过用户验收和回归后，再推广到多输入类型与群体实验。
