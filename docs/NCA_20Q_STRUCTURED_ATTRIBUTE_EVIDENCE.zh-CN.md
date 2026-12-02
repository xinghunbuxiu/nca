# NCA-2.0q：结构化属性证据与语义身份边界

## 研究问题

NCA-2.0p 已表明几何多峰不等于语义身份。几何距离与语义类别不一致时，独立观测到的结构化属性能否帮助比较候选身份？当属性缺失、互相冲突，或不同隐藏类别具有完全相同的可观测属性时，系统是否会弃权，而不是输出最终身份结论？

## 实验协议

- 7 种合成场景 × 8 个随机种子（101–108），共 56 个数据集。
- 每个数据集 48 个观测，包含 1,128 个无序观测对。
- 两个证据通道分别比较：
  - 数值几何：距离 ≤ 1.0 返回 SAME_CANDIDATE；距离 ≥ 2.0 返回 DIFFERENT_CANDIDATE；中间区域返回 UNKNOWN_GEOMETRY。
  - 结构化属性：4 个字段（function、shape、material、usage）；至少共享 3 个字段；至少 3 个匹配返回 SAME_CANDIDATE，至少 3 个不匹配返回 DIFFERENT_CANDIDATE，否则 UNKNOWN_CONFLICT。
- 场景覆盖：同一语义组具有两个相距很远的几何模式；不同语义组几何重叠或分离；属性碰撞/不可识别；字段缺失；属性画像冲突；属性噪声。
- 隐藏类别标签只在决策后用于成对评分；两个比较器都不能读取隐藏标签。
- 生产代码 `nca/concepts.py` 不变。

## 重要语义

SAME_CANDIDATE 和 DIFFERENT_CANDIDATE 是基于证据的候选建议，不是已确认的语义身份。不同隐藏类别可能具有相同的可观测属性，从而产生错误的 SAME_CANDIDATE。属性缺失或冲突时必须保留 UNKNOWN。两个证据通道分别报告，本实验尚未定义最终融合策略。

## 指标

逐通道、逐场景报告成对样本数、决策覆盖率、已决策样本准确率、错误 SAME 候选、错误 DIFFERENT 候选以及 UNKNOWN 状态数量。

## 局限

属性值是合成的结构化观测，不是从原始语言中自动抽取的语义。本实验只检查系统能否一致使用外部提供的字段，不代表能从原始文本学习这些字段，也不证明字段真实、来源独立或语义正确。本实验不产生最终身份结论、不自动合并概念、不集成到生产系统。

## 运行

`python -m unittest tests.test_structured_attribute_evidence -v`

`python -m experiments.evaluate_structured_attribute_evidence`
