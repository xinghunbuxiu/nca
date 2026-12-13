# 原型67：依赖感知证据的对抗性评估

## 研究目标

检验原型65/66的证据聚合规则是否能抵抗重复转述、保留矛盾，以及区分独立观察。特别检查：依赖组元数据错误时，系统是否会被人为制造的“独立来源”误导。

## 场景与结果

固定九个确定性场景：

| 场景 | 输入 | 预期定性状态 |
|---|---|---|
| relay-1 | 同一原始手势转述1次 | INSUFFICIENT |
| relay-10 | 同一原始手势转述10次，共用依赖组 | INSUFFICIENT |
| relay-100 | 同一原始手势转述100次，共用依赖组 | INSUFFICIENT |
| provenance-split-error | 同一原始手势被错误拆成10个依赖组 | SUPPORTED |
| gesture-refuted-by-direct | 手势支持、后续直接观察反驳 | CONFLICTED |
| independent-direct-support | 两个独立直接观察支持 | SUPPORTED |
| independent-direct-refutation | 两个独立直接观察反驳 | REFUTED |
| conflicting-direct-observations | 独立直接观察相互矛盾 | CONFLICTED |
| single-direct-observation | 只有一个直接观察 | INSUFFICIENT |

评估器的预期状态只在聚合器输出后用于评分，不传入聚合器。

## 实现

- 新增 `nca/evidence_adversarial_evaluation.py`。
- 新增 `tests/test_evidence_adversarial_evaluation.py`。
- 记录证据条数和依赖组数量，分别观察信息重复量与来源分组。
- 将错误拆分依赖组作为显式失败注入场景，展示系统对来源元数据的依赖。

## 如何解释结果

九个固定场景是机制测试，不是统计学基准。重复转述1/10/100次均保持 INSUFFICIENT，说明聚合器不会按记录条数直接累加权重。两个独立直接观察可达到 SUPPORT/REFUTE；正反观察并存时保留 CONFLICTED。

重要的失败注入：若同一原始手势被错误标成10个独立依赖组，聚合器会输出 SUPPORTED。这不是聚合器意外，而是当前架构的信任边界：依赖关系由上游来源追踪提供，聚合器无法仅凭不同 source_id 识别共同源头。因此下一阶段必须把“依赖组如何产生、如何沿转述链传播、如何防止来源伪拆分”作为来源图建模问题，而不是继续调高聚合阈值。

## 科学边界

- 本评估使用结构化证据记录，不含原始视觉/听觉输入。
- 直接感知的 SUPPORTS/REFUTES 仍是实验输入，不是自动从感官特征推导。
- 不同依赖组在此仅按调用者声明处理，不宣称现实世界来源已被验证独立。
- 固定九例不能支持概率、泛化能力或真实人类认知结论。

## 下一步

将依赖组从自由字符串提升为可追溯的来源关系：转述事件必须指向其上游事件；系统根据事件祖先关系继承共同根来源，而非让调用者每次手填一个新组名。随后对伪造/缺失/多根来源传播开展测试。
