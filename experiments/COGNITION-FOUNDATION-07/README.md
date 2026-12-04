# COGNITION-FOUNDATION-07：显式噪声预算下的候选保留

## 研究动机

FOUNDATION-06 发现一条矛盾标签即可让 exact-fit 候选集合归零。FOUNDATION-07 不判断哪条标签错，而是允许研究者显式设定最大不匹配数，并保留所有满足预算的候选规则。

## 实现

`nca/noise_tolerant_induction.py`：
- 使用与 FOUNDATION-05 相同的两类有限特征族：模数余数桶、单阈值两侧桶。
- 对每个桶，将训练观察中出现过的输出类别作为候选映射值，枚举映射组合。
- 对每条规则逐条计算训练观察的不匹配索引。
- 只有不匹配数不超过 `max_mismatches` 的规则保留。
- 候选枚举有显式 `max_candidates` 上限，超限直接报错，不静默截断。
- 重复输入允许存在相互矛盾的观察；每条观察都保留为独立记录。
- 未观察过的桶预测为 None/UNKNOWN。
- 不计算噪声概率、不推断哪条观察错误、不按得分选赢家、不提升 VERIFIED。

## 实验

训练观察：
- 1 → B
- 2 → A
- 4 → B（与前一轮 parity 样例的预期规律冲突）

严格 exact-fit（预算 0）应产生 0 个候选；预算 1 应保留多个候选，并对每个候选显式记录其不匹配观察索引。测试确保其中存在 modulo-2 候选：它预测输入 3 为 B，并将第 3 条观察（4→B）标记为不匹配。

## 核心边界

这不是自动纠错或抗噪学习器。预算由外部给定；预算太大时会保留过多解释，太小时仍会无候选。系统不知哪条数据“真错”，也不应该在没有额外证据时自行删除观察。所有候选并存，后续需要独立探针和新观察来区分。

## 文件

- `nca/noise_tolerant_induction.py`
- `tests/test_noise_tolerant_induction.py`
- `experiments/run_cognition_foundation_07.py`
- `.github/workflows/nca-3.0-cognition-foundation-07.yml`
