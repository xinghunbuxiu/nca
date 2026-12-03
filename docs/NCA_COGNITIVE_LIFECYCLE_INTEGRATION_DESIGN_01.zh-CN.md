# NCA 认知循环 × 证据生命周期集成设计审查（DESIGN-01）

日期：2026-12-03  
状态：设计提案，未实现、未批准进入生产代码

## 1. 本设计要解决什么

NCA-2.0x/2.0y 已有一个范围受限的符号认知循环：输入解析、带来源事实记忆、两条显式推理规则、冲突/UNKNOWN、快照恢复。NCA-2.0z 已单独验证证据撤回、修正、历史保留和活动证据投影。

当前真正的认知缺口不是再增加签名或密钥机制，而是验证：

**当一条已被推理使用的事实被撤回或修正时，认知循环能否基于当前有效证据重新推理，同时保留旧证据、推理来源和不确定性？**

本阶段只定义集成边界和验收矩阵，不修改生产模块。

## 2. 方向审查结论

本项目仍遵循：
- 一个中心认知核心，不引入平级 Agent 或多主脑；
- 观察、事实、概念、假设、推理和决策分层；
- 证据不足时返回 UNKNOWN，不用猜测补齐；
- 规则和推理路径可检查、可复现；
- CPU 优先、离线测试，不依赖预训练模型或外部 LLM；
- 失败、反例、测试夹具错误和修正过程永久留档。

证据生命周期、签名、账本、密钥轮换属于证据完整性支撑，不等于学习、理解或推理能力。后续不以继续堆叠密码学基础设施作为主线进度。

## 3. 当前模块事实与边界

### 3.1 CognitiveCycle

现有 `nca/cognitive_cycle.py`：
- 持有 `FactMemory`；
- `observe()` 将受支持句子写入事实记忆；
- `ask()` 调用 `InferenceEngine`；
- 维护认知事件并提供 schema v1 快照/恢复。

当前循环没有证据级别的撤回/修正 API；它的事件校验也比 2.0z 生命周期事件回放校验更宽松。不能把它描述成已支持完整证据生命周期。

### 3.2 EvidenceLifecycle

现有 `nca/evidence_lifecycle.py`：
- 保存逐条 `EvidenceRecord` 和 append-only 生命周期事件；
- 支持 OBSERVED、OBSERVATION_REJECTED、RETRACTED、CORRECTED；
- 校验事件顺序、证据 ID 顺序、状态转换和快照一致性；
- `active_memory()` 仅投影 ACTIVE 证据，`query()` 使用该投影推理。

它是隔离原型，不是当前 CognitiveCycle 的生产事实源。其记录状态更新通过替换不可变记录实现；“append-only”指历史记录/事件不被物理删除，不意味着所有字段都只追加不变。

## 4. 建议集成形态（待评审）

1. **单一证据事实源：** 集成后由 EvidenceLifecycle 持有逐条观察记录；不得同时维护一份可独立修改的 FactMemory 事实副本。
2. **活动投影：** 每次问答时从 ACTIVE 记录构建只读 FactMemory，交给现有 InferenceEngine。推理规则本身不变。
3. **认知核心仍拥有决策权：** EvidenceLifecycle 只负责观察历史、状态转换和活动证据投影；它不负责判断现实世界真伪，也不自主决定哪条来源可信。
4. **事件分层：** 生命周期事件记录观察/拒绝/撤回/修正；认知交互事件记录提问、回答状态和证明摘要。避免两套日志重复宣称同一观察的权威历史。
5. **快照版本：** 集成快照必须显式版本化，分别保存生命周期历史和认知交互历史；恢复时校验两者引用关系和事件顺序。
6. **兼容策略：** 旧 CognitiveCycle schema v1 快照没有逐条原始观察历史，无法无损重建。若未来提供迁移，必须标注为“从现存事实重建的迁移记录”，不得伪称原始事件历史；未经专门测试不得静默升级。
7. **不扩展密码学范围：** 本集成不要求签名、外部时间戳、分布式共识或新密钥角色。若未来确有需求，另立威胁模型和实验。

## 5. 必须通过的验收矩阵

| 场景 | 操作 | 必须观察到的结果 |
|---|---|---|
| 基础推理 | 输入“植物属于生物、树属于植物”，询问树是否属于生物 | DERIVED，证明路径包含两条活动事实 |
| 撤回关键前提 | 撤回“树属于植物”，再次询问 | 不再沿旧证明推导；若无其他路径则 UNKNOWN |
| 修正事实 | 将“树属于动物”显式修正为“树属于植物” | 旧记录仍可审计且为 SUPERSEDED；新记录 ACTIVE；新答案只引用新证据 |
| 多来源同命题 | A、B 两来源记录同一命题，只撤回 A | B 仍可支持答案；证明不再引用 A |
| 冲突保留 | 活动正反证据同时存在 | CONFLICT，不由“最新记录”自动覆盖另一条 |
| 无效修正 | 提交不受支持或含糊的替换句 | 操作原子失败；历史和事件逐字节不变 |
| UNKNOWN | 删除唯一支持路径后询问 | UNKNOWN，不从已关闭证据或历史缓存中复活结论 |
| 快照恢复 | 在观察、推理、修正、冲突后保存并恢复 | 生命周期历史、活动投影、推理结果和证明来源一致 |
| 对抗恢复 | 篡改事件顺序、重复关闭、缺少引入事件、错链 supersession | 恢复拒绝，不静默修复或猜测 |
| 顺序扰动 | 以不同输入顺序重放同一组独立事实 | 语义结果一致；事件顺序仍如实记录，不声称事件历史相同 |

所有用例先使用合成儿童科学语料，并明确标记为合成数据。后续必须增加独立 held-out 组合，不能只用训练/开发夹具自测。

## 6. 测量与报告

至少分别报告：
- 推理正确率、覆盖率、UNKNOWN 比例；
- 修正前后答案变化正确率；
- 证明路径来源完整率；
- 冲突检出率和误报率；
- 快照恢复等价率；
- 对抗恢复拒绝率；
- 运行时间和峰值内存（若测量条件可靠）。

不能只报告测试通过数。合成规则测试通过只证明实现符合规则，不证明自然语言理解、事实真伪、因果发现或通用泛化。

## 7. 明确不做

- 不训练大模型，不声称已经建成基础模型；
- 不启动大规模训练；
- 不增加新的推理规则或自由文本解析范围；
- 不把数值无监督概念聚类直接并入符号事实记忆；
- 不把证据来源标签、签名数量或密钥数量当作独立性证明；
- 不增加 Agent 群体、投票机制或分布式主脑；
- 不把成长图册故事写成系统自主发现了现实真理。

## 8. 进入实现前的评审门槛

只有在以下问题全部明确后，才开始实现：
1. 单一事实源和两类事件流的职责边界得到确认；
2. schema v1 的兼容/迁移策略明确；
3. 上述验收矩阵映射为具体测试；
4. 测试证明旧的 2.0x/2.0y 推理行为不退化；
5. 实现范围不扩展到密码学、分布式系统或无关模块。

本文件本身只是设计审查产物，不代表集成已经实现或通过。


## 9. 第二轮代码级设计审查：新增的关键约束

审查了当前 `nca/cognitive_cycle.py`、`nca/evidence_lifecycle.py`、`nca/facts.py`、`nca/inference.py` 及现有认知循环测试后，补充以下约束。此审查仍不修改生产代码。

### 9.1 证明必须能回指稳定的 evidence_id

当前 `InferenceEngine` 的 proof 只序列化 `Fact`（包含原句和 source），不包含 `EvidenceRecord.evidence_id`。这不足以证明某个推理具体依赖了生命周期账本中的哪一条记录，尤其当同一来源重复观察同一事实时。

集成实现必须为每个 proof fact 附带稳定的 `evidence_ids`（允许一个完全相同的 Fact 对应多个记录 ID），并且这些 ID 必须都存在于当前快照且处于 ACTIVE 状态。不能仅凭 source 字符串推断证据身份。撤回/修正后重新询问，新的 proof 不得引用已关闭的 ID。

### 9.2 活动投影与重复观察的语义

`Fact.key()` 包含 subject、relation、object、polarity、evidence 原句和 source；因此不同来源的同命题和同来源不同原句会保留为不同 Fact。完全相同的原句和来源会被 `FactMemory` 去重。集成层必须保留所有 EvidenceRecord 和事件，但不能把重复记录数量当作独立来源数量，也不能因投影去重丢失 evidence_id 映射。

### 9.3 认知事件不得缓存权威答案

`QUESTION_ANSWERED` 事件可以保存问题、状态、证明摘要和 evidence_id 引用，用于审计历史当时的回答；但每次新问答必须从当前 ACTIVE 投影重新执行推理。历史答案不能作为未来推理输入，旧 proof 也不能被静默改写成新 proof。

### 9.4 明确的候选 API 与快照契约

候选接口（最终命名可在实现前调整）：
- `observe(text, source) -> {status, evidence_id, ...}`
- `retract(evidence_id, reason) -> {status, evidence_id}`
- `correct(evidence_id, replacement, source, reason) -> {status, old_evidence_id, new_evidence_id}`
- `ask(question) -> {status, ..., proofs: [... evidence_ids ...]}`

候选 schema v2 至少包含：
- `schema_version: 2`
- 完整的 EvidenceLifecycle snapshot（records + lifecycle events）
- 单独的认知交互事件列表（连续序号；不重复拥有观察事实）

v1 快照迁移只能从现有事实构造明确标注的迁移观察；不能恢复历史上未保存的原始句子、重复观察、真实观察顺序或来源变更。v1 原始数据必须保留，迁移结果必须标记为非无损迁移；默认不自动迁移。

### 9.5 具体回归测试名称（实现前冻结的候选集合）

- `test_existing_cognitive_cycle_v1_behavior_unchanged`
- `test_integrated_cycle_emits_stable_evidence_ids_in_direct_proofs`
- `test_integrated_cycle_emits_all_ids_for_duplicate_identical_observations`
- `test_retract_removes_only_target_evidence_from_new_proofs`
- `test_correct_reinference_uses_replacement_evidence_id`
- `test_retracted_evidence_never_reappears_after_snapshot_restore`
- `test_independent_source_remains_after_other_source_retraction`
- `test_conflict_and_unknown_are_recomputed_from_active_projection`
- `test_failed_correction_is_atomic_for_records_and_both_event_streams`
- `test_snapshot_restore_preserves_lifecycle_and_interaction_history`
- `test_snapshot_rejects_invalid_cross_references_and_closed_proof_ids`
- `test_v1_snapshot_is_not_silently_promoted_to_lossless_v2`
- `test_heldout_composition_after_correction_uses_only_active_evidence`

### 9.6 实现门槛更新

在开始生产模块改动前，必须先通过一次小型原型证明：proof 的 evidence_id 映射不会丢失多来源记录；撤回后重新推理不会复用旧 proof；快照恢复不会让关闭证据重新进入活动投影。若这三项无法在不改变既有推理规则的情况下实现，应停止并重新设计，而不是扩大推理引擎范围。
