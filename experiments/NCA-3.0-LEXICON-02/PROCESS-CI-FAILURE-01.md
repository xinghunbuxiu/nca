 # LEXICON-02 PROCESS GATE — CI-FAILURE-01

状态：已归档；分类为测试断言文本/字段检查错误，评估器进程协议本身未发现数据泄漏。

- 失败提交：0eff33fd9355629f02f7d751b00b0085ae2335cc
- 专项 workflow run：47372834462
- Job：145180016315
- 17 项测试中 15 项通过、2 项失败。
- 失败一：测试正则预期 "unknown or nonheldout"，实际异常文本为 "unknown or non-heldout"；仅连字符匹配错误。
- 失败二：测试在整个 JSON 序列化结果中搜索子串 "target_span"，但指标名称 "heldout_exact_target_span" 合法包含该子串；错误地把指标名称当成了标签字段泄漏。修复为检查对象键是否包含 target_span / concept_id。
- 处理：只修正测试断言，不更改 evaluator worker、pipe 协议或指标内容。
- 原始失败保留，不覆盖。修复后 CI 结果另行记录。
