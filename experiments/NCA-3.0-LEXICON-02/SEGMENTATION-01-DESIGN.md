# NCA-3.0-LEXICON-02 / SEGMENTATION-01 — 可证伪的表达单元候选学习协议

状态：DESIGN / IMPLEMENTATION NOT STARTED  
基线分支 HEAD（审查时）：`9f699f8c9d2713e666b791bd0a6ba6117d837bed`  
前置门禁：LEXICON-02 learner public-input process gate（21/21 tests，commit `5b556b86ab157e7cf6aba4a854a5d1e9aa8af587`）

## 1. 本次审查发现

现有 `generate_fixture()` 语料包含 4 种隐藏表面表达（每种恰好 2 个字符），每种在训练集出现 4 次、留出集出现 3 次。训练和留出的上下文模板族分离，ID 也隔离；但表达长度固定、词汇规模很小，留出表达均已在训练中出现。

因此，现有 fixture 可以检验：
- 公开输入是否只含原文和 opaque observation ID；
- 训练/留出隔离与 evaluator gold 的进程边界；
- 一个未来算法能否把训练中重复出现的片段投射到新上下文。

它不能单独检验：
- 开放词汇发现；
- 可变长度表达单元的边界归纳；
- 面对高频干扰片段时的边界判断；
- 未见表达的合理拒绝；
- 自然中文分词或语义理解。

旧 fixture 与旧 CI 结果永久保留，不能通过改写它来制造更强的结论。

## 2. SEGMENTATION-01 的研究问题

学习器只接收未分词原始文本与不含语义信息的观察 ID。它能否从训练观察中提出可复查的表达单元/边界候选，并在未见组合和上下文中保持有效，同时对证据不足或未见表达返回 UNKNOWN？

本实验只研究表达结构候选，不研究词义、概念关联、语义理解或因果推理。

## 3. 新数据集要求

建立独立的 fixture v2；不改变 v1。

### 3.1 隐藏生成世界

- 由 evaluator 私有保存随机生成的表达单元表面形式、边界、组合结构和 split 元数据。
- 表达单元长度必须变化，不能全部为 2 字符；首轮建议覆盖 1–5 个 Unicode code point。
- 每个已见表达单元在训练中出现在多种不同左右邻接与句式中。
- 训练与留出按上下文模板族、组合实例分组，不允许近重复句跨 split。
- 留出包含训练中见过的表达单元在新组合/新上下文中的实例。
- 单独加入完全未在训练出现的表达单元；该组用于测量拒绝/UNKNOWN，而不是要求模型猜中。
- 生成器种子、目标边界、表达单元 ID、概念标签和模板族均不得进入 learner payload。

### 3.2 必须存在的干扰

- 高频但不是目标单元的跨边界子串；
- 目标单元的共享前缀、共享后缀和嵌套片段；
- 相同片段在不同组合位置出现；
- 不同长度目标单元；
- 只靠固定长度或单纯频率会失败的对照；
- 训练材料复制/近重复导致的虚假频率提升；
- 完全未见表达与证据不足案例。

### 3.3 输入白名单

learner 只允许收到：
- schema version；
- training observations：opaque ID + 原始 text；
- unlabeled held-out observations：opaque ID + 原始 text。

不得收到 target span、segment ID、split、family、seed、模板名、生成器参数或 evaluator gold pipe。不得使用外部 tokenizer、词典、预训练模型、在线 LLM 或网络服务。

## 4. 输出协议

第一版 learner 不得强制每句只给一个切分。对每个 observation 输出：
- 候选字符区间 `[start, end)`；
- 候选来源证据 ID（仅引用训练观察）；
- 可审计的统计特征摘要（如跨观察重复次数、左右上下文多样性）；
- 候选状态：CANDIDATE / AMBIGUOUS / UNKNOWN；
- 若无充分证据，输出空候选并说明 UNKNOWN 原因。

所有偏移以 Python Unicode code point 为单位；原始文本不得规范化后再计算偏移。重复候选必须去重，越界区间必须拒绝。候选本身不等于已确认词边界。

## 5. 基线与评估

所有方法使用同一份训练/留出原文和相同 evaluator：
1. Empty baseline：不预测，校验指标下限。
2. Frequency baseline：仅按训练频次产生候选。
3. Fixed-length baseline：固定长度扫描，暴露长度先验。
4. Longest-match baseline：只用训练中发现的片段作最长匹配。
5. NCA candidate learner：只用允许的原始观察与自身证据历史。

分别报告：
- exact span precision / recall / F1；
- character-boundary precision / recall / F1；
- candidate recall@K 与 precision@K；
- coverage、UNKNOWN 正确拒绝率、错误拒绝率；
- 对未见表达的误报率；
- 对高频跨边界干扰的误报率；
- 训练顺序置换后的输出稳定性；
- ID 重命名、文本观察顺序置换后的结果稳定性；
- checkpoint 恢复前后结果一致性；
- 时间与峰值内存。

不得只报告准确率；必须同时报告覆盖率，避免通过全部返回 UNKNOWN 获得虚假的高精度。所有阈值只能用训练材料确定，不能查看留出 gold 后调参。

## 6. 预注册对抗检查

- 删除/复制某条训练观察，检查候选是否被频率操纵；
- 打乱观察 ID 与输入顺序，预测不得依赖 ID/排序；
- 高频干扰子串不能仅凭频率晋升为确定边界；
- 共享前缀/后缀不能导致所有重叠候选都被强制选中；
- 未见表达不能因为长度或字符形状相似而被自动标为已知；
- 仅固定窗口无法区分的案例应保留歧义或 UNKNOWN；
- learner payload、stdout、checkpoint 中不得出现隐藏标签或生成器私有字段；
- 反馈/观察顺序变化必须保留历史并可解释差异。

## 7. 阶段门禁

1. 先实现 fixture v2 与独立 evaluator；运行泄漏探针和基线。
2. 数据门禁通过后，冻结 fixture、指标、种子与基线参数。
3. 再实现独立 segmentation candidate learner；不接入 NCA 核心。
4. 对照组与 learner 在同一固定留出集上评估。
5. 若 NCA learner 不优于最强简单基线，保留失败并分析，不改写成功标准。
6. A（表达单元候选）未独立通过前，不开始 B（词汇—概念关联）。

## 8. 结论边界

即使 SEGMENTATION-01 在受控合成世界成功，也只说明该算法在该生成分布中学到了可泛化的结构候选；不能据此宣称学会真实中文分词、词义、儿童认知或通用理解。真实自然语言材料必须作为后续独立实验，不能与合成数据分数混报。

本协议是下一阶段设计，不代表 fixture v2、learner 或实验结果已经实现。
