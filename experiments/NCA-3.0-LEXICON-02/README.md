# NCA-3.0-LEXICON-02 — 上下文驱动的候选词汇与概念归纳（实验设计）

状态：DESIGN ONLY / NOT IMPLEMENTED  
前序：NCA-3.0-LEXICON-01、ARTICLE-LEARNING-01、ARTICLE-CONTEXT-01、ARTICLE-QUESTION-01、QUESTION-TO-HYPOTHESES-02/03/04  
研究分支：research/nca-3-0-learning-to-solution-model

## 1. 研究问题

在不向学习器提供目标词典、目标词义、词性标签、分词结果或目标概念名称的条件下，NCA 能否从原始表达及其上下文/交互反馈中形成可检验的词汇候选，并在未见表达中正确区分支持、挑战、歧义与未知？

本实验不把“重复出现”“上下文相似”或“共现频率”直接当成词义。它们只能生成候选。

## 2. 与前序工作的边界

- LEXICON-01 是人工词条加载与检索基线，不是自主学习器。
- ARTICLE-LEARNING-01 发现重复表面片段并保留原文偏移，不做分词或语义解释。
- ARTICLE-CONTEXT-01 只比较精确字符上下文。
- QUESTION-TO-HYPOTHESES-02 使用有限的左右字符关系语法，不是开放域语义假设生成。
- 本实验必须在这些能力之上检验“新知识形成”，不得把已有候选发现结果改名为词义学习。

## 3. 分离两个子问题

### A. 表达单元候选（segmentation hypothesis）

输入为未分词的原始字符串/句子。学习器不得读取人工边界、词典或分词器输出。它可以提出多个切分候选，也可以返回 UNKNOWN。

要求：
- 候选边界必须链接原始字符区间；
- 同一片段在不同位置可以有不同候选；
- 歧义切分保留多个候选，不强制唯一答案；
- 频率、长度、左右上下文只能作为可观测特征，不能单独证明词边界；
- 测试集中的人工边界只供评估器使用，不进入学习器输入。

### B. 词汇—概念关联候选（lexical grounding hypothesis）

在 A 的边界候选冻结后，给学习器提供表达与非语言场景/属性观察的配对，或由交互环境提供的最小反馈。反馈只能表明某个候选在某个观察中是否适用/被选择，不直接提供目标释义字符串。

要求：
- 学习器从多次正例、对照例和反例中形成候选属性关联；
- 不同候选可共享属性，也可形成多义/多概念候选；
- 只有单一上下文支持时保持 CANDIDATE；
- 证据冲突时返回 CONFLICTED/AMBIGUOUS，不以多数票自动覆盖历史；
- 没有足够可区分证据时返回 UNKNOWN。

A 与 B 必须分别报告结果，不能用 B 的成功掩盖 A 的失败，反之亦然。

## 4. 数据设计

使用可完全复现的微型受控语料作为首轮机制实验。语料中的目标表达与概念映射由评估器私有保存；训练输入不包含目标词义、类别名、边界标签或目标映射表。

数据至少包含：
1. 多个隐藏概念，每个概念在不同句式/上下文中出现；
2. 表面形式相近但概念不同的干扰项；
3. 同一表达对应不同场景的多义/歧义案例；
4. 只出现一次的新表达；
5. 训练与留出阶段不同的句式和上下文；
6. 反例与最小对照，避免只凭共现频率成功；
7. 完全未见的概念/表达，检查拒绝与 UNKNOWN。

训练集与留出集按概念实例和表达上下文分组隔离，不能随机拆句造成近重复泄漏。评估器的隐藏映射、标签和边界不得序列化进学习器 checkpoint。

第一轮使用合成微型语料，只能证明在该受控世界中的学习行为；不得据此宣称已经学会真实中文。

## 5. 学习器允许看到什么

允许：
- 原始文本及稳定的观察 ID；
- 来源、位置、字符偏移和可追溯上下文；
- 训练阶段明确允许的场景观察/交互反馈；
- 自己此前产生的候选、预测、反例和修订历史。

禁止：
- 目标词典、人工分词结果、目标词义/类别标签；
- 留出集标签、目标映射、隐藏生成规则；
- 通过样本 ID、排序、文件名或元数据泄漏标签；
- 外部预训练模型、在线 LLM、外部 NLP 分词器或网络查询；
- 将评估器的答案回传给学习器，除非该轮被明确标记为一次用户反馈实验。

## 6. 对照组

至少比较：
- **Lookup baseline**：只使用显式提供的词条；对未收录项返回 UNKNOWN。
- **Frequency baseline**：仅使用频率/共现统计，不做候选修订。
- **Fixed-rule baseline**：使用预先声明的简单边界/关联规则。
- **NCA learner**：只使用本实验协议允许的原始观察、候选和反馈。

所有基线使用同一训练材料与同一留出集。基线参数只能在训练集确定。不得根据留出结果调参。

## 7. 指标与成功条件

分开报告：
- 候选边界 precision / recall / F1（按字符边界评估）；
- 词汇—概念关联的 held-out precision / recall / coverage；
- 多义/歧义案例的识别率；
- UNKNOWN 的正确拒绝率与错误拒绝率；
- 反例进入历史的完整率；
- 训练/留出泄漏检查；
- checkpoint 恢复前后输出一致性；
- 与各基线的差值、运行时间和内存消耗。

首轮成功不是“准确率达到某个漂亮数字”，而是同时满足：
1. 输入隔离测试通过；
2. 原始观察、候选、支持、挑战和修订全部可追溯；
3. 冲突不被静默消除；
4. 未知项不会被强制猜测；
5. 在预先登记的留出集上，NCA 至少在一个预先指定的学习指标上优于最强简单基线，且没有通过降低覆盖率伪造精度；
6. 所有失败与不确定结果均保留。

如果不优于基线，结果记为 FAIL/PARTIAL/INCONCLUSIVE，并据此修改假设；不得修改历史数据或测试标准。

## 8. 必须包含的对抗测试

- 近重复句子与复制文本；
- 词频高但语义关联错误；
- 相同候选在不同概念下出现；
- 仅靠左右固定窗口无法区分的案例；
- 训练集与留出集来源/上下文泄漏；
- 标签通过 ID、顺序、长度或元数据泄漏；
- 反馈顺序改变；
- 重复反馈与冲突反馈；
- checkpoint 字段篡改、事件遗漏和重复；
- 新表达或新概念不在候选范围内。

## 9. 实施顺序

1. 只实现数据生成器和隐藏评估器；先验证数据隔离与泄漏探针。
2. 实现 segmentation hypothesis 的最小学习器与基线，单独完成 A。
3. 固定 A 的输出协议后，再实现 lexical grounding learner，完成 B。
4. 加入追加式证据修订、冲突处理和 checkpoint/replay。
5. 运行固定种子与多种子实验，归档全部原始 JSON、日志、失败和哈希。
6. 最后才决定是否把能力接入通用 LearningCycle；不得先改生产认知核心。

## 10. 当前结论

本文件只是实验设计，不代表实现已经开始或实验已经通过。当前没有证据证明 NCA 能自主发现中文词边界、学习词义或完成语义迁移。

下一步只应实现数据生成器、隐藏评估器和泄漏测试。通过这些测试前，不开始学习器实现。


## 11. 第一阶段实现补记 — 数据生成器与隐藏评估器

- 实现提交见 CURRENT_STATE 中的 LEXICON-02 data gate 记录。
- 新增受控合成材料：训练 16 条、留出 12 条；训练/留出上下文模板族分离，观察 ID 不重叠。
- 学习器 payload 采用字段白名单，仅含 opaque observation_id 与原始 text；目标片段边界、隐藏概念 ID、上下文族和 split 信息仅保存在 evaluator 私有记录。
- 隐藏评估器返回留出精确片段边界与概念聚类 pairwise 的聚合指标，不返回逐例标签。
- 新增固定种子、多种子、字段白名单、canary、split family 隔离、未知/训练 ID 拒绝、非法预测和 oracle mutation 测试。
- 此处“隐藏”是同一 Python 进程中的 API/对象边界，不是恶意代码安全隔离；后续必须将 evaluator 拆分为独立进程或服务，才能进一步检验真正的访问隔离。
- 当前没有实现 segmentation learner 或 grounding learner；数据门禁 CI 待精确 HEAD 验证。不得把数据隔离测试通过解释为学习能力。


### CI-FAILURE-01 — held-out context-family count expectation

- 首次专项 CI run 47363222451：12 项测试中 11 项通过，1 项失败。
- 失败原因是测试把留出模板族数量预期为 4；生成器每个概念只生成 3 条留出观察，因此实际是 3。
- 分类：测试期望/夹具计数错误；不是生成器或评估器实现缺陷。
- 原始失败永久保存在 CI-FAILURE-01.md。修复只调整断言，不改生成器、数据或评估器。


### DATA-GATE-RESULT-01 — 修复后专项验证结果

- 测试代码精确提交：8095f3acee53a3a7586f81f02ee871375021dfac。
- 专项 Push workflow：47363392322，结论 SUCCESS；12/12 项测试通过，确定性运行器成功。
- 训练材料 16 条、留出材料 12 条；训练上下文族 4 个、留出上下文族 3 个；观察 ID 重叠 0、上下文族重叠 0。
- 学习器输入字段白名单通过；canary 命中 0；隐藏字段暴露 false。
- 空预测 smoke 仅验证 evaluator 接口：分词 F1=0、grounding pairwise F1=0（这是刻意的空预测，不是学习结果）；两种评估均未泄露 gold 标签。
- 训练 payload SHA-256：3787c3d4328a05f07913ac23dfcca6c39b8c5fd7fd0e16242557111144fbe7b3。
- 留出 payload SHA-256：fa07c5d798f733cf1ec708cf268d28748fc39964d3949aa5e1a85bf9361af953。
- 首次测试失败仍保存在 CI-FAILURE-01.md；修复只调整错误的测试计数预期。
- 结论：数据/评估接口的受控隔离检查 PASS；学习能力结论仍为 NOT TESTED。当前实现没有独立进程隔离，不能抵御恶意 Python 代码。


## 12. 第二道门 — 独立进程评估器原型

- 新增 nca/lexicon02_evaluator_worker.py：独立 Python worker 读取专用继承管道中的 gold 记录，只从 stdin 接收冻结预测，只向 stdout 返回聚合指标。
- 新增 nca/lexicon02_process.py：可信 harness 通过单向 pipe 传入 gold，通过 stdin 传入 predictions；gold 不进入 worker argv/env，也不进入 learner payload。
- 新增 tests/test_lexicon02_process.py；数据门禁 runner 已改为通过独立进程执行 evaluator。
- 专项 workflow 已覆盖 worker、process harness 和新测试。
- 安全边界：这是进程/API 隔离原型，不是 OS sandbox。worker 与调用方仍使用相同 OS 用户和运行环境；恶意同 UID 代码仍可能通过 /proc、调试器、进程注入或其他系统能力攻击。不得宣称防恶意代码。
- 当前尚无 learner process；本阶段只验证可信 harness 到 evaluator worker 的管道协议和汇总返回。真正 learner integration 要求 learner 只获得公开 JSON，并在无 gold FD 的独立进程中运行。
- 结果状态：EXACT-HEAD CI PENDING。未通过前不推进 segmentation learner。


### PROCESS-CI-FAILURE-01 — 测试断言修正

- 首次进程门禁 run 47372834462：17 项测试中 15 项通过、2 项失败。
- 一项为异常文本连字符预期不一致；另一项把合法指标名称中的 target_span 子串误判为隐藏标签字段。
- 只修正测试断言；不改 worker、pipe 协议或评估指标。详细原始分类见 PROCESS-CI-FAILURE-01.md。


### PROCESS-GATE-RESULT-01 — 独立评估进程验证

- 修复后的测试代码提交：130f40ab2cc466d4951b94fb97963a37f40eacec。
- 专项 workflow run：47373066224，SUCCESS；17/17 项测试通过，确定性数据门禁运行器成功。
- worker 由独立 Python 子进程执行；gold 通过继承的专用 pipe 传递，预测通过 stdin 输入，stdout 只返回 segmentation / grounding 聚合指标。
- 测试覆盖：进程评分、空预测、非法 ID 拒绝、argv/env 不携带 gold、超时参数验证。
- 日志确认：训练/留出上下文族交集 0；留出 12 条；两类 evaluator 均 gold_labels_disclosed=0；runner all_passed=true。
- 首次进程测试失败保留在 PROCESS-CI-FAILURE-01.md；修复只改正两个测试断言。
- 结论：可信 harness 与 evaluator worker 的进程/管道协议门禁 PASS。仍不是 OS sandbox：同 UID 恶意代码的系统级隔离未实现。当前没有 learner process，也未验证自主学习能力。


## 13. 第三道门 — 学习器进程公开输入协议

- 新增 nca/lexicon02_learner_process.py：只构造 schema_version、training_observations、heldout_observations 三类公开字段，并通过 stdin 启动独立学习器进程。
- 新增 nca/lexicon02_learner_probe.py：纯协议探针，不做任何学习；检查输入字段白名单，返回空预测，并检查是否继承额外文件描述符。
- 新增 tests/test_lexicon02_learner_process.py；runner 已串联公开输入探针与独立 evaluator worker。
- 学习器收到训练原文和无标签留出原文，但不接收目标边界、概念标签、family/split 元数据或 evaluator gold pipe。
- 该进程接口是数据/API边界，不是 OS sandbox；同 UID 恶意代码仍可能利用系统级能力。探针成功不代表学习能力。
- 状态：EXACT-HEAD CI PENDING。


### LEARNER-PROCESS-GATE-RESULT-01 — 公开输入进程协议验证

- 测试代码提交：5b556b86ab157e7cf6aba4a854a5d1e9aa8af587。
- 专项 workflow run：47373456286，SUCCESS；21/21 项测试通过，数据门禁 runner all_passed=true。
- 学习器探针作为独立 Python 子进程启动，只接收 training_observations 与无标签 heldout_observations；字段白名单通过。
- 探针进程发现的额外继承文件描述符：[]；隐藏目标标签、边界、概念 ID、family/split 元数据均不在公开输入中。
- 探针只返回空预测，learning_implemented=false；这不是学习器，也没有任何学习能力结论。
- 与独立 evaluator worker 顺序集成：learner probe 先结束并输出预测，随后 evaluator worker 单独接收 gold pipe 并评分。两进程不共享 gold FD。
- 安全边界仍为同 UID 进程/API 隔离，不是 OS sandbox；无法防御恶意代码通过系统调试、/proc 或进程注入等手段攻击。


## NCA-3.0-LEXICON-02 / SEGMENTATION-01 — design opened (2026-12-05)

- Design record: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-01-DESIGN.md`.
- Audit baseline HEAD: `9f699f8c9d2713e666b791bd0a6ba6117d837bed`; learner public-input protocol gate remains 21/21 tests at code commit `5b556b86ab157e7cf6aba4a854a5d1e9aa8af587`.
- Fixture v1 audit: four hidden surface forms, each exactly two characters; each appears four times in training and three times in held-out. This validates a narrow repeated-fragment projection setup, not open-vocabulary segmentation, variable-length boundary induction, or natural Chinese segmentation.
- Decision: preserve v1 unchanged as the protocol baseline. Design fixture v2 with variable-length units, high-frequency cross-boundary distractors, overlapping prefixes/suffixes, unseen units, group-isolated contexts, and held-out recombinations. Score exact spans, character boundaries, candidate ranking, coverage, and UNKNOWN behavior against frequency/fixed-length/longest-match baselines.
- Design document commit: `d1e7dcd20cda73638136dc338ccd9bbc96d86574`.
- No learner or fixture-v2 implementation yet. No learning-capability result claimed. PR #42 remains open, draft, and unmerged.
- Exact-commit Actions result for the design-only commit was not available at the time of this record; do not claim CI pass for this commit.


## SEGMENTATION-01 fixture v2 — implemented and gated (2026-12-05)

- New isolated implementation: `nca/segmentation01_fixture_v2.py`; v1 fixture remains unchanged.
- New evaluator process boundary: `nca/segmentation01_process_v2.py` and private worker `nca/segmentation01_evaluator_worker_v2.py`. Gold records travel through a dedicated inherited pipe to the evaluator worker; predictions travel over stdin; only aggregate metrics return. This is process separation, not an OS sandbox against hostile same-UID code.
- Dataset: 24 training observations, 10 held-out observations; known target-unit lengths cover 1–5 Unicode code points; held-out includes recombinations and 2 entirely unseen-expression cases. Training/held-out observation ID overlap = 0; context-family overlap = 0; public payload fields are allowlisted to opaque ID + raw text.
- Metrics: exact target-span precision/recall/F1; character-boundary precision/recall/F1; false-positive count on unseen-expression cases. Out-of-range spans are rejected.
- First fixture-only gate: commit `6b9b77af91c0eb4d7086058777cef605d4d702a7`, workflow run `47472002468`, 11/11 tests passed; empty baseline F1=0; all checks passed.
- Isolated-worker hardening gate: commit `d097eec4efa36d7711dec400d094a73fe1e5ccbb`, workflow run `47472209550`, 15/15 tests passed; evaluator worker aggregate-only checks passed; empty baseline F1=0; unseen-expression false positives=0 for empty predictions; `all_passed=true`.
- This is fixture/evaluator protocol validation only. No segmentation learner, baseline comparison, semantic grounding, or learning-capability result exists yet. Do not describe it as autonomous segmentation success.
- Current branch HEAD at archive time: `d097eec4efa36d7711dec400d094a73fe1e5ccbb`.


## SEGMENTATION-01 v2 heuristic baselines — measured (2026-12-05)

- Baselines added: empty, frequency-substring (min 4 total occurrences and 2 distinct observations), fixed 2-code-point windows, and greedy longest-match (min 3 occurrences and 2 distinct observations). Parameters are frozen in `experiments/run_segmentation01_baselines.py`; no held-out tuning.
- Test suite: 22/22 passed in workflow run `47472564614` on code/test commit `766b4aa208b49cfdd36154e2295a01422ccd5bc1`. Fixture data gate also reported `all_passed=true`.
- Held-out gold: 16 target spans, 24 boundaries, 10 cases (including 2 unseen-expression cases).
- Exact-span results:
  - Empty: F1 0.000, no predictions.
  - Frequency: precision 0.111, recall 1.000, F1 0.200; 144 predicted spans; 12 false-positive spans on unseen-expression cases.
  - Fixed length 2: precision 0.047, recall 0.375, F1 0.084; 127 predicted spans; 23 unseen-expression false positives.
  - Longest match: precision 0.400, recall 1.000, F1 0.571; 40 predicted spans; 6 unseen-expression false positives.
- Longest-match is currently the strongest simple baseline. It still emits 24 false-positive spans overall and 6 on the two unseen-expression cases. A future candidate learner must be compared against this baseline, not merely against empty/fixed-length baselines.
- These are controlled synthetic results only. No NCA learner has been implemented; no autonomous learning, natural Chinese segmentation, lexical meaning, or semantic understanding is established.
- Code/test commit: `766b4aa208b49cfdd36154e2295a01422ccd5bc1`; workflow run: `47472564614`; workflow passed.


## SEGMENTATION-01 candidate discovery 01 — first measured result (2026-12-05)

- Added `nca/segmentation01_candidate_discovery.py`: raw substring enumeration (1–5 code points), repeated-observation evidence, left/right context diversity and entropy ranking. It receives only public raw training/held-out observations; no target spans, hidden labels, dictionary, tokenizer, pretrained model, or online LLM.
- Candidate evidence is append-free/statistical in this first prototype; it is not a semantic model. Output candidates may overlap and are not final tokenization.
- Candidate set (13): `风`, `海`, `山`, `山海`, `海风`, `山海风`, `记录`, `远方星河岸`, `风铃`, `青石桥`, `云杉林间`, `观察`, `查`. The context fragments (`记录`, `观察`, `查`) and subfragments (`风`, `海`) expose false candidate discovery.
- Final gate: workflow run `47473064518`, commit `d4ed3b54bb11428e3d5d5d64b75b5e017e8f31f6`, 29/29 tests passed; fixture/evaluator gate `all_passed=true`.
- Candidate discovery metrics on the fixed 10-case held-out split (16 gold spans): exact-span precision 0.381, recall 1.000, F1 0.552; boundary precision 0.571, recall 1.000, F1 0.727; 42 predicted spans, 26 false positives; 2 false-positive spans on the 2 unseen-expression cases. It did not abstain on any held-out case (`unknown_case_count=0`).
- Strongest simple baseline remains longest-match: exact-span precision 0.400, recall 1.000, F1 0.571; boundary F1 0.571; 40 predicted spans, 24 false positives; 6 unseen-expression false positives.
- Interpretation: candidate discovery improved boundary F1 and reduced unseen-expression false positives versus longest-match, but did not beat it on exact-span F1 and still overproduced context fragments. This is a useful partial result, not a pass for segmentation learning. The learner must improve candidate rejection/ambiguity handling and be retested without held-out tuning.
- No semantic grounding or NCA core integration. Synthetic corpus only; no natural Chinese segmentation or understanding claim.


## SEGMENTATION-02 — three-way validation and abstention design frozen (2026-12-05)

- Preregistered design: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-DESIGN.md`.
- SEGMENTATION-01 v2 and candidate discovery 01 are frozen. Their held-out labels/metrics are diagnostic history only and MUST NOT tune the next method.
- Next fixture must use disjoint train / validation / final-heldout generation families and opaque IDs. Validation may guide candidate and threshold selection; final-heldout is sealed and evaluated once after source/parameters are frozen.
- The new protocol separately measures exact spans, character boundaries, unseen-expression false positives, known-case coverage, false abstention, and UNKNOWN precision/recall/F1. Segmentation and abstention must not be collapsed into one score.
- Required stress cases include cross-boundary distractors, context fragments, overlapping candidates, known units in new contexts, unseen expressions, and candidate substrings shared by known/unknown cases.
- Baselines include empty, frequency, fixed-length, longest-match, frozen SEGMENTATION-01 candidate discovery 01, and the new method. Tunable parameters are selected on validation only.
- This is a preregistration only. No SEGMENTATION-02 fixture, learner, or capability result is claimed yet.


## SEGMENTATION-02 three-way fixture and validation evaluator — data gate passed (2026-12-05)

- Added `nca/segmentation02_fixture.py`, `nca/segmentation02_evaluator_worker.py`, `nca/segmentation02_process.py`, `tests/test_segmentation02_fixture.py`, `experiments/run_segmentation02_data_gate.py`, and workflow `.github/workflows/nca-3.0-segmentation02-data-gate.yml`.
- Fixture seed: `20261206`. Public partitions: train 24, validation 10, final held-out 10. Generation/context-family counts are 24 / 10 / 10; observation ID overlap = 0; context-family overlap = 0. Target-unit lengths cover 1–5 Unicode code points.
- Public learner-facing rows contain only opaque observation ID and raw text. Evaluator-only gold records include target spans, family/split metadata, known-vs-unknown state, and a private canary. Canary is absent from all three public payloads.
- Validation includes 8 known and 2 UNKNOWN challenge cases. The validation empty baseline correctly returns exact-span F1 0, boundary F1 0, UNKNOWN recall 0; this is a protocol baseline, not a learner result.
- The evaluator runs in a separate process; gold is transferred only through an inherited private pipe and aggregate metrics return on stdout. This is process separation, not an OS sandbox.
- The current harness now explicitly refuses to score `final_heldout`; final partition status remains `SEALED_NOT_EVALUATED`. A misleading constant `canary_hits=0` metric was removed rather than presenting a hard-coded zero as a probe result. False abstentions are separately reported.
- First data-gate run `47475883392` passed; its result was superseded by hardening that seals final held-out. Final hardened run: `47475969550`, job `145535376437`, exact tested commit `68dad7171905d857137d61b46565b2e9098ca58f`; 13/13 tests passed and the validation-only runner reported `all_passed=true`.
- Implementation commits: fixture `c43383c`; worker `bba02cf`; process harness `329ce39`; tests `d0b4c66`; runner `b66f7b1`; workflow `683aaa7`; hardening commits `127499d`, `ae83da0`, `68dad71`.
- Scope: synthetic fixture, split integrity, public payload allowlist, aggregate evaluator protocol, and final-heldout lock only. No segmentation candidate learner, no natural-language learning, no semantic grounding, and no cognitive-core integration have been implemented or validated.

### Next
Implement candidate discovery 02 against train and validation only. Record all parameter trials and failed hypotheses. Do not invoke the final-heldout evaluator until the learner and parameters are frozen in a new exact commit.


## SEGMENTATION-02 validation baselines 01 — historical methods measured (2026-12-05)

- Added frozen baseline module `nca/segmentation02_baselines.py`, tests, and `experiments/run_segmentation02_validation_baselines.py`. This runner scores Validation only; final-heldout remains sealed.
- Exact validation workflow: `47476191228`, job `145536120170`, exact tested commit `870ace49c107caedd824adfca4b68cdf8018a39c`; 18/18 tests passed, three-way data gate `all_passed=true`, baseline runner completed.
- Validation contains 16 gold spans and 24 gold boundaries across 8 known cases; 2 UNKNOWN cases.
- Frozen baseline results:
  - Empty: exact-span F1 0.000; boundary F1 0.000; UNKNOWN F1 0.000.
  - Frequency (min 4 occurrences, 2 observations): exact-span F1 0.209; boundary F1 0.369; 137 predicted spans; 11 false-positive spans on UNKNOWN cases.
  - Fixed length 2: exact-span F1 0.087; boundary F1 0.289; 122 predicted spans; 22 UNKNOWN false-positive spans.
  - Longest match (min 3 occurrences, 2 observations): exact-span F1 0.561; boundary F1 0.516; 41 predicted spans; 5 UNKNOWN false-positive spans.
  - Frozen SEGMENTATION-01 candidate discovery 01 parameters: exact-span F1 0.561; boundary F1 0.738; 41 predicted spans; 3 UNKNOWN false-positive spans.
- Candidate discovery 01 tied longest-match on exact-span F1 and improved boundary F1 / UNKNOWN false-positive spans on this validation split, but it still did not abstain on either UNKNOWN case (UNKNOWN F1 0). It also selected context fragments such as `复核`, `记`, and `材料`. These are validation diagnostics only; they do not prove semantic learning.
- No parameter tuning against final-heldout. Final partition status remains `SEALED_NOT_EVALUATED`.

### Next research task
Candidate discovery 02 must separately test (a) rejecting overlapping subfragments/context fragments and (b) per-observation UNKNOWN abstention. Do not combine them into one success score. Parameter selection is allowed on Validation only; final-heldout remains locked.


## SEGMENTATION-02 Candidate Discovery 01 — negative validation result (2026-12-05)

- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-CANDIDATE-DISCOVERY-01.md`.
- Added overlap-aware weighted interval projection and a separate abstention threshold sweep. Candidate induction reused frozen SEGMENTATION-01 candidate discovery 01 parameters; only Validation was scored.
- Exact CI: run `47476495820`, job `145537072971`, tested commit `0fef3a96813ba328b9130164a37829cf9b09506c`; 25/25 tests passed and the validation-only runner completed. Final-heldout remained sealed.
- Weighted non-overlap projection: 13 candidates, 28 predicted spans, exact F1 0.364 (8 TP / 20 FP; precision 0.286, recall 0.500), boundary F1 0.719 (23/24 boundaries recalled), 2 false-positive spans on UNKNOWN cases. It underperformed frozen candidate discovery 01 on exact F1 (0.561) and boundary F1 (0.738), despite fewer predictions.
- Abstention threshold 1: identified both UNKNOWN cases (recall 1.0, F1 0.571) but falsely rejected 3 of 8 known cases (known coverage 5/8; UNKNOWN precision 0.4). Threshold 2 falsely rejected 7 known cases; thresholds 3 and 4 rejected all 8 known cases. The count heuristic is not useful.
- Negative conclusion: non-overlap suppression loses legitimate nested/overlapping units; raw candidate count is not calibrated uncertainty. Preserve this result and do not integrate the selector into NCA core.
- Next: retain overlapping candidate evidence, test boundary support without forced single segmentation, and study UNKNOWN as a separate evidence-based decision. No final-heldout evaluation, semantic learning, lexical grounding, or natural-language understanding claim.


## Candidate evidence diagnostics and SEGMENTATION-03 design (2026-12-05)

- Permanent diagnostic: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-CANDIDATE-DIAGNOSTICS-01.md`. The diagnostic inspected only public train/validation text and candidate statistics; it did not access hidden gold labels.
- Diagnostic workflow: run `47476682234`, job `145537688690`, commit `90b25a38f26229292091dd0489484054f51965ff`; all workflow steps completed successfully.
- Candidate score ordering exposed a key defect: single-character fragments 风/海/山 scored 103.27 / 96.93 / 91.39, above longer expressions such as 山海风 (49.46), 远方星河岸 (37.35), 青石桥 (31.27), and 云杉林间 (31.19). Context fragments 复核/记/材料 also passed candidate filters. The score measures repetition and context diversity, not lexical confidence.
- New frozen design: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-DESIGN.md`. It separates candidate inventory discovery, occurrence segmentation, ambiguity retention/resolution, and UNKNOWN decisions. Candidate hypotheses and overlap relations must be preserved rather than greedily collapsed.
- The next learner should emit evidence-backed candidate hypotheses and competing interpretations. Explicit contextual feedback is a scoped evidence event, not an infallible global dictionary entry. Keep event history and conflicting evidence.
- No candidate inventory learner or semantic learning capability has yet been implemented. Final-heldout remains sealed.


## SEGMENTATION-03 candidate inventory gate 01 — validation result (2026-12-05)

- Permanent result: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-CANDIDATE-INVENTORY-GATE-01.md`.
- Added a three-way fixture with 26 train / 12 validation / 12 final-heldout observations. It includes an explicit ambiguity: the surface 山海风 is a target expression in one occurrence and a cross-boundary substring in another (山海 + 风铃).
- Initial failure is permanently preserved: run `47477295964`, 30/31 tests passed; fixture audit used the wrong family suffix. See `SEGMENTATION-03-FIXTURE-CI-FAILURE-01.md`.
- Corrected exact-head run `47477349830`, job `145539859086`, commit `b7dbbf84cb1fbeb02f8e8f92df8604ca92c22bec`; 31/31 tests passed, all workflow steps succeeded.
- Frozen candidate discovery 01 on validation inventory: 8 gold expression types; 14 proposed candidate surfaces; 8 TP, 6 FP, 0 FN; candidate type precision 0.571, recall 1.000, F1 0.727. Empty inventory baseline F1 0.
- This measures candidate type coverage only. It does not establish occurrence segmentation: 山海风 is a valid candidate type in one occurrence but crosses the target boundary in another. Final-heldout remains SEALED_NOT_EVALUATED.
- Decision: preserve overlapping candidate hypotheses and evidence. Do not force a unique segmentation or integrate into NCA core. Continue to candidate inventory precision, occurrence grounding, ambiguity resolution, and scoped feedback as separate questions.


## SEGMENTATION-03 occurrence-scoped feedback ledger — protocol gate passed (2026-12-05)

- Added `nca/segmentation03_feedback.py`: append-only feedback events are scoped to one observation ID and exact character span. Judgments are UNIT_HERE, NOT_UNIT_HERE, or UNSURE. Repeated surface forms in different contexts are not globally merged.
- Same surface can be SUPPORTED_HERE in one occurrence and REJECTED_HERE in another; aggregate surface status becomes CONTEXT_DEPENDENT. Opposing feedback on the same occurrence becomes CONFLICT while retaining both event IDs. UNSURE remains UNKNOWN. Event sequence, source, reason, and full snapshot history are retained.
- Added tests for occurrence scoping, context-dependent surface status, conflict retention, UNKNOWN, duplicate IDs, invalid spans, contiguous event sequence, and snapshot/restore.
- Final exact workflow: run `47477569989`, job `145540573494`, tested commit `38dd5e93b227689124f75394ce30726a8473aa0f`; 41/41 tests passed, and all fixture/baseline/diagnostic/inventory steps succeeded.
- This is a feedback evidence protocol, not an autonomous learner. No feedback is generalized into a global dictionary, and no semantic learning or cognitive-core integration is claimed.
- Earlier SEGMENTATION-03 fixture audit failure remains preserved at `SEGMENTATION-03-FIXTURE-CI-FAILURE-01.md`; corrected suffix-only commit is the passing run above.

### Next
Connect candidate inventory hypotheses to this occurrence-scoped evidence ledger without collapsing candidate overlaps. Test that feedback updates only the referenced occurrence, conflicting feedback remains visible, and the same surface can remain context-dependent. Do not evaluate final-heldout until this interaction protocol and learner are frozen.


## SEGMENTATION-03 learner process boundary

See [SEGMENTATION-03-LEARNER-PROCESS-GATE-01.md](SEGMENTATION-03-LEARNER-PROCESS-GATE-01.md). The subprocess runner exposes only public observation IDs/raw text plus a digest and validates learner JSON output against the frozen proposal contract. Protocol probe emits an empty proposal only. CI status remains pending/unverified; no autonomous learning claim is made.


## SEGMENTATION-03 first raw-text proposer

See [SEGMENTATION-03-RAW-PROPOSER-GATE-01.md](SEGMENTATION-03-RAW-PROPOSER-GATE-01.md). A subprocess proposer now enumerates recurrent raw substrings with context-diversity thresholds, preserves overlaps, emits evidence IDs, and binds output to the public-input digest. It is a statistical substring candidate generator, not semantic learning. The train-only proposer / validation-inventory runner is registered in CI, but the matching Actions run has not been verified; no PASS or test count is claimed. Final-heldout remains sealed.


## SEGMENTATION-03 first raw-text proposer — validation gate passed (2026-12-05)

- Permanent report: `SEGMENTATION-03-RAW-PROPOSER-GATE-01.md`.
- First CI attempt failed on a test-fixture context-diversity mismatch; 71/72 tests passed. Failure preserved in `SEGMENTATION-03-RAW-PROPOSER-CI-FAILURE-01.md`, run [47489650352](https://github.com/xinghunbuxiu/nca/actions/runs/47489650352), job 145579220201, commit `ab16db5dfa3ace0266b44736ff0d224e3190f420`.
- Correction changed only test observations to provide three distinct left contexts; no algorithm threshold changed. Corrected run [47489653765](https://github.com/xinghunbuxiu/nca/actions/runs/47489653765), job 145579230733, commit `02741f7569c7bd8e1ebcaaadd2187d89b429ca8f`; 72/72 tests passed and the validation runner completed.
- Train-only proposer emitted 14 candidate surface types, 165 occurrence records, 165 evidence records. Validation inventory: 8 TP, 6 FP, 0 FN; precision 0.571, recall 1.000, F1 0.727. This ties the frozen candidate-discovery-01 inventory baseline; it is not an improvement.
- Scope is executable statistical substring proposal through the process contract. Inventory score is not occurrence segmentation. Short fragments and context fragments remain; no meaning, syntax, semantic transfer, or autonomous cognitive learning is established.
- Final-heldout remains `SEALED_NOT_EVALUATED`.

### Next
Freeze this proposer as the first executable baseline. Next design and test an occurrence-level evidence/feedback revision cycle that can distinguish the same surface in different contexts, retain overlap and conflict, and preserve every revision. Do not tune against final-heldout.


## SEGMENTATION-03 occurrence-scoped revision cycle — gate passed (2026-12-05)

- Permanent report: `SEGMENTATION-03-REVISION-CYCLE-GATE-01.md`.
- Added `CandidateRevisionJournal`: each occurrence feedback transition records before/after status, candidate ID, source event, previous revision digest, resulting store digest, and a hash-chained revision digest. Restore replays the append-only event sequence and rejects tampering.
- Exact workflow: [47493302109](https://github.com/xinghunbuxiu/nca/actions/runs/47493302109), job 145590686825, tested commit `1984e6d42d2df9fb79c211ebcea57fb7e22c2253`; 79/79 tests passed and the revision-cycle experiment runner completed.
- Controlled synthetic feedback: same surface `山海风` is SUPPORTED_HERE in one occurrence and REJECTED_HERE in another, producing CONTEXT_DEPENDENT; contradictory feedback on one occurrence produces CONFLICT without deleting prior events/evidence. Snapshot replay is identical.
- This validates evidence bookkeeping and replay only. Feedback is explicitly supplied, not autonomously inferred. No segmentation accuracy or semantic learning claim. Final-heldout remains sealed.

### Current focus
Specify and test the occurrence decision layer over overlapping hypotheses: multiple candidates, locally supported unit, conflict, and UNKNOWN must remain distinguishable. Do not globally promote a surface based on one occurrence. Do not open final-heldout yet.


## SEGMENTATION-03 occurrence decision protocol — gate passed (2026-12-05)

- Report: `SEGMENTATION-03-OCCURRENCE-DECISION-GATE-01.md`.
- Added `OccurrenceDecisionEngine` to summarize overlapping candidate hypotheses for one exact region in one observation, preserving each candidate's local status and all overlaps.
- Outcomes distinguish UNKNOWN, SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES, SUPPORTED_LOCAL, MULTIPLE_SUPPORTED, CONFLICT, and NO_SUPPORTED_CANDIDATE. No result globally promotes or rejects a surface.
- CI: [47493687713](https://github.com/xinghunbuxiu/nca/actions/runs/47493687713), job 145591879042, tested commit `c4dea12598a39d85343ba41d2d1c45b370bd7285`; workflow succeeded and decision runner completed.
- Controlled cases: UNKNOWN with no feedback; supported but alternatives unresolved; local support only after alternatives rejected; explicit conflict; same surface in another context remains UNKNOWN; multiple overlapping supported candidates remain multiple.
- This validates deterministic decision semantics over supplied feedback, not autonomous cognition or semantic learning. Final-heldout remains sealed.

### Next research boundary
Do not keep expanding status enums. The next meaningful question is whether the system can obtain evidence through a minimal interaction/learning task: observe contrasts, generate a question or prediction, receive a response, and preserve the resulting evidence without preloading the answer.


## SEGMENTATION-03 interaction protocol — implementation gate 01 (2026-12-05)

- Report: `SEGMENTATION-03-INTERACTION-GATE-01.md`.
- Added `nca/segmentation03_interaction.py`: inquiry records must be committed before a teacher response can be accepted. Inquiry records bind one candidate occurrence, exact span, evidence IDs, public answer alternatives, sequence, and digest.
- Teacher responses bind the committed inquiry digest and cannot supply a different occurrence. They are converted to the existing `OccurrenceFeedback` and appended through `CandidateRevisionJournal`; no duplicate evidence store was introduced.
- Same-surface cross-context evidence remains local; contradictory responses remain CONFLICT; UNSURE remains UNKNOWN. Snapshot restore checks inquiry/response digests and revision bindings.
- Added interaction tests and a controlled inquiry → teacher response → local evidence revision runner. CI status is pending until an exact workflow run is inspected.
- This is a protocol test with synthetic feedback, not an autonomous question generator or semantic learner. Final-heldout remains SEALED_NOT_EVALUATED.

### Next
Verify the exact CI run and all adversarial cases. Then freeze the deterministic maximum-overlap inquiry-selection baseline and measure ambiguity reduction per answer. Do not build an adaptive policy before this baseline is measured.

- Exact CI: [47494281646](https://github.com/xinghunbuxiu/nca/actions/runs/47494281646), job `145593771618`, tested commit `bd25a626abb192cfa389cae157c5a3236afcbe26`; 97/97 tests passed and all runner steps succeeded.


## SEGMENTATION-03 maximum-overlap inquiry policy — baseline 01 (2026-12-05)

- Report: `SEGMENTATION-03-INQUIRY-POLICY-BASELINE-01.md`.
- Added a deterministic policy that selects the unresolved candidate occurrence with the greatest number of overlapping hypotheses, requiring local evidence and at least one competing candidate. Ties use opaque observation ID, span, and candidate ID; insertion order does not affect selection.
- The policy emits an inquiry proposal only. It does not answer, inspect gold, or access validation/final-heldout. It abstains when there is no candidate, no useful overlap, no local evidence, or all candidates have decisive evidence.
- Added tests and a controlled ASK/ABSTAIN runner. CI result pending exact workflow inspection.
- This is a selection baseline, not a learned question policy. Semantic usefulness and ambiguity reduction per answer remain unmeasured.

- Inquiry effect comparison CI: [47502983469](https://github.com/xinghunbuxiu/nca/actions/runs/47502983469), job `145620943932`, triggered by `4c1264980e782bf4271b44d5f3fbb4c53b25bae0`; 109/109 tests passed. On a controlled three-candidate fixture, no-inquiry uncertainty burden stayed 3→3; one inquiry plus synthetic `UNIT_HERE` feedback changed 3→2 (one of three occurrences became decisive; 33.33% burden reduction). `UNSURE` stayed 3; contradictory feedback stayed 3 and retained CONFLICT. The region decision remained `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES` with two unresolved alternatives. This measures evidence ingestion only, not question semantic quality or autonomous learning. Report: `SEGMENTATION-03-INQUIRY-EFFECT-01.md`.

- Multi-turn inquiry gate: [47503170989](https://github.com/xinghunbuxiu/nca/actions/runs/47503170989), job `145621527255`, PR head `8de65929b512aaf8a0edcbf696cab16015916d6b`; 112/112 tests passed. Three overlapping candidates were queried in deterministic order (`candidate-shf`, `candidate-sh`, `candidate-fl`); controlled synthetic answers moved the local region through `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES` twice, then `SUPPORTED_LOCAL`. Non-decisive burden was 3→0 after three answers; no-inquiry remained 3→3. After all candidates became decisive, the policy abstained. This is a tiny synthetic evidence-loop demonstration, not autonomous semantic learning; teacher oracle mapping lived in the same runner process and is not an OS security boundary. Report: `SEGMENTATION-03-MULTI-TURN-INQUIRY-GATE-01.md`.

- Repeat-inquiry guard exposed a genuine policy gap: run [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197), job `145622189090`, failed with 3 errors because the selector did not accept prior inquiry history. Failure is preserved in `SEGMENTATION-03-INQUIRY-REPEAT-GUARD-CI-FAILURE-01.md`. The selector now accepts append-only prior inquiry records and skips already-asked exact occurrences. At this historical point CI was pending; the corrected PASS is recorded in the following entry.


- Repeat-inquiry guard corrected CI: [47503551878](https://github.com/xinghunbuxiu/nca/actions/runs/47503551878), job `145622691436`; Push run [47503548242](https://github.com/xinghunbuxiu/nca/actions/runs/47503548242) also succeeded. The focused suite ran 115 tests, all passed. The three repeat-guard cases passed: no re-asking after UNSURE, no duplicate while pending, and abstention when all unresolved occurrences were already asked. The earlier failure [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197) remains preserved in `SEGMENTATION-03-INQUIRY-REPEAT-GUARD-CI-FAILURE-01.md`; PASS report: `SEGMENTATION-03-INQUIRY-REPEAT-GUARD-GATE-01.md`. This validates repeat suppression only, not question usefulness or semantic learning.

### Next experiment frozen

- Design: `SEGMENTATION-03-DISCRIMINATING-INQUIRY-DESIGN-01.md` (commit `da66049a920503ad70652d3fb3ebf8e6811aa5c0`). Compare no inquiry, the existing candidate-local binary question, and a contrastive question over explicitly registered alternative segmentations. The new strategy must ground every alternative in local candidate evidence, abstain if alternatives are incomplete, and preserve UNSURE/conflict. Use validation only; final-heldout remains sealed. Do not change the existing candidate proposer or evidence lifecycle for this experiment.


## SEGMENTATION-03 contrastive inquiry protocol — gate 01 passed

- Added `nca/segmentation03_contrastive_inquiry.py`, focused tests, and a controlled runner. Contrastive alternatives must be made only from registered candidate occurrences, bind evidence IDs to exact spans, tile the queried region without gaps/overlap, and collectively account for every registered candidate occurrence in that region. If coverage cannot be established, the protocol rejects the inquiry rather than inventing a segmentation.
- Responses select a listed alternative, `NONE_OF_THE_ABOVE`, or `UNSURE`; resulting judgments are appended occurrence-by-occurrence through the existing hash-chained revision journal. Contradictions remain CONFLICT, and feedback does not transfer to other contexts.
- Push CI [47505695137](https://github.com/xinghunbuxiu/nca/actions/runs/47505695137), job `145629339847`, and PR CI [47505698723](https://github.com/xinghunbuxiu/nca/actions/runs/47505698723), job `145629351696`, both passed 126/126 tests; all 17 experiment steps succeeded. Report: `SEGMENTATION-03-CONTRASTIVE-INQUIRY-GATE-01.md`.
- First failed CI [47505525296](https://github.com/xinghunbuxiu/nca/actions/runs/47505525296) remains archived in `SEGMENTATION-03-CONTRASTIVE-INQUIRY-CI-FAILURE-01.md`; it exposed a mismatched test expectation (the implementation correctly rejected an unregistered span first). The test was corrected without weakening validation.
- Controlled runner: two alternatives, three grounded spans; UNKNOWN before response; SUPPORTED_LOCAL after one controlled synthetic selection; 1 candidate supported and 2 rejected; inquiry digest bound and checkpoint replay identical. The teacher answer was synthetic. This does not prove S2 is better than S1: a contrastive answer carries more information than a binary answer, so interaction counts are not information-equivalent. Natural question quality and autonomous learning remain NOT TESTED. Final-heldout remains sealed.

### Next research step

Build a separate validation fixture with complete and incomplete candidate inventories. Compare S0 no inquiry, S1 binary candidate-local inquiry, and S2 contrastive inquiry using information-aware metrics; S2 must abstain when its alternatives cannot be grounded or when the candidate inventory cannot form valid complete segmentations. Do not unseal final-heldout.


## SEGMENTATION-03 information-aware inquiry metrics — implemented, CI pending

- Added `nca/segmentation03_inquiry_metrics.py`, tests, and a synthetic sanity runner. Metrics separate prior/posterior entropy and uncertainty reduction (bits) from minimum answer capacity (`log2(option_count)), accuracy, coverage, selective accuracy, abstention, false certainty, and inquiry count.
- The sanity fixture demonstrates why answer capacity must not be confused with information gained: two-option and four-option interfaces have capacities of 1 and 2 bits respectively, while the same synthetic posterior change reduces uncertainty by 1 bit in both cases. This is bookkeeping only, not a real S0/S1/S2 comparison or teacher workload measurement.
- Exact-HEAD Push run [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011), triggered by `97d2e02e436b94afdef4d4e4be28b8c642f720b6`, was queued when this note was written. CI must be inspected before marking this gate passed.
- Report: `SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`. Final-heldout remains sealed.


### Information-aware inquiry metric gate — verified

- Push [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011), job `145638018961`: SUCCESS, **131/131 tests passed**. PR [47508464005](https://github.com/xinghunbuxiu/nca/actions/runs/47508464005), job `145638028168`: SUCCESS. All 18 experiment steps completed.
- The five new focused metric tests passed. The synthetic sanity run confirmed answer capacity (S1-style 1 bit, S2-style 2 bits) is reported separately from the same 1-bit posterior uncertainty reduction.
- This gate validates metric implementation only; no real S0/S1/S2 performance result or autonomous learning result. Report: `SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`.


## SEGMENTATION-04 validation fixture — initial gate passed; fixture correction rerun pending

- Added five validation-only synthetic cases: multiple acceptable segmentations, same surface with context-dependent boundaries, a unique segmentation, and an incomplete candidate inventory. Public payload includes only opaque IDs, raw text, candidate occurrences, and evidence IDs; hidden labels are absent.
- Initial fixture gate [47511777989](https://github.com/xinghunbuxiu/nca/actions/runs/47511777989): SUCCESS, 137/137 tests. Added separate evaluator worker and inherited gold pipe; isolated-process gate [47511894219](https://github.com/xinghunbuxiu/nca/actions/runs/47511894219): SUCCESS, 138/138 tests. Only aggregate metrics return; this is process separation, not an OS sandbox.
- Review then found the initial incomplete-inventory case accidentally included a full-span candidate, invalidating its intended gap. This design defect is preserved in `SEGMENTATION-04-FIXTURE-REVIEW-CORRECTION-01.md`; the full-span candidate was removed and a test now asserts character index 2 is uncovered.
- Corrected exact-HEAD rerun [47511965900](https://github.com/xinghunbuxiu/nca/actions/runs/47511965900), job `145649078829`: SUCCESS, **138/138 tests**, all 19 workflow steps passed. The corrected case now has no candidate covering character index 2; the evaluator confirms correct abstention on the incomplete inventory.
- The all-abstain baseline on the intended fixture scores 1/5 correct (0.20): it correctly abstains on the one incomplete case but also abstains on all four complete cases (coverage 0.0). No S0/S1/S2 comparison or learner result yet. Final-heldout remains sealed.
