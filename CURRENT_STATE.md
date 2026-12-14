# NCA 当前状态（2026-12-14 原型103更新）

**最新研究：** 原型103——细胞信号传播机制审计与路径汇合验证  
**已验证基线：** `c19184f0697a80e8106babe29a66a273f5cb1c23`（原型102；Run #2344 成功）  
**本轮目标：** 审计即时单跳与逐 tick 传播两套已有机制，验证分支路径汇合、幅度衰减、来源路径和零传输边界。  
**关键发现：** TemporalCellSignalNetwork 已支持逐边逐 tick 传播、路径保留和环路防回访；但 source_cell 不是唯一刺激事件 ID，汇总活动无法还原各条事件。AdaptiveCellularTouchSensor 仍使用即时单跳网络，传播副本未进入 touch_signals 注意输入。  
**边界：** 不新增传播机制，不改生产触觉链路，不接入注意或记忆；tick 和 transmission 均为实验参数。  
**工作方式：** 直接在 main 上推进；每轮检查最新 HEAD 对应的完整 CI。

# NCA 当前状态（2026-12-14 原型102更新）

**最新研究：** 原型102——连续空间距离与空间区域分组  
**已验证基线：** `4e786c4a23043c82a598af71171965818bea7d40`（原型101；Run #2343 已成功）  
**本轮目标：** 固定连续坐标，扫描欧氏距离阈值，检查空间区域分组与刚体旋转不变性。  
**边界：** 距离阈值和坐标均为合成实验参数；不改生产注意机制、不写记忆，不代表真实组织连接或生理传播距离。  
**工作方式：** 直接在 main 上推进；每轮检查最新 HEAD 对应的完整 CI。

# NCA 当前状态（2026-12-14 原型101更新）

**最新研究：** 原型101——空间注意分组对扇区分辨率的敏感性  
**已验证基线：** `d747f2c99f6d0fdfc1f2cfac24d9695fbe911f66`（原型100；Run #2342 已成功）  
**本轮目标：** 固定物理角度位置，改变离散扇区数量，测量局部位置与空间区域分组变化。  
**边界：** 8/16/32扇区均为实验参数；本轮不改生产注意机制、不写记忆，不代表人体受体分布或神经分辨率。  
**工作方式：** 直接在 main 上推进；每轮检查最新 HEAD 对应的完整 CI。

# NCA 当前状态（2026-12-14 原型100更新）

**最新研究：** 原型100——空间区域注意的弱信号连带效应  
**最新已验证基线：** `1d9459373f0351e707ee42e4633698371b9df1e8`（原型99；Run #2341 已成功）  
**本轮目标：** 检查区域整体选中是否会连带带入弱信号，并挤掉独立的高优先级信号。  
**方法：** 三组人工可控数值输入，容量1，对照单通道、局部位置组和空间活动区域。  
**边界：** 弱/显著阈值是实验分析标签；本原型不改生产注意机制、不写入记忆，不代表生理阈值或人类注意结论。  
**工作方式：** 直接在 main 上推进；每轮检查最新 HEAD 对应的完整 CI。

# NCA 当前状态（2026-12-14 原型99更新）

**最新研究：** 原型99——单通道、局部位置组与空间活动区域的注意竞争对照  
**最新已验证基线：** `c61ba2df30eef8e745d3ab9a215c14245fde7a89`（原型98；Run #2340 已成功）  
**本轮目标：** 使用相同触觉输入比较三种注意预算单位，并同时报告组数、通道数、遗漏和空间覆盖。  
**设计约定：** 组优先级取组内最大通道优先级；空间区域按环形扇区邻接形成；均为实验规则，不是生理结论。  
**边界：** 原型99只做选择层比较，不写记忆账本，不改生产 AttentionSelector。不同粒度的容量单位不同，不可直接视为等成本预算。  
**工作方式：** 直接在 main 上推进；每轮检查最新 HEAD 对应的完整 CI。

# NCA 当前状态（2026-12-14 原型98更新）

**最新研究：** 原型98——多点触觉输入与有限注意竞争  
**基线 HEAD：** `7cbb6ce1206e5c7878facbdad1b3c1db7ba21d7d`  
**本轮目标：** 验证多个身体位置同时受刺激时，现有注意容量如何分配及遗漏。  
**关键发现：** 注意容量按受体通道计量，不按完整接触位置计量；同优先级按 signal_id 字典序打破平局。  
**边界：** BodySignalIntegrator 仅用于并行观察空间活动，尚未参与注意决策；当前平局规则是工程确定性策略，不是生理机制。  
**工作方式：** 直接在 main 上推进；以最新 HEAD 对应的完整 CI 为准。

## 原型98完成标准
1. 两个几何接触确实落在不同身体扇区。
2. 空间活动场保留两个局部活动，不被压成全局标量。
3. 容量0/1/2/4下，注意和记忆线索数量符合实际选择结果。
4. 未注意信号及隐藏世界对象ID不进入个体记忆。
5. 记录现有单通道粒度与确定性平局规则的限制。

---

# NCA 当前状态（2026-12-14 原型97更新）

**最新研究：** 原型97——机械触觉帧接入注意与情景编码  
**基线 HEAD：** `f9833a0e9414b002d224bc2e4ac16dfa4cf5e223`  
**本轮目标：** 打通触觉观察→注意→账本→记忆痕迹→延迟检索的最小链路。  
**边界：** 不宣称完整认知闭环；编码强度仍为实验输入，cue ID 不等于语义概念。  
**工作方式：** 直接在 main 上推进；以最新 HEAD 对应的完整 CI 为准。

## 原型97完成标准
1. EmbodiedWorld 根据 Body 与 PhysicalObject 几何关系产生 PerceivedObject，机械触觉通路输出可转换为 AttentionSignal。
2. cue 身份跨帧稳定，frame/event 身份保留具体发生来源。
3. 只有注意选中的信号写入个体账本和记忆痕迹。
4. 零激活且零变化的通道不进入注意。
5. 后续独立触觉帧（刺激释放）能经注意形成相同通道/位置 cue，并在延迟后找回先前经历。
6. 未注意信号不得通过账本或记忆序列化泄漏。

---

# NCA 当前状态（2026-12-14 架构审计更新）

**最新审计记录：** [认知架构一致性审计](docs/COGNITIVE_ARCHITECTURE_AUDIT_96.zh-CN.md)
**审计基线 HEAD：** `193266be67fc616ab6804c1b41940dd9fd0c03a6`
**基线 CI：** [Run #2335 — success](https://github.com/xinghunbuxiu/nca/actions/runs/49218278554)
**本轮决定：** 暂缓原型96；先完成感官—注意—经历—记忆的数据流审计和端到端连接验证。
**本轮代码变更：** 无运行时代码变更；仅增加架构审计文档与交接记录。
**工作方式：** 直接在 main 上推进；最终必须检查最新 main HEAD 对应的 CI。

## 当前架构判断
NCA 已有物理交互、机械/温度感受、身体信号整合、注意、情景记忆、关联回忆、来源归属和行动学习等局部原型；但尚未形成自动连续运行的完整认知个体。尤其是身体信号到注意、注意到编码、关联激活到候选评分之间仍有接口/语义缺口。

## 当前下一步
1. 绘制代码实际执行的数据流，不把文档设想当成已连接实现。
2. 明确原型78与90/91两种关联来源和职责。
3. 选一个机械触觉场景，打通物理接触→受体→身体信号→注意→经历→记忆→延迟检索。
4. 验证未注意信号不进入个体记忆，来源链不丢失。
5. 端到端成立后再决定原型96是否值得实施。

---

# NCA 当前状态（2026-12-14 更新）

**最新研究：** 原型95——线索匹配度与记忆新近性的竞争  
**最终 main HEAD：** `072594cdc2d3bd0e52c0c334db80d920cc6fda8d`  
**最终 CI：** [GitHub Actions Run #2333 — success](https://github.com/xinghunbuxiu/nca/actions/runs/49218117248)  
**仓库：** https://github.com/xinghunbuxiu/nca  
**工作方式：** 直接在 main 上推进；每轮结束检查最新 main HEAD 对应的 CI。

## 原型95已完成
- 复用 `MemoryAccessibility.retrieve`，未增加重复机制。
- 新增7项测试、实验脚本和中文研究协议；CI 已纳入。
- 当前线索 rain/roof/indoor；旧经历匹配度0.75、tick 0编码；新经历匹配度0.25、tick 40编码；tick 50评估。
- cue_strength=0时近期但较弱匹配的新经历领先；cue_strength=0.2时高匹配旧经历反超；0.5和1.0也由旧经历领先。
- 反向条件中新经历同时更新且匹配度更高，因此领先。
- 最终 CI 的标准测试660项及原型95测试/实验步骤通过。

## 关键边界
- cue similarity 是结构化 cue 的 Jaccard 重叠，不代表语义理解。
- cue_strength 是当前检索公式的实验参数，不是生理常数，也不等同于注意力。
- 检索排名不代表记忆真实、准确或重要。
- 未引入身体状态、情绪、主动抑制、重巩固或内容重构。
- 区分客观世界、个体感知、记忆、推断和实验真值；相关不等于因果，重复来源不等于独立证据。

## 下一步
原型96：同一当前线索经由不同联想路径激活记忆时，路径来源与线索匹配如何共同影响候选；防止相关路径被误算成多份独立证据。

---

# NCA 当前状态（2026-12-14 更新）

**最新研究：** 原型95——线索匹配度与记忆新近性的竞争  
**最新代码/文档提交：** 待最终 CI 验证  
**仓库：** https://github.com/xinghunbuxiu/nca  
**工作方式：** 直接在 main 上推进；最终必须核对最新 main HEAD 对应的 CI。

## 原型95
- 复用 `MemoryAccessibility.retrieve`，未增加重复机制。
- 新增 `tests/test_cue_match_vs_recency_95.py`（7项）、`experiments/cue_match_vs_recency_95.py`、`docs/CUE_MATCH_VS_RECENCY_95.zh-CN.md`。
- 固定当前线索 rain/roof/indoor；旧经历匹配度0.75、tick 0编码；新经历匹配度0.25、tick 40编码；tick 50评估。
- 比较 cue_strength 0、0.1、0.2、0.5、1.0，检验近期性与匹配度的排序翻转。
- CI 已加入原型95测试与实验步骤。

## 认知边界
- cue similarity 是结构化线索 Jaccard 重叠，不代表语义理解。
- cue_strength 是检索公式实验参数，不是生理常数。
- 排名不代表记忆真实、准确或重要。
- 未引入身体状态、情绪、主动抑制或记忆重巩固。
- 继续区分客观世界、个体感知、记忆、推断和实验真值；不把相关当因果，不把重复来源当独立证据。

## 下一步
原型96：同一当前线索通过多条联想路径激活记忆时，路径来源、线索匹配与候选排序的关系；防止相关路径被误计为独立证据。

---

# NCA 当前状态（2026-12-14 更新）

**最新研究：** 原型94——近期经历对旧记忆检索竞争的影响  
**原型94代码与测试提交：** `30a9835277b9dc6f887d63fe3c9919612252cebd`  
**原型94验证：** [GitHub Actions Run #2325 — success](https://github.com/xinghunbuxiu/nca/actions/runs/49214207463)  
**仓库：** https://github.com/xinghunbuxiu/nca  
**当前分支约定：** 直接在 main 上推进；每轮结束检查最新 main HEAD 对应的完整 CI。

## 原型94本轮内容
- 检查并复用现有 `MemoryAccessibility.retrieve`，没有新增重复的近期记忆机制。
- 近期优势来自时间衰减后的 accessibility，以及排序中的 accessibility 次级键。
- 新增测试：`tests/test_recent_memory_competition_94.py`（7项）
- 新增实验：`experiments/recent_memory_competition_94.py`
- 新增中文协议：`docs/RECENT_MEMORY_COMPETITION_94.zh-CN.md`
- CI 已加入原型94测试和实验步骤。

## 原型94实测结论
- 正常衰减、tick 50：旧经历可及性 0.121802，新经历 0.603288。
- cue_strength=1 时两者分数都为 1.0，但 accessibility 次级排序仍使新经历领先。
- 关闭时间衰减后，两者可及性均为 0.9，年龄优势消失。
- 候选容量1时旧经历暂时不在 shortlist；容量2时新旧经历均保留。
- 旧经历原始账本内容和记忆痕迹没有被覆盖。
- 以上是当前确定性模型的程序行为，不是人类记忆普遍定律。

## 项目原则
- NCA 核心研究认知机制，不是游戏或通用 Agent 框架。
- 区分客观世界状态、个体感知、记忆、推断与外部实验真值。
- 未知和不确定必须保留；相关不等于因果；重复来源不自动构成独立证据。
- 实验参数不是生理常数；窄实验不能证明通用智能或人类普遍规律。
- 优先复用已验证机制，不为相同功能重复建模。
- 失败与修正保留在开发日志，不把中间失败描述成最终成功。

---

# NCA 当前状态（2026-12-14 更新）

**最新研究：** 原型94——近期经历对旧记忆检索竞争的影响  
**最新实现提交：** 待最终 CI 验证  
**仓库：** https://github.com/xinghunbuxiu/nca  
**当前分支约定：** 直接在 main 上推进；每轮结束检查最新 main HEAD 对应的完整 CI。

## 原型94本轮内容
- 检查并复用现有 `MemoryAccessibility.retrieve`，没有新增重复的近期记忆机制。
- 近期优势来自时间衰减后的 accessibility，以及排序中的 accessibility 次级键。
- 新增测试：`tests/test_recent_memory_competition_94.py`
- 新增实验：`experiments/recent_memory_competition_94.py`
- 新增中文协议：`docs/RECENT_MEMORY_COMPETITION_94.zh-CN.md`
- CI 已加入原型94测试和实验步骤（最终提交状态待确认）。

## 原型94核心边界
- 新经历可以因较高可及性排在旧经历之前；候选容量有限时旧经历可能暂时落选。
- 旧经历的账本内容、来源和编码痕迹不应因此被覆盖。
- cue_strength=1 会抵消分数中的可及性差异，但当前排序仍使用 accessibility 作为次级键。
- 关闭时间衰减后，年龄导致的可及性优势消失。
- 近期排序优势不等于真实性、准确性或重要性。

## 项目原则
- NCA 核心研究认知机制，不是游戏或通用 Agent 框架。
- 区分客观世界状态、个体感知、记忆、推断与外部实验真值。
- 未知和不确定必须保留；相关不等于因果；重复来源不自动构成独立证据。
- 实验参数不是生理常数；窄实验不能证明通用智能或人类普遍规律。
- 优先复用已验证机制，不为相同功能重复建模。
- 失败与修正保留在开发日志，不把中间失败描述成最终成功。

---

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-12
**Latest embodied-world prototype:** `ee82b7f353864f7ef20900db5d9ea6281b7e4e91`
**Embodied-world tests:** [Run #1658 — success](https://github.com/xinghunbuxiu/nca/actions/runs/48984846032)
**Latest verified CI:** [Run #1658 — success](https://github.com/xinghunbuxiu/nca/actions/runs/48984846032)
**Latest active-exploration implementation:** `d3ba3c83326e8a27c99a72aa1d3e2547888cc7b3`
**Active-exploration tests:** [Run #1651 — success](https://github.com/xinghunbuxiu/nca/actions/runs/48984529832)
**Latest documentation update:** [Run #1652](https://github.com/xinghunbuxiu/nca/actions/runs/48984557781) — status to be rechecked  
**Last verified implementation HEAD:** `9a4f99e1aacb90a5ece36da7def54d4d513f8eb7`  
**Latest full CI:** [Run #77 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626277406)  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Research phase:** CPU-first, no-foundation-model cognitive architecture experiments

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-12
**Latest embodied experiment orchestration:** `nca/embodied_experiment.py` (prototype 08; CI verified)
**Latest verified main:** `f1b44a01173a67bb087322f88f9f8ceab82038a1` — [Run #1666 success](https://github.com/xinghunbuxiu/nca/actions/runs/48987672938)
**Repository:** https://github.com/xinghunbuxiu/nca

## Latest continuation — Embodied experiment orchestration prototype 08

- Added `nca/embodied_experiment.py` to connect `EmbodiedWorld`, `ConceptLearner`, and `ActiveExplorer`.
- Initial and post-action sensory frames are converted one observation at a time; different perceived objects are never merged into one feature set.
- An action outcome is recorded only if the target perception is assigned to the same provisional concept after execution. Disappearance or ambiguous tracking remains unknown.
- `choose_and_step` executes only a command selected from experience-supported predictions. Unsupported predictions do not trigger an action.
- Competing interpretations remain explicitly supplied by the experiment caller. The current concept learner tracks provisional objects but does not yet generate multiple interpretations of one object.
- Added six orchestration tests and `docs/EMBODIED_EXPERIMENT_08.zh-CN.md`.
- GitHub Actions Run #1666 succeeded on main commit `f1b44a01173a67bb087322f88f9f8ceab82038a1`; the full CI workflow completed successfully.

## Immediate next research question

How can one individual's own observations produce multiple competing explanations for the *same* perceptual target, without using world IDs, hidden properties, or externally supplied labels? The next step should address hypothesis generation and revision, not introduce unrelated subsystems.

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-12
**Latest research:** Prototype 09 — evidence-derived competing continuity hypotheses (CI verified)
**Latest prototype 09 code/documentation commit:** `244437d3ba966c1552e60810d001256f233f2bfd` — [Run #1677 success](https://github.com/xinghunbuxiu/nca/actions/runs/48990699619)
**Repository:** https://github.com/xinghunbuxiu/nca

## Latest continuation — Prototype 09

- `ConceptLearner.feature_profile_for` exposes a provisional concept's descriptive feature profile, computed only from its own perceptual observations.
- `EmbodiedExperiment.hypotheses_for_observation` derives competing continuity hypotheses from an actually AMBIGUOUS assignment and its candidate concepts.
- `choose_and_step_for_observation` uses those derived candidates; no caller-supplied semantic labels are required.
- An ambiguous target may be followed after action against any of its candidate tracks. A DIRECT action experience is recorded only if the post-action perception is assigned to one of those candidates.
- No supported predictions or no actual competing candidates means no action is executed.
- This is ambiguity about perceptual track continuity, not semantic interpretation, object category, material, use, or causal explanation.
- Added `docs/AMBIGUOUS_CONTINUITY_HYPOTHESES_09.zh-CN.md` and regression tests. GitHub Actions Run #1677 completed successfully on the prototype 09 code/documentation commit.

## Immediate next research question

Can the individual learn stable and changing properties from repeated observation and action outcomes, without assuming that a feature profile is an object's essence? Separate appearance variation, spatial continuity, contact response, and action-conditioned change; test whether evidence supports each distinction before introducing semantic explanations.

## Start here at every new session

1. Read this file.
2. Read `docs/DEVELOPMENT_MEMORY.md`.
3. Read the newest entries in `docs/DEVELOPMENT_LOG.md`.
4. Inspect the latest referenced source files, result artifacts, and GitHub Actions run.
5. Verify current main HEAD and CI before changing code.

## Core research boundaries

- One central NCA cognitive core owns reasoning and final decisions. Memory, learning, inference, and feature discovery are internal capabilities, not peer agents.
- First phase uses no pretrained foundation model and no external LLM API.
- CPU-first, deterministic, auditable experiments.
- Keep facts, memory, concepts, learned rules, model parameters, and compute resources distinct.
- Unknown is valid. Preserve evidence and uncertainty.
- Do not claim general Chinese understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Public GitHub repository; no license has been selected. Do not add one without explicit decision.

## Latest continuation — Active exploration prototype 06 (2026-12-12)

- Added `nca/active_exploration.py`: low-level motor commands, directly experienced action/perception transitions, experience-grounded outcome prediction, and selection among commands expected to distinguish competing provisional hypotheses.
- Added `tests/test_active_exploration.py` and `docs/ACTIVE_EXPLORATION_06.zh-CN.md`.
- The planner cannot access world identity or hidden properties. It does not execute actions; an external body/world simulator must return post-action perception before the experience can be recorded.
- Unknown predictions remain unknown. This prototype does not yet model body dynamics, visual input, physical execution, fatigue, hunger, pain, risk, or attention constraints.
- Test commit `6e7bc21e1eeec7f5b1e652b0eef3ecbebfa68e11`: CI Run #1651 succeeded.
- Documentation commit `d3ba3c83326e8a27c99a72aa1d3e2547888cc7b3`: CI Run #1652 status is being rechecked.

## Latest continuation — Embodied world prototype 07 (2026-12-12)

- Added `nca/embodied_world.py`: a deterministic 2-D simulator with bounded body movement, geometric contact, resistance-limited object displacement, and quantized sensory output.
- Simulator-only `PhysicalObject` values contain internal IDs and physical parameters. Perceived records contain only observation IDs, sequence, sensory feature bins, perceived coordinates, and contact status.
- Contact feedback is captured at the instant of contact, including when the object moves away during the same step.
- Added `tests/test_embodied_world.py` and `docs/EMBODIED_WORLD_07.zh-CN.md`.
- CI Run #1658 passed on test commit `64d49850b1721c144ee4281b5e796c5df7cc289b`; Runs #1656 and #1657 also passed.
- Important: this is a tiny 2-D toy simulator, not realistic body physics. The world-to-concept and action-selection-to-execution links are not yet automatically wired.

## Implemented milestones

### NCA-0.7 — Chinese fact memory
- `nca/facts.py`, `tests/test_facts.py`, `docs/NCA_07_SCOPE.md`.
- Finite sentence-pattern extraction and question templates; conflict/unknown handling and evidence/source retention.
- Not general Chinese understanding.

### NCA-0.8 — Bounded composition inference
- `nca/inference.py`, `tests/test_inference.py`, `docs/NCA_08_INFERENCE.md`.
- Limited IS_A transitivity and REQUIRES inheritance with evidence chains.
- Does not support unrestricted natural-language reasoning.

### NCA-0.9 — Single-feature rule induction
- `nca/learning.py`, `tests/test_learning.py`, `docs/NCA_09_LEARNING.md`.
- Supervised single-feature rules with support/precision thresholds and held-out evaluation.

### NCA-1.0 — Incremental rule revision
- `nca/revision.py`, `tests/test_revision.py`.
- Append-only examples, rebuild-based updates, rule state events, snapshot/restore schema v1.

### NCA-1.1 — Bounded conjunction learning
- `nca/combination.py`, `tests/test_combination.py`, `docs/NCA_11_COMBINATION.md`.
- Enumerates feature conjunctions up to a configured maximum; explicit UNKNOWN/CONFLICT and evidence IDs.

### NCA-1.2 — Automatic feature-combination discovery
- `nca/feature_discovery.py`, `tests/test_feature_discovery.py`, `docs/NCA_12_FEATURE_DISCOVERY.md`.
- Bounded candidate enumeration, complexity-adjusted ranking, redundant-superset pruning.
- Features and labels are still externally supplied.

### NCA-1.3 — Controlled comparison
- `experiments/compare_learners.py`, `tests/test_benchmark.py`, `docs/NCA_13_BENCHMARK.md`.
- Compared NCA-0.9/1.1/1.2 on the same fixed 90-row training and 60-row test partitions with 8 nuisance features at probability 0.35.
- Synthetic mechanism benchmark only; not broad evidence.

### NCA-1.4 — Multi-seed/noise robustness (implemented; experiment passed CI)
- Generator parameterization: `experiments/compare_learners.py`.
- Sweep: `experiments/robustness_sweep.py`.
- Tests: `tests/test_robustness_sweep.py`.
- Protocol and measured analysis: `docs/NCA_14_ROBUSTNESS.md`.
- Chinese report: `docs/NCA_14_ROBUSTNESS.zh-CN.md`.
- Exact 25-scenario JSON: `experiments/results/nca_1_4_robustness.json`.
- Five paired train/test seed pairs; nuisance probabilities 0.0, 0.2, 0.35, 0.5, 0.7; 90 training and 60 held-out rows per scenario.
- Shared thresholds: min_support=4, min_precision=0.8, max_features=2.

## NCA-1.4 measured results

GitHub Actions run #58 on implementation commit `237903e7dad968d2245601d42fcc59b326bdd19f` completed successfully. The job completed the standard-library tests, NCA-1.3 benchmark, and NCA-1.4 sweep. Later commits preserved the exact result artifact and added analysis/log documentation; verify the latest main run before the next implementation.

Across 25 scenarios:
- NCA-0.9 mean accuracy 0.6667; NCA-1.1 and NCA-1.2 mean accuracy 0.9347 (population SD 0.0750).
- NCA-0.9 mean coverage 0.6967; NCA-1.1 and NCA-1.2 mean coverage 0.9347 (population SD 0.0750).
- Combination learner accuracy exceeded NCA-0.9 in 25/25 scenarios.
- Combination learner coverage exceeded NCA-0.9 in 23/25 scenarios. Two regressions are preserved: seed pair 2101/3101 at noise 0.35 and 0.5, where combination learners abstained more, reducing coverage but improving accuracy.
- NCA-1.2 matched NCA-1.1 coverage and accuracy in 25/25 scenarios.
- NCA-1.2 rule count was no greater in 25/25 scenarios; mean rule count 3.92 versus 13.12 for NCA-1.1.
- These results support stability only within this synthetic generator family. They do not demonstrate generalization to natural language or unrelated tasks.

## Next research task

**NCA-1.5 — Separate language parsing from concept/inference learning.**

Start with a small, clearly scoped Chinese entity/relation corpus and explicit provenance. Measure:
1. sentence extraction precision/recall against manually labeled examples;
2. unknown/ambiguous sentence rejection;
3. entity and relation normalization errors;
4. held-out compositional queries after facts are loaded;
5. evidence-chain correctness.

Do not feed raw dictionary/encyclopedia text into the rule learner and expect open-ended answers. First determine whether the parser produces reliable structured facts. Use public-domain, CC0/CC BY, or user-owned materials only. Keep train/test facts and query templates separated where applicable.

## NCA-1.5a — Chinese fact corpus and parser baseline

- Corpus: `data/nca_1_5a_corpus.jsonl` (20 project-authored examples: 12 PARSED, 4 UNSUPPORTED, 4 AMBIGUOUS; fixed train/test split).
- Annotation/evaluator: `experiments/evaluate_chinese_corpus.py`; regression tests: `tests/test_chinese_corpus.py`.
- Protocols: `docs/NCA_15A_CORPUS.md` and `docs/NCA_15A_CORPUS.zh-CN.md`.
- This milestone measures extraction only; it does not modify parser rules or inference.
- Baseline (20 authored examples): precision 0.75, recall 1.00, unsupported rejection 0.50, ambiguous rejection 0.50. Exact result artifact: `experiments/results/nca_1_5a_parser_baseline.json`.
- Two held-out unsafe acceptances: reported-speech prefix in `有人说巴黎位于法国。` and causal question `猫为什么需要水？`; two generic-copula ambiguous acceptances occur in train.
- CI run #72 on HEAD `9549cafc1716be077eaf7debdef486579fad50d8` passed standard tests, NCA-1.3 benchmark, NCA-1.4 sweep, and Chinese corpus evaluation.
- Known design risk: generic copula `是` and substring-style regex matching can over-accept; preserve errors rather than relabeling examples.

## Next research task

Inspect the NCA-1.5a per-example errors, then design a bounded entity-normalization experiment. Keep the held-out test examples untouched. After parser evaluation stabilizes, test inference separately by supplying gold facts directly and asking held-out compositional questions.

## NCA-1.5b — Conservative Chinese utterance-intent gate

- Intent classifier: `nca/intent.py`; parser integration: `nca/facts.py`.
- New corpus: `data/nca_1_5b_intent_corpus.jsonl` (16 authored examples; 6 train, 10 held-out test).
- Evaluator: `experiments/evaluate_chinese_intent.py`; tests: `tests/test_intent.py`, `tests/test_chinese_intent.py`.
- Bilingual protocols: `docs/NCA_15B_INTENT.md`, `docs/NCA_15B_INTENT.zh-CN.md`.
- Run #77 success on HEAD `9a4f99e1aacb90a5ece36da7def54d4d513f8eb7`.
- NCA-1.5b corpus: precision/recall 1.0 (4/4), unsupported rejection 1.0 (10/10), bare-copula ambiguity rejection 1.0 (2/2); narrow authored-mechanism check only.
- Re-evaluated NCA-1.5a corpus: precision 0.9231 (12/13), recall 1.0 (12/12), unsupported rejection 1.0 (4/4), ambiguity rejection 0.75 (3/4). `苹果是红色的。` remains an ambiguous acceptance.
- A false rejection on `法国的首都是巴黎。` was fixed by protecting the explicit `首都是` relation. Run #77 includes the regression test.
- CI Run #74 failure and the subsequent test correction are documented in DEVELOPMENT_LOG.

## Next research task

NCA-1.5c: construct a separate contrast set for valid copular statements, property descriptions, class membership, identity, and relation-token overlap. Measure false rejection and ambiguity calibration before expanding the parser. Keep entity normalization and inference evaluation separate.

## Required end-of-session routine

Append the actual question decomposition, hypotheses, decisions, files changed, commits, tests, measured evidence, failures/corrections, limitations, next question, and child-friendly learning-story seed to `docs/DEVELOPMENT_LOG.md`. Update this file with the verified main HEAD and latest Actions result. Never mark CI successful until the workflow for the latest relevant commit has completed successfully.


## 2026-12-12 — 具身条件学习原型 01（新增，CI待验证）

- Implementation: `nca/embodied_learning.py`
- Tests: `tests/test_embodied_learning.py`
- Protocol: `docs/EMBODIED_LEARNING_01.zh-CN.md`
- Scope: one individual, hunger drive, direct bodily feedback, cue-specific conditioned expectation, probabilistic action tendency.
- The world/body simulation supplies actual feedback; the learner does not infer toxicity or nourishment from hidden world properties.
- Severe hunger increases the probability of retrying despite learned discomfort; it does not force an action or guarantee survival.
- Conflicting outcomes remain in append-only episode memory.
- Observation/social transmission, context discrimination, causal inference, full physiology, and subjective experience are not implemented.
- CI runs #1631 and #1632 both reached the new embodied-learning tests; all 10 passed. Both full-suite runs stopped at the pre-existing test `tests/test_segmentation09_adjudication_policy.py`, which imports missing module `nca.segmentation09_adjudication_policy`. Remaining CI stages were skipped. The action-selection policy was revised from a single weighted score to competing, inspectable stochastic action channels.
- Next: validate CI, then add observer-only evidence without exposing another individual's hidden bodily state.


## 2026-12-12 — SEGMENTATION-09 adjudication policy restored

- Added `nca/segmentation09_adjudication_policy.py` to implement the already-committed test contract.
- Selection signals are separately exposed: disagreement among independent source groups, reliability/calibration uncertainty, and abstention uncertainty.
- Correlated sources sharing `group_id` contribute once to reliability uncertainty and once to the independent vote; internal disagreement within a correlated group becomes an UNSURE group vote.
- Source agreement is explicitly not treated as truth.
- Adjudicator packets hide source answers and scores; they contain only the raw item and an independent task instruction.
- Batch selection is deterministic, budget-limited, excludes adjudicated/pending IDs, and selects at most one item per context.
- Validation: GitHub Actions Run #1635 succeeded on commit `a379aea498fa69c3820cdb324236d1feabbeec06`; all standard-library tests, controlled learner benchmark, multi-seed robustness sweep, Chinese fact parser corpus, and Chinese intent gate corpus passed.
- Provenance hardening: Run #1636 succeeded after locking `ObservedEvent.source` to OBSERVED and adding a test that rejects source spoofing.


## 2026-12-12 — Observed-event memory prototype 02 (CI pending)

- Added OBSERVED-only event records with actor ID, cue signature, observed action signature, and visible result signature.
- Observation memory is stored separately from DIRECT bodily episodes.
- The observation API accepts only perception records; it does not accept another individual's private bodily feedback.
- Observed results remain uninterpreted; no inference of pain, hunger, illness, death, toxicity, or causation is made.
- An unobserved death does not create another individual's memory.
- This step does not yet use observations to change action choices.


## 2026-12-12 — Observation-linked self-response prototype 03 (CI pending)

- Added a distinct observer reaction record supplied by the observer's own body/affect simulation after an observed event.
- Reactions can only be recorded against an event already in that individual's observation memory.
- Learned anticipatory distress from observed events is kept separate from distress learned through direct eating experience.
- The decision trace exposes both channels independently; observed self-response can increase refrain activation without copying the actor's hidden state.
- No causal, toxicity, illness, or death inference is made from temporal association.


## 2026-12-12 — Communication signal association prototype 04 (CI pending)

- Added private per-listener receipt of communication signals.
- Signal signatures are stored with an optional co-present reference signature; no predefined word or object meaning is loaded.
- Repeated co-occurrence is counted, conflicting references remain visible, and unreferenced messages remain ungrounded.
- Sender beliefs, evidence, truth status, and private memory are not transferred.
- Validation: GitHub Actions Run #1638 succeeded on commit `d0753e9b5c4bdb8d1200c8b72cfe388395cb920d`; all unit tests, controlled learner benchmark, multi-seed robustness sweep, Chinese fact parser corpus, and Chinese intent gate corpus passed.


## 2026-12-12 — 概念形成原型 05（CI 验证中）

- Implementation: `nca/concept_formation.py`
- Tests: `tests/test_concept_formation.py`
- Protocol: `docs/CONCEPT_FORMATION_05.zh-CN.md`
- Perceptual input contains only an individual's feature signatures, perceived position, and observation sequence. It does not accept world entity IDs, labels, or meanings.
- A provisional concept is created from the first observation. Later observations are matched using feature overlap plus short-range spatial/temporal continuity.
- Sufficient evidence assigns an observation; close competing candidates produce AMBIGUOUS and remain unassigned; insufficient evidence starts a separate provisional concept.
- Internal concept IDs are bookkeeping only. This is not a visual perception model or proof of object identity.
- Tests cover partial feature overlap, distant similar objects, ambiguous nearby candidates, view-change evidence insufficiency, temporal gaps, duplicate/out-of-order input, and hidden identity/label exclusion.
- Latest implementation commit: `127b60ee96f0ae6cc86ccedcfc0521054627f6a5`. GitHub Actions Run #1642 was observed in progress; do not mark successful until completion.
- Next: evaluate the limits of this matching rule, then connect the resulting provisional concepts to the existing communication signal associations without treating co-occurrence as word meaning.


## 2026-12-12 — 概念形成原型 05b：逐帧感知与短时运动连续性

- Implementation: `nca/concept_formation.py`
- Tests: `tests/test_concept_formation.py`
- Protocol: `docs/CONCEPT_FORMATION_05B.zh-CN.md`
- Added `observe_frame`: multiple perceptions can share one frame/sequence.
- Enforces conservative one-to-one matching within a frame; competing detections or near-equal candidates remain AMBIGUOUS.
- Uses the individual's last two perceived positions to estimate short-term motion and bridge a bounded missing-frame gap.
- Preserved `observe` as a single-perception convenience method.
- Added tests for multi-object frames, continuous movement, short occlusion gaps, duplicate-track competition, and atomic frame validation.
- Full CI Run #1647 succeeded on commit `77ff0fba33e065614e0f24af096314088fb6ad7f`; standard-library tests, controlled learner benchmark, multi-seed robustness, Chinese fact parser, and Chinese intent gate all passed.
- This is still perceptual tracking, not invariant object recognition, visual understanding, or semantic concept learning. Viewpoint changes with entirely different feature signatures remain unresolved.
- Next: define active exploration as a way for the individual to choose actions that distinguish competing perceptual hypotheses, without access to world truth.


# NCA — Current State and Session Handoff

**Last updated:** 2026-12-12
**Latest research:** Prototype 10 — descriptive perceptual feature recurrence
**Prototype 10 files:** `nca/perceptual_variation.py`, `tests/test_perceptual_variation.py`, `docs/PERCEPTUAL_VARIATION_10.zh-CN.md`
**Latest main/CI:** pending final workflow verification
**Repository:** https://github.com/xinghunbuxiu/nca

## Latest continuation — Prototype 10

- Added a descriptive analysis over one individual's own provisional perceptual track.
- For each feature actually observed, records count, denominator, and frequency; statuses are INSUFFICIENT, RECURRENT, OCCASIONAL, or INTERMITTENT.
- Does not infer material, object essence, viewpoint invariance, causal action effects, or features never observed.
- This analysis inherits errors from provisional concept tracking; a mistaken track association can contaminate its statistics.
- Six tests cover recurrence, small samples, non-invention, duplicate IDs, sequence order, and invalid thresholds.
- Next: introduce observable context records and controlled action/perception contrasts before attempting any causal or invariant-property claim.


## Prototype 10 verification update

- Corrected the test fixture so the feature frequencies match the declared thresholds: 4/5 recurrent, 1/5 occasional, and 2/5 intermittent.
- Corrected the corresponding count assertion.
- GitHub Actions Run #1686 succeeded on commit `83e237dfa42258a8df951ad5b9a8fe4c5b0ac9e1`: https://github.com/xinghunbuxiu/nca/actions/runs/48991572702
- Earlier Runs #1681–#1685 failed during the standard-library test stage; the fixture/count mismatch was corrected rather than hidden. Recheck the final archival HEAD after this state update.


# NCA — Current State and Session Handoff

**Last updated:** 2026-12-12
**Latest research:** Prototype 11 — matched action outcome contrast
**Files:** `nca/action_contrast.py`, `tests/test_action_contrast.py`, `docs/ACTION_CONTRAST_11.zh-CN.md`
**Latest full CI:** pending
**Repository:** https://github.com/xinghunbuxiu/nca

## Latest continuation — Prototype 11

- Compares two directly experienced motor commands only when their recorded starting feature sets are exactly equal.
- Pairs repeated experiences one-to-one within each matching start context.
- Compares post-action feature sets and preserves similar, different, mixed, and insufficient-evidence outcomes.
- This is descriptive matched comparison, not causal inference: unobserved context may still differ.
- Six tests cover matching, repeated pairs, different/mixed outcomes, unmatched contexts, and validation.
- Next: test repeated trials with controlled or randomized action order and record observable context; do not inspect simulator-only state.


# NCA — Current State and Session Handoff

**Last updated:** 2026-12-13
**Latest research:** Prototype 12 — randomized matched action trials
**Files:** `nca/controlled_action_trials.py`, `tests/test_controlled_action_trials.py`, `docs/CONTROLLED_ACTION_TRIALS_12.zh-CN.md`
**Latest CI:** pending
**Repository:** https://github.com/xinghunbuxiu/nca

## Latest continuation — Prototype 12

- Added a trial harness that runs each of two motor commands once per pair, each in a newly created EmbodiedExperiment.
- Randomizes within-pair order and balances A-first/B-first counts across pairs; stores seed for reproducibility.
- Records only the target's own initial and post-action perceptual feature sets, plus tracking success.
- The factory must recreate experimental conditions. The harness cannot certify hidden simulator state equality; only observed starting features can be matched.
- Failed tracking is missing outcome, not a negative result.
- Five tests cover paired execution, fresh instances, balanced reproducible order, perception-only records, and validation.
- Next: connect this trial output to prototype 11's matched comparison while explicitly reporting unmatched starts and tracking failures.


## Prototype 12 verification update

- Initial test runs #1695–#1698 failed in the standard-library test stage because the test fixture's default concept-association threshold rejected a one-bin distance change, so the harness correctly recorded tracking failure rather than fabricating an outcome.
- The fixture now explicitly uses a lower matching threshold appropriate to this controlled test geometry; no production matching policy was silently changed.
- GitHub Actions Run #1699 succeeded on code/test commit `b20ff061d58e3e358cadad827e62f712581cbee7`: https://github.com/xinghunbuxiu/nca/actions/runs/48998186468
- Final archival commit and its own CI must still be checked.


## Latest direction correction — 2026-12-13

- The current focus is world/life/sensory parameterization, not adding mandatory observe/explore/compare/learning pipelines.
- Design baseline: `docs/WORLD_LIFE_SENSORY_PARAMETERS_01.zh-CN.md`.
- It defines astronomy/time, climate/geography, plant physiology/phenology/chemistry, physical contact, optical vision, hearing, smell, taste, touch and interoception parameter families.
- Important correction: vision is an optical process, not mechanical collision. Contact/collision belongs to mechanics and tactile feedback.
- Plant cycles arise from species physiology, photoperiod, temperature history, water/nutrients and developmental state, not a month/season switch.
- Existing `nca/embodied_world.py` remains a tiny 2-D contact fixture, not a world model.
- Pre-change HEAD `0af438d7f6ab36360016d1b00d556f450eb1c2e1` had full CI Run #1701 success. Parameter-baseline documentation commit: `27c53ff6d0e2d87813d9329bcb1e6eb4645e8171`; its CI is pending verification.
- Next: review scientific parameter provenance and implement the shared unit/time foundation, then astronomical illumination. No new mandatory cognitive workflow.


### Scientific review update — 2026-12-13
- Parameter baseline now cites USNO/NASA/NOAA for seasonal insolation, peer-reviewed photoperiod-temperature phenology review, plant chilling/heat accumulation literature, and NEI for visual physiology.
- Chilling requirements and growing-degree accumulation are species-specific mechanisms, not universal plant switches. Earth axial tilt is a planet-specific configuration, not a universal constant.
- Unknown parameter values remain UNKNOWN until sourced; do not invent biological calibration values.
- Updated design doc commit: `b2acf528a6e2e880012495f5dd4e0fb339b304ac`; CI pending.


## Latest implementation — astronomy prototype 01 (2026-12-13)

- Added `nca/astronomy.py`: SI-unit star luminosity, two-body masses, semi-major axis, eccentricity, axial tilt, signed rotation period and phase parameters.
- Orbital period is derived from Newtonian two-body mass and semi-major axis using Kepler's third law; it is not an independently hard-coded period.
- Computes Keplerian orbital position, orbital distance, solar declination, local hour angle, solar altitude, top-of-atmosphere direct-normal and horizontal direct irradiance.
- Added `tests/test_astronomy.py`; Run #1711 succeeded on implementation/test HEAD `0fc12ed3572e4e9cb53057df28b680a72448e05d`.
- Limitations: ideal two-body orbit and geometric direct sunlight only; no perturbations, atmosphere, clouds, terrain shadow, diffuse radiation, or thermal model. Not yet connected to climate, plants, or sensory transduction.
- Design document: `docs/WORLD_LIFE_SENSORY_PARAMETERS_01.zh-CN.md`.
- Latest implementation documentation commit: `fda8535b36deb5fa87af9cf0d63926fba238ecc1`; its CI and subsequent archive commit must be verified.
- Next: surface energy balance and thermal inertia, not another cognitive workflow.


## Latest implementation — surface energy balance prototype 01 (2026-12-13)

- Added `nca/surface_energy.py` for a lumped surface-layer energy balance using SI-unit heat capacity, albedo, emissivity, sensible transfer coefficient, shortwave/longwave radiation, latent heat and ground heat fluxes.
- Atmospheric, hydrological and subsurface fluxes are explicit inputs; they are not fabricated by this module.
- Added `tests/test_surface_energy.py`. Initial tests #1716–#1718 exposed an invalid expectation that a huge positive heating flux must be rejected; the model has no arbitrary temperature-jump cap. Test corrected to verify rejection only when the step produces a nonphysical temperature at/below absolute zero.
- Test correction commit `3ce299b003dc56952783c0ed36052d1a4cb145c5`; Run #1719 pending at the time of this update.
- Limitations: lumped grey surface, explicit Euler, no atmospheric/hydrological/subsurface process implementations; caller must choose suitable time step.
- Design baseline: `docs/WORLD_LIFE_SENSORY_PARAMETERS_01.zh-CN.md`.


## 2026-12-13 continuation — connected local environment

- Added `nca/shortwave_atmosphere.py`: broadband Beer–Lambert direct-beam attenuation with explicit optical depth, single-scattering albedo and downward-scatter fraction; separates atmospheric absorption and upward/downward scattering.
- Added `nca/local_environment.py`: connects orbital/rotational solar geometry -> atmospheric shortwave transfer -> local surface energy balance.
- Air temperature, downwelling longwave, latent heat and ground heat remain explicit external forcing. No fabricated atmospheric or hydrological values.
- Added `tests/test_shortwave_atmosphere.py` and `tests/test_local_environment.py`.
- Run #1728 failed because the night-cooling fixture used zero surface emissivity; the fixture was corrected to use a radiating surface. Run #1729 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49002576369
- Latest verified implementation/test commit: `a7a742bf6d478ff1de2b8f793142ed5f34f011d9`.
- Limitations: plane-parallel, broadband, single-scattering atmosphere; one local surface layer; no spatial weather, clouds, water cycle, soil moisture or plant physiology.
- Next: implement a minimal physically bounded water storage/evaporation process and explicit heat/moisture exchange boundaries before adding plant physiology.


## 2026-12-13 continuation — soil water balance

- Added `nca/soil_hydrology.py`: one-layer soil-water storage, capacity-limited infiltration, runoff, water-limited evaporation and saturation-dependent drainage.
- Precipitation and potential evaporation remain explicit external forcing inputs; water mass balance is reported and tested.
- Added `tests/test_soil_hydrology.py` and section 15 to `docs/WORLD_LIFE_SENSORY_PARAMETERS_01.zh-CN.md`.
- Initial full-soil runoff test accidentally left drainage enabled; corrected the fixture to isolate runoff. Runs #1734 and #1735 failed for that test assumption; Run #1736 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49002850083
- Verified implementation/test commit: `35ad3eb4a5c3c8bec4841682d37df3bb03dd03b4`.
- Limitations: single soil layer; no groundwater, capillary rise, slope runoff routing, interception, snow, freeze/thaw, or vegetation coupling. Inputs are not yet generated by weather/energy processes.


## 2026-12-13 — 最新环境物理进展：土壤蒸发—地表潜热耦合

- 新增 `nca/soil_surface_coupling.py` 与 `tests/test_soil_surface_coupling.py`。
- 土壤水桶计算实际蒸发质量；按同一时间步换算为潜热通量并传入天文—大气短波—地表能量链路。
- 干土不会产生蒸发冷却；实际蒸发受可用土壤水限制；潜热通量遵守 kg/m²/s × J/kg = W/m²。
- 使用约 20 °C 液态水汽化潜热 2.45 MJ/kg 作为明确标记的参考近似值，不当作普适常数。
- 潜在蒸发、空气温度、向下长波和地中热通量仍由外部输入；局部空气热湿过程、水循环和植物生理尚未实现。
- Implementation commit: `3646042e08524444c0040e963dca3383738708f5`; test commit: `5e7cd8bb18490575d57c6c68b29dc77e0f3ad228`。
- Latest full CI: pending verification; do not treat this HEAD as verified until Actions completes.
- Next: local air heat/moisture state and physically bounded exchange with the surface.


## 2026-12-13 continuation — finite local air column

- Added `nca/local_air.py`: finite-depth dry-air column with areal heat capacity, air temperature, water-vapour mass and a separate latent-energy store.
- Added `nca/soil_air_coupling.py`: advances soil water, surface energy and air state on one shared time step. Surface sensible heat is applied as equal-and-opposite energy exchange to surface and air.
- Actual soil evaporation is removed from soil water and added with identical mass to air-column vapour storage; associated latent energy is tracked separately from dry-air sensible temperature.
- Added `tests/test_local_air_coupling.py` for sensible exchange, vapour mass transfer, dry-soil boundary, latent-energy accounting and air-temperature feedback.
- General test forcing uses a bounded potential evaporation rate of 1e-5 kg m-2 s-1 to avoid an intentionally unstable explicit-Euler surface step; dry-soil test retains higher demand to verify zero actual evaporation.
- Scientific limits: no advection, wind, turbulence, vertical layers, saturation/relative humidity, condensation, clouds, precipitation or atmospheric longwave transfer. Potential evaporation remains external. Only sensible exchange is an equal-and-opposite internal energy transfer; total system energy remains subject to external radiative/ground boundaries.
- Code commits: `c0c4fe53655a77f3b6c4f7cef1b334f7347d5095`, `66ff3f5228ab63cd36f62eb444c8a56ee4b5d2d3`; test fixture correction: `cc354b1ef020798a90fbc321ea9d220e822b47d8`.
- Latest documentation and handoff commits are being recorded; full CI for final HEAD is pending.
- Next: implement temperature-dependent saturation vapour pressure, vapour partial pressure/relative humidity, and a mass-conserving condensation boundary before clouds or precipitation.


## 2026-12-13 — 水汽热力学与凝结质量边界原型 18

- 新增 `nca/vapour_thermodynamics.py`：Buck 液态水饱和水汽压（限 0–50 °C）、由水汽质量/空气柱厚度计算水汽分压与相对湿度。
- 新增 `AirMoistureState`：显式区分水汽质量与液态凝结水质量；世界模拟状态不暴露给个体认知。
- 过饱和时联立求解凝结质量与潜热升温后的最终温度，最终水汽质量按最终温度饱和容量确定；凝结质量转入液态储量。
- 返回水质量收支残差与潜热—空气显热能量残差；不生成云、降水或冰相。
- 新增 8 项测试，覆盖饱和压参考点、未饱和/恰饱和/过饱和、质量守恒、潜热温升、温度反馈和非法输入。
- 首轮 CI 暴露测试夹具错误：10 m 空气柱中 0.03 kg/m² 水汽仅约 17% 相对湿度，并非过饱和。将夹具改为 0.18 kg/m²；同时修正求解器边界，使其仅在实际平衡温度超出 Buck 适用范围时拒绝，而不是按“全部水汽都凝结”的极端上界过早拒绝。
- 首轮失败 Runs #1752/#1753 保留；修正后最终归档 CI 仍待完成，不能提前标记通过。
- 当前为独立热湿平衡函数，尚未接入土壤—地表—空气每步调度。下一步需统一蒸发、凝结和潜热状态，避免同一水/能量在模块间重复记账。


## Latest verified — Prototype 19: unified local water–energy coupling

- Added `nca/unified_water_energy.py` and `tests/test_unified_water_energy.py`.
- One shared time step now connects soil storage, surface energy, local air moisture and condensation.
- Evaporation demand is driven by the positive surface-to-air vapour-pressure difference multiplied by an explicit mass-transfer coefficient; actual evaporation remains limited by soil water.
- Actual evaporation removes water from soil, cools the surface through latent heat, and adds the same mass to air vapour.
- Surface sensible heat changes air sensible temperature with equal/opposite surface exchange.
- Supersaturated air condenses after sensible exchange; liquid condensate remains an explicit water store and released latent heat warms air.
- Water balance includes soil water, vapour, condensate, precipitation, runoff and drainage. Internal exchange residuals are returned.
- Initial test incorrectly expected absolute surface cooling despite concurrent solar/radiative heating. Corrected the fixture to compare against an otherwise identical no-evaporation case; no physical model clamp was added.
- GitHub Actions Run #1762 succeeded on test-corrected commit `47f7551e78ab2ef250bfa4255f30ace174847bc2`: https://github.com/xinghunbuxiu/nca/actions/runs/49057246340
- Earlier Runs #1760/#1761 failed due the test's invalid absolute-cooling expectation and are retained.
- Limitations: mass-transfer coefficient is explicit input, not yet derived from wind/turbulence/boundary-layer resistance; precipitation, downwelling longwave and ground heat remain external; no cloud microphysics, precipitation formation, horizontal transport or vertical stratification.
- Next: add physically grounded atmospheric transport resistance and condensate fate (retention/deposition/evaporation) without inventing rainfall.

 
## Latest continuation — Prototype 20: neutral-boundary-layer vapour transfer

- Added `nca/atmospheric_transfer.py`: derives aerodynamic resistance from wind speed, measurement height, momentum roughness and scalar roughness under a neutral logarithmic-profile approximation.
- Converts vapour-pressure difference to a mass-transfer coefficient using `rho_v=e/(R_v*T_air)`; the result can be passed into prototype 19's existing pressure-based coefficient input.
- Added six tests and `docs/ATMOSPHERIC_TRANSFER_20.zh-CN.md`.
- Scientific limits: neutral stability only; no Monin–Obukhov correction, displacement height, canopy wind, gusts, spatial wind field or free convection. Roughness values must be sourced for the actual surface. A common air reference temperature is used for pressure-to-density conversion.
- Latest main implementation commits: `3b28327bced33b0a315542f3fa5a968cc4eac202`, `d1d5a31c69d773c223e6dc4286b6f61f9772b77c`, `4dfa601bb148890970ddcdb8663b52e8643a8563`.
- CI for the current HEAD must be checked before marking prototype 20 verified.
- Next: verify this prototype, then connect its derived coefficient to the unified water-energy step without changing the physical assumptions silently.


## Latest continuation — Prototype 21: condensate fate

- Added `nca/condensate_fate.py`: Stokes low-Reynolds-number settling from a well-mixed finite air column, explicit surface liquid retention capacity, overflow runoff, and surface-water re-evaporation back into air vapour.
- Added `tests/test_condensate_fate.py` (9 tests) and `docs/CONDENSATE_FATE_21.zh-CN.md`.
- Water accounting covers vapour, suspended condensate, surface liquid storage and runoff; settling and evaporation are internal transfers.
- Scientific limits: single representative droplet radius, well-mixed column, Stokes validity restricted to droplet Reynolds number <= 0.1; no droplet spectrum, turbulent resuspension, collision/coalescence, or routed runoff.
- Surface re-evaporation is not yet coupled to latent cooling of the surface temperature. This must be integrated in a later unified energy step.
- CI for final archival HEAD must be checked before marking this prototype verified.
- Next: integrate prototype 20's transfer estimate and prototype 21's condensate fate into one water/energy time step with explicit latent-energy accounting.


## Latest verification — Prototype 21

- Initial CI exposed one implementation defect in the mass-balance diagnostic (scalar treated as a state object), corrected in commit `1de6971581fcb1de1696cbfc2fe38d2eafec407d`.
- Further CI exposed invalid test assumptions: the no-evaporation fixture was not above surface saturation pressure, the surface evaporation assertion omitted condensate deposited during the same step, and a capacity assertion needed floating-point tolerance.
- Corrected only the diagnostic and test fixtures/assertions; no physical model clamps or hidden fallback were introduced.
- Final full CI Run #1781 succeeded on `a3c392da9ad9d1eb25444f6e5146d16bcbc91e13`: https://github.com/xinghunbuxiu/nca/actions/runs/49063626486
- Prototype 21 is verified. Its re-evaporation latent cooling remains intentionally unintegrated; next stage must combine film evaporation and soil evaporation under one shared vapour-transfer demand and charge the same actual evaporated mass to surface latent heat.


## Latest continuation — Prototype 22: unified local water cycle and surface energy

- Updated `nca/unified_water_energy.py` to integrate prototype 20 neutral aerodynamic transfer and prototype 21 condensate settling/retention into the shared water-energy step.
- Replaced caller-supplied transfer coefficient with explicit wind/height/roughness properties; air reference temperature must match moisture state and settling column depth must match air-column depth.
- One aerodynamic evaporation demand is shared: surface film evaporates first, and only residual demand is offered to the soil bucket. Combined actual evaporation sets one latent heat flux and enters air vapour.
- Condensation follows sensible exchange; newly formed condensate settles at step end. Newly deposited water is available for evaporation from the next step, avoiding unaccounted same-step latent cooling.
- Unified water balance includes soil, vapour, airborne condensate, surface film, precipitation, soil runoff/drainage and surface overflow.
- Updated integration tests. Run #1785 failed because tests still used the superseded prototype 19 input API; tests were updated to the explicit physical inputs. Run #1786 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49063862855
- Added `docs/UNIFIED_WATER_ENERGY_22.zh-CN.md`.
- Scientific limits: neutral stability bulk transfer, single-radius Stokes settling, one surface-film store, externally supplied precipitation/downwelling longwave/ground heat, no cloud microphysics or precipitation formation.
- Latest full code/test CI success: commit `ffb2aa6816654071fa7427f6334414abe7a67759`, Run #1786. Documentation/archive HEAD requires its own final CI verification.


## Latest continuation — Prototype 23: continuous surface patch parameters

- Added `nca/surface_patch.py` with `SurfacePatchProperties` and `SurfacePatchState`. A patch is not assigned a semantic material category; it is described by explicit thermal, liquid-retention, and aerodynamic roughness parameters.
- Unified water-energy input now accepts the patch bundle and derives neutral aerodynamic transfer inputs from its roughness plus current wind, measurement height and air temperature. It rejects an initial liquid store above the patch's configured retention capacity.
- Added tests showing albedo changes absorbed shortwave and temperature response; areal heat capacity changes thermal response; roughness changes aerodynamic resistance and integrated evaporation; invalid roughness and over-capacity initial storage are rejected.
- No default soil/rock/leaf parameter presets were added. Parameters must come from target-surface measurements, reliable literature, or clearly labelled experiment assumptions.
- Initial interface CI Run #1792 failed because the test caller still used the superseded split-property API; tests were migrated to the patch bundle and Run #1793 succeeded. A further integrated roughness contrast test was added afterward; final archival HEAD CI remains to be checked.
- Limits: one homogeneous patch, one thermal layer, neutral bulk transfer; no patch fractions, lateral exchange, contact-angle hysteresis, pore geometry, leaf geometry, or canopy wind profile.
- Next: spatially distinct surface patches with area-weighted boundary fluxes while preserving each patch's own nonlinear temperature and water state.


## Latest continuation — Prototype 24: heterogeneous surface mosaic

- Added `nca/surface_mosaic.py`: multiple spatial patches retain separate properties, temperatures and liquid-water stores; each patch is advanced independently, then energy fluxes are area-weighted.
- Patch IDs are spatial keys only. Area fractions must sum to one, IDs must be unique, and each patch must have exactly one forcing.
- No pre-averaging of albedo, emissivity, heat capacity or temperature. Nonlinear longwave emission is calculated per patch before area-weighted aggregation.
- Added `tests/test_surface_mosaic.py` for independent states, weighted shortwave absorption, single-patch equivalence, area-fraction validation and forcing/ID mapping.
- Added `docs/SURFACE_MOSAIC_24.zh-CN.md`.
- Runs #1799 and #1800 passed for implementation and type refinement. Test and documentation archive HEAD must be checked before marking prototype 24 verified.
- Limits: no lateral conduction, inter-patch runoff, shadowing, aerodynamic wakes, patch microclimate, or shared-air-column feedback from area-weighted vapour/sensible fluxes.
- Next: calculate each patch's evaporation and sensible exchange independently, area-weight those actual fluxes, and update the shared local air column once.


## Latest continuation — Prototype 25: heterogeneous patches with one shared air column

- Added `nca/surface_mosaic_air.py`: each patch calculates its own vapour-pressure gradient, neutral aerodynamic transfer, film-first/soil-residual evaporation and surface energy response.
- Actual evaporation mass and sensible heat are area-weighted and applied to the shared air column once; condensation equilibrium is also performed once after all patch exchanges.
- Regional water accounting includes area-weighted soil and film stores, shared vapour/airborne condensate, precipitation, soil runoff and drainage.
- Added `tests/test_surface_mosaic_air.py` for patch-specific evaporation, wet/dry contrasts, area-weighted sensible exchange, single shared-air condensation, water conservation and internal exchange energy accounting.
- Added `docs/SURFACE_MOSAIC_SHARED_AIR_25.zh-CN.md`.
- Final CI for implementation/tests/archive HEAD must be checked before marking verified.
- Limits: horizontally well-mixed air column, neutral bulk transfer, no advection/turbulent spatial structure/wakes/microclimate; condensate remains airborne and is not yet allocated to patch-specific interception/retention.
- Next: distribute shared airborne condensate across heterogeneous patches using each patch's physical deposition/retention properties, with area-weighted water conservation.


## Latest continuation — Prototype 26: condensate settling and capture across surface patches

- Added `nca/surface_mosaic_condensate.py`: shared airborne condensate settles under the existing Stokes approximation; each patch receives the same local areal settling amount under the well-mixed-column assumption.
- Patch-specific `collection_efficiency` controls capture; captured liquid enters the patch film, retention-capacity excess becomes overflow, and uncaptured liquid is explicitly accounted as non-retained runoff/output.
- Airborne condensate is reduced by the total settled mass. Surface stores and runoff are area-weighted for the regional water balance.
- Added `tests/test_surface_mosaic_condensate.py` and `docs/SURFACE_MOSAIC_CONDENSATE_26.zh-CN.md`.
- Final CI for test and archival HEAD must be checked before marking verified.
- Limits: no droplet impact/bounce/splash/canopy-throughfall mechanics, no sensible heat transfer from settling droplets, no infiltration from film into soil, and no lateral runoff routing.
- Next: couple retained film evaporation/infiltration and droplet sensible heat to the unified patch/air water-energy step.


## Latest continuation — Prototype 27: surface-film infiltration and droplet sensible heat

- Updated `nca/surface_mosaic_air.py`: residual patch film infiltrates into its own soil bucket after the current step's evaporation/drainage operator split, limited by infiltration capacity and remaining soil storage.
- Actual infiltration is exposed as `MosaicPatchExchange.film_infiltration_kg_m2` and treated as an internal transfer in the regional water ledger.
- Updated `nca/surface_mosaic_condensate.py`: droplet temperature is an explicit input; captured droplets and the surface layer undergo instantaneous heat-capacity-weighted contact equilibrium. Area-weighted sensible heat to the surface is reported with sign.
- Added tests for infiltration and cooler-droplet surface cooling/heat-flow sign.
- Code/test HEAD passed CI Run #1824 (260 tests). Runs #1820–#1823 failed because the new test asserted the wrong sign for cooler droplets; implementation was not changed to satisfy the bad assertion.
- Limits: bucket infiltration only, sequential splitting, instantaneous droplet/surface thermal equilibrium; no Richards flow, wetting front, impact/splash, phase change, or droplet runoff enthalpy.
- Next: multi-layer soil water and heat transport with layerwise mass/energy conservation.



## Latest continuation — Prototype 28: layered soil water and heat transport

- Added `nca/layered_soil.py`: each layer has its own thickness, porosity, residual water content, van Genuchten alpha/n, saturated hydraulic conductivity, thermal conductivity, dry volumetric heat capacity, water storage and temperature.
- Vertical water transfer uses van Genuchten pressure head, Mualem unsaturated conductivity, harmonic interface conductivity and Darcy total-head gradients. Both downward drainage and upward capillary redistribution are possible.
- Top infiltration and evaporation are explicit mass boundaries; bottom drainage uses an explicitly stated free-drainage (unit-gradient) boundary.
- Vertical heat transfer uses Fourier conduction and harmonic-mean interface thermal conductivity. Wet-layer heat capacity includes liquid-water sensible heat capacity.
- The API returns per-layer water residuals, whole-column water residual, equal-and-opposite interface heat transfers, per-layer energy changes and whole-column energy residual.
- Added `tests/test_layered_soil.py` and `docs/LAYERED_SOIL_28.zh-CN.md`.
- The first CI attempt failed because the repository uses standard-library unittest and the new test imported pytest. After converting the test, a second failure exposed a mistaken test expectation: internal heat transfer must sum to zero across the closed pair, not to the downward interface transfer. The assertion was corrected; the physical implementation was not changed to satisfy the mistaken expectation.
- Final archival HEAD CI is pending.
- Limits: explicit layer-centre finite-volume approximation, no nonlinear implicit Richards solver, no lateral flow, no groundwater boundary/capillary rise, no vapor transport, no freezing/thawing latent heat, and no thermal advection with moving water. Hydraulic parameters must come from measurements/reliable literature or explicitly labelled experiment assumptions.
- The module is not yet wired into the existing surface-mosaic or unified atmosphere coupling. The surface film can be supplied as the top infiltration mass boundary; integration is a separate next step.


## Latest continuation — Prototype 29: coupled surface mosaic, layered soil and shared air

- Added `nca/layered_soil_surface_mosaic.py` as a separate coupled pathway, leaving the prior single-bucket prototype untouched.
- Each heterogeneous patch owns a surface film and temperature plus a multi-layer soil column with independent hydraulic/thermal properties and states.
- Precipitation enters the surface film; film evaporation is satisfied first; residual film infiltrates only into the top soil layer, bounded by the explicit top-layer saturated-conductivity rate and available pore space. Film above the configured surface retention capacity becomes explicit surface runoff.
- Remaining evaporative demand is supplied from the top soil layer through the layered-soil top boundary; vertical Darcy water transfer and bottom free drainage continue through the soil column.
- Surface/topsoil heat exchange uses an explicit per-patch interface conductance. The same signed heat amount is removed from the surface and added to the top soil layer; bottom soil heat flux remains an explicit boundary.
- Patch evaporation and sensible heat are area-weighted; the shared air column is updated once and condensation is equilibrated once.
- Added `tests/test_layered_soil_surface_mosaic.py` and `docs/LAYERED_SOIL_SURFACE_MOSAIC_29.zh-CN.md`.
- Initial CI exposed a water-ledger double count: evaporation was subtracted as an external loss even though the same mass was already represented by the increase in air vapour. The ledger was corrected to count the soil/surface-to-air transfer only once. No test expectation was weakened.
- Final CI verification for the latest archival HEAD is pending.
- Limits: explicit operator splitting; interface conductance is an explicit measured/configured parameter; infiltration is bounded by top-layer saturated conductivity rather than a full surface infiltration solution; no lateral flow, root uptake, plant transpiration, soil vapour diffusion, advective heat transport, freezing/thawing or groundwater boundary.


## Latest continuation — Prototype 30: plant–soil–atmosphere water and leaf energy exchange

- Added `nca/plant_hydraulics.py`: root uptake from layered soil water-potential gradients, a finite plant water store, explicit stem/leaf hydraulic supply, leaf transpiration into the air-vapour store, and a lumped leaf energy balance.
- Exposed `soil_pressure_head_and_conductivity` from `nca/layered_soil.py`; plant uptake reuses the existing van Genuchten–Mualem relation rather than duplicating it.
- Root fractions, per-layer root/soil conductance, plant storage capacity and water-potential endpoints, stem/leaf conductance, LAI, leaf vapour conductance, leaf heat capacity, emissivity, shortwave absorptance and sensible transfer coefficient are explicit.
- Added `tests/test_plant_hydraulics.py` and `docs/PLANT_HYDRAULICS_30.zh-CN.md`.
- Water ledgers separately expose layerwise root uptake, plant storage change, transpiration and air-vapour gain. Leaf energy residual is checked against the leaf heat store.
- Final verified HEAD: `6c31eb20fc768e4e0196995fa99a88f3dbc07619`; GitHub Actions Run #1855 succeeded (all CI jobs, including standard-library tests, learner benchmark, multi-seed robustness sweep, Chinese fact parser and intent gate): https://github.com/xinghunbuxiu/nca/actions/runs/49072529497.
- Limits: one plant water pool; linear hydraulic conductance; no root-soil rhizosphere dynamics, xylem embolism, dynamic stomata, photosynthesis, canopy radiative transfer, leaf angle distribution, root growth or plant carbon allocation. Plant fluxes are not yet integrated into prototype 29's patch scheduler; regional callers must area-weight plant fluxes and update shared air once.


## Latest continuation — Prototype 31: plant community competition on shared soil

- Added `nca/plant_community.py` and `tests/test_plant_community.py`.
- Multiple plant cohorts retain independent root distributions, plant water stores and leaf states while competing for one shared layered soil profile.
- Root uptake requests are computed against the same pre-step soil water potentials. Per-cohort requests are first capped by total storage room across all layers; each soil layer then allocates available water proportionally across cohort requests. This avoids cohort iteration-order priority and plant storage overfill.
- Cohort area fractions convert cohort-basis plant storage and fluxes to shared patch-ground-area water budgets. The fractions must sum to no more than one.
- Transpiration is area-weighted and added to the shared air moisture state once after all cohorts are advanced.
- Leaf energy outputs are separately area-weighted. Air sensible heat, condensation, canopy radiative transfer and coupling to the prototype 29 patch scheduler remain outside this module.
- Final code/test HEAD `04ca8c12ef47a148015e57ead0d2174be7de8236` passed CI Run #1864; final documentation/archive HEAD `7d0ffeab23c674c776c370985ca87262e5654ff4` passed all CI jobs in Run #1865: https://github.com/xinghunbuxiu/nca/actions/runs/49074326290.


## Latest continuation — Prototype 32: vertically layered canopy shortwave transfer

- Added `nca/canopy_radiation.py`, `tests/test_canopy_radiation.py`, and `docs/CANOPY_RADIATION_32.zh-CN.md`.
- Ordered canopy layers receive direct and diffuse shortwave separately; each uses an explicit effective Beer-Lambert extinction coefficient and LAI.
- Intercepted energy is partitioned into leaf absorption, downward redistribution, and upward loss using explicit optical parameters. Bottom transmission and direct/diffuse energy residuals are returned.
- This module is intentionally independent of plant hydraulic state and does not yet drive leaf temperature or the shared air column.
- CI for the final archival HEAD is pending.


## Latest continuation — Prototype 33: vertical canopy–plant–air coupling

- Added `nca/canopy_plant_air.py`: vertically overlapping canopy strata share one multi-layer soil profile and one finite, well-mixed air column. This deliberately does not reuse prototype 31's `PlantCohort.area_fraction`, which means mutually exclusive ground occupancy rather than vertical canopy overlap.
- Each optical layer maps one-to-one to a plant hydraulic layer. Optical LAI and plant LAI must match on a ground-area basis; shortwave absorptance must also match.
- Canopy-absorbed shortwave (W/m² ground) is converted to leaf-model incident flux (W/m² leaf) by dividing by LAI and absorptance; the leaf model applies those factors once, avoiding double absorption.
- Root uptake requests from all vertical layers use the same initial soil state, are limited by each plant store, then allocated proportionally against each soil layer's available water.
- Layer transpiration and sensible heat are aggregated; shared air vapour is incremented once and air temperature is updated once. One condensation equilibrium follows the aggregate exchange.
- Added `tests/test_canopy_plant_air.py` and `docs/CANOPY_PLANT_AIR_33.zh-CN.md`.
- Final code/documentation HEAD: `81679df0377dc0ee2082c88b496ffab4d37ef39c`; GitHub Actions Run #1876 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49075543286
- Known boundaries: one plant hydraulic layer per optical layer; no multiple functional types within one optical layer, canopy longwave radiative transfer, vertical air gradients, turbulent transport, or root spatial geometry. Air moisture state does not store vapour enthalpy, so this prototype does not claim total soil–plant–air enthalpy closure. It also does not call prototype 29's full soil-surface-air step; doing so sequentially would double-advance shared air. A single orchestrator integrating soil-surface and canopy fluxes remains necessary.



## Latest continuation — Prototype 34: unified soil–surface–canopy–air scheduler

- Added `nca/unified_environment.py`. `CanopyPatchSystem` maps optional vertical canopy strata to individual heterogeneous surface patches; bare patches remain valid and share the same regional air column.
- Added deferred-air-update modes to `advance_layered_soil_surface_mosaic` and `advance_canopy_plant_air`. In deferred mode, these submodels return local state/exchange results without committing a shared-air update or condensation.
- Unified step order is explicit: surface rainfall/film evaporation/infiltration/soil evaporation/soil heat; canopy root uptake and transpiration using the resulting soil state; aggregate area-weighted surface evaporation plus canopy transpiration; aggregate surface and leaf sensible energy; update shared air once; equilibrate condensation once.
- Root uptake, plant storage, transpiration, surface water and soil water are included in a single domain water ledger. Precipitation, surface runoff and bottom drainage are the only external water terms.
- Added `tests/test_unified_environment.py` and `docs/UNIFIED_ENVIRONMENT_34.zh-CN.md`.
- Prototype 34 CI Run #1883 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49089130601
- Remaining boundaries: explicit operator splitting (surface step precedes root uptake); all transfer diagnostics use the initial shared-air state; horizontally well-mixed air; no canopy vertical air gradients/turbulence/advection; no full soil–plant–air enthalpy ledger because AirMoistureState does not retain vapour enthalpy. This is a unified single-step scheduler, not yet a fully implicit simultaneous solver.


### Prototype 34 deferred-ledger verification
- Corrected deferred submodel diagnostics so local water-balance residuals include the submodel's virtual outgoing vapour transfer even though the shared air state is deliberately not committed there. This preserves closed local ledgers without double-updating shared air.
- Added assertions that the deferred canopy vapour ledger closes; CI Run #1889 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49089278412


## Latest world prototype — 35: vertically stratified air

- Added `nca/stratified_air.py`: independent air-layer geometry, dry-air mass/heat capacity, temperature, vapour and condensate state.
- Adjacent sensible-heat and vapour exchange is explicit, pairwise equal-and-opposite, and driven by caller-supplied conductances.
- Layer-local heat/vapour sources and layer-local condensation are supported.
- Explicit thermal and vapour positivity timestep limits are enforced; no default layer count or transfer coefficients are invented.
- Tests: `tests/test_stratified_air.py`; design/boundaries: `docs/STRATIFIED_AIR_35.zh-CN.md`.
- Not yet coupled to prototype 34. No turbulence closure, wind/momentum, advection, top boundary, condensate settling, or water-vapour latent enthalpy transport. Full moist-enthalpy closure is not claimed.
- Final prototype 35 implementation HEAD: `4e55f1fcbbdc82029de3165fa59000221117ec9c`; CI Run #1898 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49090829643. Subsequent archive-only commits must still be checked independently.


## Latest world prototype — 36: canopy strata coupled to vertically stratified air

- `advance_canopy_plant_air` accepts optional per-canopy-layer air states/properties while preserving the legacy single-column interface.
- New `nca/stratified_environment.py` routes surface evaporation/sensible heat to the lowest air layer and each canopy stratum's transpiration/sensible heat to its explicitly mapped air layer.
- Within each canopy patch, root uptake competition still occurs simultaneously over the same layered soil profile; soil is not duplicated per air layer.
- Area-weighted local sources are committed once to the prototype-35 stratified air solver, which then performs adjacent-layer exchange and layer-local condensation.
- Tests/docs: `tests/test_stratified_environment.py`, `docs/STRATIFIED_ENVIRONMENT_36.zh-CN.md`.
- Limits: no turbulence closure, wind/advection, condensate settling/capture, or latent-enthalpy transport with interlayer vapour mass. Explicit split-step; no within-step feedback iteration.
- Final archived main HEAD: `fa815927f1f2ca6166a4f3210cea556e560832fd`; GitHub Actions Run #1912 succeeded, including standard tests, controlled learner benchmark, multi-seed robustness sweep, Chinese fact parser evaluation and Chinese intent gate evaluation: https://github.com/xinghunbuxiu/nca/actions/runs/49093820827


## Latest world prototype — 37: stratified-air vapour latent-energy transport

- Updated `nca/stratified_air.py`: vapour mass transferred between adjacent layers now carries latent energy using the same explicitly supplied `L_v` (`dm * L_v`), with equal-and-opposite layer budgets.
- Local evaporation/transpiration sources add vapour latent storage; they do not directly heat air a second time because the surface/leaf energy models already account for evaporative cooling.
- Condensation converts vapour latent storage into air sensible heat through the existing coupled equilibrium solver.
- Added per-layer and regional moist-air energy diagnostics alongside existing water and sensible-energy residuals.
- Added `tests/test_stratified_air.py` regressions and `docs/STRATIFIED_AIR_ENERGY_37.zh-CN.md`.
- Code commit `f3578cdca0ac4d03b5100b456e342e5e183c8087`: [Run #1908 success](https://github.com/xinghunbuxiu/nca/actions/runs/49093722314). Test commit `e50a8afe578bf43eb18bb7811140b04edfeec586`: [Run #1909 success](https://github.com/xinghunbuxiu/nca/actions/runs/49093745295). Final archive HEAD and its CI must still be checked.
- Limits: constant uniform `L_v`; no vapour sensible enthalpy, liquid condensate sensible heat, pressure work, kinetic/potential energy, condensate settling/capture/re-evaporation, or full soil–plant–air enthalpy closure. No turbulence closure or advection.

## Latest world prototype — 38: condensate settling and surface sensible-energy ledger

- Updated `nca/surface_mosaic_condensate.py`: explicitly supplied droplet temperature is retained; Stokes settling and heterogeneous patch capture now account for substrate + existing-film heat capacity, retained-film storage change, rejected/overflow runoff sensible energy, and per-patch/regional energy residuals.
- Existing surface film is assumed to be at substrate temperature. Captured droplets mix instantaneously; overflow leaves at post-contact temperature; uncaptured droplets leave at incident temperature.
- Water specific heat is an explicit module constant (4186 J kg⁻¹ K⁻¹); no temperature-dependent cp.
- Added tests for cold droplets, pre-existing film thermal capacity, overflow enthalpy, uncaptured-droplet sensible energy, and patch-order invariance.
- Added `docs/CONDENSATE_SENSIBLE_ENERGY_38.zh-CN.md`.
- Initial test run exposed floating-point overshoot at a surface retention limit; fixed by clamping final storage to the exact configured capacity before deriving overflow (no relaxed validation). Fix commit `aedbb083c209f199fa8b9a8a63125d2191fcd957` passed all CI steps in Run #1920: https://github.com/xinghunbuxiu/nca/actions/runs/49094400234. Final archive HEAD CI remains to be verified.
- Limits: no droplet temperature distribution, impact/splash/rebound, film temperature gradient, evaporation/infiltration/phase change or runoff routing in this operator; this is local sensible-energy closure, not whole soil–plant–air enthalpy closure.

## Latest cognitive prototype — 59: cross-context symbol grounding

- Research direction: retain completed physiology modules as body mechanisms, but stop expanding cellular detail without a cognitive validation target. Resume the core question: how an individual forms concepts and learns symbols through its own perception and communication.
- Added `nca/symbol_grounding.py`: a received signal can be associated with the individual's own provisional perceptual concept only after repeated unambiguous co-occurrence across multiple perceived contexts. Zero candidates remain ungrounded; multiple candidates and conflicting concepts remain ambiguous.
- The module consumes provisional concept IDs from `ConceptLearner`; it does not accept world entity IDs, externally assigned semantic labels, or the speaker's private knowledge.
- Added eight tests, including an end-to-end check that first forms a concept from the individual's own sequential perceptions and then grounds a received signal to that concept across contexts.
- Added `docs/SYMBOL_GROUNDING_59.zh-CN.md` with thresholds, evidence semantics, limitations and test scope.
- Final code/test/documentation HEAD: `3cc6bbbb7d79c9aa583649a0c1be852105fab611`; GitHub Actions Run #2005 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49110249737.
- Limits: this is a conservative signal-to-provisional-concept association, not full word understanding, speech perception/generation, grammar, active reference, or context-sensitive polysemy resolution. Context signatures are caller-supplied perceptual proxies; different signatures do not prove independent evidence. Repeated signals from one speaker are not treated as independent testimony.

## Immediate next research question

Can the individual use a grounded signal to identify or refer to the same provisional concept in a new scene, and can it discover when a familiar signal is used for a different concept? The next prototype should test held-out contexts and active clarification without importing hidden world identity or speaker truth.


## Latest cognitive prototype — 60: referential interpretation in held-out scenes

- Added `nca/referential_interpretation.py`: applies a symbol association learned by `SymbolGroundingLearner` to the individual's current perceptual concept candidates in a new scene.
- Resolution states distinguish `RESOLVED`, `NOT_IN_CURRENT_PERCEPTION`, `NO_PERCEIVED_CANDIDATES`, `UNRESOLVED`, and `AMBIGUOUS`. The system does not treat an unseen target as proof that a speaker is wrong or that the object does not exist.
- Past unresolved attempts can be reassessed after new learning without modifying the original attempt record.
- Added six tests and `docs/REFERENTIAL_INTERPRETATION_60.zh-CN.md`.
- Final implementation commit `89390deab4606af9ceb01e0a7f24b1efbb143974`; final tested implementation commit `df785469c519727682933f65634c2784f84934f7`; Run #2010 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49110690199.
- Limits: this is candidate matching in held-out contexts, not full language understanding. It does not yet infer speaker intent, resolve polysemy by context, understand pointing, ask clarification questions, or generate language.

## Immediate next research question

How can an individual notice that its current perception is insufficient to resolve a reference, then actively request and interpret additional observable evidence (for example, a speaker's pointing gesture), without importing the speaker's private answer? The next prototype should model a clarification interaction as a new perceptual event and retain its provenance.


## Latest cognitive prototype — 61: active clarification from observed pointing

- Added `nca/clarification.py`: uncertain referential interpretations can produce an explicit clarification request; the request is then resolved only from a receiver-observed pointing event and the receiver's own current perceived candidate positions.
- A pointing gesture is modeled as a noisy 2-D ray. Candidates behind the origin or outside the configured angular tolerance are excluded; near-collinear candidates remain ambiguous; a unique candidate is accepted only when the angular margin is sufficient.
- Requests and gesture events have unique IDs; repeated requests/events are rejected. The observation schema contains no speaker-private intended target or world entity ID.
- Added nine tests and `docs/CLARIFICATION_61.zh-CN.md`.
- Experimental angle thresholds are configuration values, not measured human gesture-recognition accuracy.
- Limits: no camera/keypoint extraction, 3-D body geometry, dynamic arm trajectory, gaze integration, speaker-intent inference, or natural-language question generation. This is an auditable clarification loop over supplied perceptual observations, not free conversation.
- Implementation, tests, and design documentation committed sequentially on `main`; matching CI must be checked before marking verified.

## Immediate next research question

Can clarification evidence be integrated into the individual's durable episodic memory and provenance graph, so that later concept updates can reassess the original utterance without overwriting what was originally perceived? Then evaluate a multi-step interaction on held-out scenes, including misleading, ambiguous, and absent-target cases.


## Latest cognitive prototype — 62: portable episodic memory and provenance DAG

- Added `nca/episode_memory.py`: append-only `EpisodeLedger` with typed event/source categories, monotonic sequence numbers, explicit parent-event links, child lookup, and versioned JSON export/restore.
- Event payloads are defensively copied and canonicalized; callers cannot mutate stored history through original or returned dictionaries.
- Unknown/future parents, duplicate event IDs, duplicate parent links, invalid JSON values, non-finite numbers, schema corruption, and reserved hidden/private fields are rejected.
- Added nine tests and `docs/EPISODE_MEMORY_62.zh-CN.md`.
- The ledger is not yet automatically wired into the perception/communication/clarification pipeline; it is the portable storage and provenance primitive for that next integration step.
- CI for the final state/archive commit must be checked before marking verified.

## Immediate next research question

Build a small cognitive interaction orchestrator that records the actual sequence—perception, received signal, reference attempt, clarification request, observed gesture, interpretation, and later reassessment—into the episode ledger. Verify that replay/restore preserves the exact history and that new knowledge appends a revision rather than overwriting the original interpretation.


## Latest cognitive prototype — 63: integrated interaction and automatic episode recording

- Added `nca/cognitive_session.py`: composes the existing concept-assignment handoff, symbol grounding, referential interpretation, clarification protocol, and append-only episode ledger into one deterministic interaction session.
- The session records receiver-side perception events, received symbol exposures, reference attempts, clarification requests, observed pointing gestures, interpretations, and later reassessments.
- Provenance links connect each interpretation to the perception/communication/gesture events that support it. New learning creates a reassessment event; the original reference event remains unchanged.
- The session rejects communication candidates that have no recorded self-perception, rejects unrecorded concepts during reference/gesture handling, and does not accept speaker-private targets or hidden world IDs.
- Clarification evidence is local to that interaction and does not silently rewrite global symbol grounding; context-sensitive polysemy remains unresolved.
- Added six end-to-end integration tests and `docs/COGNITIVE_SESSION_63.zh-CN.md`.
- Final verification is tied to the archive commit and matching CI run listed below after completion.

## Current cognitive milestone status

The repository now has a testable, auditable pipeline for provisional concept handoff, cross-context symbol grounding, held-out referential interpretation, active clarification from observed 2-D pointing, and append-only episodic provenance. It still does not have raw image/audio perception, speech recognition/generation, grammar, context-sensitive polysemy, general-purpose reasoning, software authoring/execution, or a deployed interactive dashboard.

## Immediate next research question

Evaluate the integrated pipeline on a controlled held-out interaction corpus with positive, ambiguous, occluded, misleading-pointing, and absent-target cases. Measure resolution accuracy, false-resolution rate, abstention, clarification utility, and provenance completeness separately. Do not start the dashboard until the evaluation demonstrates that the model's state and event data are stable enough to expose.


## Latest cognitive prototype — 64: held-out evaluation and misleading-evidence failure case

- Added `nca/cognitive_evaluation.py`: a deterministic six-case held-out harness. Expected targets are consulted only after the model emits its output; no target labels are passed to perception, grounding, reference, or gesture interpretation.
- Cases: correct held-out reference, conflicting symbol meaning, occluded scene, target absent from current perception, honest pointing, and misleading pointing.
- Reports initial reference resolution accuracy, false-resolution rate, abstention rate, and clarification accuracy as separate metrics.
- The fixed corpus demonstrates conservative initial reference handling (one resolved case, three abstentions) and an important failure: misleading pointing is still accepted as a clarified result. Clarification accuracy is 1/2 on the two illustrative pointing cases.
- Added four tests and `docs/COGNITIVE_EVALUATION_64.zh-CN.md`.
- This is a small deterministic mechanism test, not a statistically meaningful benchmark or real image/audio evaluation. Next: add independent evidence checks and randomized held-out scenes; do not treat a pointing gesture as truth.

## Immediate next research question

Can the individual distinguish evidence that is merely repeated by the same source from genuinely independent observations, and can it compare a speaker's pointing claim with subsequent directly perceived properties/events before updating a concept? Implement source-dependence-aware evidence aggregation and adversarial tests before building the dashboard.


## Latest cognitive prototype — 65: dependence-aware evidence assessment

- Added `nca/evidence_assessment.py`: qualitative claim evidence grouped by an explicitly supplied `dependence_group`.
- Repeated reports within one dependence group count as one evidence group; contradictory items within that group become a conflict rather than two votes.
- Independent supporting and refuting groups remain conflicted; a qualitative supported/refuted status requires the configured number of distinct groups.
- Preserves evidence IDs, source IDs, kinds, and polarity. Does not infer independence from distinct source strings, compute probabilities, or equate record count with confidence.
- Added eight tests and `docs/EVIDENCE_ASSESSMENT_65.zh-CN.md`.
- Not yet connected automatically to the episode ledger or cognitive session. The next integration must derive dependence groups from provenance rather than arbitrary per-record IDs.

## Immediate next research question

Connect evidence assessment to episode provenance. A pointing gesture should create a hypothesis, not settle it. Later direct perception of the referenced object's features/events should create a new evidence event; repeated retellings of the same gesture must share a dependence group. Reassess the claim without rewriting the original interpretation. Add adversarial integration tests for repeated testimony, independent observation, and contradictory observations.


## 最新认知原型 — 66：证据评估接入认知情节记忆

- `CognitiveInteractionSession` 接入 `EvidenceAggregator`；澄清手势产生针对当前指称候选的 GESTURE 证据，解释事件明确标记为 `PROVISIONAL`。
- 后续直接感知通过 `record_direct_evidence` 追加证据；调用者必须显式提供证据极性与依赖组，本原型不从特征字符串自动推断语义真伪。
- 新增 `EVIDENCE_ASSESSMENT` 情节事件，链接原始指称/手势解释和后续直接感知；原始事件不被覆盖。
- 新增集成测试：后续观察反驳手势、重复转述共用依赖组、原事件保持不变、JSON 账本往返保留证据事件。
- 设计边界：目前 JSON 恢复只恢复事件账本，尚未从旧账本重建整个会话对象及聚合器内存索引；原始图像/声音感知和自动语义极性判断尚未实现。
- 文档：`docs/COGNITIVE_EVIDENCE_INTEGRATION_66.zh-CN.md`。


## 最新认知原型 — 67：依赖感知证据对抗评估

- 新增 `nca/evidence_adversarial_evaluation.py` 与对应测试，使用九个固定场景检查重复转述、独立直接观察、正反冲突和来源元数据错误。
- 同一手势转述1/10/100次，只要共用一个依赖组，状态均保持 INSUFFICIENT；不会因记录数量增加而升级为支持。
- 两个独立直接观察可形成 SUPPORT/REFUTE；支持与反驳并存时保留 CONFLICTED。
- 显式失败注入：同一手势被错误拆成10个依赖组，会被误判为 SUPPORTED。说明当前核心风险在上游依赖关系标注，而不在聚合器阈值。
- 边界：依赖组仍由调用者提供；本原型没有从情节来源图自动计算共同根来源，也没有自动从原始感官特征判断证据极性。
- 文档：`docs/EVIDENCE_ADVERSARIAL_EVALUATION_67.zh-CN.md`。


## 当前研发进度：原型68（事件来源依赖）

- 已取消证据调用者自由填写 dependence_group 的接口，改用情节事件来源 ID 集合。
- 仅显式来源字段参与来源继承；普通时间/因果父边不会被误认为共同证据来源。
- 多来源集合交叠时按连通分量合并；来源缺失时不计为独立证据。
- 认知会话的直接观察证据从已记录感知事件自动解析来源。
- 11个对抗场景与新增来源图测试已编写；等待 CI 验证。
- 仍未实现现实传播链自动发现、原始感官输入的证据极性判断或完整自由对话。

- 原型68最终提交 `12146816606c3c11cb511aa8b8d9891a6287d1d6` 的 GitHub Actions Run #2062 全部步骤成功（标准库测试、受控学习基准、多随机种子稳健性、中文事实解析与意图门控语料）。


## 当前研发进度：原型69（跨个体交流来源继承）

- 已增加发送、接收和转发结构化交流事件的接口。
- 发送方只能引用本地账本已有事件；来源由账本解析后随消息传递。
- 接收方可把交流内容作为 COMMUNICATION 证据记录并评估。
- 每个情节账本有独立 origin_namespace，本地来源 ID 跨个体不再碰撞；JSON schema 为 2。
- 已增加 A→B→C、同源多路径、转述者加入自身观察、无效本地来源和 JSON 恢复测试。
- 当前仍未实现自然语言通信、来源令牌密码学认证、自动证据极性判断或恶意来源声明识别。

- 原型69最终代码提交 `68608ebcfe4d3975e83e191a29953542d10915f4` 的 CI Run #2070 全部成功：507 项标准库测试及受控学习、多随机种子稳健性、中文事实解析和意图门控评估均通过。

## 原型70状态：结构化命题与本地感知核验
- 新增属性级测量和可观察命题比较；证据极性由本地测量计算，不再由直接证据/交流证据调用者填写。
- 收到的交流只提供待核验命题，不计入其自身的支持证据；证据来源绑定接收者本地感知事件。
- 无匹配/多重/低置信度测量保留为 UNDETERMINED。
- 限制：尚无自然语言解析、单位换算、原始传感器输入或因果推断。

- 原型70补充：结构化命题已写入通信事件负载；接收端核验从通信事件读取命题，证据来源只绑定接收者自己的测量事件。


## Latest cognitive prototype — 71: communicated proposition identity isolation

- `CognitiveInteractionSession` now binds a receiver-local `claim_id` to the first structured `ObservableProposition` successfully assessed under that ID.
- Reusing the same ID with a different attribute, operator, value, or unit is rejected before evidence aggregation, preventing incompatible claims from contaminating one evidence assessment.
- Added regression coverage and `docs/COMMUNICATED_PROPOSITION_IDENTITY_71.zh-CN.md`.
- The binding is session-local; restoring only the episode ledger does not reconstruct it. This is structured identity integrity, not natural-language equivalence or unit normalization.
- Implementation commit: `67482e203bbcffbffc9b6d69b5d0fc8bf1bc8578`; regression test commit: `dc36b89fa88c55ee887e0fce095ef817ef47dd5e`; documentation commit: `93da14af4277a89f09c2acf140a2561beb85ba8a`; development log commit: `c71e528516f66d91e7a2ea721c396cd497cf7612`. Final archive HEAD and matching CI must be checked.

## Immediate next research question

Evaluate proposition evidence across repeated local observations: duplicate use of the same perception event must not become independent evidence; genuinely new local perception events should remain separately traceable; support/refutation conflicts and undetermined measurements must remain distinct. Then assess how to restore the claim-binding index from persisted episodes without mutating historical records.


## 原型71：多感官交叉核验
- 感知测量增加 modality 字段；同一属性/单位可以有不同感知通道的读数。
- 新增跨通道一致性判断：通道一致支持、通道一致反驳、跨通道冲突、单通道、证据不足。
- 冲突不通过平均值消除；无有效一致判断时保留 UNDETERMINED。
- 多通道一致只说明一次感知事件内部的通道一致性；多个通道共享同一个事件来源，不增加独立证据组数量。
- 当前 modality 与数值仍由模拟器/实验输入提供，尚未实现真实视觉、触觉传感器及其物理标定。


## 原型72：感官转导信号接入情节记忆（实现中）
- 新增 `nca/sensory_signal_bridge.py`：机械感受器输出映射为身体扇区坐标下的变化敏感/持续通道信号；热传入场保留皮肤/核心、冷/暖敏感通道和局部坐标。
- `CognitiveInteractionSession.record_sensory_signals` 将同一来源帧写入 `SENSORY_SIGNAL` 情节事件，标记为个体自身感知。
- 信号没有被自动转成疼痛、温暖、危险或属性测量；多通道保留为同一帧内的活动，不扩张独立证据来源。
- 测试覆盖通道、空间位置、时间、账本来源和无语义测量约束。
- 首轮 CI 暴露测试时序和热场稀疏输入假设错误，已修正；最终验证待完成。


## 原型73：身体信号时间关联（实现中）
- 新增描述性时间关联学习器，区分同 tick 同时出现与正 lag 先后出现。
- 使用条件出现率相对目标基线率的 lift，保留支持数和观测机会数；缺失 tick 不插值。
- 只报告统计关联，不把先后顺序等同因果。完整验证待 CI。


## 原型74：由经历形成并修正暂时性预期（实现中）
- 新增 `nca/temporal_expectation.py`：重复时间关联达到支持门槛后形成暂时预期；后续源信号触发目标窗口，命中/明确未命中更新经验置信度，未采样目标记为未观测。
- 修正原型73统计：源和目标键必须在对应帧都被采样才构成有效配对；目标基线只统计目标确实被采样的帧。缺失键不再当作零激活。
- 保留离散 tick、通道位置精确匹配和非因果边界。当前学习器没有事件账本 ID，初始预期的来源事件 ID 为空；不能伪造来源链。
- 新增测试覆盖预期形成、命中、明确零值未命中、未采样未知、事件 ID 去重及缺失通道统计。最终 CI 待验证。


## 原型75：预期记忆与情节账本连接（CI通过）
- `TemporalExpectationMemory.learn_from(..., ledger=..., frame_event_ids=...)` 要求每个学习 tick 都能对应真实的 `SENSORY_SIGNAL` 事件，并校验事件类型和 source_tick。
- `CognitiveInteractionSession.learn_temporal_expectations()` 从账本建立 tick→event ID 映射，将学习出的预期追加为 `TEMPORAL_EXPECTATION` 事件；预期事件携带支持经历的父事件和显式 evidence origin。
- 后续命中、未命中、未观测均把触发帧/结果帧追加到预期来源链。更新采用追加快照，不覆盖旧预期事件；没有变化时不重复写入。
- `TemporalExpectationMemory.to_json()/from_json()` 保存预期、计数、待兑现预测窗口和去重事件 ID。可从 EpisodeLedger 与预期记忆分别恢复，再继续更新。
- `observe_ledger_event()` 直接从账本重放感官帧，避免调用方重建数据。
- 新增端到端测试：形成预期、检查父事件和 evidence origins、双账本序列化恢复、恢复后命中并追加更新快照。


## 原型76（2026-12-13）：长期预期稳定性与证据新鲜度
- 区分累计历史统计、近期验证结果与证据新鲜度；历史命中率不因单纯时间流逝而衰减。
- 增加最近有效证据 tick、近期命中/未命中窗口及 CURRENT/STALE 状态；STALE 仅表示近期缺少有效验证，不代表遗忘或反驳。
- 新反证持续累积，可能使预期 WEAKENED；历史命中保留，不被覆盖。
- 认知会话快照记录近期统计和证据新鲜度；预期记忆 schema 2 保存新字段。
- tick 仍是离散实验序号，窗口是实验参数，不代表现实时间或生物学遗忘周期。


## 原型77（2026-12-14）：记忆留存、可及性与线索唤起
- EpisodeLedger 保持 append-only；低频访问不删除原始经历。
- 新增独立 MemoryAccessibility：经历线索匹配、时间相关可及性、线索强度唤起与回想强化。
- 每次回想追加 MEMORY_RETRIEVAL 情节事件，并链接到原始经历。
- 可及性参数与记忆痕迹可序列化恢复。
- 目前编码强度/线索由实验输入提供；tick 为离散实验序号。未实现自动重要性判断、语义联想或真正存储淘汰，不把低可及性称为彻底遗忘。


## 原型78（2026-12-14）：经历共现驱动的记忆联想
- 在原型77的记忆痕迹上派生线索关联图；同一经历中的线索共现形成关联边。
- 当前线索可经共享经历线索逐跳扩散，唤起间接相关经历；每跳激活衰减且有最大跳数。
- 候选包含联想线索路径和提供关联边的事件 ID，便于审计联想来源。
- 联想关系不代表因果或语义相似；回忆不等于当前感知，候选不自动等于事实。
- 关联图由记忆痕迹派生，不单独持久化；序列化恢复后结果一致。
- 情绪/身体变化尚未自动参与编码，本原型不将“重大事故”硬编码为高记忆权重。


## Latest cognitive prototype — 80: attention-gated episodic encoding

- Added `nca/attentional_encoding.py`: only signal IDs selected by finite-capacity attention become memory cues in `MemoryAccessibility`.
- Unattended signal IDs are not copied into the individual's memory trace; if no signal is attended, no memory trace is created.
- Encoding strength remains an independent experimental input and is not inferred from attention priority.
- Added four tests and `docs/ATTENTIONAL_ENCODING_80.zh-CN.md`.
- CI passed for implementation commit `9ee2118070cb715752ac8c5e38645a21562eef61`, test commit `d72fe4ee55c9ebd4312cdccee1c3fb43e85e9847`, and documentation commit `95b9c1103f6df31276dd61f4568059d140e77618`; development-log and handoff updates are being committed afterward and require their own final CI check.
- Limits: encoding strength is still experimentally supplied; raw sensory feature extraction, delayed retrieval accuracy evaluation, and false-recall modeling are not implemented.

## Immediate next research question

Build a delayed retrieval evaluation that keeps complete stimulus ground truth outside the individual's accessible memory. Measure correct retrieval, omission, and false recall separately. A cue-triggered memory candidate is not automatically an accurate recollection.


## Latest cognitive prototype — 81: delayed recall accuracy evaluation

- Added `nca/recall_evaluation.py` with experiment-side `ExperimentGroundTruth` and delayed recall evaluation.
- Ground truth remains outside individual memory; evaluation occurs only after recall candidates are submitted.
- Separately classifies correct target recall, target omission, and concrete false reports of non-target items; preserves target/recalled denominators and reports recall rate and precision.
- Added six tests, including an explicit check that unattended stimulus IDs do not enter the individual's ledger or memory serialization.
- Current boundary: recall candidates are still supplied by the experiment flow; memory retrieval is not yet converted into a participant-side report, and false memories are not generated.

## Immediate next research question

Separate cue-triggered memory candidates from the individual's final recall report. Evaluate candidate competition under partial cues, delay, and repeated retrieval while keeping experiment ground truth inaccessible until scoring.


## Latest continuation — Prototype 82: bounded recall report formation (2026-12-14)

- Added `nca/recall_report.py`: retrieves episodic candidates from the individual's own `MemoryAccessibility`, ranks them, and applies finite `candidate_limit`.
- `cue_strength` is exposed to control how current cue strength compensates for accessibility decay. Report items are extracted only from selected encoded traces.
- Each reported signal retains its strongest supporting episode IDs; scores from repeated episodes are not summed.
- The report exposes candidate event IDs/scores, recalled signal IDs, and item-level evidence. A minimum item score can suppress weakly supported items.
- Report formation does not access `ExperimentGroundTruth`, does not mutate the ledger or memory, and does not create retrieval-rehearsal side effects.
- Six tests cover candidate ranking/capacity, candidate competition, non-additive support, threshold suppression, unrelated cues, state immutability, and invalid inputs.
- Intermediate CI failures are preserved in Actions history. Latest verified main implementation/test HEAD: `8e4f9ea49667c8b3a3f7a32f6869399db18e289c`; CI Run #2195 / [Run 49136531178 success](https://github.com/xinghunbuxiu/nca/actions/runs/49136531178).
- Scope: structured signal-ID report only; no natural-language reconstruction, semantic memory, or automatic false-memory generation. Retrieval scores are heuristics, not calibrated probabilities.

### Immediate next experiment
Connect `RecallReport.recalled_signal_ids` to the prototype 81 evaluator only after the report has been formed and frozen. Keep ground truth outside all individual-facing APIs. Compare delays, cue strength, candidate capacity, and encoding strength; measure correct recall, omissions, and false reports separately.


## Latest continuation — Prototype 83: end-to-end delayed recall (2026-12-14)

- Added `nca/delayed_recall_experiment.py` with experiment-side `run_delayed_recall_trial`.
- Individual-facing stages: sensory signal input → finite-capacity attention → attended-only episodic encoding → delayed memory retrieval → bounded RecallReport.
- The report is frozen and individual ledger/memory snapshots are captured before the experimenter constructs `ExperimentGroundTruth` and evaluates it.
- Ground truth target IDs and full stimulus IDs are excluded from individual episode payload and memory JSON.
- Four integration tests cover the end-to-end chain, unattended-target omission, delay-induced inaccessibility, truth isolation, and invalid target sets.
- Code CI Run 49194476501, test CI Run 49194479594, and docs CI Run 49194483715 all succeeded.
- Scope: same-process experiment orchestration, structured signal IDs, one deterministic episode; not a process-level security boundary, natural sensory decoding, individual-difference model, or false-memory generator.

### Immediate next experiment
Run controlled parameter comparisons with fixed stimuli: vary attention capacity, encoding strength, delay, and cue strength one at a time. Report per-trial counts and denominators. Then add multiple related episodes and distractors to test candidate competition and omissions before attempting any false-recall mechanism.


## 最新认知实验 — 原型84：受控延迟回忆参数对照（2026-12-14）

- 新增 `experiments/delayed_recall_sweep.py`，固定四个刺激，单独改变注意容量、编码强度、延迟和线索强度，共 12 个确定性试次。
- 结果 artifact：`experiments/results/nca_84_delayed_recall_sweep.json`；协议：`docs/DELAYED_RECALL_SWEEP_84.zh-CN.md`。
- 首轮实测：注意容量 1/2/4 → 正确 1/4、2/4、4/4；编码强度 0.25/0.5/0.8 → 0/4、0/4、4/4；延迟 0/10/50 → 4/4、4/4、0/4；线索强度 0/0.5/1 → 0/4、4/4、4/4。
- 12 个试次均无错误回忆；当前报告机制只输出编码过的 cue，因此不能据此推断真实人类错误记忆规律。
- 首轮阈值 0.7 因部分线索 Jaccard 相似度 0.25 导致所有报告被抑制；阈值校准为 0.2 后，逐条件回归断言通过。中间失败已保留。
- 最新完整 CI：GitHub Actions Run #2215 成功（`872ffbffa6350e5dd8cd84b404ba759166f4fff4`），[Run 49196814621](https://github.com/xinghunbuxiu/nca/actions/runs/49196814621)。
- 局限：每条件仅一个确定性试次，存在延迟与线索天花板效应，编码强度断点受固定阈值影响。
- 下一步：加入多段相关经历与干扰项目，研究候选竞争及来源混淆。


## 最新认知实验 — 原型85：多段经历与回忆竞争（2026-12-14）

- 新增 `nca/multi_episode_recall.py`：多段经历按时间顺序独立经过注意、编码，再通过共同线索竞争检索。
- 修正 `nca/recall_report.py`：同一项目在多个入选经历中出现时，完整保留所有来源事件 ID；分数仍取最强单一来源，不累加。
- 可复现实验：`experiments/multi_episode_recall_85.py`；结果：`experiments/results/nca_85_multi_episode_recall.json`；设计：`docs/MULTI_EPISODE_RECALL_85.zh-CN.md`。
- 候选容量1：正确3、错误0、遗漏0，精确率100%；容量2：正确3、错误2、遗漏0，精确率60%。两项错误输出都来自另一段真实经历，不是凭空生成。
- 实验真值中的目标经历角色只在回忆报告冻结后用于评估；个体账本保留正常事件 ID，但不包含目标角色标记。
- 首轮CI发现旧来源断言与新完整来源追踪目标冲突；第二轮发现测试误把事件 ID 当成目标角色泄漏。修正后 Run #2226 成功，实验脚本/CI命令 Run #2227 成功。
- 局限：确定性结构化 ID 模型；没有自然语言重建、时间归属、细节绑定错误或个体差异。
- 下一步：显式表示“回忆内容—来源经历—上下文”绑定，验证多经历竞争时是否出现来源错配。


## 最新认知实验：原型86（2026-12-14）

- 已实现回忆内容的来源经历与上下文绑定。
- 每个回忆项目携带 `source_bindings`：来源事件 ID + 该来源自己的上下文信号 ID。
- 唯一来源标记 `UNIQUE`；多个来源标记 `AMBIGUOUS`，不强行选择来源、不合并不同经历上下文。
- 上下文受注意门控；未被注意的上下文不会被写入或推断补全。
- 实验结果：episode-a 蓝色细节唯一绑定厨房/早晨；episode-b 红色细节唯一绑定办公室/傍晚；共同划痕/对象保留双来源。目标经历正确5、遗漏0、混入另一经历的真实细节3项。
- 实现：`nca/recall_report.py`、`nca/multi_episode_recall.py`；测试：`tests/test_recall_source_attribution.py`；实验：`experiments/recall_source_attribution_86.py`；结果：`experiments/results/nca_86_recall_source_attribution.json`；设计：`docs/RECALL_SOURCE_ATTRIBUTION_86.zh-CN.md`。
- 最终 main HEAD：`90d12eef89ec9c2301a7f66f9c2b707225064ccc`；CI Run #2239 成功。
- 局限：上下文由结构化实验信号输入，尚未从原始连续感官流自动形成；UNIQUE 仅表示当前候选中的唯一已记录来源。

### 下一步
原型87：相似经历中的细节来源错配。研究同一对象在不同经历中属性改变时，是否把某次经历的属性绑定到另一次经历；分别保留内容正确性、来源归属、来源不确定性与虚构内容，禁止把它们混为同一错误类型。


## 最新认知实验：原型87（2026-12-14）

- 新增独立来源归属阶段：`nca/source_attribution.py`。回忆内容检索与来源归属不再是同一个过程。
- `RecallReport.candidate_contexts` 保存全部已激活候选经历的上下文。归属阶段依据当前上下文线索比较候选，而不是仅在真实来源中挑选。
- 每项同时保留真实来源 `actual_source_event_ids` 和当前归属 `attributed_source_event_ids`；状态为 ATTRIBUTED / AMBIGUOUS / UNRESOLVED。
- 控制试验：episode-a 杯子蓝色/厨房/早晨；episode-b 杯子红色/办公室/傍晚。误导线索导致红色细节和傍晚时间都错配到 episode-a，但真实来源链仍为 episode-b。共同杯子对象保持来源不确定。
- 来源归属7项：正确4、错配2、不确定1。内容层目标4项正确4、遗漏0，另有3项来自另一段真实经历的内容；未生成从未经历过的内容。
- 代码：`nca/source_attribution.py`；测试：`tests/test_source_attribution_87.py`；实验：`experiments/source_misbinding_87.py`；结果：`experiments/results/nca_87_source_misbinding.json`；协议：`docs/SOURCE_MISBINDING_87.zh-CN.md`。
- 首轮失败发现归属机制只比较真实来源集合，无法表达错误来源选择；修正为比较全部激活候选上下文并保留真实来源。失败 Run #2245–#2248 保留。
- 最终代码验证 Run #2249 成功，所有602项标准测试及新增实验步骤通过。
- 局限：当前上下文线索由实验输入，误导线索为受控操纵；还没有从个体当下感官状态自主形成。

### 下一步
原型88：从个体当下感知状态和被激活记忆线索中形成当前上下文提示，测试来源归属的正确、不确定和错配；真实来源链必须始终保留，不得被主观归属覆盖。


## 最新认知实验：原型88（2026-12-14）

- 新增 `nca/context_formation.py`：从当前感知帧经有限注意筛选后的信号形成上下文 cue。
- 待归属回忆项目从自身当前上下文帧排除，防止自我确认循环。
- 当前感知可产生正确归属、错误归属和歧义三种情况；真实来源链不受主观归属影响。
- 新增6项测试、可复现实验和中文协议，CI 增加独立测试/实验步骤。
- 重要边界：当前仅连接离散感官信号与上下文，不是连续感知或场景语义理解；记忆联想尚未参与上下文生成，以避免读取真实来源绑定泄漏答案。
- 下一步：原型89研究独立联想记忆如何参与当前上下文形成，同时避免待归属内容自我提供来源证据。


## 最新认知实验：原型89（2026-12-14）

- 新增 `nca/context_memory_association.py`：当前注意到的感知线索激活既有经历共现图，从独立记忆痕迹形成第二条上下文线索通道。
- 感知线索、联想记忆线索、联想记忆事件 ID 分开记录；来源归属前才组合线索。
- 排除本轮回忆候选经历、经过这些候选经历的联想路径，以及包含已回忆项目的记忆痕迹，防止目标来源自我证明。
- 控制实验展示正确归属、联想偏向造成的错配、双重联想造成的歧义。
- 新增7项测试、实验脚本、中文协议；CI 已加入对应检查步骤（待验证）。
- 局限：独立环境记忆仍由实验脚本构造；共现关系不是因果或语义理解。
- 下一步：原型90从连续感官帧的共同出现与时间邻近形成联想记忆痕迹，测试重复、时间间隔和注意门控对联想强度的影响。


- 原型89首轮失败修正：最初过度排除所有已回忆信号，导致独立环境上下文线索为空；现仅排除当前待归属项目，候选经历和经过候选经历的关联路径仍隔离。首轮失败 Runs #2262–#2264 保留，最终验证待确认。

- 原型89第二轮 CI Run #2268 发现 cue 收集阶段仍过度过滤共享地点线索；已修正为仅排除当前待归属 signal_id。首轮/第二轮失败均保留，最终 CI 待验证。

- 原型89最终补充显式联想偏向错配场景：木纹感知唤起厨房独立记忆，可将红色细节错配到 episode-a，但真实来源仍为 episode-b。该扩展后的最终 HEAD CI 待验证。


## 最新认知实验 — 原型90：从注意到的感官共现形成联想

- 新增 \`nca/sensory_association.py\`：按时间顺序接收感官帧，仅从注意结果中的 attended 信号形成关联。
- 同帧共现形成同步证据；跨帧时间邻近形成衰减证据；重复共现提高有界关联强度。
- 关联保留同步次数、时间邻近次数、加权证据和来源帧 ID；未注意信号不会进入关联。
- 新增7项测试、控制实验、中文协议和 CI 步骤。
- 参数均为实验控制，不是生理常数；关联不表示因果、语义相似或事实。
- 局限：仍使用结构化信号 ID，尚未处理原始感官特征、更高阶联合模式、联想竞争或关联衰减。
- 下一步：原型91把自主形成的感官关联接入记忆检索，检验关联唤起与当前感知/事实判断的区分。

- 原型90首轮 CI 失败原因已记录：测试与实验夹具误用了5参数 AttendedSignal 构造；修正后源码 HEAD 的 Run #2290 成功，文档记录提交后需再验证最终 HEAD。


## 最新认知实验 — 原型91：当前感知触发关联记忆检索

- 新增 `nca/sensory_associative_recall.py`：当前注意到的信号沿原型90感官关联边扩散，再检索既有记忆。
- 当前感知、联想激活线索、记忆候选分开输出；候选保留直接感知命中、联想命中和来源帧 ID。
- 复用现有 `MemoryAccessibility.retrieve`，不新增记忆系统，不把回忆候选当成当前事实。
- 新增7项测试、实验、中文协议及 CI 步骤；最终 main HEAD CI 待验证。
- 局限：结构化信号 ID、受控关联边；多路径竞争与抑制尚未实现。
- 下一步原型92：多个记忆候选的竞争、抑制与歧义保留。


## 最新认知实验 — 原型92：多个记忆候选的竞争与歧义保留

- 新增 `nca/sensory_recall_competition.py`：分析原型91输出的多个候选，保留所有候选及其来源帧。
- 根据启发式分差区分明显领先与近似平局；支持关系必须显式声明并带证据 ID，冲突关系保留但不自动消解。
- 未声明的候选关系明确标记为未解决；不把共同 cue 当成语义支持/矛盾。
- 新增9项测试、控制实验、中文协议；CI 已纳入完整标准测试与实验流水线。
- 最终验证：main HEAD `5230f7104ae30ae4f73617df82c52868cb4ea7b4`，GitHub Actions Run #2306 成功（https://github.com/xinghunbuxiu/nca/actions/runs/49212538662）。
- 局限：未实现神经抑制或自动语义矛盾识别；激活分数不是确信概率或记忆真实性。


## 最新认知实验 — 原型93：反复回忆与记忆可及性

- 复用 `MemoryAccessibility`，明确区分候选搜索 `retrieve` 与实际回忆 `recall`：只有实际回忆会增加 retrieval_count 并追加带原始经历父链的 MEMORY_RETRIEVAL 事件。
- 受控比较不回忆、回忆一次、回忆三次；在相同 tick 评估，且一次/三次条件最后回忆时刻相同。
- 新增8项测试、实验和中文协议；验证可及性变化与原始经历 payload、cue_signature、encoding_tick、encoding_strength、来源链相互独立。
- 局限：retrieval_count 是简化强化代理；尚未建模回忆难度、注意投入、成功程度或内容重构。实验参数不是生理常数。
- 实验结果（tick 50）：不回忆可及性0.073876，回忆一次0.241754，回忆三次0.491733；三种条件的原始内容、编码线索和来源保持不变。
- 最终验证：main HEAD `974e8af89df533fe2f0c13f1142198bba2279492`，GitHub Actions Run #2317 成功（646项标准测试及所有实验步骤通过）。


### 原型93验证修正
- 首轮测试把跨时间可及性误判为应单调增加，忽略时间衰减；现改为在每个回忆发生的同一 tick 比较回忆前后，并以共同评估时刻比较不同回忆次数。
- 失败 Run #2310、#2311 已记入开发日志；修正后最终 HEAD CI 待确认。
