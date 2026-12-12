# SEGMENTATION-09：盲仲裁查询选择策略

## 目标

从多个来源对同一批目标的响应中，挑选值得独立仲裁的目标。模块只决定“先检查什么”，不决定事实答案。

## 原则

1. **分歧优先**：独立来源对同一目标的回答越不一致，越值得独立检查。
2. **不确定性优先**：来源校准样本少、后验方差高或尚未校准，会提高检查优先级；不表示其回答必然错误。
3. **相关来源不重复计数**：相同 `group_id` 的来源只构成一个独立来源组。组内回答冲突时，该组按 UNSURE 处理。
4. **一致不等于事实**：不同来源可能共享数据、方法或系统性偏差。结果始终返回 `source_agreement_treated_as_truth=False`。
5. **盲仲裁**：仲裁者只收到原始文本和独立任务说明，不看到来源回答、来源身份或优先级分数。
6. **批次多样性**：受预算限制，且每个 context 在一个批次中最多选一项；已完成和待处理目标不重复提交。

## 优先级分项

- `disagreement`：不同独立来源组之间的成对分歧比例。
- `reliability_uncertainty`：每个独立来源组的后验方差、校准样本不足项和未校准惩罚的组级均值。
- `abstention_uncertainty`：独立来源组中 UNSURE 票的比例。

当前总优先级为三个分项之和。该分数仅用于批次排序，不是事实概率、模型准确率或真理评分。权重和惩罚值是待真实仲裁数据验证的工程启发式。

## 输入

`estimates` 按 source_id 索引，每个来源包含：
- `group_id`：来源相关性分组；
- `calibration_count`：校准样本数；
- `posterior_variance`：后验方差；
- `calibration_status`：CALIBRATED 或 UNCALIBRATED。

每个候选行包含 `target_id`、`context_id`、`raw_text` 和 `response_pattern`。响应只允许 UNIT、NOT_UNIT、UNSURE。若响应项携带校准状态，必须与来源估计一致。

## 输出

- `selected`：带有分项分数的内部候选列表。
- `adjudicator_packets`：只含 inquiry_id、target_id、raw_text、question、source_responses_hidden 的盲仲裁包。
- `source_agreement_treated_as_truth`：固定为 false。

## 运行

```bash
python -m unittest discover -s tests -v
```

## 限制

这是一个查询选择策略，不是仲裁结果，也不是因果/事实验证机制。来源组的定义质量、方差校准、分项权重和 context 粒度都需要真实仲裁记录验证。
