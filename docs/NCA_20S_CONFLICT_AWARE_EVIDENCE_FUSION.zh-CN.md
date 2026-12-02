# NCA-2.0s——冲突感知的多通道证据融合

## 研究问题

能否在不采用多数投票的前提下，保守地组合几何、结构化属性和声明谱系，并明确表达通道冲突、缺失、来源不确定和不可识别情况？

## 实验协议

- 11 种合成场景 × 8 个随机种子（141–148），共 88 组。
- 复用 NCA-2.0q 的几何/属性比较器，以及 NCA-2.0r 的字段级声明谱系分析。
- 融合必须满足：声明谱系完整，且几何与属性候选状态一致。
- 几何与属性不一致时返回 EVIDENCE_CONFLICT。
- 谱系缺失/未知/冲突时返回对应 UNKNOWN；几何或属性无法判断时保留 UNKNOWN_INCOMPLETE_CROSS_CHANNEL 或 UNKNOWN_INSUFFICIENT。
- 隐藏语义标签和评价器专用的真实 actor ID 只在决策完成后读取。
- 不修改生产模块，不自动合并概念。

## 场景

1. 几何与属性都支持同一候选。
2. 几何与属性都支持不同候选。
3. 几何与属性互相冲突。
4. 几何处于无法判断区间。
5. 属性谱系未知。
6. 属性来源互相冲突。
7. 属性字段缺失。
8. 多个发布者复制同一个来源。
9. 两个声明来源根对应评价器定义的两个真实主体。
10. 两个声明来源根实际对应同一主体，且隐藏类别不同。
11. 不同隐藏类别在属性和近距离几何上发生碰撞。

## 融合状态语义

CONSENSUS_SAME_CANDIDATE 和 CONSENSUS_DIFFERENT_CANDIDATE 仍只是候选建议，不是已确认身份。EVIDENCE_CONFLICT 表示通道不一致，系统不进行投票。UNKNOWN 不能被当作反面证据。声明来源根数量不是信任度或独立性评分。

独立来源与伪造来源 ID 两个控制场景，提供完全相同的可观测声明，但评价器隐藏的真实主体/类别不同。决策程序必须给出相同结果；这是输入信息边界，而不是通过调阈值就能修复的问题。

## 局限

所有数据均为合成数据。几何与属性通道并不天然统计独立。本实验不证明来源真实、现实世界独立性、语义理解或通用身份解析能力，不授权生产集成。

## 运行

python -m unittest tests.test_conflict_aware_evidence_fusion -v

python -m experiments.evaluate_conflict_aware_evidence_fusion


## 精确 HEAD 实验结果

- 精确实现 HEAD：62c4a9ed41a810422e27b62c2098b5527a1dcdb2。
- Push CI Run #46851794864 与 PR CI Run #46851817204 均在该 SHA 上通过。完整测试 337 项；NCA-2.0s 专项测试 9 项；评价断言 9/9 通过。
- Push artifact #15589237169 与 PR artifact #15589151834 均已下载并解析；两份结果均为 88 组，状态数量完全一致。
- 融合状态数量：CONSENSUS_SAME_CANDIDATE 40、CONSENSUS_DIFFERENT_CANDIDATE 8、EVIDENCE_CONFLICT 8、UNKNOWN_CONFLICT 8、UNKNOWN_INCOMPLETE_CROSS_CHANNEL 8、UNKNOWN_INSUFFICIENT 8、UNKNOWN_PROVENANCE 8。
- 候选覆盖率：48/88 = 54.5%。已发出候选的准确率：32/48 = 66.7%。其中 16 个错误 SAME 候选，错误 DIFFERENT 候选为 0。
- 几何/属性不一致时，8/8 弃权。谱系未知、来源值冲突、字段缺失、几何无法判断，分别在 8/8 场景中进入各自 UNKNOWN 状态。
- 属性碰撞和伪造来源 ID 两个场景，各有 8/8 错误 SAME 候选。尤其是“真实独立来源”和“伪造来源根”两个控制场景，其可观察声明完全相同，但隐藏主体/类别不同；融合输出也完全相同，这是正确且无法回避的信息边界。
- 未修改生产模块。共识只是候选，不是身份真相；当前结果不支持生产集成。
