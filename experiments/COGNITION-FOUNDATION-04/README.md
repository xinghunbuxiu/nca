# COGNITION-FOUNDATION-04：受控环境中的有限假设检验

## 研究问题

当多个候选解释对某个测试给出不同预测时，系统能否在有限预算内选择一个区分性测试、接收环境结果，并把结果作为可追溯证据追加到每个候选假设上？当没有可区分测试时，系统是否停止并保留未知，而不是强行选出赢家？

## 本轮实现

- `nca/learning_episode.py` 将 FOUNDATION-03 的预测排序原语接入一个有预算上限的 episode。
- 检验执行由调用者注入的 `execute_test` 环境接口完成；结果必须包含 test_id、原始 Observation 和实际 outcome。
- 每个候选假设都追加 SUPPORTS 或 CHALLENGES 证据，说明其声明预测与观察结果是否一致。
- 已执行测试不会重复推荐；预算耗尽或没有区分性测试时停止。
- 报告始终把所有假设列为 unresolved。单次结果不自动选出赢家、不提升为 VERIFIED。

## 能力边界与实验设计限制

本轮是**受控闭环编排原语**，不是自主假设生成或自主实验设计。候选假设、候选测试和每个假设的预测仍由调用者提供；环境由外部回调执行。代码只负责排序、调用、校验结果、记录证据和遵守预算。

因此本轮不能证明 NCA 已能从任意原始材料自主发现规则，也不能证明预测本身正确。SUPPORTS/CHALLENGES 只表示实际 outcome 与声明预测一致或不一致，不代表该假设整体为真或为假。

## 测试覆盖

- 区分性测试被选中并执行；
- 每个假设均得到与预测一致性对应的证据；
- 无区分性测试时不执行，保留所有候选；
- 测试预算是硬上限；
- 环境返回错误 test_id 时拒绝；
- 负预算拒绝。

## 结果状态

本文件记录实验协议与实现范围。CI 结果和实测数据应追加到独立的 RESULT 文件，不覆盖本档案或任何历史失败证据。

## 第二阶段：评估端隐藏规则环境

新增 `nca/controlled_environment.py`。环境持有隐藏规则和 test_id 到输入的映射；调用者只能通过 `execute(test_id)` 取得 `TestResult`。结果中只包含 test_id、原始 Observation 和观察到的 outcome，不包含规则函数本身。该隔离是实验接口边界，不是抵御同进程恶意 Python introspection 的安全沙箱。

控制任务使用两条可能规则：
- parity rule：偶数输入输出 A，奇数输入输出 B；
- constant rule：所有输入均输出 A。

初始观察只给出 2→A 和 4→A，因此两条规则均与已有观察相容。候选检验 3 和 5 在两条规则下预测不同结果。测试分别运行两种隐藏规则，验证实际结果会反转 SUPPORTS/CHALLENGES 证据极性。

另修正 episode 报告：除保存 observation_id 引用外，报告现在保留完整原始 Observation，避免证据链只有引用而丢失本轮观察内容；相同 observation_id 不允许绑定不同内容。

## 第二阶段测试覆盖

- 隐藏 parity 规则下，奇数探针支持 parity 假设、挑战 constant 假设；
- 隐藏 constant 规则下，证据极性反转；
- 环境拒绝未注册 test_id 和重复执行；
- 非法隐藏规则输出拒绝；
- Episode 报告保留原始 Observation；
- 隐藏规则不出现在 learner-facing TestResult / episode snapshot 中。

注意：候选假设和预测仍然由测试夹具提供；该实验验证的是受控环境接口、测试执行和证据更新链路，不是自主提出假设。规则函数在同一 Python 进程中不构成安全隔离。
