# LEXICON-02 DATA GATE — CI-FAILURE-01

状态：已归档；分类为测试期望/夹具计数错误，不是实现缺陷。

- 首次失败提交：0eb3ab89b37ac6e15fae63b6f4bdd84b13d1e699
- Push workflow run：47363222451
- Job：145146019681
- 专项测试：12 项运行，11 项通过，1 项失败
- 失败测试：test_train_and_heldout_are_disjoint
- 原始断言：期望 heldout_context_families = 4
- 实际结果：heldout_context_families = 3
- 原因：生成器为每个概念生成 3 条留出观察，模板索引范围为 0..2，因此实际有 3 个留出模板族。测试错误地把训练模板族数量 4 复制到了留出断言。
- 处理：仅将测试预期修正为 3；不更改生成器、数据、评估器或研究假设。
- 历史失败不删除、不覆盖。修复提交及新 CI 结果另行记录。
