# NCA-2.0z-ORDER-INVARIANCE-14 — 证据输入顺序与冲突证明稳定性

- 日期：2026-12-03
- 状态：PASS（仅限本实验定义的确定性测试）
- 代码/测试提交：`936ab6ef28fdd650429fd4085c2429f7338904a8`
- 测试文件：`tests/test_lifecycle_cognitive_cycle.py`
- 测试：`test_conflict_and_proof_paths_are_invariant_to_evidence_insertion_order`
- Push CI：[#47130677031](https://github.com/xinghunbuxiu/nca/actions/runs/47130677031) — success，85/85 steps
- PR CI：[#47130690348](https://github.com/xinghunbuxiu/nca/actions/runs/47130690348) — success，85/85 steps
- 两条工作流均针对同一精确 SHA：`936ab6ef28fdd650429fd4085c2429f7338904a8`

## 研究问题

当完全相同的一组证据以不同顺序进入 NCA-2.0z 生命周期认知循环时，针对同一问题得到的冲突状态、极性以及可解释证明集合是否保持一致？

## 固定输入

五条观察：

1. `蕨类属于植物。` — `source-A`
2. `植物需要水。` — `source-B`
3. `蕨类属于陆生植物。` — `source-C`
4. `陆生植物需要水。` — `source-D`
5. `蕨类不需要水。` — `source-E`

测试使用三种输入顺序：

- 正序：A、B、C、D、E
- 逆序：E、D、C、B、A
- 交错：C、E、A、D、B

每次均从全新 `LifecycleCognitiveCycle` 开始，逐条 observe，然后提问：`蕨类需要水吗？`

## 判定标准

- 三种顺序均返回 `CONFLICT`，且 `polarity` 为 `None`。
- 每种顺序均得到三个规范化后的证明：两条不同的正向派生路径，以及一条直接负向证据。
- 每条证明中的 evidence ID 必须能映射回该事实对应的 source；规范化比较不依赖插入顺序产生的 evidence ID。
- 三种顺序的规范化答案和证明集合完全相同。
- 每种顺序均通过 snapshot/restore 一致性检查，恢复后的交互状态仍为 `CONFLICT`。

## 结果

上述断言全部通过。Push CI 与 PR CI 在同一精确提交上均完成 85/85 steps 并成功。

该测试说明：在这五条固定输入和当前有限规则下，证据插入顺序不会改变规范化后的冲突分类与证明路径集合。证据 ID 本身仍按各自插入过程分配，因此测试有意按事实内容、规则、极性和来源规范化证明，而不是要求不同运行的 ID 相同。

## 失败与历史

本实验提交未出现失败 CI。此前相关实验中的失败记录仍保留在各自档案中；本档案不覆盖、不重写任何既往失败或结论。

## 结论边界

- 这是小规模、确定性、固定五条事实的顺序不变性测试，不是大规模随机排列测试。
- `source-A` 至 `source-E` 是测试标签，不证明现实世界采集源独立。
- 两条正向推理路径不等于两个独立的现实证据来源。
- 不证明陈述真实、自动知识发现、一般自然语言理解、因果推理、统计泛化、神经基础模型或大规模训练能力。
- 只验证 NCA-2.0z 当前符号规则与证据生命周期集成的这一项性质。

## 复现

在仓库根目录运行：

```bash
python -m unittest tests.test_lifecycle_cognitive_cycle.LifecycleCognitiveCycleTests.test_conflict_and_proof_paths_are_invariant_to_evidence_insertion_order
```

再检查上述 Push/PR CI 的精确 SHA 和结果。
