# NCA-2.0o：密度间隙佐证与分裂弃权

## 研究问题

能否用一个简单的密度间隙信号，减少 NCA-2.0m 的二均值 / silhouette 诊断产生的错误分裂提示，同时避免把不确定情况偷偷转换成“簇纯净”的结论？

## 实验协议

- 复用 NCA-2.0n 的八种场景生成器，但使用新的确定性随机种子（71–78），共 64 个合成案例。
- 对比 NCA-2.0n 基线（silhouette ≥ 0.55）与一个保守的多信号佐证规则。
- 佐证分数：把观测投影到两个均值中心的连线上，计算两个分组最近投影点之间的间隙，再除以组内相邻投影间距的中位数。
- 固定阈值：silhouette 0.55，投影间隙比 5.0。
- 状态：`SPLIT_SIGNAL_CORROBORATED`、`WEAK_GAP_ABSTAIN`、`NO_SPLIT_SIGNAL_NOT_PROOF`。
- 隐藏标签只在决策后用于评分；生产代码 `nca/concepts.py` 不变。

## 指标

对比纯分布上的基线误分裂数、佐证后误分裂数，混合分布上的检测数，以及每种场景的弃权数。佐证规则按设计只能从基线分裂信号中筛选，不会创造额外检测结果。

## 局限

这是一个几何启发式过滤器，不是通用密度估计器，也不是语义概念测试。沿质心轴投影可能漏掉弯曲、多峰或非凸结构；间隙比会受到样本量和局部间距影响。新种子降低了直接复用 NCA-2.0n 评估样本的风险，但仍不等于真实场景验证。本实验不授权自动拆分、自动合并或生产集成。

## 运行

`python -m unittest tests.test_density_aware_split_abstention -v`

`python -m experiments.evaluate_density_aware_split_abstention`
