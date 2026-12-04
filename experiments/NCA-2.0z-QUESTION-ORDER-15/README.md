# NCA-2.0z-QUESTION-ORDER-15 — 提问顺序与证据状态隔离

- 日期：2026-12-03
- 状态：PASS（限本实验定义的固定知识集与问题集）
- 代码/测试提交：`a0ded796d925754307f627b45c072778cec45f6c`
- 测试文件：`tests/test_lifecycle_cognitive_cycle.py`
- 测试：`test_question_order_does_not_change_answers_or_evidence_state`
- Push CI：[#47133255542](https://github.com/xinghunbuxiu/nca/actions/runs/47133255542) — success，85/85 steps
- PR CI：[#47133268405](https://github.com/xinghunbuxiu/nca/actions/runs/47133268405) — success，85/85 steps
- 两条工作流针对同一精确 SHA：`a0ded796d925754307f627b45c072778cec45f6c`

## 研究问题

在证据集不变的情况下，提问顺序、重复提问是否会改变后续答案，或意外改变底层证据生命周期状态？

## 固定知识集

1. `植物属于生物。` — `source-A`
2. `树属于植物。` — `source-B`
3. `植物需要水。` — `source-C`

固定问题：

- `树属于生物吗？` — 预期 DERIVED
- `树需要水吗？` — 预期 DERIVED
- `树需要盐吗？` — 预期 UNKNOWN

测试使用三种提问顺序：

- 0、1、2
- 2、1、0
- 1、2、0

## 检查项目

- 每种顺序下三个问题分别得到预期的 DERIVED、DERIVED、UNKNOWN。
- 每次开始提问前记录 lifecycle snapshot；全部提问后必须完全相同。
- 再按固定顺序重复三个问题，答案对象与第一次查询结果逐项相等。
- 重复提问后 lifecycle snapshot 仍与初始状态相同。
- snapshot/restore 后整个 cycle snapshot 完全一致。
- 三种提问顺序产生的按问题索引答案集合完全一致。

## 结果

全部断言通过。Push CI 与 PR CI 在同一精确 SHA 上均成功，85/85 steps。

本实验支持一个有限结论：当前实现中，针对该固定知识集和三个固定问题，查询次序与重复查询不改变答案结果，也不修改证据生命周期事件状态。

## 失败与历史

本实验提交未出现失败 CI。此前失败实验继续保留于原档案，不被本实验覆盖。

## 结论边界

- 这是固定三条事实、三个问题、三种顺序的确定性测试，不是任意问题空间或并发查询测试。
- 不证明推理规则正确覆盖现实世界，不证明知识真实或来源独立。
- 不证明一般自然语言理解、开放域学习、因果推理、统计泛化、神经基础模型或大规模训练能力。
- 只验证当前 LifecycleCognitiveCycle 查询接口在该测试范围内的只读证据行为和结果一致性。

## 复现

```bash
python -m unittest tests.test_lifecycle_cognitive_cycle.LifecycleCognitiveCycleTests.test_question_order_does_not_change_answers_or_evidence_state
```
