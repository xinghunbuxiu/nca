# 输入驱动发散式理解：现有代码调用链审计 01

审计基线：e12f5c86e009109084f17c3bfb94aae93502a277
状态：只读静态审计；未修改运行时代码、未运行测试。
研究主线：语言与句子理解。

## 1. 总结结论

仓库已有多个局部能力，但没有统一调用链将“输入触发 → 多方向激活 → 候选反馈 → 整体组织 → 返回当前理解”贯通。

最重要的发现：

1. Prototype 117 的 SentenceUnderstandingModel 与 LearningUnderstandingSystem 的命题解析链彼此分离。
2. LearningModel.learn 调用 facts.parse_sentence 的固定正则模板，没有调用 SentenceUnderstandingModel。
3. MemoryAccessibility.retrieve_associative 能沿共同经历 cue 扩散并召回记忆，但它不理解 cue 语义，也不让候选之间互相解释或修正。
4. 感官注意、编码、共现关联是独立的数据路径，没有接入语言输入和句子语义框架。
5. 符号接地、跨模态命题核验和上下文记忆关联都是专用模块，不是统一认知编排器。

因此，不能把模块数量或专项测试通过描述成已经具备多方向理解。

## 2. 现有能力映射

| 目标步骤 | 现有代码 | 实际行为 | 判断 |
|---|---|---|---|
| 输入触发 | LearningModel.learn | 保存声明性文本和来源事件 | 有输入记录，类型有限 |
| 语言结构 | language_understanding.py | 词典扫描、有限组合规则、语义框架 | 独立解析器，未接入学习主链 |
| 命题解析 | facts.parse_sentence | 固定正则模板抽取主语/关系/宾语/极性 | 另一条受限解析路径 |
| 多方向激活 | MemoryAccessibility.retrieve_associative | 精确字符串 cue 沿共同经历图扩散 | 有记忆召回，不是语义激活 |
| 感官选择 | AttentionSelector / sensory_attention.py | 按幅度、变化幅度和成本分配注意预算 | 有资源选择，不理解语义重要性 |
| 感官关联 | SensoryAssociationBuilder | 同帧共现、时间邻近统计 | 有信号关联，不代表意义或因果 |
| 上下文联想 | derive_context_from_perception_and_memory | 感知 cue 召回独立记忆 cue | 专用回忆归属流程 |
| 符号接地 | SymbolGroundingLearner | 将交流信号与调用方提供的概念候选关联 | 候选由上游提供 |
| 跨模态核验 | proposition_grounding.py | 比较结构化属性/单位/数值测量 | 数值命题核验，不是语义整合 |
| 整体组织 | SemanticFrame / UnderstandingResult | 将有限句式组织成角色框架 | 没融合记忆激活和候选反馈 |
| 再反馈 | LearningUnderstandingSystem | 受限命题推理、证据评估、事件记录 | 没有整体解释驱动的再激活循环 |

## 3. 关键调用链事实

### 3.1 两条语言路径没有接通

SentenceUnderstandingModel.understand 使用 ChineseLexicon 和有限组合规则，生成 SemanticFrame、DiscourseRelation、UNKNOWN/PARTIAL 结果。该模块没有调用 MemoryAccessibility 或 LearningUnderstandingSystem。

反过来，LearningModel.learn 调用 facts.parse_sentence。facts.py 只匹配列出的固定正则命题模板，不调用 Prototype 117。

所以仓库中存在两套不同的语言处理路径，而不是一个共享的语言认知链。

### 3.2 现有发散激活是记忆召回

MemoryAccessibility.retrieve_associative：
- 将输入 cue 作为种子；
- 从已编码记忆 trace 的共同出现关系建立无向边；
- 按 spread_factor 和 max_hops 扩散；
- 根据激活和记忆可及性排序；
- 返回候选并保留 cue_path、来源事件。

它确实具备“沿关联路径发散召回”的能力，但关联边只表示共同出现，不表示语义相似、属性约束、因果或解释关系。候选之间没有相互反馈。

UnderstandingModel.answer_question 只在问题已被解析为 subject/relation/object 后，用三个精确字符串作为 cue 召回知识候选，再对召回子集运行 InferenceEngine。它没有从“苹果”自动发散到类别、外观、味觉描述、食用事件等不同认识方向。

### 3.3 感官路径未接入语言路径

sensory_attention.py 接收结构化 SensorySignalObservation，执行注意选择并写入 EpisodeLedger / MemoryAccessibility。sensory_association.py 单独统计注意信号的共现。

当前没有机制把“苹果”文字输入自动连接到相关感官 trace，也没有在句子语境下选择、抑制或重新解释感官候选。感官候选与句法角色、事件角色之间没有反馈契约。

### 3.4 符号接地与跨模态核验依赖上游结构

SymbolGroundingLearner 接收的 GroundingExposure 已包含概念候选 ID；它不负责自行从语言和感官输入中发现概念候选。

proposition_grounding.py 要求调用方提供明确属性、运算符、数值、单位和模态测量，不会自行把“苹果很甜”转换为味觉认识。

## 4. 三个目标输入的当前能力边界

| 输入 | 当前可用能力 | 尚未实现 |
|---|---|---|
| 苹果 | Prototype 117 可扫描词汇；调用方可显式提供 cue 做记忆召回 | 自动激活类别、外观、外部味觉描述、食用经历等方向 |
| 绿色的苹果 | 可识别“苹果”；“绿色”目前是未知片段，整句结构不受支持 | 颜色属性绑定、与旧认识反馈、形成整体对象解释 |
| 我吃了一个苹果 | 可识别部分词；完整动作句式不受支持 | 组织施事、动作、对象、体貌、事件及已有经历 |

## 5. 真正缺少的机制

当前不需要再新增普通关联图或向量库。缺口是跨模块交互契约：

1. 统一候选表示：词语、对象、属性、事件、关系、外部描述和记忆能作为候选参与当前理解，并保留类型与来源。
2. 触发路径：输入片段如何激活候选，记录可解释依据。
3. 候选反馈：补充、约束、冲突、属性绑定、角色匹配等不同作用不能被压成一个简单分数。
4. 上下文组织：句子结构影响候选适用范围，候选也能反过来帮助解释句子结构。
5. 整体解释：组织对象/事件、角色、属性和关系，区分直接输入、既有认识、外部陈述和内部推导。
6. 有限再迭代：整体解释发现冲突或缺项时，能有限地重新激活相关候选。
7. 可修正历史：当前解释可以变化，旧解释和形成路径保留。

## 6. 下一步：最小跨模块实验

建议在 experiments/ 中建立隔离的研究适配器，不改生产链：

- 复用 Prototype 117 的词语扫描和有限结构结果；
- 复用 MemoryAccessibility 召回已有认识，但明确它只是关联召回；
- 由实验夹具提供少量带来源的对象、属性、事件候选；
- 研究候选间补充、冲突、属性绑定、角色约束及整体组织；
- 对照词法解析、单独记忆召回、解析加召回但无反馈、完整反馈组织四种条件；
- 输入使用“苹果”“绿色的苹果”“我吃了一个苹果”；
- 增加缺失味觉来源、旧样本多数为红苹果、品牌语境等对照。

暂不扩展词典，不训练大模型，不改 LearningModel / UnderstandingModel 生产代码。实验若证明反馈和整体组织有独立贡献，再决定是否进入主链。

## 7. 审计限制

本次是目标模块与关键调用路径的静态审计，不是全仓库逐行审计；未运行测试，没有新增测试或 CI 结果。结论只描述当前代码连接关系，不宣称已经实现通用理解。
