# Learning question generation — implementation 02

状态：IMPLEMENTED（受控结构化目标）；不是自主语义规划。

## 做了什么

新增 `nca.learning_question_generation`。它只接受缺口诊断结果，以及与开放缺口显式绑定的结构化学习目标，按通用认知意图构造问题：
- 定义（DEFINE）
- 机制解释（EXPLAIN_MECHANISM）
- 因果解释（EXPLAIN_CAUSALITY）
- 比较（COMPARE）
- 反例寻找（FIND_COUNTEREXAMPLE）
- 定量（QUANTIFY）

每个问题保留 criterion_id、预期答案类型、验证方式、优先级和生成理由；没有覆盖到的缺口会明确列出。支持中英文模板。

## 边界

当前模块不会从自由文本自动推断目标、选择意图或产生真实搜索式。目标描述、意图、答案类型和验证方式仍由上游规划者提供。模板生成只证明了可追溯的问题构造，不证明问题有用。

## 下一项评估

下一阶段应测试问题是否可回答、是否区分相近概念、能否命中缺口，以及回答后是否提升原任务表现。必须与直接搜索原问题、固定搜索词基线比较，并使用未参与设计的任务。
