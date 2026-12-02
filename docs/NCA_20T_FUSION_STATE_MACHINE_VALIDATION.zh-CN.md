# NCA-2.0t——融合状态机穷举验证

## 研究问题

NCA-2.0s 的融合函数是否对几何、属性、谱系状态的所有组合都严格执行书面决策规则，包括弃权与冲突优先级？

## 实验协议

- 穷举 3 种几何状态 × 4 种属性状态 × 4 种谱系状态，共 48 种组合。
- 将实现结果与独立编写的决策表规范逐项比较。
- 使用固定随机种子生成 1,000 组状态组合，验证候选不变量。
- 只有谱系为 COMPLETE_DECLARED_LINEAGE，且几何/属性都已明确并一致，才能输出共识候选。
- 未知谱系、未知属性和几何无法判断时，绝不输出共识。
- 不修改生产融合或学习代码。

## 不变量

1. 谱系不完整时不能输出共识。
2. 几何与属性不一致时不能输出共识。
3. 谱系完整但通道冲突时返回 EVIDENCE_CONFLICT。
4. 未知谱系保持对应 UNKNOWN。
5. 未知/冲突/不足的属性不能被当成投票。
6. SAME 与 DIFFERENT 两种共识方向都必须可达。

## 局限

本阶段只验证确定性状态机，不验证几何/属性是否真实、独立、校准或具有语义。它不能修复 NCA-2.0s 不可识别性对照中出现的错误 SAME 候选。通过本阶段不代表获得生产授权。

## 运行

python -m unittest tests.test_fusion_state_machine_validation -v

python -m experiments.evaluate_fusion_state_machine_validation


## 精确 HEAD 验证结果

- 精确验证 HEAD：53be721b66da16de159b7ee3e4c4ce7f42581a63。
- Push CI #46853052947 与 PR CI #46853084990 均在该 SHA 上通过，各自完成 73/73 个工作流步骤。
- 完整单元测试：345 项。NCA-2.0t 专项测试：8 项。
- 穷举矩阵：48/48 种组合与独立规范一致，零差异。
- 固定种子的模糊测试：1,000/1,000 组均保持候选不变量。
- Push artifact #15589847386 与 PR artifact #15590248463 均已下载解析，JSON 语义内容完全一致；摘要与断言相同。
- 48 种组合输出：1 个 CONSENSUS_SAME_CANDIDATE、1 个 CONSENSUS_DIFFERENT_CANDIDATE、2 个 EVIDENCE_CONFLICT、15 个 UNKNOWN_CONFLICT、15 个 UNKNOWN_INSUFFICIENT、12 个 UNKNOWN_PROVENANCE、2 个 UNKNOWN_INCOMPLETE_CROSS_CHANNEL。
- 8/8 项评价断言通过。生产融合与学习模块未修改。

### 解释与边界

这说明当前有限融合状态机在穷举的状态组合上遵循书面规则，但不能证明上游几何、属性或声明谱系是真实、独立或语义有效的。它不能解决 NCA-2.0s 中由可观察信息碰撞/伪造 ID 导致的错误 SAME 候选，也不授权生产环境进行身份判定。
