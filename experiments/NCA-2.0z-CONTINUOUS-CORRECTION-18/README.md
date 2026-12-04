# NCA-2.0z-CONTINUOUS-CORRECTION-18 — 连续纠错链与历史证据谱系

## 研究问题

当同一条证据连续经历 A→B→C 两次显式纠错时，系统是否能够保持完整的历史谱系、只让当前有效证据参与新推理，并在快照恢复时验证整条纠错链？

## 假设

- A 被 B 替换后，A 状态为 SUPERSEDED，且 superseded_by 指向 B。
- B 再被 C 替换后，B 状态为 SUPERSEDED，且 superseded_by 指向 C。
- C 保持 ACTIVE；当前推理只能引用 C。
- 历史回答保留各自回答边界上的证据身份和状态。
- 快照恢复能够重建上述链条，并拒绝与事件账本不一致的伪造 superseded_by 关系。

## 方法与测试

精确测试提交：`90269ac67a7b3a8435a55d35265d2bf70998b308`

新增测试：`test_two_consecutive_corrections_preserve_full_evidence_lineage`

测试步骤：
1. 观察 A：“树属于动物。”，记录来源 source-A，并回答旧问题，确认 DIRECT 证明绑定 A 的 evidence ID。
2. 将 A 显式纠正为 B：“树属于植物。”，来源 source-B。旧问题变为 UNKNOWN；B 对应问题为 DIRECT，且绑定 B 的 ID。
3. 再将 B 显式纠正为 C：“树属于真菌。”，来源 source-C。A、B 对应问题均为 UNKNOWN；C 对应问题为 DIRECT，且绑定 C 的 ID。
4. 检查 A、B、C 的状态及 superseded_by 链接；检查生命周期事件依次为 OBSERVED、CORRECTED、CORRECTED。
5. Snapshot/restore 后要求快照完全一致，并核对六条历史回答的状态和证据 ID 序列：DIRECT(A)、UNKNOWN、DIRECT(B)、UNKNOWN、UNKNOWN、DIRECT(C)。
6. 恢复后再次查询当前 C，确认当前证明只引用 C。
7. 篡改 A.superseded_by，使其错误指向 C，同时保持事件账本不变；恢复必须以 `correction event does not match` 拒绝。

## 结果

- Push CI #47258513800：success。
- PR CI #47258521253：success。
- 两条 CI 均验证同一精确 SHA：`90269ac67a7b3a8435a55d35265d2bf70998b308`。
- 连续两次纠错的证据链、历史回答边界、快照往返和事件/状态一致性篡改检测均通过。

## 结论

在当前隔离的 NCA-2.0z 符号认知候选中，连续两次显式纠错可以保留 A→B→C 的完整证据谱系；历史回答保留其回答时的证据身份；当前推理仅使用 ACTIVE 的 C；恢复过程会拒绝与纠错事件不一致的 superseded_by 篡改。

## 结论边界与局限

这是一个确定性软件测试，不是现实世界自主学习实验。纠错由显式操作触发；系统没有因此获得自主事实发现、事实真伪判断、自然语言泛化、因果推理或神经网络模型能力。测试不证明可信时间、外部防篡改存储、分布式并发一致性、来源真实性或来源独立性。尚未进入大规模训练阶段。

## 后续研究

下一实验转向多分支纠错：同一历史证据是否可能产生互相竞争的修订分支；系统如何表示分支、选择当前活动分支，以及如何防止一个分支的撤回/纠错污染另一个分支。必须先明确冲突语义和并发写入规则，再实现测试；不得把线性 A→B→C 结果外推到并发场景。

## 历史保留

本实验的原始代码/测试提交与失败、修正或后续结果均不得覆盖。后续补充使用独立 amendment 或新实验目录。
