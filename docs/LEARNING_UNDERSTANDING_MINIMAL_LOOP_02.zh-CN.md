# NCA 学习—理解最小闭环 02：来源依赖与证据评估

日期：2026-12-15
状态：代码已通过 PR CI #2420；PR #43 仍为草稿，未合并。

## 1. 本阶段问题

第一阶段已能从原始输入追溯到知识候选和理解结果，但学习模型尚未调用已有的 `EvidenceAggregator`。因此，多个相同陈述可能被误当成多份支持证据；同一来源中的自相矛盾也缺少统一评估结果。

## 2. 来源身份成为正式记忆事件

新增 `EpisodeEventType.SOURCE_ORIGIN`。

- 每个 `(EvidenceSource, source_id)` 在一个个体账本内建立一个来源事件。
- 不同内容来自同一 source_id 时，输入事件引用同一个 SOURCE_ORIGIN。
- 相同内容来自不同 source_id 时，建立不同 SOURCE_ORIGIN。
- INPUT 的 `parent_event_ids` 指向来源事件；输入 payload 的 `evidence_origin_event_ids` 也指向该来源事件。
- `EpisodeLedger.evidence_origin_ids()` 沿事件链解析为带 ledger namespace 的来源根标识。

这使来源身份不再是游离的哈希字符串，而是账本中可查看、可引用、可恢复的事件。来源事件表达调用方声明的来源身份，不是密码学认证，也不证明内容真实。

## 3. 学习模型中的证据评估

每条成功解析的知识候选都会形成一条 `ClaimEvidence`：

- claim_id：由 subject、relation、object 生成，刻意不包含 polarity，因此正反命题归入同一主张。
- evidence_id：知识候选事件 ID。
- source_id：调用方提供的来源标识。
- origin_event_ids：由 SOURCE_ORIGIN 事件解析出的依赖根。
- kind：USER_REPORT 或 EXTERNAL_MATERIAL。
- polarity：SUPPORTS 或 REFUTES。

EvidenceAggregator 使用来源根的交集形成依赖组，而不是简单按输入条数或说话者数量计数。默认至少两个独立依赖组才返回 SUPPORTED 或 REFUTED。

每次评估追加 EVIDENCE_ASSESSMENT 事件，其 parent 指向被评估的知识候选，payload 保存分组、状态、来源和原始来源根。理解模型返回该评估及其事件 ID。

## 4. 回归场景

1. 单一来源只产生一个依赖组，状态为 INSUFFICIENT。
2. 同一来源重复相同内容，不增加知识事实，也不增加独立依赖组。
3. 同一来源提供不同内容，仍然属于一个依赖组。
4. 同一来源对同一主张给出正反陈述，依赖组内部冲突，状态为 CONFLICTED。
5. 不同 source_id 的相同陈述可形成不同依赖组；达到默认门槛后状态为 SUPPORTED。
6. 序列化恢复后，SOURCE_ORIGIN、输入链、知识候选、证据聚合结果和最近一次评估事件引用保持一致。
7. 新增 `不属于` 的受限 IS_A 句式，以便在同一命题身份下测试正反证据冲突。

## 5. 认识论边界

- SUPPORTED / REFUTED 仅表示达到当前依赖组数量门槛，不等于现实事实已验证。
- source_id 是调用方给出的来源身份。如果同一份资料被错误地分配不同 ID，系统仍可能把它们误判为独立来源。
- 不同来源也可能共享更上游的同一资料；当前仅按显式来源身份和事件 lineage 合并，尚无跨资料的自动来源溯源。
- 当前来源只接受 USER_INPUT 与 EXTERNAL_MATERIAL。跨个体转述仍被拒绝，直到显式 origin 继承和通信链实现。
- 证据评估不负责自动撤销知识、修改旧事件或决定现实真伪；原始事件始终追加保留。

## 6. 验证结果

最新代码提交：`ecfe77dd95a76ed6126aca9fffb058e225d13cd3`

PR CI #2420：
- 标准库测试：853 项通过。
- 后续现有受控学习、解析器、记忆检索、来源归因及数值实验步骤全部通过。
- 整个 workflow conclusion：success。

运行记录：https://github.com/xinghunbuxiu/nca/actions/runs/49466493566

## 7. 下一阶段

下一阶段将把现有 MemoryAccessibility 接入理解模型的检索路径，但只先做确定性 cue 回归：由已解析命题产生显式 cue，验证线索检索能否找回较早记录，并保留检索路径。暂不声称具备自由语义检索，也不引入第三个核心模型。
