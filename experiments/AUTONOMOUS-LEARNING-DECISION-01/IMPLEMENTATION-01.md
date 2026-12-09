# AUTONOMOUS-LEARNING-DECISION-01 — Gap diagnosis implementation 01

状态：IMPLEMENTED（受控结构化输入）；尚未证明自然语言目标理解或自主学习。

## 本次实现

新增 `nca.learning_gap_diagnosis`，仅接收显式成功条件、逐项评估记录和证据来源谱系。输出 UNKNOWN、PARTIAL、SUPPORTED、CONFLICTED 四种状态，并列出未满足条件及尚未解决条件。

- 支持条件可声明最低独立来源数。
- 同一 provenance_root 下的转载/派生材料只计作一个独立来源。
- 同时存在 SUPPORTS 与 CHALLENGES 时标记 CONFLICTED，不静默覆盖。
- 每个判断保留 assessment_id、evidence_id 和来源根。
- 不从描述文本抽取关键词，不生成搜索问题，不调用网络或大模型。

## 运行

```bash
python -m unittest tests.test_learning_gap_diagnosis
python -m experiments.AUTONOMOUS_LEARNING_DECISION_01.run_gap_diagnosis
```

## 限制

该实现验证的是“在评估结果已由外部提供时，能否可靠归类缺口”。它还不能判断评估本身是否正确，也不能自行生成评估、拆解自然语言目标或选择搜索行动。状态 IMPLEMENTED 仅指本地逻辑与测试代码已提交；需由 CI 或本地执行结果确认测试通过。
