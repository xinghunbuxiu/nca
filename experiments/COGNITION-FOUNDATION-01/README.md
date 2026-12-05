# COGNITION-FOUNDATION-01 — 原始观察与候选表示边界

**状态：首个软件原型已实现；认知能力本身尚未得到证明。**

## 研究问题

NCA 能否在不预设领域词汇、类别或语义规则的前提下，保存输入原貌，并建立可追溯到原始输入的候选表示，同时避免把解释自动升级为事实？

## 假设

- H1：原始观察可逐字节（UTF-8 内容层面）保留，并由内容哈希检测意外篡改。
- H2：候选表示必须引用已存在的原始观察及精确字符区间。
- H3：表示在本阶段只能是 CANDIDATE，不能自行声明 VERIFIED。
- H4：相同文本来自不同 source/observation ID 时分别保留；相同内容哈希不证明来源独立。
- H5：快照恢复严格校验 schema、字段、引用和内容哈希。

## 实现范围

- `nca/cognition.py`：`Observation`、`Representation`、`CognitiveRecord`。
- `tests/test_cognition.py`：覆盖原文保留、哈希篡改、重复 ID、跨来源相同文本、精确 span、候选状态、快照往返和 schema 严格性。
- 这是通用数据边界原型，不包含语言理解、自动分词、概念发现、事实判断、学习策略或神经网络训练。

## 数据模型

- Observation：observation_id、原始 content、source_id、modality、content_sha256。
- Representation：representation_id、observation_id、kind、value、start/end、status。
- start/end 使用 Python Unicode code-point 字符索引，左闭右开；不等同于 UTF-8 字节偏移或用户界面 grapheme cluster。
- Representation.value 必须与原文对应区间完全相等，且状态固定为 CANDIDATE。

## 测试与失败判据

本实验是确定性边界测试，不使用目标语义标签训练学习器。若原文被规范化覆盖、表示无法回溯、错误 span 被接受、未知状态被伪装为已验证、来源相同性由内容哈希直接推断，均判失败。

## 结果解释边界

即使所有测试通过，也只证明数据结构和校验逻辑按设计工作。它不证明 NCA 能从原始输入中自动发现实体、理解语言、辨别真实世界事实或形成可迁移知识。Representation 是由调用者提供的候选，不是模型自主观察/理解的证据。

## 后续门槛

下一实验应研究候选表示如何由通用观察过程提出、如何保留竞争解释，以及如何设计可区分假设的检验；不得直接把当前候选表示接口等同于认知能力。


## CI failure and correction record

- Permanent failure record: [CI-FAILURE-01.md](CI-FAILURE-01.md). It preserves the exact full-suite failure on HEAD `282c876ede4f1cbf8031e18457019e059df4a474` (527 tests, one failure).
- Fix commit: `ef3560414bc29afb55f5378b9df8333bc6ffd271`. Existing representation IDs are now checked before validating a conflicting payload: exact retry is idempotent; changed payload is rejected as an identity conflict; unseen IDs still undergo full span/status validation.
- The correction is awaiting fresh CI. The archived failure remains unchanged.
