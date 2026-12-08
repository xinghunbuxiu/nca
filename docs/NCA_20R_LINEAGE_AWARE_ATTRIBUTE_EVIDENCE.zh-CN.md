# NCA-2.0r——带证据谱系的属性佐证

## 研究问题

当结构化属性用于支持候选身份时，能否利用已有证据谱系，避免把同一来源的多次转载错误计为多个独立来源？同时，对缺失/未知谱系保持 UNKNOWN，并且不把“声明了多个来源根”误说成“已经证明来源独立”？

## 实验协议

- 8 种合成场景 × 8 个随机种子（121–128），共 64 组。
- 复用现有 nca.lineage.EvidenceRecord 和 analyze_claim；不修改生产谱系模块或概念学习器。
- 四个结构化字段：function、shape、material、usage。
- OBSERVATION 声明来源根；COPY 继承父证据的声明来源根；UNKNOWN 表示谱系不完整，不能被当成新来源。
- 一个声明来源根返回 SINGLE_ROOT_CANDIDATE；两个及以上声明来源根返回 MULTI_DECLARED_ROOT_CANDIDATE；多个有支持的冲突值返回 CONFLICT；缺失和谱系不完整保持 UNKNOWN。
- 两个对象的比较至少需要三个已解析字段；冲突、来源不确定或证据不足时显式弃权。
- 隐藏语义标签和评价器专用的真实 actor ID 只能在决策后读取。

## 场景

1. 两个声明观察来源根给出一致值。
2. 多个发布者通过 COPY 边转载同一份观察。
3. 不同声明来源根给出冲突值。
4. 证据谱系未知。
5. 只有一个观察来源根。
6. 两个来源 ID 声明为不同根，但评价器隐藏信息显示它们实际由同一主体控制。
7. 两个字段缺失。
8. 两个实体具有不同且有来源支持的属性画像。

## 状态语义

MULTI_DECLARED_ROOT_CANDIDATE 只表示输入谱系图里出现多个声明的 OBSERVATION 根，不证明来源身份、真实观察行为或独立性。发布者可以伪造多个来源 ID，或签署虚假的 OBSERVATION 声明；签名只能认证声明内容，不能证明声明真实。伪造身份场景专门说明：仅凭两个来源 ID，系统无法区分两个真实主体和一个主体使用两个 ID。

## 局限

所有证据记录、来源和真实主体关系均为合成数据。本评价只测试声明谱系的计数规则和保守弃权，不代表现实来源验证、语义抽取或事实真伪判断。任何候选都不是已确认身份，本阶段不授权自动合并或生产集成。

## 运行

python -m unittest tests.test_lineage_aware_attribute_evidence -v

python -m experiments.evaluate_lineage_aware_attribute_evidence


## 精确 HEAD 实验结果

- 精确实现 HEAD：1c5de99d7611d6a82554d88615fb004b5c3d6693。
- Push CI Run #46850325583 与 PR CI Run #46850339485 均在该 SHA 上通过。完整测试 328 项；NCA-2.0r 专项测试 8 项；评价断言 8/8 通过。
- Push artifact #15588703059 与 PR artifact #15587748759 均已下载并解析；两份结果均为 64 组，汇总状态一致。
- 64 组的决策状态：SAME_CANDIDATE 32、DIFFERENT_CANDIDATE 8、UNKNOWN_CONFLICT 8、UNKNOWN_INSUFFICIENT 8、UNKNOWN_PROVENANCE 8。
- COPY 转载控制：每个字段有 3 个发布者，但只有 1 个声明来源根。发布者数量不等于来源数量。
- UNKNOWN 谱系计为 0 个声明来源根，并始终返回 UNKNOWN_PROVENANCE。存在冲突的已支持值始终返回 UNKNOWN_CONFLICT；字段缺失返回 UNKNOWN_INSUFFICIENT。
- 伪造来源 ID 控制：每个字段有 2 个声明来源根，配对决策为 SAME_CANDIDATE，但评价器隐藏信息显示两个 ID 实际属于同一主体。对决策程序而言，它与两个真实主体的场景在可观察输入上无法区分；independence_proven 始终为 false。
- 未修改生产模块 nca/lineage.py 与 nca/concepts.py。
