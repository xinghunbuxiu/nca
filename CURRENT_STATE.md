# NCA 当前状态（2026-12-14 原型117-H QP数值敏感性）

**最新阶段：** 原型117-H——现有对偶坐标QP求解器在近相关约束、正比例行缩放和已知矛盾约束下的受控实验。
**已验证：** 约束与 bound 同时正比例缩放时原始可行域不变，最优解保持一致，乘子单位反向变化；已知矛盾约束不被误报为 solved 或一般 infeasible 证书。
**观察：** 对已知可行的近相关约束族记录条件数、状态、迭代数、KKT残差和原始 slack。
**限制：** 参数扫描不构成一般收敛界；not_converged 不是不可行证明；未修改求解器。
**下一步：** 根据实验结果决定是否需要独立的约束预处理/缩放研究；不接入原型116或生产触觉链路。


# NCA 当前状态（2026-12-15 原型117-I QP行缩放审计）

**最新阶段：** 原型117-I——固定解析 QP 上的正比例约束行缩放与原始单位 KKT 审计。
**前序验证：** 原型117-H完整CI成功；近相关约束族在epsilon 0.01至0.3的测试范围内均收敛，迭代数从103降至7（epsilon增大时），KKT残差约在浮点精度量级。
**本阶段目标：** 同时缩放每条约束行及其bound，记录求解状态、迭代数、解、乘子映射和原始单位可行性/KKT指标。
**关键数学关系：** A_i'=s_i A_i、b_i'=s_i b_i且s_i>0时可行域不变；原始表示乘子lambda_i=s_i*lambda_i'。
**边界：** 不修改QP求解器、不自动重标度、不声称归一化普遍改善收敛；不接入原型116或生产触觉链路。
**117-I结果：** CI #2388 success。所有13组行缩放（每行单独缩放至1e-6至1e6及反向尺度组合）均 solved，均为2次迭代；原始解、映射乘子、原始单位KKT指标与解析参考一致至浮点误差。该结果只说明这个可分离解析案例对所测缩放不敏感，不能推广到耦合QP。


# NCA 当前状态（2026-12-15 原型117-J）

**最新阶段：** 原型117-J——非对角正定 Hessian、相关活动约束下的正比例行缩放敏感性。
**前序状态：** 原型117-I 结果归档提交 37a75ab7666ff0dfad5851e1d6549608d4e509bc 的 CI #2389 完整 success。
**解析参考：** H=[[2,0.8],[0.8,1.5]]，A=[[1,0],[1,1]]，b=[1,2]；唯一最优解 (1,1)，原始表示乘子 (0.5,2.3)，目标值2.65。
**本阶段目标：** 在保持数学可行域不变的情况下扫描正比例行缩放，比较迭代数、缩放单位残差与原始单位 KKT 指标。
**边界：** 不修改QP求解器、不自动重标度、不把 not_converged 解释为不可行；不接入原型116或生产触觉链路。
**117-J结果：** CI #2391 success。15组缩放均返回 solved，但行缩放达到1e6时出现可复现的提前停止：解误差与原始单位互补误差约7.3e-6，远高于指定tolerance=1e-10。根因指向求解器停止尺度包含缩放后的bound和乘子。已增加缺陷复现测试；下一步先设计尺度稳健的KKT停止判据，再单独实现。


# NCA 当前状态（2026-12-15 原型117-K）

**最新阶段：** 原型117-K——独立、无量纲、正比例约束行缩放不变的 KKT 残差审计器。
**前序门禁：** 117-J结果归档提交7175a576c330935081f13475437fcaaf46d9bbe8 的 CI #2392 完整 success。
**本阶段定义：** 分别归一化 primal feasibility、dual feasibility、stationarity、complementarity；审计器独立于求解器。
**关键限制：** 诊断残差不是前向误差界；不证明不可行；不包含坐标更新停滞处理；不修改QP求解器。
**117-K结果：** 修正输入维度校验后，CI #2394 完整 success（841项测试及117-K实验通过）。审计器在9组缩放中保持四项归一化残差不变至浮点舍入误差；117-J基准缩放残差约5.57e-12，而1e6行缩放时约7.30e-6，明确识别当前solver的假成功。审计器仅为独立诊断，不修改solver。


# NCA 认知学习主线状态（2026-12-15）

**当前分支：** `research/nca-cognition-learning-regression`
**当前阶段：** 学习—理解最小闭环 01；草稿 PR #43，未合并。
**核心边界：** 两个核心模型：LearningModel 负责输入与学习，UnderstandingModel 负责问题理解与输出；两者共享同一个 EpisodeLedger 与 FactMemory。没有第三个 Agent。
**已实现原型：** 原始声明输入 → 解析事件 → 知识候选事件 → 查询事件 → 推断/解释结果事件。结果事件可引用查询和知识候选，知识候选可追溯到原始输入。
**记忆链原则：** parent_event_ids 与 evidence_origin_event_ids 分开；相同来源重复输入不制造独立来源；原始记录追加保留，不被后续推断覆盖。
**个体边界：** 每个 LearningUnderstandingSystem 绑定一个 individual_id，拒绝跨个体身份访问；尚无群体知识聚合。
**代码：** `nca/learning_understanding.py`；测试：`tests/test_learning_understanding.py`；设计记录：`docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_01.zh-CN.md`。
**CI：** PR #43 已创建并触发 NCA CI；截至本次状态记录，运行结果尚未完成/确认。不得标记成功。
**限制：** 仅支持现有有限中文命题句式与 IS_A / REQUIRES 两条规则；尚未接入自动记忆 cue 编码、EvidenceAggregator、知识修正、撤回、跨个体传播。
**下一步：** 根据 PR #43 CI 结果修复问题，再进行端到端记忆链回归与用户验收；未验收前不扩展多体模拟。


# NCA 认知学习主线状态更新（2026-12-15，闭环01）

**当前阶段：** 学习—理解最小闭环 01，PR #43 草稿，未合并。
**当前代码提交：** `44a1ae8c07bca2ed0ad9bc0bc51b359964572441`（该代码提交的 CI #2401 完整 success）；后续仅补充了说明文档。
**CI 结果：** #2396 通过；#2399/#2400 暴露一项测试夹具遗漏必填 source_id 的错误；#2401 修正后通过。标准库测试 850/850 通过，现有实验步骤成功。
**来源边界：** source_id 必填；当前仅 USER_INPUT / EXTERNAL_MATERIAL。跨个体 RECEIVED_COMMUNICATION 暂缓，直到实现显式来源继承。
**认识边界：** 知识候选为 RECORDED_UNVERIFIED；DIRECT/DERIVED 不代表事实真实性，输出提供 epistemic_status。
**可验收文件：** `nca/learning_understanding.py`、`tests/test_learning_understanding.py`、`docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_01.zh-CN.md`。
**下一步：** 用户验证输入、学习、检索/推理和记忆来源链；修正后再接入记忆可及性与证据评估，最后才进入多体实验。


# NCA 认知学习主线状态更新（2026-12-15，最小闭环02）

**分支：** `research/nca-cognition-learning-regression`
**PR：** #43 草稿，未合并 main。
**最新已验证代码提交：** `ecfe77dd95a76ed6126aca9fffb058e225d13cd3`。
**CI：** #2420 完整 success；853 项标准库测试通过，所有后续现有工作流步骤通过。
**核心模型：** LearningModel 输入/学习；UnderstandingModel 查询/理解/输出；共享 EpisodeLedger 与 FactMemory。
**记忆来源：** 新增 SOURCE_ORIGIN 事件；同一 `(EvidenceSource, source_id)` 在同一账本内共享来源根。INPUT、解析、知识候选、评估、查询、推断均可沿 parent/origin 链回溯。
**证据评估：** EvidenceAggregator 已接入 LearningModel。单一来源不足；同源不同内容仍依赖；同源正反命题冲突；不同 source_id 可以形成独立组。EVIDENCE_ASSESSMENT 事件记录分组和结果。
**认识边界：** SUPPORTED/REFUTED 只表示达到来源组门槛，不是事实真实性证明；source_id 由调用方提供。
**限制：** 仅受限中文句式；USER_INPUT/EXTERNAL_MATERIAL；无自动知识撤销/版本生命周期；无跨个体通信；无群体知识视图；无通用语义理解。
**可验证文档：** `docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_01.zh-CN.md`、`docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_02.zh-CN.md`。
**下一步：** MemoryAccessibility 确定性 cue 检索接入理解路径，先验证可追溯回忆，不扩展第三个模型。


# NCA 认知学习主线状态更新（2026-12-15，最小闭环03）

**分支：** `research/nca-cognition-learning-regression`
**PR：** #43 草稿，未合并 main。
**最新已验证代码提交：** `62a8bae61c38e4801e4f4972db2a976553dbb8d3`。
**CI：** #2427 完整 success；853 项标准库测试通过，后续全部现有受控实验步骤通过。
**模型边界：** 仍只有 LearningModel（输入/学习）和 UnderstandingModel（检索/推理/输出），共享 EpisodeLedger、FactMemory 和事件驱动的 MemoryAccessibility。
**来源与证据：** SOURCE_ORIGIN → INPUT → PARSED_PROPOSITION → KNOWLEDGE_CANDIDATE → EVIDENCE_ASSESSMENT；来源依赖由 EvidenceAggregator 评估。
**记忆检索：** KNOWLEDGE_CANDIDATE → MEMORY_ENCODING；理解查询召回时写 MEMORY_RETRIEVAL。结果事件引用查询、知识候选和检索事件。
**Cue 边界：** cue 仅由成功解析命题的 subject/relation/object 精确字段生成；关联扩散不等于语义理解。tick 为 ledger 事件序号，不是物理时间。
**限制：** 无同义改写检索、无一般文本自动学习、无知识修正/撤回/版本生命周期、无跨个体通信和群体知识视图。
**文档：** `docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_01.zh-CN.md`、`docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_02.zh-CN.md`、`docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_03.zh-CN.md`。
**下一步：** 实现可追溯的知识修正与版本化，不删除原始经历，不把新判断覆盖成旧事实。


# NCA 认知学习主线状态更新（2026-12-15，最小闭环04）

**分支：** `research/nca-cognition-learning-regression`
**PR：** #43 草稿，未合并 main。
**最新已验证代码提交：** `8b2599dbe2b7e8f32d186bedbc175af1a6009c18`。
**CI：** #2435 完整 success；853 项标准库测试通过，后续所有受控实验步骤通过。CI #2430–#2435 均 success。
**核心模型：** LearningModel（输入/学习）与 UnderstandingModel（检索/推理/输出）；共享事件账本、知识视图和事件驱动的 MemoryAccessibility。
**来源链：** SOURCE_ORIGIN → INPUT → PARSED_PROPOSITION → KNOWLEDGE_CANDIDATE → EVIDENCE_ASSESSMENT。
**记忆链：** KNOWLEDGE_CANDIDATE → MEMORY_ENCODING；查询时 MEMORY_RETRIEVAL；理解结果引用检索事件。
**知识版本：** KNOWLEDGE_REVISION 形成不可变状态快照，记录 previous revision、assessment、candidate events、状态和来源根。冲突保留为 UNRESOLVED_CONFLICT，不投票。
**边界：** SUPPORTED/REFUTED 仅表示来源组门槛；source_id 由调用方提供；cue 为精确命题字段；tick 为 ledger 事件序号；无显式来源更正/撤回；无跨个体传播和群体知识视图。
**文档：** `docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_01.zh-CN.md` 至 `docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_04.zh-CN.md`。
**下一步：** 做事件 schema、引用完整性、恢复一致性和端到端回归审计；通过后交付用户验收。


# NCA 认知学习主线状态更新（2026-12-15，最小闭环05）

**分支：** `research/nca-cognition-learning-regression`
**PR：** #43 草稿，未合并 main。
**最新已验证代码提交：** `48c3a1439ca6dd6c6da09dc583f604cc411481cc`。
**CI：** #2440 完整 success；856 项标准库测试通过，后续全部现有受控实验步骤通过。
**结构审计：** 新增 LearningUnderstandingSystem.validate_integrity()，验证 SOURCE_ORIGIN、INPUT、PARSED_PROPOSITION、KNOWLEDGE_CANDIDATE、EVIDENCE_ASSESSMENT、MEMORY_ENCODING、MEMORY_RETRIEVAL、KNOWLEDGE_REVISION 和理解结果的引用与恢复一致性。
**当前完整链：** 来源事件 → 原始输入 → 解析 → 知识候选 → 证据评估 → 记忆编码 → 线索检索 → 推断/解释 → 知识状态版本。
**回归：** 恢复后完整性摘要一致；故意破坏查询引用会被审计拒绝。
**边界：** 结构有效不证明来源真实性、事实真伪或通用理解；受限中文句式、个体内存、确定性 cue 仍是当前原型边界。
**文档：** 最小闭环01至05，详见 docs/LEARNING_UNDERSTANDING_MINIMAL_LOOP_05.zh-CN.md。
**下一步：** 系统级验收与参数敏感性实验，之后交付用户验收；不启动群体模拟，直到单体链路稳定。


**恢复安全补充：** LearningUnderstandingSystem.from_json() 现在自动运行 validate_integrity()；不完整的来源、检索、知识版本或理解结果引用会在恢复阶段失败，而不是带病进入运行态。
**最新 CI：** #2444 success；856 项标准库测试通过。


# NCA 认知学习主线状态更新（2026-12-15，来源撤回与多路径恢复）

**分支：** `research/nca-cognition-learning-regression`
**PR：** #43 Draft/open，未合并 main。
**最新代码提交：** `299b17a6b82e5d531b50ce7d2045eaf7204d87b7`
**CI：** Run #2493（`49485924951`）completed/success；93/93 步骤成功；主标准库测试 866 项通过。

**来源生命周期：**
- 新增 `SOURCE_STATUS_CHANGE` 追加式事件，记录 ACTIVE/WITHDRAWN 状态；不删除来源、输入、候选或旧评估。
- `withdraw_source` 从活动证据投影中排除来源；`restore_source` 重新纳入并触发必要的评估与依赖推理重评估。
- `correct_source` 采用撤回旧来源并以新 source_id 接收一条替代陈述；禁止复用已撤回 source_id 继续输入。
- 每次来源状态改变都追加证据评估与知识版本快照，即使总体状态未变，也保留证据组变化的审计记录。
- `validate_integrity` 检查来源状态迁移、来源引用、证据评估候选和状态事件 parent links。

**推理链：**
- proof path 保留各自前提候选和极性，独立评估后聚合。
- 来源撤回/恢复可以沿两层依赖链传播；替代路径仍有效时保留结论支持；最后有效路径失效后，下游转为冲突/未验证。
- 恢复事件和重评估事件追加写入，原始推理和经历保持不可变。

**已验证回归：**
- 单来源撤回使两来源命题回到 INSUFFICIENT，依赖推理转为 UNVERIFIED。
- 来源恢复后命题和依赖推理恢复 SUPPORTED。
- 来源更正保留旧历史并建立新的来源根。
- 两条替代路径组成的多层推理链：两条反证来源撤回后恢复；逐一恢复反证后，一条路径冲突不会抹掉另一条路径的支持；两条都恢复反证后，下游重新转为 CONFLICTED。
- JSON 恢复后来源活动状态、证据聚合和完整性摘要一致。

**边界与后续：**
- source_id 仍由调用方提供，不是现实来源身份认证；撤回/恢复是当前知识视图中的证据状态，不证明来源真实或虚假。
- `correct_source` 当前一次替换一条受限命题；多命题来源的事务性更正尚未实现。
- 仍需审计多来源依赖组部分撤回、source_id 重用策略、事件依赖 DAG/循环检测，以及不同极性推理候选的状态继承。
- 不启动群体模拟；先稳定单体认知事件链。


# NCA 认知学习补充审计（2026-12-15，派生来源闭包）

**最新代码提交：** `7f60853842985bc410a99adac472d62706d154f8`
**CI：** Run #2501（`49486989566`）completed/success；93/93 步骤成功；867 项标准库测试通过。
**修正：** 内部推理候选不能无条件永久继承上游全部来源根，也不能被简单地一律排除。当前 `_active_candidate_origin_ids` 沿仍可用的 proof paths 递归计算活动来源闭包，只保留活动的原始来源根。
**语义：** 派生候选可形成一个继承来源组，但不产生新的独立来源；当上游来源全部撤回时，派生候选不再携带这些失效来源，不能与一条新外部来源错误地凑成两个独立组。
**新增回归：** 上游全部来源撤回后，单一外部来源仍不足以支持派生结论；保留既有“有效派生来源组 + 新独立来源”达到来源门槛的测试。
**剩余审计：** 部分来源撤回、事务性多命题更正、依赖 DAG/循环检测，以及不同极性内部推理候选的来源闭包。


# NCA 认知遗传研究状态（2026-12-16）

- 研究分支：`research/nca-cognition-learning-regression`；PR #43 Draft/Open，未合并。
- 基线 HEAD：`f222856180326e100825ea2781b2cf1952c7e5d6`；该精确提交 PR CI #2674 completed/success。
- 新增 Prototype 132：双个体认知结构遗传与交叉重组；实现、专项测试和协议文档已提交到当前隔离分支，结果以新提交的精确 HEAD CI 为准。
- 研究边界：只证明重复有序字符关联的传递和路径重组，不证明字义、语义或自主理解；父代经历不复制为子代亲身经历。
- Final Held-out 保持封存；不合并 PR #43；失败实验必须保留。


## Prototype 132 输入边界修正（2026-12-16）

- 首轮实现提交 `e75410dcd65657fe3e374c5b97dcb70cb0025f23` 对应 PR CI #2675 success，标准库回归 1113 项通过，Prototype 132 专项 11 项通过。
- 复核发现“3000 字同时输入”与“有序字符经历”必须分开：同时呈现批次不能自动产生两两/顺序关联。
- 新增 `receive_batch` 只记录同时刺激；`observe_sequence` 才记录后续有序经历并诱导相邻序列模式。修正后提交的 CI 待验证。


## Prototype 132：3000 字规模重组审计（2026-12-16）

- 同时批次与后续有序经历已分离；修正提交 `0b951d192e9982e12d1c9d30d154b17e87a1df3f` 对应 PR CI #2676 completed/success，标准库回归 1114 项通过，Prototype 132 专项 12 项通过。
- 规模审计发现朴素双亲结构两两比较是 O(|A|×|B|)，对 3000 字连续序列会做近 900 万次不必要比较。
- 改为按端点建立索引，只检查实际可拼接路径；新增 3000 字序列重组回归，当前提交等待精确 HEAD CI。


## Prototype 132 精确 HEAD 验证完成（2026-12-16）

- 最新实现提交：`008d5cdd2a9a88ebed64cfd3b64292ab1bf4a7b3`。
- PR #43 CI #2677（run `49808984326`）completed/success，head SHA 与实现提交完全一致；93/93 工作流步骤成功。
- 标准库回归 1115 项通过；Prototype 132 专项 13 项通过。
- 3000 字规模案例：每个个体形成 2999 个重复相邻结构；子代继承 5998 份结构并生成 5996 个三符号组合路径；专项测试约 0.053 秒。
- 结论仅限同时刺激与有序经历分离、父代结构传承、显式路径重组和子代独立经历；不代表字义或通用理解已实现。
- PR #43 仍 Draft/Open，未合并；Final Held-out 继续封存。
