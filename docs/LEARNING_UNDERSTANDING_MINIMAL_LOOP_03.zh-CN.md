# NCA 学习—理解最小闭环 03：事件驱动的线索记忆检索

日期：2026-12-15
状态：代码已通过 PR CI #2427；PR #43 仍为草稿，未合并。

## 1. 目标

将已有 MemoryAccessibility 接入 UnderstandingModel 的实际检索路径，使回答不再直接遍历全部知识事实，而是先通过可追溯的记忆线索召回候选，再对召回结果进行规则推理。

本阶段只验证受限命题 cue，不声称具备通用语义检索。

## 2. 编码路径

成功解析并首次加入 FactMemory 的知识候选，会追加 MEMORY_ENCODING 事件：

- 被编码对象：知识候选事件 ID。
- cue_signature：由解析事实的 subject、relation、object 三个字段去重生成。
- cue_derivation：`parsed_proposition_fields`。
- encoding_tick：当前 ledger 事件序号。
- encoding_strength：当前原型基线 1.0。

同一事实候选若只是重复输入、未加入知识视图，不重复创建记忆 trace；但输入、解析、候选与证据评估事件仍保留在历史中。

## 3. 理解与检索路径

对当前受限问题，UnderstandingModel 先取得问题结构（subject、relation、object），以这三个字段作为 query cue：

1. MemoryAccessibility.retrieve_associative 通过经历中共同出现的 cue 进行有限跳数扩散。
2. 找到的知识候选事件 ID 用于构造本次推理可访问的 FactMemory 子集。
3. InferenceEngine 只在召回子集上执行已有规则。
4. 每条召回记录追加 MEMORY_RETRIEVAL 事件，保留 cue_path、association_event_ids、activation、retrieval_score、tick 和 retrieval_count。
5. 最终理解结果的 parent_event_ids 引用 query、使用的知识候选和 retrieval 事件。

因此可以从理解结果反向查看：本次用了哪些记忆、通过什么 cue 路径找到、关联路径由哪些经历记录支撑。

## 4. 恢复机制

MEMORY_ENCODING 与 MEMORY_RETRIEVAL 都保存在 EpisodeLedger 中。LearningModel 初始化时按事件顺序重放这两类事件，重建 MemoryAccessibility traces 与检索次数，不需要另存一份互不一致的私有记忆文件。

## 5. 参数和时间单位边界

- 当前 encoding_strength 基线为 1.0。
- MemoryAccessibility 沿用现有 decay_rate=0.02、rehearsal_gain=0.15 默认值。
- tick 取 ledger 事件序号，因此衰减单位是“记录事件步”，不是秒、小时或人类生理时间。
- 这些是可调整的算法实验参数，不是神经生理常数，也未经过人类数据标定。

## 6. 回归覆盖

- 学习事实会产生 MEMORY_ENCODING 事件，并引用对应知识候选。
- 推断查询通过关联 cue 找到两个前提事实，结果可追溯两个知识候选和两条检索事件。
- 每条 MEMORY_RETRIEVAL 保存 cue_path。
- 重复输入不产生重复记忆 trace。
- 序列化恢复后 retrieval_count 与 last_retrieval_tick 保持一致。
- 现有全部标准库和实验工作流仍需通过。

## 7. 已知限制

1. 仅对成功解析的受限命题编码 cue；未解析文本仍保留原文，但暂时没有自动 cue。
2. cue 是精确字段字符串，不识别同义词、改写、上下位词或跨语言表达。
3. 共同出现只建立关联路径，不代表语义等价、因果关系或证据支持。
4. tick 是事件序号，事件产生频率会影响衰减速度；当前未引入真实时间模型。
5. 检索只在当前个体的知识候选 trace 中进行；尚未实现跨个体记忆传播。
6. 记忆可访问性降低不会删除账本事件；记忆修正、旧知识版本保留与撤回仍待实现。

## 8. 验证结果

最新代码提交：`62a8bae61c38e4801e4f4972db2a976553dbb8d3`

PR CI #2427：完整 success；标准库测试 853 项通过，后续全部受控实验步骤通过。

运行记录：https://github.com/xinghunbuxiu/nca/actions/runs/49467108795

## 9. 下一阶段

研究知识修正与版本化：新证据反驳旧知识时，旧记录不可覆盖；系统要能建立新评估/新版本，保留支持、反驳、冲突与修正链，并明确区分“旧知识不再被当前采用”和“旧经历被删除”。
