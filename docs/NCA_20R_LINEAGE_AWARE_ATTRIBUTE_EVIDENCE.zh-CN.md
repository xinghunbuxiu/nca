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
