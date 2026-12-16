# NCA 学习—理解最小闭环 04：知识评估版本与冲突保留

日期：2026-12-15
状态：代码提交 `8b2599dbe2b7e8f32d186bedbc175af1a6009c18` 对应 PR CI #2435 完整成功；PR #43 仍为草稿，未合并。

## 1. 目标

当新来源加入、支持或反驳已有主张时，不能修改或删除旧输入、旧知识候选和旧评估。系统需要记录“当前对该主张的证据状态如何变化”，并能恢复历史版本。

## 2. 新事件

新增 `EpisodeEventType.KNOWLEDGE_REVISION`。每次一个新的知识候选加入知识视图后，为其 claim 追加一个版本事件：

- `claim_id`：subject、relation、object 的稳定命题身份，不含 polarity。
- `revision_number`：该主张的递增版本号。
- `previous_revision_event_id`：上一版状态事件。
- `assessment_event_id`：本次证据评估事件。
- `candidate_event_ids`：截至本版参与评估的知识候选事件。
- `state_status`：当前证据状态，如 INSUFFICIENT、SUPPORTED、REFUTED、CONFLICTED。
- `resolution`：若冲突则为 UNRESOLVED_CONFLICT；不自动选胜方。
- `evidence_origin_event_ids`：本版涉及的来源根事件。

版本事件的 parent 指向本次证据评估和上一版本；来源根单独保存在 evidence_origin_event_ids。理解结果会引用当前知识版本事件。

## 3. 状态变化示例

以同一命题“猫属于动物”为例：

1. 来源 A 支持：版本 1 = INSUFFICIENT。
2. 独立来源 B 支持：版本 2 = SUPPORTED（达到默认两个独立来源组门槛）。
3. 独立来源 C 反驳：版本 3 = CONFLICTED，resolution = UNRESOLVED_CONFLICT。

版本 1 和版本 2 的事件内容不被改写；三个知识候选和三份来源均保留。系统不按多数票自动决定真伪。

## 4. 重复输入边界

- 完全重复的同源输入仍保留输入、解析、候选和评估事件。
- 若该候选没有加入新的 FactMemory 事实（added_to_knowledge=false），不增加新的 KNOWLEDGE_REVISION 版本，也不重复创建记忆编码。
- 新来源或新候选加入知识视图时才创建新的 revision snapshot。

## 5. 恢复与追溯

LearningModel 启动时按 ledger 顺序重建候选列表、EvidenceAggregator 状态、最新 revision_event_id 和 revision_number。序列化恢复后，当前版本号、状态、前一版本链接和来源根应保持一致。

## 6. 认识论边界

KNOWLEDGE_REVISION 是当前证据评估视图的版本，不代表现实世界事实版本。SUPPORTED / REFUTED 只表示达到当前来源依赖门槛；CONFLICTED 表示存在不能被当前机制消解的相反证据。此阶段没有自动撤销、自动纠错裁决或来源可信度模型。

## 7. 验证结果

PR CI #2435：完整 success；853 项标准库测试及后续全部受控实验步骤通过。

运行记录：https://github.com/xinghunbuxiu/nca/actions/runs/49467751123

## 8. 下一阶段

进入整条闭环的系统性验收：检查每类事件的 schema/引用完整性、恢复一致性、输入和输出端的边界，以及检索结果是否只依赖已召回记忆。随后再设计显式“来源更正/撤回”操作；在没有可靠来源更正证据前，不自动删除或覆盖旧知识。
