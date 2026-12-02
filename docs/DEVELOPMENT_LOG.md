## 2026-12-01 — NCA-1.5i signed lineage declarations and adversarial source-spoofing

### Research question and decomposition
Can a publisher cryptographically bind the ancestry fields it declares, so that deleting or changing a parent edge after signing becomes detectable? What can still be forged by a publisher that signs a false OBSERVATION declaration with its own registered key?

Decompose into: (1) bind evidence_id/source_id/claim_id/kind/parent_ids into one signed payload; (2) verify key identity and signature before trusting the declaration; (3) validate the reconstructed graph using NCA-1.5h rules; (4) test post-signing edge removal, malformed graph declarations, unknown/mismatched keys, and key compromise; (5) preserve the counterexample where a signer truthfully controls its key but lies about having observed the claim.

### Hypotheses and decisions
Hypothesis A: signing the complete lineage record makes post-signature parent-link deletion detectable. Hypothesis B: signatures cannot distinguish a genuine observation from a knowingly false self-declaration by the same signer.

Decision: add an isolated signed-attestation layer that reuses the maintained Ed25519 implementation and the existing lineage validator. Do not invent cryptography, do not interpret signature validity as truth, and do not integrate with FactMemory. Each record is independently signed in this experiment; it is not a replay-protected source event log.

### Implementation
- Added nca/signed_lineage.py with NCA_LINEAGE_V1 payloads, sign_lineage_record(), and verify_signed_lineage().
- Signed payload binds evidence_id, source_id, claim_id, kind, and all parent_ids.
- Verification checks the existing public-key/source binding and signature, validates payload field types/schema, reconstructs EvidenceRecord objects, then calls validate_lineage().
- Reports keep observations_proven=False and independence_proven=False, including for a valid self-signed OBSERVATION declaration.
- Added tests/test_signed_lineage.py and tests/test_signed_lineage_evaluation.py.
- Added experiments/evaluate_signed_lineage.py, bilingual protocol docs docs/NCA_15I_SIGNED_LINEAGE.md and docs/NCA_15I_SIGNED_LINEAGE.zh-CN.md.
- Added the evaluator and artifact upload to .github/workflows/ci.yml; added README links and command.
- PR #7: https://github.com/xinghunbuxiu/nca/pull/7; branch research/nca-1-5i-signed-lineage-attestations; based on PR #6 head 54d5e5659f015d433a912fedf7d6e4c1964f10e2.

### Experiment and evidence
- GitHub Actions Run #138 succeeded on implementation HEAD 299c5d21bf484066f49924ca4f05e3841e180d5f: https://github.com/xinghunbuxiu/nca/actions/runs/46643136692.
- Full unit suite: 166 tests passed.
- Existing benchmark, robustness, parser, context, provenance, signature, and lineage evaluator steps all passed.
- NCA-1.5i evaluator outcomes:
  - Valid signed copy chain: VALID_DECLARATIONS; all 3 records reconstructed and parent edge retained.
  - Removing a parent link after signing: UNTRUSTED_ATTESTATION; the changed payload failed digest/signature verification (INVALID_PAYLOAD).
  - A source signing its own OBSERVATION declaration: VALID_DECLARATIONS, but observations_proven=false and independence_proven=false.
- Artifact nca-1-5i-signed-lineage-results: ID 15486770644, attached to Run #138.
- These are deterministic mechanism checks, not evidence of real-world observation truth or independence.

### Failure and correction
- First PR workflow Run #136 failed in the unit-test stage with 2 test failures, not a production-code failure:
  1. The test helper used registry-or-default logic, so an intentionally empty key registry was replaced by the default trusted registry. Corrected to distinguish None from an empty mapping.
  2. The compromised-key fixture expected VALID_PRE_COMPROMISE even though the test evidence was issued after the declared compromise date. Corrected the expectation to KEY_COMPROMISED, consistent with the existing NCA-1.5g key lifecycle semantics.
- During the correction pass, added explicit string-type validation for signed identity/kind fields and regression tests for malformed field types and signed source/signer mismatch.
- Run #138 then passed all 166 tests and every CI experiment/artifact step. The original failure remains part of the research history; it is not erased.

### Limitations
- A signer can still create a new signed OBSERVATION record while concealing that it copied another source. Cryptography authenticates the declaration, not the physical act of observation.
- Public-key registry identity binding is trusted input; no identity enrollment/real-world verification is implemented.
- Independent attestations are not replay-protected event logs; no per-source sequence or external checkpoint is attached to these declarations.
- No trusted timestamp, independent witness, transparency log, semantic paraphrase/translation matching, or FactMemory integration.
- Small deterministic adversarial tests do not establish real-world fraud-detection rates.

### Learning-story seed
A library signs a card saying “I copied this from Library A.” If someone erases the parent name after signing, the seal no longer matches. But a dishonest library can make a new card saying “I saw this myself” and sign that too. The signature identifies who signed the statement, not whether the librarian really observed the event.

Animation: (1) signed copy card with parent link; (2) erase parent link and show signature failure; (3) create a self-observation card and sign it; (4) verifier accepts the signature but keeps an “observation unproven” warning. Ask: “If the signature is real, does that make the statement true?” The seal is an analogy, not the actual cryptographic mechanism.

### Next question
NCA-1.5j should test whether an independent witness or trusted collection process can attest to the observation event itself, and how witness identity, event time, replay prevention, and external transparency-log checkpoints interact. Keep claim semantics and source independence as separate problems; do not add semantic similarity as a proof mechanism.
 
---

## 2026-12-01 — NCA-1.5d 利用明确上下文消解名词性系词

### 问题与拆解
NCA-1.5c 发现“X是Y”仅凭表层形式无法可靠区分类别归属、身份和角色。NCA-1.5d 进一步拆分为三种证据通道：实体类型证据、显式身份/别名链接、精确角色框架；同时测试无证据时的暂缓判断，以及多个关系候选同时出现时的冲突处理。

### 假设与决策
假设：若提供结构化且来源可追溯的上下文证据，确定性主脑逻辑可以把一部分名词性系词解析为 IS_A、IDENTITY 或角色关系；但证据缺失或冲突时必须保持 NEEDS_CONTEXT / CONFLICT。
决定：新增独立模块 nca/context_resolution.py；不改动 nca/facts.py，不把解析结果写入 FactMemory。上下文是实验输入，不宣称系统能够从自然语言自动抽取这些上下文。

### 实现
- 新增 EntityTypeEvidence、IdentityEvidence、RoleEvidence、Resolution。
- IS_A 需要主语类型为 ENTITY/INSTANCE 且谓语类型为 CLASS。
- IDENTITY 需要明确身份/别名链接。
- 角色关系需要 subject、predicate 完全匹配的显式角色框架，并提供 relation 和 object。
- 没有候选关系返回 NEEDS_CONTEXT；多个不同关系候选返回 CONFLICT；所有结果保留来源标识。
- 新增14条项目原创语料：6 train、8 held-out test，覆盖类别、身份、角色、证据缺失和冲突。
- 新增 evaluator、单元测试、语料测试、中英文研究文档、结果JSON、README入口和CI步骤。
- PR #2：https://github.com/xinghunbuxiu/nca/pull/2；分支 research/nca-1-5d-context-resolution。

### 实验与证据
- 无上下文基线：将所有名词系词统一暂缓判断，与gold状态一致3/14，准确率21.43%（train 1/6，test 2/8）。
- 上下文候选：14/14匹配预设gold状态和关系，准确率100%；train 6/6，held-out test 8/8。
- 缺失/不完整证据返回 NEEDS_CONTEXT；多关系候选返回 CONFLICT；来源标识保留。
- GitHub Actions Run #85：https://github.com/xinghunbuxiu/nca/actions/runs/46628776975，完整成功；标准库测试、学习基准、鲁棒性实验、中文事实/意图评价、NCA-1.5c和NCA-1.5d评价全部通过。验证HEAD 82adfbb4117cef289ab0c32c2f0cb212b23ec9e0。

### 失败、修正与未解决问题
- 本阶段没有把所有名词系词都强行分类；无上下文样本保留 NEEDS_CONTEXT，冲突样本保留 CONFLICT。
- 21.43%的无上下文基线准确率低，是因为它对明确提供上下文的样本也全部弃权；这不是错误分类率与现实任务性能的全面比较。
- 14/14是对人工提供证据的规则执行一致率，不是系统自动理解或发现关系的准确率。

### 局限
实体类型、身份链接、角色框架由数据集直接提供；系统没有从原始中文句子抽取它们，也没有校验证据真实性、权威性、时效性或适用范围。语料小且按机制设计，尚未覆盖复杂改写、同名实体、过期知识、多候选类别、角色冲突和来源可靠性。事实记忆集成继续暂缓。

### 儿童学习故事素材
孩子当“关系裁判”：看到“苹果是水果”，先查苹果是否标为具体事物、水果是否标为类别；看到“晨星是金星”，需要一张可靠的别名/同一实体证明；看到“北京是中国的首都”，需要一张明确的角色关系卡。没有卡片就说“我还不知道”；两张卡片互相打架就举起“冲突”牌。互动问题：如果证据卡片写错了，裁判能只靠卡片判断真相吗？不能，这正是实验还没解决的来源验证问题。卡片是教学类比，不是程序内部真实结构。

### 下一步
NCA-1.5e：做对抗与分布偏移测试，新增独立语料，覆盖不同改写、不完整/过期证据、多个候选类别、表面相似但无关实体、互相矛盾角色框架和来源可靠性；重点测量错误解析率、弃权率、冲突识别和证据溯源。事实写入保持不变。

---

## 2026-12-01 — NCA-1.5c 系词边界与上下文需求实验

### 问题与拆解
NCA-1.5b 的保守门控拒绝了裸名词系词句，但没有完整处理否定形式和带“的”的名词谓语。例如“苹果不是蔬菜”可能绕过裸系词歧义门控；“北京是中国的首都”因谓语中包含“的”而可能被当作普通“是”事实。拆为：属性形态、类别归属、身份/角色、否定名词系词、显式关系短语重叠；比较现有解析器与独立候选策略；冻结新语料并做 held-out 测试。

### 假设与决策
假设A：现有意图门控可能对正向裸名词系词较保守，但在否定系词和含“的”的名词谓语上存在漏网。假设B：将表层模式拆为属性候选、需要上下文的名词系词、显式关系委派，可以减少错误接收。
决定：候选策略单独放在 nca/copula.py，不集成到事实记忆；属性判断只叫 PROPERTY_CANDIDATE，不能据此宣称语义识别或事实为真；名词系词返回 NEEDS_CONTEXT，不凭空决定 IS_A 或 IDENTITY。

### 实现
- 新增 nca/copula.py：PROPERTY_CANDIDATE、NOMINAL_NEEDS_CONTEXT、NEGATED_NOMINAL_NEEDS_CONTEXT、EXPLICIT_RELATION、NOT_APPLICABLE。
- 新增 24 条原创对照语料 data/nca_1_5c_copula_corpus.jsonl，train/test 各12条，未复用 NCA-1.5a/1.5b held-out 句子。
- 新增 experiments/evaluate_copula_boundaries.py，对比现有 parse_sentence 与候选表层策略。
- 新增 tests/test_copula.py、tests/test_copula_corpus.py。
- 新增中英文协议 docs/NCA_15C_COPULA.md、docs/NCA_15C_COPULA.zh-CN.md，结果文件 experiments/results/nca_1_5c_copula.json。
- CI 增加独立评价步骤；README 增加双语文档和运行命令。
- PR #1：https://github.com/xinghunbuxiu/nca/pull/1；分支 research/nca-1-5c-copula-boundaries；PR HEAD 2c8236d2f7e4bcb617cb306fc8e1e99b63e9604a。

### 实验与证据
- 语料24条：属性6、类别归属6（含否定1）、身份/角色6、显式关系6；train 12、held-out test 12。
- 现有解析器基线22/24正确，准确率0.9167；train 12/12，test 10/12。
- 两个 held-out 错误接收：
  1. “苹果不是蔬菜。”现有负向“是”模板将其写为事实，未要求关系上下文。
  2. “北京是中国的首都。”裸系词门控因谓语中出现“的”未触发，泛化“是”模板接收了名词性角色判断。
- 候选表层策略24/24匹配预先定义动作，准确率1.0；train 12/12，test 12/12。它把名词性肯定/否定系词标为 NEEDS_CONTEXT，把句末“的”谓词标为属性候选，并把显式关系交给既有关系解析器。
- GitHub Actions Run #79：https://github.com/xinghunbuxiu/nca/actions/runs/46627987529，completed/success；标准测试、NCA-1.3 benchmark、NCA-1.4 robustness、NCA-1.5a/1.5b评价和新增 NCA-1.5c 评价全部通过。
- 文档、handoff 和结果证据补齐后的最新 PR HEAD `c97b922cf6c2926760830e1f9ce52f9807034b69` 又由 Actions Run #82 完整验证成功：https://github.com/xinghunbuxiu/nca/actions/runs/46628154164。

### 失败、修正与未解决问题
- 本次不是修补现有 parser，而是先保留两个现有误接收作为对照证据，避免通过修改解析器消除基线错误、污染比较。
- “句末的”只是一种属性形态启发式；不能证明谓词一定是形容词，也不能证明陈述真实。
- “苹果是水果”和“晨星是金星”都可能是名词谓语，但前者表达类别归属，后者表达同一性。仅凭当前句型无法可靠区分。
- “北京是中国的首都”更像角色/关系表达，仍需要关系语义或上下文，不应硬编码所有名词性“是”句为同一关系。
- 24条小型原创语料与候选规则匹配，1.0只是该集合上的动作标签一致率，不是统计泛化保证。

### 局限
候选策略尚未进入事实写入路径；没有利用实体类型、上下文、外部证据或语义知识；没有验证事实真伪、开放式中文理解或推理。train/test 都很小，后续必须扩展不同句式和反例，且不可把当前规则当作通用中文语法。

### 儿童学习故事素材
孩子当“句子侦探”：看到“水是透明的”，可以先把它放进“属性描述候选”；看到“苹果是水果”或“晨星是金星”，先问“这是类别，还是两个名字指向同一个东西？”；看到“苹果不是蔬菜”，也不能因为多了一个“不”就忘记检查关系。动画展示两张外表相似的卡片，提醒孩子“句型像，不代表意思一定一样”。互动问题：如果只看到“X是Y”，我们还缺什么线索才能知道它们是什么关系？这些卡片是教学类比，不是程序内部真实结构。

### 下一步
NCA-1.5d：使用新的独立语料，研究上下文中的实体类型证据能否区分类别归属、身份和角色关系；无上下文或证据冲突时必须保留 NEEDS_CONTEXT/UNKNOWN。事实记忆集成继续暂缓。

---

## 2026-12-01 — NCA-1.5b 中文表达意图门控与修正

### 问题与拆解
NCA-1.5a 显示有限正则会把疑问句、转述句当成事实。下一步拆为：独立识别句子表达框架；在事实模板前做保守门控；对裸名词系词句返回 AMBIGUOUS；新建未复用旧 test 样本的语料；单独测量准确抽取、拒绝和歧义。

### 假设与决策
假设：有限的句首/疑问标记可以拦截部分明显非陈述句，但可能误伤合法关系词，也可能漏掉改写表达。决定先用显式规则做可解释的前置门控，不引入大模型，不把分类结果称为理解。对裸“X是Y”采取保守歧义策略；对“X是红色的”这类描述仍未解决。

### 实现
- 新增 `nca/intent.py`：QUESTION、REPORTED、CONDITIONAL、UNCERTAIN、AMBIGUOUS、DECLARATIVE。
- 修改 `nca/facts.py::parse_sentence`：先执行意图门控；非陈述返回 UNSUPPORTED，裸系词歧义返回 AMBIGUOUS，不生成 Fact。
- 新增 16 条独立原创语料 `data/nca_1_5b_intent_corpus.jsonl`（6 train、10 held-out test）。
- 新增 `experiments/evaluate_chinese_intent.py`、`tests/test_intent.py`、`tests/test_chinese_intent.py`。
- 新增中英文研究文档，并把意图评价纳入 CI。
- 实现提交：`37809ae`；历史基线测试修正：`ce7d2ef`；首都关系误拒绝修正：`dab0854`；补充回归测试：`9a4f99e`。

### 实验、证据与实测结果
- Actions Run #77：`9a4f99e1aacb90a5ece36da7def54d4d513f8eb7`，成功。标准测试、NCA-1.3 benchmark、NCA-1.4 sweep、NCA-1.5a 语料评价和 NCA-1.5b 意图评价全部通过。
- 新 NCA-1.5b 语料：16 条，4 条明确事实均精确抽取；precision=1.0、recall=1.0；10/10 不支持句拒绝；2/2 裸系词歧义拒绝。test 10 条中 2 条事实正确抽取，6 条不支持句拒绝，2 条歧义句拒绝。
- 这些数字只反映小型人工编写机制语料，不代表中文总体能力。
- 新门控重新测量 NCA-1.5a：accepted=13、exact=12、precision=0.9231、recall=1.0、不支持句拒绝率=1.0、歧义拒绝率=0.75。唯一歧义误接收是“苹果是红色的。”；没有剩余不支持句误接收。

### 失败与修正
- Actions Run #74 失败：旧 NCA-1.5a 测试硬性要求原始错误接收继续存在。修正为只验证语料完整性、统计总数和指标边界，历史 baseline JSON 保持不变。
- 首轮门控误把“法国的首都是巴黎”中的“首都是”当成裸“是”系词，导致应解析事实漏抽。增加显式关系保护并加入回归测试；Run #77 验证通过。
- “苹果是红色的”仍被接收，说明当前裸名词系词规则不能解决形容词描述句的语义歧义。不能用规则把所有“是”句一概拒绝，否则会继续伤害合法陈述。

### 局限
规则依赖有限词表和句首前缀；嵌套转述、引号、反问、复杂条件、同义改写都可能漏掉。16 条语料过小且与机制规则高度贴合。意图识别不是通用中文理解，也不判断事实真假。

### 儿童学习故事素材
孩子当“小图书管理员”：先判断句子是在问问题、转述别人的话、提出条件，还是直接陈述。遇到“苹果是水果”时先放进“需要更多线索”的盒子。动画也要展示第一次误把“首都是”当成“是”的失败，以及如何修正规则。互动问题：一句话里出现“是”，它一定在表达同一种关系吗？纸盒只是教学类比，不是程序内部的真实结构。

### 下一步
NCA-1.5c：专门建立合法系词陈述、属性描述、类别归属、同一性、关系词重叠的对照语料；重点衡量 false rejection 与 ambiguity calibration。之后再推进实体规范化，推理评价仍与解析评价分离。

---

## 2026-12-01 — NCA-1.5a 中文事实语料与解析器基线（CI成功）

### 问题与拆解
从 NCA-0.7 的有限句式解析器开始，先回答“句子能否被正确转成事实”，暂不把推理能力混入同一指标。拆为：建立人工标准语料、明确 provenance 与 train/test、定义解析/拒绝/歧义标签、编写只读评价器、加入 CI 和中英文协议。

### 假设与决策
假设一：当前有限模板能正确抽取部分明确陈述。假设二：通用“是”及较宽松的正则可能错误接收歧义句或嵌套/转述句。决定先冻结小型诊断集，不修改解析器以追求分数；把 UNSUPPORTED 与 AMBIGUOUS 分开统计。样本由项目原创，不复制第三方材料。

### 实现
- `data/nca_1_5a_corpus.jsonl`：20 条样本，12 PARSED、4 UNSUPPORTED、4 AMBIGUOUS，固定 train/test。
- `experiments/evaluate_chinese_corpus.py`：精确匹配、precision/recall、不支持句拒绝率、歧义句拒绝率、分 split 统计。
- `tests/test_chinese_corpus.py`：语料结构、唯一 ID、歧义和不安全接收可见性。
- `docs/NCA_15A_CORPUS.md`、`docs/NCA_15A_CORPUS.zh-CN.md`：中英文协议。
- CI 增加独立的中文语料评价命令；README 和 CURRENT_STATE 增加入口。
- 语料实现提交：`e2114f37c9b92598c30e8feffed26856b1894863`；后续文档/CI/交接提交以 main 历史为准。

### 实验与证据
执行命令：`python -m experiments.evaluate_chinese_corpus`。GitHub Actions run #71（commit `6c0bd8808d7df1bf72f1d9102086b99a0d56202d`）成功，包含标准测试、NCA-1.3 benchmark、NCA-1.4 sweep 和中文语料评价。评价器只调用现有 `parse_sentence`，不训练、不更新规则、不触碰事实记忆。

### 实测结果与失败分析
- 语料 20 条；解析器接收 16 条；完全匹配 12 条。
- extraction precision = 0.75；recall = 1.00。
- 不支持句拒绝率 = 0.50（4 条中拒绝 2 条）；歧义句拒绝率 = 0.50（4 条中拒绝 2 条）。
- train 14 条：10 exact、2 ambiguous accept；test 6 条：2 exact、2 unsafe accept。
- 两条 test 错误接收：“有人说巴黎位于法国。”被误切成 subject=“有人说巴黎”；“猫为什么需要水？”被误判为肯定的 REQUIRES 陈述。
- 两条歧义接收：“苹果是水果。”、“苹果是红色的。”均被通用“是”模板接收。
- 结果 JSON 保存在 `experiments/results/nca_1_5a_parser_baseline.json`。

### 失败风险与修正原则
预期最重要的失败类别是：转述句中嵌套出现“位于/需要”可能被错误抽取；“为什么……”问句可能被宽松模板误接收；“苹果是水果/红色”这类“是”句有类别/描述歧义。保留错误，先分析原因，不通过改标、删样本或查看 test 后调参掩盖。

### 局限
语料只有 20 条，项目原创且覆盖面很窄，不能代表真实中文分布、方言或领域迁移。当前实体规范化只是表面清理，没有别名、指代、分词或实体链接。事实抽取评价也不能证明事实真实性或推理能力。

### 儿童学习故事素材
把每句话做成一张卡片：圈出“谁”、框出“关系”、划出“对象”，再给卡片贴上“清楚 / 不支持 / 有歧义”标签。动画必须保留系统误接收的句子，让孩子看到“机器也会读错”。互动问题：一句话里出现“需要”两个字，就一定是在陈述一个确定事实吗？类比只用于教学，不表示主脑内部真的使用纸卡。

### 下一步
先检查 CI 的逐条结果和错误接收；再设计独立的实体规范化实验。推理能力另用人工标准事实直接喂给推理引擎，以 held-out 组合问题单独测量。

---

## 2026-12-01 — 补充 NCA-1.4 中文研究文档

- 用户提出补充中文文档；为 NCA-1.4 新增完整中文版本 `docs/NCA_14_ROBUSTNESS.zh-CN.md`，覆盖研究问题、版本对照、种子/噪声设计、运行方式、指标定义、实测结果、两组覆盖率回归、结论边界、儿童教学素材和 NCA-1.5 下一步。
- 中文版与英文版及已保存的 25 场景 JSON 结果保持一致；没有改变实验参数或代码。
- README 增加中英文文档入口，CURRENT_STATE 增加中文文档路径。
- 中文文档提交：`ad98cca666aa2cc22b16c926b9dfd416596d686d`；README 与状态文件后续提交见 Git 历史。
- 本次属于文档补全，不改变 NCA 算法，也不把既有合成实验结论扩大解释。
- 教学素材沿用“三组卡片分类队”的真实实验类比，明确说明类比不代表系统内部真实机制。

---

## 2026-12-01 — NCA-1.4 multi-seed/noise robustness

### Research question and decomposition
Does the NCA-1.2 result survive changes in deterministic random seeds and nuisance-feature noise, or was the NCA-1.3 result tied to one train/test pair? The work decomposed into (1) parameterize the existing generator without changing its default, (2) use paired distinct train/test seeds, (3) sweep multiple noise probabilities, (4) compare all three learners on identical partitions, (5) preserve per-scenario and aggregate outputs, and (6) run the full sweep in CI.

### Hypotheses and decision
Hypothesis A: the conjunction learners' accuracy and coverage advantage is stable across seeds/noise. Hypothesis B: it is distribution-specific and some scenarios regress. For NCA-1.2, test whether pruning consistently retains NCA-1.1 held-out behavior with fewer rules. We selected a deterministic 5 × 5 sweep and explicitly did not encode a requirement that the new learners win. Regressions are reported rather than tuned away.

### Implementation
- Parameterized `experiments/compare_learners.py::make_partition` with `noise_probability`, retaining the NCA-1.3 default of 0.35.
- Added `experiments/robustness_sweep.py`: five train seeds (2101–2105), five distinct test seeds (3101–3105), and noise levels 0.0/0.2/0.35/0.5/0.7; 25 scenarios total.
- Added `tests/test_robustness_sweep.py` for deterministic generation, input validation, seed pairing, complete scenario reporting, and model comparisons.
- Added protocol/results: `docs/NCA_14_ROBUSTNESS.md`.
- Added exact CI JSON output: `experiments/results/nca_1_4_robustness.json`.
- CI runs the standard test suite, NCA-1.3 benchmark, and NCA-1.4 sweep. README links the new protocol and command.
- Implementation and test commits: `7bb02b4`, `be935d2`, `fbfcfa7`; docs and CI: `fd20d74`, `fe43778`; README: `237903e`; preserved results: `2e6dc20`.

### Experiment and evidence
Each scenario has 90 training and 60 held-out rows (30/20 per class). Train/test seeds are distinct and entity IDs are checked disjoint. Each model receives the same training rows; test rows are used only by evaluation. Shared thresholds are min_support=4, min_precision=0.8, max conjunction size=2. No foundation model or external API is used.

GitHub Actions run #58 on commit `237903e7dad968d2245601d42fcc59b326bdd19f` completed successfully, including the standard tests, NCA-1.3 benchmark, and NCA-1.4 sweep. Exact sweep JSON was retrieved from the successful job log and committed as `experiments/results/nca_1_4_robustness.json`.

Observed across 25 scenarios:
- NCA-0.9 mean accuracy 0.6667; NCA-1.1 and NCA-1.2 mean accuracy 0.9347 (population SD 0.0750).
- NCA-0.9 mean coverage 0.6967; NCA-1.1 and NCA-1.2 mean coverage 0.9347 (population SD 0.0750).
- NCA-1.1 and NCA-1.2 accuracy exceeded NCA-0.9 in 25/25 scenarios.
- Coverage exceeded NCA-0.9 in 23/25 scenarios, not 25/25.
- NCA-1.2 matched NCA-1.1 coverage and accuracy in 25/25 scenarios.
- NCA-1.2 rule count was no greater in 25/25 scenarios; mean rule count 3.92 versus 13.12 (about 70.1% fewer).
- Mean selective accuracy was 1.0 for both combination learners; NCA-0.9 mean selective accuracy was 0.9622.

### Failures and correction / honest regressions
Two scenarios (train 2101/test 3101 at noise 0.35 and 0.5) had lower coverage for both combination learners than NCA-0.9, while their accuracy was higher. At noise 0.35, coverage was 0.75 versus 0.8667 and accuracy 0.75 versus 0.6667. At noise 0.5, coverage was 0.80 versus 0.8167 and accuracy 0.80 versus 0.6667. The combination learners abstained more and made fewer wrong predictions. These are retained as trade-offs; thresholds/data were not changed to hide them.

### Interpretation and limitations
The evidence supports stability within this one synthetic generator family, not broad generalization. Nuisance features are independent additions. We have not tested unrelated tasks, natural-language feature extraction, missing core signals, adversarial corruption, causal reasoning, or real-world distribution shift. Five seed pairs are not a statistical guarantee. Runtime differences are small and runner-dependent; no energy or memory measurement was made. NCA-1.2's lower rule count demonstrates pruning on this task, not general cognitive efficiency.

### Learning-story seed
Three teams sort the same picture cards. Change the shuffle and add distracting stickers in five strengths. Keep every round's result visible. Two rounds show a useful lesson: the combination team gets more answers right but leaves more cards unsorted. Animation should show the score for each seed/noise round, then compare rule piles. Ask: is a team reliable if it is more accurate but sometimes refuses to answer?

### Next question
Do not yet claim robust general intelligence. The next experiment should test whether the feature vocabulary itself can be learned from structured natural-language facts, beginning with a tightly scoped Chinese entity/relation corpus, explicit parser error analysis, and held-out compositional queries. Continue separating text parsing errors from inference errors; retain UNKNOWN and evidence provenance.
 
---

# NCA Development Log

## 2026-12-01 — NCA-1.3 controlled comparison

### Research question
On identical fixed training and held-out partitions, do conjunction learners improve coverage and accuracy over single-feature induction? Does NCA-1.2 remove redundant rules without reducing measured held-out performance relative to NCA-1.1?

### Decomposition
- Build deterministic, disjoint train/test partitions with separate seeds.
- Construct a target class requiring signal_a AND signal_b; make either signal alone ambiguous.
- Add a simple negative-class marker and eight independent nuisance features at a fixed probability.
- Fit NCA-0.9, NCA-1.1, and NCA-1.2 with identical support/precision thresholds and the same training rows.
- Evaluate all three on the same held-out rows; never pass test rows to fit.
- Report coverage, all-example accuracy, selective accuracy, rule count, maximum rule length, candidate search size, and fit time.
- Execute the benchmark in CI, not only its unit tests.

### Hypotheses and decisions
The conjunction learners should recover a target concept that the single-feature learner cannot fully cover. NCA-1.2 should prune qualifying supersets that add no new same-label coverage while retaining the same predictions as NCA-1.1 on this distribution. We chose a deterministic synthetic benchmark first because it isolates the mechanism and is reproducible without external packages or pretrained models. A single seed pair is not enough for a general superiority claim.

### Implementation evidence
- Benchmark: experiments/compare_learners.py — commit 34913ded602ba8f77705cd616b5d5fbfa7e75bcc; candidate-count reporting correction commit 22119bf9a74e9d47c4f142dabc05ddbc546c5100
- Tests: tests/test_benchmark.py — commit 03de0cb4e4d75409d6079cf37098d3cbe67c6f94
- Protocol: docs/NCA_13_BENCHMARK.md — commit dbf9199469fe07e7866f90d9c47396e12081c59d
- CI now runs both the standard-library test suite and the benchmark command: .github/workflows/ci.yml — commit 0d5559ae46edf72e2b5a8e6fc75bd29082369b13
- README entry point: commit 60029455177d6aeb75b90316d3cfa7d860dc84c2
- Latest main HEAD at this entry: 60029455177d6aeb75b90316d3cfa7d860dc84c2
- GitHub Actions run #50: https://github.com/xinghunbuxiu/nca/actions/runs/46597421198 — success. Its job confirms both “Run standard-library tests” and “Run controlled learner benchmark” completed successfully.

### Experiment specification
- Train: 90 rows, 30 per group, seed 1301.
- Held-out test: 60 rows, 20 per group, seed 1302.
- Target rows contain signal_a + signal_b.
- Negative-A rows contain signal_a + negative_marker.
- Negative-B rows contain signal_b + negative_marker.
- Eight nuisance features are independently sampled at probability 0.35.
- Shared thresholds: minimum support 4, minimum precision 0.8; max conjunction length 2 for NCA-1.1 and NCA-1.2.
- Train and test entity IDs are disjoint; test rows are not passed to fit.
- The benchmark prints a JSON report including per-model metrics and environment-dependent fit time. CI success verifies the benchmark ran and its assertions passed. Exact metric values and timing have not yet been transcribed into a committed results table; do not invent or infer them from the assertions.

### Evidence versus interpretation
Observed: CI completed successfully, including the comparative benchmark command. Unit tests assert that NCA-1.1 and NCA-1.2 have higher coverage and accuracy than NCA-0.9 on this constructed distribution, and that NCA-1.2 preserves NCA-1.1 coverage/accuracy while using no more rules. The workflow also executes the JSON-reporting benchmark script.

Interpretation: this confirms the implementation can recover the deliberately embedded conjunction under the chosen nuisance-feature setting. It does not show broad superiority or generalization beyond this one synthetic distribution. Runtime is runner-specific and must not be compared across unrelated environments.

### Failure and correction
An initial draft counted only accepted rules as NCA-0.9's search size. That was not comparable to candidate enumeration. It was corrected to report the training vocabulary size for NCA-0.9, while NCA-1.1 and NCA-1.2 report the number of possible combinations enumerated up to length two. The distinction is documented: these are different search-space sizes, not identical units of computational work.

### Limitations
- One fixed train/test seed pair and one synthetic distribution only.
- Nuisance variation is independent binary feature noise; no adversarial noise, class imbalance, or distribution shift.
- No repeated-seed confidence intervals or cross-validation.
- Feature and label extraction remain external.
- The benchmark does not establish Chinese language understanding, causal discovery, general intelligence, or real-world task performance.
- Runtime is printed but is machine-dependent; memory and energy are not measured.

### Learning-story seed
Three sorting teams receive identical picture cards. One team uses one clue at a time, one tries pairs of clues, and one also removes pairs that add no new information. All teams face the same unseen cards. The animation compares correctly sorted cards, cards left undecided, number of rules, and time taken.

Question for learners: Is a system better because it makes more rules, or because its rules work on new examples without unnecessary complexity?

### Next question
Run a multi-seed benchmark over several nuisance-noise probabilities, preserve each seed's result (including regressions), and summarize mean/spread before deciding whether the NCA-1.2 pruning/scoring strategy is robust.

---

## 2026-12-01 — NCA-1.2 automatic feature discovery

### Research question
Can the single NCA core automatically select useful combinations from an externally supplied feature vocabulary, keep the search bounded, and avoid redundant rules?

### Decomposition
- Enumerate candidate conjunctions only up to a configured maximum feature count.
- Reject an oversized search explicitly instead of silently truncating candidates.
- Measure support, counterexamples, precision, global training coverage, and a complexity-adjusted ranking score.
- Remove a qualifying superset when a simpler qualifying subset already predicts the same label.
- Preserve evidence entity IDs and explicit UNKNOWN/CONFLICT outcomes.
- Evaluate on separate examples without mutating the fitted model.
- Keep raw-text feature extraction and label assignment outside this milestone.

### Hypotheses and decision
A useful conjunction can survive when its individual features are too ambiguous, while a simpler qualifying rule should make a larger conjunction redundant. We chose exhaustive bounded enumeration because it is deterministic and auditable for small vocabularies. The score is precision × global training coverage minus a per-extra-feature penalty; it is a ranking heuristic, not a probability. Search overflow raises ValueError to avoid order-dependent partial search.

### Implementation evidence
- Code: nca/feature_discovery.py — commit d4ddb7c4e61b0e027dfdb15b96dabfa2e623fb3a
- Tests: tests/test_feature_discovery.py — commit 5fb0ade4342edb56b98a4af48bd0fd0aea9629e3
- Scope: docs/NCA_12_FEATURE_DISCOVERY.md — latest documentation correction commit 1d27ef3e6cde170bc83332c47aeb652cac2b8599
- The feature discovery module is part of the one NCA core, not an independent agent.
- GitHub Actions CI run #42: https://github.com/xinghunbuxiu/nca/actions/runs/46596503367 — completed successfully for commit bf023003b3a77b0496103e96d5386f5d2ab334d4. The job's standard-library test step completed successfully, including the newly added NCA-1.2 tests.

### Experiment design and current test expectations
The synthetic six-row mechanism test has three animal examples with both feature_a and feature_b, one plant example with feature_a, one with feature_b, and one with an unrelated feature. Each singleton has 75% precision for animal and fails the 0.8 threshold; the pair has support 3, precision 1.0, coverage 3/6, and score 0.48 with complexity penalty 0.02. The test expects a held-out synthetic whale with both features to be predicted as animal.

The separate three-row evaluation expects one covered correct prediction and two UNKNOWN outcomes: coverage 1/3, accuracy 1/3, selective accuracy 1.0. It also verifies that evaluation does not alter the fitted rules. Other tests cover redundant-superset pruning, conflict, unknown, candidate-budget overflow, invalid configuration, and provenance.

These are deterministic synthetic unit tests constructed to exercise the mechanism. They are not an independent representative benchmark. No runtime measurement or controlled comparison against NCA-0.9 and NCA-1.1 has yet been completed.

### Failure and correction
While documenting the score example, the first arithmetic draft stated 0.50; recalculation showed 1.0 × 0.5 − 0.02 = 0.48. The documentation was corrected before recording this entry. This illustrates why numeric examples must be checked against the implementation formula.

### Limitations
- Features and labels are still supplied externally; there is no automatic extraction from Chinese or other raw text.
- Small synthetic datasets can overfit; precision and coverage are not calibrated.
- Candidate count grows combinatorially; the explicit budget protects runtime but may reject larger vocabularies.
- No train/validation/test splitting utility, cross-validation, online adaptation, causal inference, or integration with NCA-1.0 revision is included.
- The current tests do not establish that NCA-1.2 outperforms either baseline on realistic held-out data.

### Learning-story seed
A child sorting picture cards tries clue A, then clue B, and counts the exceptions. Neither clue alone is good enough; together they may be useful. Animation: cards are mixed, clue A highlights some cards, clue B highlights another set, the pair highlights the intended group, then a new unseen card is tested. A visible search-budget meter shows that trying every possible clue combination can become too expensive.

Question for learners: What new examples would help us check whether this clue pair is really useful, rather than merely lucky on the cards we already saw?

### Next question
Build a controlled, reproducible comparison of NCA-0.9, NCA-1.1, and NCA-1.2 on identical train/test partitions with informative noise, and measure quality alongside runtime and search size.

---

Chronological research history. New session entries go at the top. Historical entries are reconstructed from the available project records and are marked as such; do not invent missing measurements or details.

## 2026-12-01 — NCA-1.1 and durable development memory

### Research question
Can the single NCA core learn useful combinations of supplied features when each feature alone is ambiguous?

### Decomposition and design
- Preserve NCA-0.9's one-feature learner as a baseline.
- Enumerate conjunctions only up to a configured maximum size.
- Require minimum support and precision.
- Return UNKNOWN when no complete rule matches and CONFLICT when matching rules disagree.
- Preserve supporting entity IDs as provenance.
- Keep feature and label extraction outside the learner and state that limitation explicitly.

### Implementation evidence
- Code: `nca/combination.py`
- Tests: `tests/test_combination.py`
- Scope: `docs/NCA_11_COMBINATION.md`
- Commit: `31215ca27bbe2ca2c81daa46888f7e8fbcca7921`
- CI: https://github.com/xinghunbuxiu/nca/actions/runs/46593509769 (success)

### Experiment and observation
Six synthetic examples were constructed: three animal examples carried both feature_a and feature_b; plant examples carried either one feature or an unrelated feature. At minimum precision 0.8 and support 2, each single feature had 75% precision and was rejected, while the pair had support 3 and precision 1.0 and was accepted. A new example with both features was classified animal; an example missing the complete pair returned UNKNOWN.

### Interpretation, failure risks, and limits
The test intentionally creates a case where conjunction helps. It verifies the algorithmic mechanism, not discovery of real semantic concepts. Small datasets can make precision unstable; exhaustive combination search grows combinatorially; features and labels are externally supplied. No causal inference or raw-language understanding is demonstrated.

### Learning-story seed
Two clue cards: either card alone is confusing, but the pair narrows the answer. Animation: mixed example cards → clue A alone → clue B alone → A+B together → a new card → explain that examples can be incomplete or misleading.

### Next question
Can the system discover and rank useful combinations automatically, control search cost, and avoid overfitting on a held-out test set?

---

## 2026-12-01 — NCA-1.0 incremental rule revision

### Research question
When new experience contradicts a previously accepted rule, can the core revise the rule without erasing the observations that led to the earlier conclusion?

### Decomposition and design
- Accept examples one at a time.
- Keep observations append-only and reject duplicate entity identifiers.
- Rebuild the simple rule set from accumulated examples.
- Compare old and new rule states and emit explicit revision events.
- Serialize observations, thresholds, schema version, and event history for later restoration.

### Implementation evidence
- Code: `nca/revision.py`
- Tests: `tests/test_revision.py`
- Scope: `docs/NCA_10_REVISION.md`
- Code SHA recorded in project history: `0492a52c98e07816012dd0bc93b9167322cf3c01`
- Test SHA recorded in project history: `5280622a203cdf5678a97944961c23d6cecad254`
- CI run: https://github.com/xinghunbuxiu/nca/actions/runs/46586871996 (success; commit `485c32c`)

### Experiment and observation
With minimum support 2 and precision 0.8, three positive examples confirm a rule at 1.0 precision. A contradictory example reduces it to 3/4 = 0.75 and revokes it. A further positive example changes it to 4/5 = 0.8 and confirms it again. The event history records the changes.

### Interpretation, failure risks, and limits
This is deterministic threshold-based revision, not autonomous truth discovery. Labels and features are still supplied externally. Snapshot/restore is JSON-compatible, but at this milestone there is no atomic file persistence, tamper protection, distributed synchronization, or schema migration. Rebuilding rules from all observations is simple but may become expensive as data grows.

### Learning-story seed
A child keeps a notebook of animal clues. A new counterexample shows that an earlier shortcut is not always right, so the child changes the rule but does not tear out the old page. Animation: first rule → surprising counterexample → rule temporarily removed → more evidence → rule reconsidered. Explain that changing one's mind when evidence changes is a strength.

### Next question
Can rules use more than one feature together when individual clues are too ambiguous?

---

## 2026-12-01 — NCA-0.9 bounded single-feature rule induction

### Research question
Can repeated labeled examples support a simple rule that applies to an unseen entity, while counterexamples and uncertainty remain visible?

### Decomposition and design
- Represent each example as an entity ID, a supplied feature set, and a supplied label.
- Enumerate one-feature-to-label candidate rules only.
- Count support and counterexamples; compute precision.
- Retain a rule only when minimum support and precision thresholds are met.
- Preserve supporting entity IDs.
- At prediction time, return UNKNOWN if no rule fires and CONFLICT if rules disagree.
- Evaluate only on a separate held-out set; do not update from evaluation examples.

### Implementation evidence
- Code: `nca/learning.py`
- Tests: `tests/test_learning.py`
- Scope: `docs/NCA_09_LEARNING.md`
- Implementation SHA recorded: `9889294d379c8dda30c75c6c2385eaf7d6dc8ea`

### Experiment and observation
Synthetic training examples used cat/dog/eagle → animal and oak/fern/moss → plant. Held-out examples included whale, cactus, and robot. The recorded test result was total=3, covered=2, correct=2, coverage=2/3, accuracy=2/3 (UNKNOWN counts incorrect), selective_accuracy=1.0.

### Interpretation, failure risks, and limits
The result shows that the learner can induce and apply simple one-feature rules in a controlled dataset. It does not show that it can extract features from text, identify natural kinds, learn multi-condition concepts, or generalize to a real-world distribution. The feature and label are supplied by the dataset. Thresholds are engineering cutoffs, not calibrated probabilities.

### Learning-story seed
A child sorts picture cards using one clue, such as “has a backbone.” Some cards fit and some do not, so the child counts both examples and exceptions before writing a rule. Animation: examples → candidate rule → counterexamples → confidence threshold → unknown new card.

### Next question
Can a rule be updated safely when new examples arrive later?

---

## 2026-12-01 — NCA-0.8 explicit compositional inference

### Research question
Can one inspectable reasoning core combine explicit facts using a small number of declared rules and show the evidence chain?

### Decomposition and design
- Introduce typed relations rather than treating every Chinese copula as class membership.
- Map only explicit sentence forms `X属于Y` and `X需要Y` to IS_A and REQUIRES.
- Define IS_A transitivity.
- Define inheritance of REQUIRES from a known superclass.
- Preserve premise facts in every derived result.
- Distinguish DIRECT, DERIVED, CONFLICT, and UNKNOWN.
- Reject unsupported open-ended questions rather than invent explanations.

### Implementation evidence
- Code: `nca/inference.py`
- Tests: `tests/test_inference.py`
- Scope: `docs/NCA_08_INFERENCE.md`
- Commit: `4b35426448edcb2d704e322b3d01622508a1530a`
- CI run: https://github.com/xinghunbuxiu/nca/actions/runs/46584182450 (success)

### Experiment and observation
Given IS_A(猫, 动物) and REQUIRES(动物, 水), the declared inheritance rule derives REQUIRES(猫, 水), preserving both premises. A generic statement such as “苹果是红色的” is not silently converted into category membership. “为什么猫需要水？” remains UNKNOWN because no causal explanation rule exists.

### Interpretation, failure risks, and limits
This is a small hand-written grammar and a pair of explicit inference rules, not open-ended reasoning. It does not resolve synonyms, pronouns, time, quantifiers, context, or causal questions. A valid proof under a rule system is only as sound as its facts and rules.

### Learning-story seed
A family tree of categories: cats belong to animals; animals need water; under the rule, cats inherit the water requirement. Animation: two fact cards → connect them with a rule arrow → show the conclusion → trace the two evidence cards. Explain that the conclusion follows from the stated rule, not from magic.

### Next question
Can the system learn a reusable rule from examples instead of requiring every rule to be hand-written?

---

## 2026-12-01 — NCA-0.7 structured Chinese fact memory

### Research question
Can a small offline program turn a narrow set of explicit Chinese statements into structured facts, preserve the original evidence, and answer a few constrained questions without inventing missing information?

### Decomposition and design
- Define a fact record with subject, relation, object, polarity, evidence sentence, and source.
- Parse a finite set of explicit sentence templates.
- Treat uncertainty language cautiously.
- Deduplicate repeated facts while preserving source evidence.
- Surface incompatible values for selected functional relations as CONFLICT.
- Support only a few fixed question templates.
- Save and restore the fact memory as versioned JSON.

### Implementation evidence
- Code: `nca/facts.py`
- Tests: `tests/test_facts.py`
- Scope: `docs/NCA_07_SCOPE.md`
- Related commits: `9adec0f...` and `322f3ac...`
- CI run #8 was recorded as successful in the project history.

### Experiment and observation
The parser supports a finite collection of forms including 出生于、发明了、位于、属于、包含、的首都是、是、不是. Queries are limited to “是什么”, “位于哪里”, and “出生于哪里”. Uncertain statements and unsupported questions are not promoted to certain answers. Contradictory values for selected functional relations are surfaced as conflicts.

### Interpretation, failure risks, and limits
This is pattern extraction, not general Chinese parsing. It does not perform word segmentation, coreference, synonym resolution, entity linking, temporal reasoning, or general question understanding. Ambiguous surface forms can be misread. Unit tests verify implementation behavior, not real-world language competence.

### Learning-story seed
A librarian writes each sentence onto a fact card: who, relation, what, and where the sentence came from. If two cards disagree, the librarian does not hide one; they put a question mark between them. Animation: sentence → fact card → source label → two conflicting cards → answer “we don't know yet.”

### Next question
Can explicit facts be combined by transparent rules while keeping the proof visible?

---

## Earlier prototype research — NCA-0 through NCA-0.6 (historical reconstruction)

These early prototypes were built before the current GitHub milestone documentation was standardized. The following is a careful summary from the available prior project record; exact source-level details and full reproducibility artifacts are not all present in the current repository history.

### NCA-0 — experience association baseline
**Question:** Can stored examples be compared with a new case to produce a simple association-based response?
**Approach:** Match simple features and compare supporting examples with counterexamples.
**What it established:** A runnable baseline for storing and comparing simple experience patterns.
**What it did not establish:** Semantic understanding, generalization beyond the represented features, or autonomous reasoning.
**Story seed:** A child compares a new animal picture with a box of earlier examples and notices similarities and differences.

### NCA-0.2 — uncertainty and competing hypotheses
**Question:** Can the system avoid committing to a guess when evidence is weak or contradictory?
**Approach:** Add support/contradiction thresholds, competing hypotheses, explicit UNKNOWN, feedback, and train/test separation.
**Recorded synthetic result:** One historical synthetic run reported accuracy 95.31% and coverage 88.89%. This was a constructed-data pipeline check only; it is not a real-world capability benchmark.
**What it did not establish:** Reliable open-domain prediction or calibrated confidence.
**Story seed:** Two detectives collect clues. If the clues are insufficient or disagree, they say “not enough evidence” instead of choosing a suspect.

### NCA-0.3 — active experiment selection
**Question:** Can the system choose which observation or experiment would best distinguish competing hypotheses?
**Approach:** A synthetic world with 20 hypotheses and an eight-round active selection loop.
**Recorded result:** The prototype produced posterior updates in that artificial setup; no independently validated causal discovery result was established.
**What it did not establish:** Real-world causal inference. Choosing informative observations is not the same as proving causation.
**Story seed:** A child has two explanations for why a toy car stopped and chooses the next test that would help tell them apart.

### NCA-0.4 — simple numerical concept clustering
**Question:** Can numerical examples be grouped into clusters with similar properties?
**Approach:** A simple numerical clustering prototype.
**Recorded synthetic result:** Cluster purity was reported as 100% on the constructed dataset.
**What it did not establish:** Human-like concept formation, semantic understanding, or robust clustering on naturally messy data.
**Story seed:** Sort colored and shaped blocks by measurable similarities, then explain that neat toy examples are easier than a mixed real-world box.

### NCA-0.5 — concept stability, composition, and persistence
**Question:** Can simple concepts remain stable across ordering changes, be combined, and survive save/restore?
**Approach:** Test concept stability, simple composition, and memory persistence.
**Recorded synthetic results:** Purity 1.0, coverage 1.0, and order stability 1.0 on the constructed data. The “composition” test at that stage was based on adjacent concept IDs and was not evidence of semantic composition.
**What it did not establish:** Robust concept identity, compositional semantics, or general memory consolidation.
**Story seed:** A child sorts the same blocks after someone shuffles the table, saves a picture of the groups, and checks whether the groups can be rebuilt later.

### NCA-0.6 — concept evolution and drift
**Question:** Can a concept representation be monitored as new examples arrive, and can the system detect when a concept may need to split or merge?
**Approach:** Add early concept evolution and drift diagnostics, with preliminary split/merge logic.
**Recorded limitation:** Drift did not trigger in the historical test and merge behavior was incomplete. The mechanism was immature and should be treated as an unfinished experiment, not a demonstrated capability.
**What it did not establish:** Reliable concept drift detection or autonomous concept restructuring.
**Story seed:** A box that once held mostly red blocks slowly receives blue blocks. The child wonders whether the box still represents one group or should be split—but must test the idea before changing the labels.

### Cross-version lesson from NCA-0 to NCA-0.6
The early work explored association, uncertainty, active information gathering, clustering, stability, persistence, and concept change. Its main value is a sequence of research questions and engineering prototypes. Synthetic scores are not comparable across versions unless datasets, splits, metrics, and baselines are aligned. The later 0.7–1.1 work narrowed the scope toward explicit facts, transparent inference, supervised rules, revision, and bounded combinations so that each claim could be tested more precisely.

---

## Historical record quality note

The early NCA-0–0.6 entries above are reconstructed summaries, not substitutes for the original prototype source code. Do not fabricate commit hashes, exact algorithms, datasets, or missing metrics. If original archives or source files are later recovered, append a verification note with exact paths and hashes rather than silently rewriting this history.

---

## 2026-12-01 — NCA-1.5e adversarial context evidence evaluation

### Question and decomposition
Can the NCA-1.5d resolver be induced to issue confident but unsupported decisions by expired, untrusted, unregistered, contradictory, incomplete, or near-matching evidence?
1. Expired identity/alias and role evidence.
2. Untrusted or absent source-registry entries.
3. Multiple incompatible types for one exact entity.
4. Similar-but-not-identical entity strings.
5. Role frames that share a relation label but disagree on their object.
6. Retain a valid current source when a duplicate source is stale.

### Hypotheses and decision
Hypothesis A: the NCA-1.5d resolver's source labels are provenance annotations only; without an explicit trust/freshness policy, stale or forged evidence can still drive a resolution.
Hypothesis B: grouping role frames only by relation name can hide disagreements about the object.
Decision: preserve nca/context_resolution.py unchanged as the baseline and implement an isolated policy layer in nca/adversarial_context.py. The policy accepts only explicitly registered trusted sources whose valid_until is not earlier than the fixed evaluation date 2026-12-01. It rejects incompatible entity type assignments and conflicting (relation, object) role frames. Fact ingestion remains untouched.

### Implementation
- Added nca/adversarial_context.py and tests/test_adversarial_context.py.
- Added 16 authored cases in data/nca_1_5e_adversarial_context.jsonl (4 train / 12 held-out test).
- Added experiments/evaluate_adversarial_context.py and tests/test_adversarial_corpus.py.
- Added bilingual protocol docs/NCA_15E_ADVERSARIAL.md and docs/NCA_15E_ADVERSARIAL.zh-CN.md.
- Added the evaluator to .github/workflows/ci.yml and links/command to README.md.
- Branch: research/nca-1-5e-adversarial-context. PR will target main; no prior PR is merged by this work.

### Experiment and evidence
The evaluator compares the original NCA-1.5d resolver with the policy-gated candidate on identical evidence rows. It reports exact status+relation correctness, false resolutions, abstentions, and conflicts overall and on the held-out split. Evaluation date is fixed to 2026-12-01 for reproducibility. CI evidence is pending at the time this entry is written; do not interpret expected outcomes as measured results.

### Failures and corrections during implementation
- The first corpus-generation attempt exposed malformed rows missing the source-list field; generation was corrected and integrity checks assert 16 unique records and the explicit split sizes.
- The split is 4 train / 12 test, not 5 / 11; bilingual protocol and test assertions were corrected before CI.
- This work deliberately avoids treating a source-name string as authentication. The registry is an explicit caller-supplied trust decision, not a cryptographic verification system.

### Limitations
- Source trust is only as reliable as the caller-supplied registry; there is no publisher authentication or cryptographic signature verification.
- valid_until is an explicit coarse date cutoff, not temporal reasoning, automatic expiration inference, or historical truth reconstruction.
- Exact-string entity matching does not solve alias discovery, fuzzy matching, or entity disambiguation.
- The authored corpus is small and mechanism-aligned; no claim about broad Chinese understanding, causal discovery, or general intelligence.
- No integration with FactMemory or automatic evidence extraction.

### Child-friendly learning-story seed
A young librarian keeps three labels on each clue card: who supplied it, whether that supplier is trusted, and whether the clue is still current. If two reliable cards say a city is the capital of two different countries, the librarian does not pick the louder card; they place both on a conflict board. If a card is old or its supplier is not approved, it is set aside. Animation: card arrives → check source badge → check date → compare entity labels → two conflicting role cards → librarian says “we need to verify.” Interactive question: “If two cards have the same title but different answers, should we merge them or stop and ask?” The analogy is educational, not the literal implementation.

### Next question
After the CI-backed evaluation, inspect every false resolution and abstention by case. Then decide whether source trust needs signed attestations, whether validity must become interval-based, and whether entity identity needs stable IDs rather than names. Do not integrate this layer into fact ingestion until those requirements are independently tested.

### NCA-1.5e CI findings and correction
- First PR workflow Run #90 failed in the standard-library suite because corpus rows adv11–adv14 had shifted JSON fields: role arrays were parsed from the wrong field. This was a corpus-construction defect, not a reason to relax tests.
- Corrected those four JSONL records and reran the full PR workflow.
- Run #91 succeeded on commit 7f4299a5efcc588cee5c3be1579bc2ff830f933b: https://github.com/xinghunbuxiu/nca/actions/runs/46630901309. All 101 unit tests and every benchmark/parser/context/adversarial evaluation step passed.
- Measured result on 16 authored cases (4 train / 12 held-out test): NCA-1.5d baseline exact status+relation correctness 9/16 (56.25%), 7 false resolutions; NCA-1.5e candidate 16/16 (100%), 0 false resolutions, 6 abstentions, 4 conflicts.
- Held-out test: baseline 7/12 correct (58.33%), 5 false resolutions; candidate 12/12 correct, 0 false resolutions, 5 abstentions, 3 conflicts.
- The seven baseline false resolutions were adv01 (expired identity), adv02 (untrusted identity), adv03 (incompatible subject types), adv05 (same relation label but conflicting objects), adv12 (unregistered source), adv13 (expired role frame), and adv14 (ambiguous predicate type). The policy abstains, or marks conflict, in each case.
- Exact result artifact: experiments/results/nca_1_5e_adversarial_context.json.
- These numbers are exact agreement on a small hand-authored, mechanism-aligned corpus. They are not estimates of real-world language performance or source-verification accuracy.

### Final-head verification
- PR #3 latest head: 3a787f25f8dddc6b3ffc9aa5ec265a5e0b74339d; base main remains 66299643fe96305dad263df5dca4a4f519fde7cd.
- GitHub Actions Run #94 completed successfully on that exact latest head: https://github.com/xinghunbuxiu/nca/actions/runs/46631130305. All 101 unit tests and all seven experiment/evaluation steps passed, including NCA-1.5e.
- PR #1 and PR #2 remain open and unmerged. PR #3 remains open and unmerged. No merge was performed.

---

## 2026-12-01 — NCA-1.5f evidence provenance and key lifecycle (CI pending)

### Question and decomposition
Can a memory/evidence record carry tamper-evident provenance, retain its position in an append-only sequence, and distinguish historical integrity from current trust after a source key is revoked or known to be compromised?
1. Canonicalize structured evidence and hash its payload.
2. Authenticate source/key identity and envelope metadata.
3. Chain records using sequence numbers and previous-envelope hashes.
4. Detect payload/MAC edits, unknown keys, wrong publishers, and chain tampering.
5. Model activation, revocation, and known compromise as distinct lifecycle dates.
6. Preserve historical verification separately from current trust.

### Hypotheses and decision
H1: canonical payload digests plus keyed authentication can detect content and metadata tampering.
H2: a hash-linked sequence can detect deletion/reordering/alteration when the trusted chain head is retained.
H3: revocation must not erase the historical fact that an earlier envelope was authentic, but current trust should be withheld after revocation.
Decision: use HMAC-SHA256 with Python standard library only for this first mechanism experiment. Explicitly do not call it a public-key digital signature: HMAC is symmetric, requires the verifier to share the secret, and provides no non-repudiation. Public-key signatures such as Ed25519 are deferred as a separate dependency/security decision.

### Implementation
- Added nca/provenance.py: SourceKey, EvidenceEnvelope, Verification, create_envelope, verify_envelope, verify_chain.
- Added tests/test_provenance.py and experiments/evaluate_provenance.py (12 deterministic mechanism cases).
- Added tests/test_provenance_evaluation.py.
- Added bilingual docs/NCA_15F_PROVENANCE.md and docs/NCA_15F_PROVENANCE.zh-CN.md.
- Added CI evaluator and README links/command.
- Branch: research/nca-1-5f-provenance-ledger. PR creation and CI are pending at the time of this entry.

### Experiment and evidence
The evaluator covers valid envelope, payload tampering, MAC tampering, unknown key, publisher/key mismatch, historical evidence after revocation, post-revocation evidence, post-compromise evidence, valid chain, altered chain link, future evidence, and evidence predating key activation. Measured results are pending CI; no pass claim is made yet.

### Failure and correction
No test result is available yet. The design explicitly distinguishes:
- revoked: old evidence may remain historically integrity-valid but is no longer currently trusted;
- compromised: evidence at/after the compromise date is rejected; earlier evidence remains historically checkable but current trust is withheld.
This date model is a caller-supplied policy, not a trusted timestamp service.

### Limitations
- HMAC is not asymmetric signature, public verification, or non-repudiation.
- Key distribution/storage and secure provisioning are not implemented.
- Hash chaining detects changes only relative to a retained trusted chain head; replacing the entire chain and its head can rewrite history.
- Authentication proves possession of the shared secret, not truth, neutrality, or independent observation.
- Lifecycle dates are caller-supplied; no certificate authority, trusted timestamping, independent-source corroboration, FactMemory integration, or natural-language extraction.
- No general intelligence or broad language claim.

### Child-friendly learning-story seed
A librarian seals each evidence card with a secret stamp and writes the previous card's fingerprint on the next card. If someone changes a sentence, the seal no longer matches; if a key is cancelled, old cards can still be checked as historical records but should no longer be treated as currently endorsed. Animation: card content → fingerprint → secret seal → linked card chain → key cancellation → “historically authentic, not currently trusted.” Interactive question: “Does a valid seal prove the sentence is true, or only that it came through the holder of the key?” The seal is a teaching analogy, not a literal NCA cognitive mechanism.

### Next question
After CI, decide whether the next milestone should add true public-key signatures (Ed25519 with a carefully managed dependency) or independent-source corroboration. Do not integrate provenance into FactMemory until key custody, chain-head anchoring, and trust policy are addressed.

### NCA-1.5f measured evidence and CI correction
- PR #4: https://github.com/xinghunbuxiu/nca/pull/4.
- GitHub Actions Run #96 completed successfully on tested implementation/handoff HEAD 781caa24e76ae68443b80afbd9590ef748263e2a: https://github.com/xinghunbuxiu/nca/actions/runs/46632169444.
- All 12 provenance evaluator cases passed; the standard unit-test step and all earlier learner, robustness, parser, context, and adversarial evaluators also completed successfully.
- Cases: valid envelope; payload tamper; MAC tamper; unknown key; publisher/key mismatch; historical pre-revocation evidence; post-revocation evidence; post-compromise evidence; valid chain; tampered chain link; future evidence; evidence before key activation.
- Exact result artifact: experiments/results/nca_1_5f_provenance.json.
- The important policy result: a pre-revocation envelope verifies as VALID_PRE_REVOCATION with trusted_now=False after revocation; post-revocation evidence returns KEY_REVOKED; post-compromise evidence returns KEY_COMPROMISED.
- No implementation failure occurred in Run #96. The experiment intentionally does not claim public-key signatures: HMAC is symmetric and requires verifier access to the shared secret.
- Documentation/results commits after Run #96 require a final-head CI run before this branch can be called fully green.

### Final-head CI verification
- Documentation, result artifact, and handoff updates were included in latest branch HEAD a47b0172f42a7fc29eea92be8ff5c72f837b3d01.
- GitHub Actions Run #99 completed successfully on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46632318701.
- Standard-library test suite, controlled learner benchmark, multi-seed robustness sweep, Chinese parser/intent evaluations, copula/context/adversarial-context evaluations, and NCA-1.5f provenance evaluator all passed.
- NCA-1.5f evaluator: 12/12 cases passed.
- PR #4 remains open and unmerged; PR #1–#3 also remain open and unmerged. No merge action was taken.


---

## 2026-12-01 — NCA-1.5g Ed25519 public-key evidence signatures (final CI pending)

### Question
Can separate knowledge nodes exchange evidence without sharing signing secrets, while preserving key rotation, historical revocation semantics, and detection of rewritten/truncated history?

### Decomposition
1. Sign the complete canonical evidence envelope with a publisher-held Ed25519 private key.
2. Verify the signature on another node using only the public key.
3. Bind the signature to source ID, key ID, sequence, issue date, payload digest, and previous-envelope hash.
4. Rotate a source from an old key to a new key without breaking its evidence sequence.
5. Preserve historical signature verification after revocation while withholding current trust.
6. Compare the current chain head with a separately retained checkpoint.
7. Measure HMAC and Ed25519 CPU and storage costs under the same CI environment.

### Hypotheses and decisions
- H1: a public-key-only verifier can validate an envelope without receiving the publisher's private key.
- H2: a sequence/hash chain can continue across key rotation if both key records are trusted and the sequence remains continuous.
- H3: an independently retained chain-head checkpoint can reveal a rewritten or truncated history.
- Decision: use the maintained `cryptography` package for Ed25519. Do not implement elliptic-curve arithmetic or signature primitives ourselves.
- Dependency decision: keep `cryptography` in the optional `requirements-signatures.txt` feature dependency. The core modules do not import it; CI installs it to exercise the new optional capability.
- Do not integrate this module into FactMemory yet.

### Implementation
- Added `nca/signatures.py`: keypair generation, public key records, canonical signed envelopes, public-key verification, per-source chain verification, and external chain-head comparison.
- Added `tests/test_signatures.py` with cases for valid public-only verification, payload/signature/metadata tampering, unknown and mismatched keys, future/inactive keys, revocation, compromise, key rotation, chain continuity, anchor match/mismatch, truncation, and mixed-source rejection.
- Added `experiments/evaluate_signatures.py` with 12 deterministic mechanism checks and `tests/test_signature_evaluation.py`.
- Added `experiments/compare_signature_costs.py`, measuring median CPU time per message for HMAC/Ed25519 signing and verification, plus binary/text signature and compact-envelope sizes. It writes a JSON result for CI artifact upload.
- Added `requirements-signatures.txt`; updated CI to install it, run all previous experiments plus the new evaluator and benchmark, and upload the benchmark JSON.
- Added bilingual docs: `docs/NCA_15G_SIGNATURES.md`, `docs/NCA_15G_SIGNATURES.zh-CN.md`; updated README.
- Branch: `research/nca-1-5g-ed25519-signatures`; PR #5: https://github.com/xinghunbuxiu/nca/pull/5.

### Observations and failure/correction record
- The first benchmark draft accidentally nested a batch loop inside a second iteration loop, which would have measured 500 batches of 500 messages rather than 500 messages. This was identified by code inspection before relying on any benchmark result and corrected so each timed sample processes one prebuilt batch, reporting median nanoseconds per message.
- The benchmark output field was renamed from an ambiguous per-sample label to `median_ns_per_message`.
- Initial PR CI Run #101 was triggered on head `0afb5891eb9b95d88e9cc5ac40c53ddd1b998653`: https://github.com/xinghunbuxiu/nca/actions/runs/46636815006. It was still in progress when this entry was written. Later benchmark and handoff commits require a new final-head CI run; no pass is claimed yet.

### Security boundaries and limitations
- Ed25519 proves that the matching private key signed the exact canonical envelope bytes. It does not prove that the claim is true, unbiased, independently observed, or correctly interpreted.
- Public verification does not prove real-world source identity. The public-key-to-source binding and registry distribution need a separate trust mechanism.
- Key activation/revocation/compromise dates and evidence issue dates are caller supplied. Without trusted timestamps or independent witnesses, a compromised signer can backdate forged evidence.
- A chain anchor only detects rewriting/truncation if the checkpoint is retained independently and its authenticity is protected. The module does not run a transparency log or anchor authority.
- Private-key persistence, encrypted backup, hardware-backed custody, provisioning, recovery, and secure rotation ceremonies are not implemented. The module intentionally does not serialize private keys.
- The benchmark compares CPU/storage under one runner only; it is not a hardware-independent performance or security ranking.
- No FactMemory integration, cross-source independence analysis, certificate authority, trusted timestamp service, or broad language/intelligence claim.

### Child-friendly learning-story seed
Two school libraries exchange fact cards. Library A stamps its card with a private stamp tool, but sends Library B only a public checking pattern. B can check the stamp without borrowing A's private tool. When A changes its stamp tool, the next card records the previous card's fingerprint so the sequence stays connected. A teacher separately keeps a sealed checkpoint; if someone rewrites the whole pile, the new last fingerprint no longer matches the teacher's copy.
Animation: private/public key pair → signed card → independent public check → old/new key rotation → linked cards → external checkpoint → rewritten stack rejected.
Interactive question: “Does a matching stamp prove the statement is true, or only that the holder of a particular private key signed it?” Explain that the stamp analogy is not the literal internal mechanism.

### Next question
After final CI and the measured cost artifact are available, can NCA distinguish genuinely independent evidence sources from sources that copied the same original claim? This requires lineage and dependence analysis, not merely counting signatures.


### Final measured evidence — NCA-1.5g

- Corrected the benchmark's HMAC comparison key to exactly 32 bytes so key-material storage is directly comparable to the 32-byte raw Ed25519 public key. This did not change the cryptographic algorithms or the signed message workload.
- GitHub Actions Run #105 succeeded on code HEAD `e15e95450fbf3529e7a2ea34dc92f11b57d86177`: https://github.com/xinghunbuxiu/nca/actions/runs/46637134884.
- The full workflow passed 134 unit tests, the controlled learner benchmark, multi-seed robustness sweep, Chinese parser/intent, copula/context/adversarial-context/provenance evaluations, the 12-case Ed25519 mechanism evaluator, the HMAC/Ed25519 cost comparison, and benchmark artifact upload.
- Environment: Python 3.11.18, cryptography 47.0.0, GitHub-hosted Linux Azure runner.
- Median CPU time per message (500 messages × 5 rounds): HMAC sign 1,203.1 ns; Ed25519 sign 26,702.7 ns; HMAC verify 1,248.0 ns; Ed25519 verify 88,310.6 ns.
- On this runner, Ed25519 signing was about 22.2× and verification about 70.8× the HMAC timings.
- Compact envelope: HMAC 337 bytes; Ed25519 364 bytes (+27 bytes, about 8.0%). Binary signature lengths: 32 vs 64 bytes. Encoded signature lengths: 64 vs 88 bytes. Shared HMAC key and raw Ed25519 public key: both 32 bytes.
- Artifact: `nca-1-5g-signature-costs`, ID `15481852308`, from Run #105.
- Interpretation: Ed25519 adds noticeable CPU cost and modest envelope-size overhead but permits independent public verification without distributing a shared signing secret. HMAC remains faster/smaller but requires verifiers to possess the same secret. This is a one-run microbenchmark, not a general performance ranking or security equivalence claim.
- The initial benchmark draft's nested loop was corrected before the measured result was accepted. The first run also used a 33-byte HMAC benchmark key; it was corrected to 32 bytes and Run #105 is the accepted comparison.
- PR #5 remains open and unmerged. PR #1–#4 remain open and unmerged. No merge was performed.

### Next research question

NCA-1.5h should examine evidence independence and lineage: if five nodes repeat a claim copied from one upstream source, can the core avoid treating that as five independent confirmations? The next experiment should model source lineage, copied-evidence links, shared upstream dependencies, and independent observations. Signature count alone must not be treated as evidence independence.


### Final handoff-head verification

- After bilingual measured results and the current-state handoff were committed, GitHub Actions Run #108 completed successfully on final handoff HEAD `d7a890765dfe8cada6109cdfc71eab4459fe6075`: https://github.com/xinghunbuxiu/nca/actions/runs/46637397311.
- The final handoff-head workflow passed the 134-test suite, all existing benchmark/parser/context/provenance steps, the 12-case Ed25519 evaluator, the HMAC/Ed25519 cost benchmark, and artifact upload.
- PR #5 remains open and unmerged. PR #1–#4 remain open and unmerged. No merge action was taken.


### Handoff metadata correction

- A post-commit inspection found that the NCA-1.5g section and final CI results were updated, but the top metadata block of `CURRENT_STATE.md` still displayed an older NCA-1.5d/1.5c handoff. The initial scripted header replacement had not matched the file and therefore changed no header lines.
- This was detected by fetching the exact committed file, not inferred from the update response. The next commit corrects the header explicitly and will receive its own CI run.
- This is a documentation/automation defect only; it does not change the tested NCA implementation or Run #108 results.


---

## 2026-12-01 — NCA-1.5h Evidence lineage and source-origin diversity (CI pending)

### Question
If several knowledge nodes publish the same claim, can the central core distinguish publisher count from the number of declared upstream observation sources? In particular, can it avoid counting copied evidence as new corroboration?

### Decomposition
1. Represent an evidence item independently of its cryptographic envelope.
2. Give each item a stable evidence ID, publisher/source ID, claim ID, evidence kind, and parent evidence IDs.
3. Distinguish direct observation, copy, and derivation.
4. Validate the lineage graph: unique IDs, valid references, compatible copy claims, and acyclicity.
5. Trace each target claim's records back to declared observation roots.
6. Deduplicate roots by source ID and compare with naive publisher counts.
7. Preserve the epistemic boundary that declared origins are not proof of real-world independence.

### Hypotheses
- H1: a transitive copy chain A→B→C should yield one declared origin, not three.
- H2: a second direct-observation record from another source should add a declared origin.
- H3: a derivation should inherit its premise sources and must not create a new observation root.
- H4: malformed or incomplete lineage must be rejected or remain unknown, not be treated as independent confirmation.
- H5: even multiple declared roots cannot establish true independence when lineage is self-reported.

### Decisions
- Implement lineage as an isolated module, not inside `nca/signatures.py` or FactMemory.
- Use caller-supplied `claim_id` for this controlled mechanism experiment; do not pretend paraphrase or semantic duplicate detection exists.
- `OBSERVATION` is a declared root with no parents; `COPY` must point to parent evidence for the same claim; `DERIVATION` must point to one or more premises and inherits their roots.
- Count root source IDs, not evidence record count or publisher count. Repeated records from the same source are deduplicated at source level.
- Report `MULTIPLE_DECLARED_ORIGINS`, not “independent confirmed”; keep `independence_proven=False` unconditionally.
- Do not transform source counts into probability/confidence.

### Implementation
- Branch: `research/nca-1-5h-evidence-lineage`, created from NCA-1.5g verified final commit `55ffe22b9708f4874a38def37b424f5cd696c75b`.
- Added `nca/lineage.py`: EvidenceRecord, IndependenceReport, LineageError, validate_lineage, analyze_claim.
- Added `tests/test_lineage.py`: direct roots, one-hop/transitive copies, distinct declared roots, copy plus another root, derivation, multi-parent copy, repeated source, unrelated claims, no evidence, missing parent, cycle, copy claim mismatch, duplicate ID, and invalid observation parent.
- Added `data/nca_1_5h_lineage_cases.jsonl`: 16 authored deterministic cases.
- Added `experiments/evaluate_lineage.py` and `tests/test_lineage_evaluation.py`.
- Updated CI to run the evaluator and upload `experiments/results/nca_1_5h_lineage.json` as `nca-1-5h-lineage-results`.
- Added bilingual protocol docs `docs/NCA_15H_LINEAGE.md` and `docs/NCA_15H_LINEAGE.zh-CN.md`.
- Updated README, CURRENT_STATE.md, and this development-memory protocol.

### Experiment design and expected comparisons
The evaluator compares naive distinct publisher count with traced declared root-source count. The 16 cases include ordinary valid structures and invalid graphs. Five valid copy/derivation structures are expected to demonstrate publisher over-counting. Two separate observation records from distinct sources are labeled multiple declared origins, but explicitly not proven independent. The exact result is pending the CI-generated JSON artifact; no numerical pass claim is made before inspecting it.

### Failure and correction record
- No CI result is available at the time of this entry.
- A first inspection attempted to fetch a guessed corpus filename from NCA-1.5f and received 404; the existing provenance and signature modules/tests were then fetched directly and used to keep the new lineage schema separate from the existing signed envelope.
- The NCA-1.5g CURRENT_STATE header was found stale during session recovery; this new branch's handoff header was rewritten explicitly rather than carrying forward the stale NCA-1.5g metadata.

### Limitations
- Lineage is self-reported. A source can omit a parent and label copied information as a fresh observation.
- Multiple declared roots are not proof of independent observations.
- No public-key registry or source identity authentication is implemented here.
- No semantic matching for paraphrases, translations, aliases, or near-duplicate claims; claim IDs are caller-supplied.
- No automatic provenance extraction from text.
- No FactMemory integration or changes to core answer confidence.
- The experiment uses a small, authored mechanism corpus; it does not establish real-world misinformation detection or epistemic reliability.

### Child-friendly learning-story seed
Three school libraries publish the same fact card. B copied A's card; C copied B. The main librarian follows the arrows and sees one original source behind three cards. A fourth library makes its own observation and records it separately. The librarian counts the source roots, not the number of stamps.
Animation: A's original card → B's copy → C's copy; a separate D observation; arrows traced back to the roots.
Question: “If three libraries repeat one sentence, do we know that three people checked it independently?” The family-tree analogy explains declared ancestry only; it does not prove honesty or real independence.

### Next question
After final CI, inspect all 16 case-level results. Then build an adversarial follow-up: a publisher omits a copy parent, invents a fake origin, or uses a new claim ID for a paraphrase. Determine what the core can safely label UNKNOWN and what requires external attestations or semantic matching.


### Post-CI design review — explicit unknown ancestry

- Initial PR CI Run #113 succeeded on the initial 16-case version (150 unit tests; 16/16 authored cases): https://github.com/xinghunbuxiu/nca/actions/runs/46640207865.
- The first result was not accepted as the final design immediately. During epistemic review, a gap was identified: the model treated every parentless record labeled OBSERVATION as a declared origin, but had no explicit representation for evidence whose ancestry was simply unknown. A caller could otherwise omit lineage and accidentally make it look like a fresh origin.
- Correction: added an explicit `UNKNOWN` kind with no parents. UNKNOWN contributes no origin root. If a target record, or any ancestor of a COPY/DERIVATION record, has unknown ancestry, the report becomes `INCOMPLETE_LINEAGE`. Known roots remain visible but are not used to conceal incomplete ancestry.
- Added three regression cases: unknown lineage, copy of unknown lineage, and known-plus-unknown origins. Updated evaluator to assert unknown-lineage counts and changed the corpus description to derive its size dynamically.
- Updated both language documents, CURRENT_STATE.md, and DEVELOPMENT_MEMORY.md to make UNKNOWN a first-class status.
- The initial 16/16 result remains a valid record for the initial implementation, but it is superseded by the revised 19-case experiment. A fresh final-head CI run is required; no final pass is claimed yet.


### CI Run #121 failure and test expectation correction

- Run #121 failed on commit `8c4ff1478b1ed709a8f1dcacaee6af961cd19ce3`: https://github.com/xinghunbuxiu/nca/actions/runs/46640638940.
- The implementation correctly propagated unknown ancestry to both records in the copy chain: the UNKNOWN parent and the COPY child both have incomplete ancestry. The unit test and corpus expected count incorrectly counted only the root UNKNOWN record.
- Corrected the expected `unknown_lineage_count` from 1 to 2 for the two-record chain. No production algorithm was weakened or changed for this correction.
- Run #121 executed 153 tests; the single failing assertion and the evaluator's corresponding case mismatch were the only reported failures. The next CI run must verify the corrected expectation on the final branch head.


### CI Run #124 failure and corpus-count correction

- Run #124 failed on commit `79627cf34c30391027c37342228778e87b0f8263`: https://github.com/xinghunbuxiu/nca/actions/runs/46640853661.
- The lineage algorithm correctly counted both target-claim records in the copy-of-unknown case: the UNKNOWN parent record and the COPY child are both publishers of the target claim, while neither contributes a known origin.
- The corpus expected publisher_count=1 even though two records were present. Corrected the expected publisher count to 2 and added a direct unit assertion for this count.
- The failure was a test-data expectation mismatch; the UNKNOWN propagation behavior itself matched the intended conservative policy. The next run must verify the updated final branch head.


### Final NCA-1.5h evidence and final-head CI

- Final branch handoff HEAD at this verification: `5c0d82142bb8c43104faf049a82ecbceba1f401a`.
- GitHub Actions Run #128 completed successfully on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46641064443.
- Full test suite: 153 tests passed.
- Revised 19-case corpus: 19/19 passed.
- Naive distinct-publisher count exceeded declared root-source count in 5 valid cases.
- 3 cases explicitly returned `INCOMPLETE_LINEAGE`: unknown ancestry, copy of unknown ancestry, and known-plus-unknown origins.
- `independence_proven` remained false in every case; no case claimed true independence.
- CI artifact `nca-1-5h-lineage-results`, ID `15485597113`, was uploaded successfully. HMAC/Ed25519 benchmark artifact was also uploaded by the same workflow.
- Run #113's 16/16 result was the initial model and is superseded by the revised UNKNOWN-aware 19-case result. Runs #121 and #124 failed on test/corpus expected-count mismatches; the exact causes and corrections are recorded above. Run #128 validates the corrected model and expectations.
- PR #6 remains open and unmerged. PR #1–#5 remain open and unmerged. No merge was performed.

### Interpretation and next stage

This milestone demonstrates that explicit declared ancestry can prevent copied records from inflating origin-source counts in controlled cases. It does not solve source deception: a publisher can omit a parent and label copied information as OBSERVATION. The UNKNOWN kind helps only when the missing ancestry is represented honestly. A future NCA-1.5i should test signed lineage attestations, key/source registry binding, missing-parent deception, and semantic paraphrases that evade caller-supplied claim IDs. Even a signed attestation cannot by itself prove an observation happened; external witnesses or independently audited acquisition paths would be required.


### Final handoff-head verification

- After bilingual results, current-state, and development-log updates, GitHub Actions Run #132 succeeded on final handoff HEAD `dafed47685f55c912900860654e635f40864e7c1`: https://github.com/xinghunbuxiu/nca/actions/runs/46641344575.
- The final handoff-head workflow passed all 153 unit tests, all prior experiment steps, and the revised NCA-1.5h 19-case evaluation (19/19). The lineage and signature benchmark artifacts both uploaded successfully.
- Final lineage result: 5 valid scenarios showed naive publisher over-counting; 3 cases retained INCOMPLETE_LINEAGE; no case claimed proven independence.
- PR #6 remains open and unmerged; PR #1–#5 remain open and unmerged. No merge or retarget action was taken.


---

## 2026-12-01 — NCA-1.5i signed lineage declarations (recovered and documented)

### Question and decomposition
Can a publisher cryptographically bind the full evidence ancestry so that deleting or changing parent links after signing is detectable? What can a valid signature still not establish?

### Design and implementation
- Branch: research/nca-1-5i-signed-lineage-attestations; PR #7 remains open and unmerged.
- nca/signed_lineage.py signs evidence_id, source_id, claim_id, kind, and every parent_id under NCA_LINEAGE_V1.
- Verification checks public-key/source registry binding and signature before reconstructing and validating the lineage graph.
- A signed OBSERVATION declaration may still be fabricated by its signer; observations_proven and independence_proven remain false.
- Each declaration is independently signed with sequence 1. This is not a replay-protected event log.
- Tests and evaluator: tests/test_signed_lineage.py, tests/test_signed_lineage_evaluation.py, experiments/evaluate_signed_lineage.py.
- Bilingual docs: docs/NCA_15I_SIGNED_LINEAGE.md and docs/NCA_15I_SIGNED_LINEAGE.zh-CN.md.

### Evidence
- Implementation HEAD tested: 299c5d21bf484066f49924ca4f05e3841e180d5f; Run #138 succeeded with 166 tests.
- Final handoff HEAD: 6ec9f25fe82c8a992ff429b55d2ae401b66d2a37; Actions Run 46643442094 succeeded.
- Artifact nca-1-5i-signed-lineage-results uploaded (ID 15486153267).
- Valid signed copy chain accepted; deleting a parent link after signing rejected; valid self-signed OBSERVATION accepted as a declaration only, not as proof of observation.
- Limitations: no proof of physical observation, real identity, source independence, replay prevention, trusted timestamp, independent witness, semantic duplicate detection, or FactMemory integration.

### Failure and correction
The current handoff and log did not initially contain a complete NCA-1.5i chronological entry. This recovery session inspected the implementation, tests, CI and artifact metadata, then restored the missing durable record. No prior failed CI evidence was removed.

### Learning-story seed
A library stamps a card saying “I copied this from A.” Removing that parent after signing breaks verification. But a dishonest library can sign a new card saying “I saw this myself.” The stamp proves who signed the statement, not that the librarian truly observed it.
Question: Does a valid signature prove the statement is true?

## 2026-12-01 — NCA-1.5j independent witness and collection-event protocol (initial implementation)

### Question
Can a separate witness co-sign the collection event for an OBSERVATION record, making missing witnesses, inconsistent event statements, and replay within a verification batch detectable?

### Decomposition and decisions
1. Bind event_id, evidence_id, claim_id, collector_source_id, witness_source_id, observed_at, nonce, and method.
2. Require two distinct enrolled source keys with COLLECTOR and WITNESS roles, signing identical event fields.
3. Require the event to match an OBSERVATION record in a valid NCA-1.5i signed-lineage report.
4. Detect duplicate event IDs and nonces within the supplied verification batch.
5. Keep physical observation, claim truth, and independence explicitly unproven.
6. Reject sensor attestation, external timestamp, transparency log, and FactMemory integration as out of scope for this first mechanism test.

### Implementation
- Added nca/witness.py, tests/test_witness.py, experiments/evaluate_witness.py.
- Added bilingual protocol docs docs/NCA_15J_WITNESSES.md and docs/NCA_15J_WITNESSES.zh-CN.md.
- Extended CI to run the evaluator and upload nca-1-5j-witness-results.
- Added README and DEVELOPMENT_MEMORY links/rules.
- Branch: research/nca-1-5j-independent-witnesses, based on the NCA-1.5i final handoff HEAD.

### Experiment
CI runs the complete historical suite plus the new 10-case unit-test module and deterministic evaluator. The result artifact and final-head run are pending; no success is claimed here.

### Failure and correction
The first replay fixture duplicated an entire event pair. Initial grouping reported a generic incomplete-pair condition. The validator was corrected to classify an event_id repeated more than twice as REPLAY_DETECTED. This is a testable batch-local duplicate check, not global replay protection.

### Limitations
Two signers may collude or sign a fabricated event. Registry identity is trusted input. observed_at is signed metadata, not a trusted timestamp. Nonce/event ID replay checks cover only the supplied batch. There is no sensor attestation, independent identity enrollment authority, external timestamp, transparency log, durable event ledger, semantic claim matching, or FactMemory integration.

### Learning-story seed
An observer writes “I saw rain,” and a second child signs that the record was made. If one signature is missing or the two copies disagree, the system detects it. But both children could invent the story together; signatures do not replace observation.
Animation: collector and witness sign one event; missing signature rejected; changed date rejected; replayed event ID detected; final scene shows that two signatures still do not prove rain occurred.
Question: If two people sign a record, does that prove they both saw the event?

### Next question
Run the full CI on the final branch head, inspect every failure, then decide whether a persistent append-only event ledger and independently retained checkpoint can provide cross-batch replay detection without claiming that signatures prove observation.


### CI Run #142 failure and evaluator correction

- PR #8 Run #142 failed at the NCA-1.5j evaluator; all unit tests and all preceding experiment steps passed.
- The evaluator submitted the exact same signed event pair twice. The validator correctly returned REPLAY_DETECTED because the event_id appeared more than twice in the same batch. The evaluator incorrectly expected DUPLICATE_OR_MISSING_ROLE.
- Corrected only the evaluator's expected status to REPLAY_DETECTED. The implementation was not weakened or changed for this mismatch.
- Preserve Run #142 as a failed run; a fresh CI run on the corrected HEAD is required.


### Final NCA-1.5j verification

- Corrected final branch HEAD: 9ab4547efbea2b0578e3ec45071b9a7412e35100.
- GitHub Actions Run #143 succeeded on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46646344101.
- Full suite: 176 unit tests passed (10 new NCA-1.5j tests).
- All historical learner, robustness, Chinese parser/intent, copula, context, adversarial context, provenance, Ed25519, signature-cost, lineage, and signed-lineage steps passed.
- NCA-1.5j evaluator passed: dual-signed collection event accepted; missing witness rejected; repeated event pair rejected as REPLAY_DETECTED.
- Artifact nca-1-5j-witness-results uploaded, ID 15486419696. Existing NCA-1.5h, NCA-1.5i, and NCA-1.5g artifacts also uploaded in the same run.
- Run #142 remains a documented failed run caused solely by the evaluator expecting the wrong replay status; the corrected evaluator and full final HEAD passed in Run #143.
- PR #8 remains open and unmerged. PR #1–#7 also remain open and unmerged. No merge or retarget action was taken.

### Interpretation

The experiment shows that a verifier can require two enrolled keys to sign the same collection-event declaration and detect incomplete or duplicated event submissions within a supplied batch. It does not show that the witness physically observed the event, that the claim is true, or that the witness is independent. A durable event ledger with externally retained checkpoints is the next engineering question; trusted identity enrollment and trustworthy acquisition remain external assumptions.


### Final handoff documentation verification

- After adding the final NCA-1.5j measured results and handoff notes, Actions Run #144 succeeded on documentation handoff HEAD 5f5bfe517f337131cc9a86759d451af18d58d56d: https://github.com/xinghunbuxiu/nca/actions/runs/46646476604.
- The same 176-test suite and all experiment steps passed; NCA-1.5j witness artifact uploaded as ID 15488150903.
- This confirms the development-log and memory-protocol updates did not break the tested branch. The next CURRENT_STATE metadata-only update is expected to trigger another CI run.


---

## 2026-12-01 — NCA-1.5k persistent evidence ledger and external checkpoints (initial implementation)

### Recovery and baseline
- Re-read CURRENT_STATE.md, DEVELOPMENT_MEMORY.md, and the latest development-log entries.
- Verified NCA-1.5j branch HEAD a09516aeb00af399dadaab1bb66da7239e4be136; PR #8 open/unmerged.
- Verified Actions Run #146 succeeded on that exact HEAD; 176 tests and all experiment steps passed.
- Verified main remains 66299643fe96305dad263df5dca4a4f519fde7cd. No research PR was merged.

### Question
Can a verifier detect deletion, truncation, or wholesale rewriting of a signed evidence history after it has been stored on a node?

### Decomposition and decisions
1. Keep the existing Ed25519 per-source sequence/hash chain; do not replace it.
2. Persist one signed envelope per JSONL line and fsync each append.
3. Before append, verify all existing links and require the next sequence and previous hash.
4. Introduce a separately signed checkpoint statement from a distinct enrolled source, binding ledger ID, source ID, sequence, and prefix envelope hash.
5. Keep the checkpoint log in a separate path/storage domain. Verify checkpoint prefixes so new post-checkpoint entries are explicitly unanchored rather than incorrectly called protected.
6. Limit this milestone to one writer per file. No distributed consensus, peer replication, cloud-storage integration, or FactMemory.

### Implementation
- Added nca/ledger.py: append_ledger_entry, append_checkpoint, create_checkpoint, read_envelope_log, verify_ledger_with_checkpoints.
- Added tests/test_ledger.py and experiments/evaluate_ledger.py.
- Added bilingual protocol docs docs/NCA_15K_LEDGER.md and docs/NCA_15K_LEDGER.zh-CN.md plus docs/NCA_15K_SCOPE.md.
- CI evaluates the ledger and uploads nca-1-5k-ledger-results.
- README and DEVELOPMENT_MEMORY updated.

### Expected adversarial cases
- Valid signed prefix with external checkpoint.
- Rewrite of an already checkpointed prefix.
- Truncation before the checkpoint.
- Valid append after a checkpoint, reported as UNANCHORED_TAIL.
- Checkpoint for the wrong ledger.
- Tampered checkpoint signature.
- Missing checkpoint.
- Duplicate append and refusal to append onto an invalid existing file.

### Limitations and hypotheses
- fsync requests local filesystem durability; it does not make the file immutable.
- The external checkpoint must actually be retained and authenticated outside the ledger's failure domain.
- A second local path on the same writable disk is not necessarily independent.
- Different source IDs do not prove different people or organizations.
- A malicious writer can sign fabricated records before a checkpoint; signatures only authenticate declarations.
- Latest checkpoint tail can be rewritten without detection until a later checkpoint is retained.
- Append implementation assumes a single writer. No locking protocol or distributed consensus.
- Trusted timestamp, secure key custody, checkpoint gossip, and recovery across real machines are not implemented.

### Learning-story seed
A small library writes each borrowing event at the end of a book. Another library periodically signs a fingerprint of the last page and keeps it in a separate safe. If pages are swapped before that checkpoint, the fingerprint disagrees. Pages added after yesterday's fingerprint are not yet covered.
Animation: write pages 1–10; external witness signs the page-10 fingerprint; replace page 3 and detect mismatch; append page 11 and show that it is valid but not yet checkpointed.
Question: Can yesterday's saved fingerprint automatically protect pages written today?
The book/fingerprint story is an analogy, not the cryptographic implementation.

### Next
Run the new unit tests and deterministic evaluator, inspect CI failures, then add explicit rollback/substitution/malformed-log tests before deciding whether to design cross-node checkpoint exchange.


### CI Run #147 failure and correction

- Run #147 on the initial NCA-1.5k implementation failed one unit test: truncating the ledger before a signed checkpoint returned CHECKPOINT_SEQUENCE_INVALID, while the test expected CHECKPOINT_MISMATCH.
- The verifier had correctly noticed that the checkpoint referenced a sequence beyond the remaining ledger, but the status was too generic. This is specifically evidence of truncation relative to the retained checkpoint, so the verifier now returns CHECKPOINT_MISMATCH.
- Added adversarial coverage for checkpoint-log rollback (which must be reported as an unanchored tail, not as a proven attack), malformed/partial JSONL, and sequence gaps.
- The checkpoint rollback test fixture initially encoded a literal backslash-n instead of a JSONL newline; corrected the fixture before the next CI run.
- Run #147 remains a preserved failed run. The corrected HEAD must pass a fresh full workflow before this milestone is marked verified.


### Final NCA-1.5k verification and preserved failures

- Run #147 failed because a truncated ledger whose retained checkpoint referenced a later sequence was reported as CHECKPOINT_SEQUENCE_INVALID rather than CHECKPOINT_MISMATCH. The verifier now classifies this as a checkpoint mismatch, since the checkpoint proves that a later prefix had previously been retained.
- Run #148 then failed only because the checkpoint-rollback test fixture wrote a literal backslash-n instead of a JSONL line terminator. The fixture was corrected; implementation behavior was not weakened.
- Final tested HEAD: e7300509ba96d7dfe5708aba13ea431883029ba9.
- GitHub Actions Run #149 succeeded on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46649365251.
- Full suite: 189 unit tests passed. All historical experiment steps passed, including NCA-1.5j and NCA-1.5k. Artifact nca-1-5k-ledger-results uploaded (ID 15488817770).
- NCA-1.5k evaluator results: external checkpoint = ANCHORED; append after checkpoint = UNANCHORED_TAIL (1 entry); rewritten history = CHECKPOINT_MISMATCH. All 3 evaluator assertions passed.
- Additional tests cover append/reload order, duplicate append, refusing writes to modified ledger, checkpoint truncation, rewritten prefix, post-checkpoint tail, wrong-ledger checkpoint, tampered checkpoint, checkpoint-log rollback, malformed/partial JSONL, sequence gaps, and absence of checkpoints.
- PR #9 remains open and unmerged. PRs #1–#8 remain open and unmerged. No merge or retarget action was taken.

### Interpretation and remaining gap

NCA-1.5k demonstrates detection of a rewritten or truncated ledger prefix when a valid, independently retained signed checkpoint is available. It does not make the local JSONL file immutable. If the checkpoint log itself is rolled back, an older valid checkpoint may still verify; the current verifier reports the resulting later ledger tail as UNANCHORED_TAIL, but cannot prove that checkpoint rollback occurred without an independently retained latest checkpoint hash or cross-node checkpoint gossip. A single-writer assumption remains; this is not a distributed ledger or consensus protocol.


### Handoff-document verification

- After updating CURRENT_STATE.md and the NCA-1.5k final analysis, Actions Run #150 succeeded on documentation HEAD d918d466404dcf9b7c7dac31b3b6c9d64f36021d: https://github.com/xinghunbuxiu/nca/actions/runs/46649556049.
- Run #150 passed all 189 tests and every experiment step; the NCA-1.5k result artifact was uploaded as ID 15488673204.
- This confirms the complete NCA-1.5k implementation plus the refreshed handoff documents pass CI. PR #9 remains open and unmerged.

---

## 2026-12-01 — NCA-1.5l 跨节点检查点交换与历史回退检测（实现与CI通过）

### 问题与拆解
NCA-1.5k 已能利用账本之外保留的签名检查点发现已锚定前缀被改写，但检查点日志本身回退时，单节点只能看到较旧检查点和未锚定尾部，不能证明检查点回退。NCA-1.5l 拆分为：① 节点对检查点签署保留回执；② 回执绑定检查点完整信封及其哈希；③ 节点交换回执后检测同序号分叉；④ 区分节点落后、网络分区与历史回退；⑤ 检查节点自身签名回执历史是否倒退。

### 假设与决策
假设A：若不同保留节点分别签署其所保留的检查点声明，验证器可以发现同一账本同一序号出现不同链头的 split view。假设B：节点报告较低序号只能说明当前视图落后，不能单凭该现象证明回退。假设C：同一节点先签署较高序号、后签署较低序号，可发现签名声明历史内部矛盾，但仍不能证明物理存储实际发生回滚。

决定：新增独立模块 `nca/checkpoint_gossip.py`，不修改 NCA-1.5k 的账本写入路径。每个 retainer 以自己的 Ed25519 key 签署 receipt，receipt 内嵌完整 checkpoint envelope 并绑定其哈希和账本字段。验证器验证 receipt 链、内嵌 checkpoint 签名和字段，再分类视图。暂不做网络传输、节点发现、共识、自动修复或 FactMemory 集成。

### 实现
- 新增 `create_checkpoint_receipt()`：签署 retainer 对指定 checkpoint 的保留声明。
- 新增 `verify_checkpoint_gossip()`：验证各 retainer 的 receipt chain、checkpoint 签名和 payload binding。
- 新增状态：CONSISTENT、EQUIVOCATION、STALE_OR_BEHIND、RECEIPT_REGRESSION、INCOMPLETE_PEERS、INVALID_RECEIPT_CHAIN、INVALID_RECEIPT、NO_VIEWS。
- 新增7个机制测试和独立评价器；新增中英文协议文档。
- CI 增加 NCA-1.5l evaluator 和结果 artifact；README 增加入口。
- 分支：`research/nca-1-5l-checkpoint-gossip`，从 NCA-1.5k 已验证 HEAD `d0f3c3034d97db5d8cc843931c6377b2c121c6b8` 创建。
- PR #10：https://github.com/xinghunbuxiu/nca/pull/10；以 NCA-1.5k 分支为 base，避免重复包含 PR #9 的改动。
- 最终实现 HEAD：`c0111a1ffbc46639d6024be31e6fa2d8a378b82b`。
- GitHub Actions Run #155 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46651970260；同一 HEAD 的 push Run #154 也成功。
- 全量单元测试 196/196 通过；NCA-1.5l evaluator 通过；所有历史实验步骤通过。
- 新 artifact：`nca-1-5l-checkpoint-gossip-results`，ID `15489769517`。

### 实验设计
固定机制用例：
1. 两个节点对同一检查点签署回执，预期 CONSISTENT。
2. 同一 ledger 同一 sequence 的不同 head hash，预期 EQUIVOCATION。
3. 节点A报告较新序号、节点B报告较旧序号，预期 STALE_OR_BEHIND，且 rollback_proven=false。
4. 同一 retainer 的签名回执链由高序号退回低序号，预期 RECEIPT_REGRESSION。
5. 缺少预期节点，预期 INCOMPLETE_PEERS。
6. 内嵌 checkpoint 或其签名被篡改，预期拒绝。
7. 出现未配置节点，预期 INCOMPLETE_PEERS。

### 失败与修正
本阶段未出现失败的 NCA-1.5l CI 运行。最初 PR 以 main 为 base，差异会重复包含尚未合并的 PR #9；随后将 PR #10 改为以 `research/nca-1-5k-persistent-ledger` 为 base，并将该 base 加入 pull_request 触发分支列表。这样 PR #10 只呈现 NCA-1.5l 相对 NCA-1.5k 的增量。Run #155 在最终实现 HEAD 上通过。

### 局限
- receipt 证明密钥签署了“我保留了该检查点”的声明，不证明节点真的持久保存。
- 仅独立验证内嵌 checkpoint 的签名和字段，不重建完整 checkpoint authority 历史链；完整历史链验证仍需独立交换 authority checkpoint log。
- 不同 source_id 不证明现实组织、人员、设备或管理权限独立。
- 同序号不同 head 证明存在冲突签名视图，不证明哪一个正确。
- 较旧视图可能来自离线、延迟、分区或回退，当前只报告 STALE_OR_BEHIND。
- 没有节点发现、网络协议、重试、共识、quorum、拜占庭容错、全局防重放存储或自动恢复。
- 没有可信时间戳、密钥轮换集成或 FactMemory 集成。

### 儿童学习故事素材
三所学校图书馆各自保存一张签名纸条，写着共同借阅记录最后一页的编号和指纹。两所图书馆都报告第12页且指纹一致，第三所只报告第9页。我们可以说第三所落后了，但不知道它是断网了，还是有人给它看了旧纸条。如果两所图书馆都报告第12页，却指纹不同，就说明有人签署了互相冲突的版本。

动画分镜：① 两所图书馆交换签名检查点；② 同一序号、不同指纹，出现“视图冲突”；③ 一所图书馆离线，恢复后报告较旧检查点；④ 屏幕显示“落后，原因未知”，而不是“攻击已确认”。

互动问题：如果一所图书馆报告的页码更旧，我们能证明它的记录被人回滚了吗？不能，它也可能只是断网了。图书馆纸条只是教学类比，不是密码学协议本身。

### 实测结果
- 两个节点报告同一检查点：CONSISTENT。
- 同一账本同一序号报告不同链头：EQUIVOCATION。
- 一个节点报告较旧序号：STALE_OR_BEHIND，rollback_proven=false。
- NCA-1.5l 评价器 3/3 断言通过；单元测试 196/196；Run #155 全部成功。

### 下一步
第二阶段研究 retainer receipt log 的链头如何通过另一条独立路径交换，进而检测 receipt log 自身回退。仍不把协议称为分布式共识。

---

## 2026-12-01 — NCA-1.5m 独立锚定节点回执链头（实现与CI通过）

### 问题与拆解
NCA-1.5l 能交换检查点保留回执，但 retainer 自己的 receipt log 仍可能只展示旧前缀。NCA-1.5m 研究另一个节点是否可以保留某条完整签名 receipt envelope，日后用它比较 retainer 重新展示的链头。拆分为：① witness 签署对 receipt head 的观察；② attestation 绑定完整 receipt envelope 与哈希；③ 验证 retainer 当前链、witness 自身 attestation 链、内嵌 receipt 签名和 checkpoint 签名；④ 比较当前链头与先前独立保留的 head；⑤ 区分旧前缀、新未锚定尾部、同序号不同签名和见证自身观察倒退。

### 假设与决策
假设A：如果 witness 独立保留 retainer 在序号N的有效签名 receipt，之后 retainer 只展示小于N的有效前缀，则可以证明“当前展示低于此前已见证声明”。假设B：这仍不能区分传输不完整、离线恢复、同步延迟和物理存储回退。假设C：如果 retainer 对同一 receipt sequence 签署了两个不同有效 envelope，则可证明其密钥产生了冲突签名声明。

决定：新增 `nca/receipt_head_anchors.py`，witness 用自己的 Ed25519 key 签署完整 receipt envelope 的 attestation。每个 witness 使用一条全局 attestation 链，可以覆盖多个 retainer；验证某个 retainer 时，先验证整条 witness 链，再筛选目标 retainer 的观察。所有报告均保持 `rollback_proven=False` 和 `independence_proven=False`。

### 实现
- 新增 `create_retainer_head_attestation()`：见证节点对完整 receipt envelope 签署保留声明。
- 新增 `verify_retainer_receipt_head()`：验证当前 retainer receipt chain、witness attestation chains、内嵌 receipt 与 checkpoint 签名和字段绑定，再比较链头。
- 新增状态：MATCHES_ATTESTED_HEAD、BEHIND_PREVIOUSLY_ATTESTED_HEAD、UNANCHORED_NEW_HEAD、RETAINER_EQUIVOCATION、WITNESS_VIEW_REGRESSION、INCOMPLETE_WITNESSES、NO_EXTERNAL_HEAD_ANCHOR、INVALID_WITNESS_CHAIN、INVALID_WITNESS_ATTESTATION。
- 新增10个机制测试（含共享 witness 全局 attestation 链覆盖多个 retainer）和独立评价器。
- 新增中英文协议文档、README入口、CI evaluator和artifact上传。
- 分支：`research/nca-1-5m-receipt-head-anchors`，从已验证 NCA-1.5l handoff HEAD `4bb9b587b1571fefd4bc4864dc39f8362abae82f` 创建。
- PR #10 仍开放且未合并；NCA-1.5m 将以 PR #10 分支为 base，保持增量堆叠。

### 实验设计
1. 当前链头与 witness 保留头完全相同：MATCHES_ATTESTED_HEAD。
2. 当前展示有效旧前缀：BEHIND_PREVIOUSLY_ATTESTED_HEAD，rollback_proven=false。
3. 当前链头比 witness 已知头更新：UNANCHORED_NEW_HEAD。
4. 同一 retainer 序号出现两份不同有效签名 receipt：RETAINER_EQUIVOCATION。
5. 两个 witness 分别保留同序号不同签名 receipt：RETAINER_EQUIVOCATION。
6. witness 后续签署较低 receipt sequence：WITNESS_VIEW_REGRESSION。
7. 缺少配置 witness：INCOMPLETE_WITNESSES。
8. 篡改 witness attestation：拒绝。
9. 单一 witness 全局链覆盖多个 retainer：验证目标 retainer 时仍能正确过滤。

### 失败与修正
代码复核时主动修正了两处边界：第一，内嵌 receipt 不仅要验自身签名，还必须验证其内嵌 checkpoint 签名及 receipt/checkpoint 字段一致性；第二，witness 使用全局 attestation 链时，不能因为链中包含其他 retainer 的有效观察就判错，因此现在先验证完整 witness 链，再按目标 retainer 和 ledger 过滤。新增共享 witness 链回归测试。Run #164 在最终 HEAD 上通过，未出现 NCA-1.5m 失败 CI。

### 局限
- witness 签名只证明密钥签署了观察声明，不证明实际持久存储。
- 当前展示旧前缀低于先前见证 head，只能证明展示落后；无法证明回退原因。
- 同序号不同 receipt envelope 证明有效冲突签名声明，但无可信时间/顺序证据时不能判定哪一个先被实际提供。
- 新 head 高于所有 witness attestations 时只是未锚定，不是无效。
- witness 公钥注册与现实身份映射仍为可信输入，不同 source_id 不证明现实独立。
- 未实现网络传输、节点发现、持久化后端、共识、quorum、拜占庭容错、可信时间戳或 FactMemory 集成。

### 儿童学习故事素材
图书馆 A 请图书馆 B 保存一张密封并签名的借阅记录末页。后来 A 拿出一张更旧的末页。B 可以说：“这张比我保存的那张旧。”但 B 无法知道 A 是丢了后面的纸、还没同步，还是有人把存储回退了。

动画分镜：① A 把第8页回执交给 B；② B 签名并保存副本；③ A 后来只拿出第5页；④ B 比较后标记“比之前见证的记录旧”；⑤ 屏幕列出“离线 / 传输不完整 / 存储回退”三个尚不能确定的原因。

互动问题：知道页码更旧，就能知道它为什么缺失吗？不能。图书馆故事只是教学类比，不是密码学实现。

### 实测结果
- 最终 HEAD：`7e4fdf660a00aa76d568f311c4869ab688f576e7`。
- PR #11 Actions Run #164 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46653957447。
- 全量单元测试 206/206 通过，所有历史实验步骤通过。
- NCA-1.5m evaluator 3/3 断言通过：MATCHES_ATTESTED_HEAD、BEHIND_PREVIOUSLY_ATTESTED_HEAD、UNANCHORED_NEW_HEAD。
- 评价器明确保持 `rollback_proven=false`、`independence_proven=false`。
- Artifact `nca-1-5m-receipt-head-anchor-results`，ID `15492146567`。

### 下一步
研究 witness attestation log 自身的独立锚定，避免无限递归地为每个签名链再建立一条未经锚定的签名链；需要明确选择有限信任根/外部存储假设。

---

## 2026-12-01 — NCA-1.5n 有限信任根与见证日志锚定

### 问题与拆解

NCA-1.5m 的 witness attestation log 也需要外部锚定。如果每个 witness 都必须再由另一个 witness 见证，就会形成无限递归。需要选择一个明确的有限信任边界，并区分“根密钥签名有效”“根日志与外部副本一致”和“根日志确实是全局最新”这三个不同命题。

拆解为：
1. 建立带外固定的离线根公钥。
2. 根签名绑定 witness source identity、attestation sequence 和 exact envelope hash。
3. 一个根日志可以为多个 witness identity 锚定链头。
4. 根密钥轮换必须由当前 active key 签署，并绑定 successor key ID 与精确公钥。
5. 外部保留的 root-head copies 用于比较根日志展示，不将副本数量误当现实独立性证明。
6. 测试 witness log 的旧前缀、锚定位置分叉、未锚定尾部、根日志截断、冲突副本和轮换边界。
7. 定义 root key 丢失/泄露时的恢复边界，不虚构密码学连续性。

### 假设与决策

假设A：由操作者通过带外流程固定一个离线 Ed25519 root public key，可以形成有限信任起点，不需要更高一级 witness。

假设B：root-signed anchor 可验证 witness log 的精确前缀；如果展示链在已锚定序号处哈希不同，即使后面继续追加了有效记录，也应报告分叉，而非普通未锚定尾部。

假设C：root log 本身可通过外部保存的 head hash 副本进行比对，但“匹配一个提供的副本”并不证明世界上不存在更新声明。

决定：新增独立模块，不把 root 设计成另一个 peer node。使用一个 operator-pinned offline root key；root statement chain 支持 WITNESS_LOG_ANCHOR 和 ROOT_KEY_ROTATION。一个 root log 可以保存多个 witness 的锚点，每个 witness 分别维护不倒退的 latest anchor。root key 丢失且没有 backup/pre-enrolled recovery key 时，必须 out-of-band 重新注册并开启新 trust epoch，不能伪造连续性。

### 实现

- 新增 `nca/trust_root.py`：
  - `create_witness_log_anchor()`：root 签署 witness identity、sequence、head envelope hash。
  - `create_root_key_rotation()`：当前 active root key 授权 successor key ID 和 raw Ed25519 public key。
  - `verify_root_anchored_witness_log()`：验证 root log、轮换链、retained root copies 和目标 witness log。
  - `RetainedRootHead`、`TrustRootReport`：显式表示副本和双层验证结果。
- 新增 `tests/test_trust_root.py`：16 个机制测试。
- 新增 `experiments/evaluate_trust_root.py`：6 项确定性断言。
- 新增中英文文档：`docs/NCA_15N_FINITE_TRUST_ROOT.md`、`docs/NCA_15N_FINITE_TRUST_ROOT.zh-CN.md`。
- 更新 CI，运行 evaluator 并上传 `nca-1-5n-finite-trust-root-results`。
- 更新 README 和 DEVELOPMENT_MEMORY。
- PR #12：https://github.com/xinghunbuxiu/nca/pull/12，base 为 `research/nca-1-5m-receipt-head-anchors`，保持增量堆叠；没有合并 PR #1–#11。

### 实验与实测结果

- 最终验证 HEAD：`50e4bb45b37c8714412684ec526c6f68fa6343df`。
- PR Actions Run #199 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46659122380。
- 同一 HEAD 的 push Run #198 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46659110751。
- 全量单元测试 222/222 通过；所有历史实验步骤和 NCA-1.5n evaluator 均通过。
- Artifact `nca-1-5n-finite-trust-root-results`，ID `15493432537`。
- 机制覆盖包括：固定根密钥、无外部副本、witness 旧视图/新尾部、锚定序号处的有效分叉、一个根日志锚定多个 witness、root anchor 序号倒退、根日志截断、冲突副本、未锚定根尾部、授权轮换、轮换后拒绝旧 key、错误 pin、签名篡改。
- 报告始终保持 `rollback_proven=false`、`independence_proven=false`。字段 `root_head_matches_retained_copy` 只表示与所提供副本一致，不声称全局最新。

### 失败与修正（保留）

- Run #171/#172 在初始实现中发现：错误 root pin 被分类为 INVALID_ROOT_KEY_TRANSITION，而不是 UNTRUSTED_PINNED_ROOT。修正为要求 root log 第一条 statement 必须由 pinned key 签署。
- Run #175 发现：将 root_latestness_proven 改为更准确的 root_head_matches_retained_copy 后，测试仍引用旧字段。同步更新测试和 evaluator，避免把“匹配外部副本”夸大成“全局最新性证明”。
- Run #185/#186 的多 witness / anchor regression 用例暴露：旧实现只保存单个 latest_anchor，会在 root log 后续为另一个 witness 写入锚点时覆盖前一个 witness；也未拒绝同一 witness 的锚点序号倒退。改为按 witness identity 独立维护锚点，并拒绝倒退或同序号冲突。
- 随后的 Run #187/#188 暴露：上述重构后，INVALID_WITNESS_LOG 分支仍引用已移除的局部变量 latest_anchor。改为在验证 witness chain 前按 witness identity 取得 target_anchor。
- 新增 fork regression：如果当前 witness log 在 root 已锚定序号处哈希不同，即使它有更高序号有效尾部，也必须报告 WITNESS_LOG_ANCHOR_MISMATCH。不能只比较当前最后一条记录。
- 修正后的 Run #193/#194 和最终 Run #198/#199 均成功。所有失败运行保留，不删除、不覆盖。

### 局限

- 离线 root key 是单一高价值信任权威；安全保管、身份映射和首次 pin 的真实性依赖操作者流程。
- root-head copy equality 不证明没有更新声明存在于其他地方；多个副本若由同一管理员控制，也不证明治理独立。
- root key rotation 由旧 active key 授权。若 key 已丢失/泄露且无预注册 recovery key 或可用备份，需要 out-of-band 新 trust epoch；本阶段没有实现 recovery-key quorum。
- 未实现公开透明日志服务、跨组织回执协议、可信时间戳、硬件密钥保管、自动恢复 quorum、网络发现/传输、共识或拜占庭容错。
- 签名不证明 witness 物理持久化、观察真实发生、事实正确或来源现实独立。
- 不接入 FactMemory。

### 儿童学习故事素材

学校把一把主印章钥匙放在离线保险柜里。校长用它签署图书馆见证笔记本的最后页码和指纹。学校另外两个办公室把这张签名纸条分别保存在不同保险柜里。如果图书馆后来拿出更旧的一页，校长的签名记录可以说明这页落后了。两个办公室的副本还能帮助发现校长自己的记录本是否被截短。但大家仍然需要决定谁有资格保管主钥匙。

动画分镜：
1. 图书馆持续写入见证记录。
2. 离线学校密钥签署笔记本的精确链头。
3. 两个不同办公室保留根链头副本。
4. 新根密钥由旧根密钥签署轮换事件授权。
5. 旧密钥在轮换后再次签署，被拒绝。
6. 如果笔记本在已经锚定的页码处被换成另一条分叉历史，即使后面页码更高，也要标记“历史不匹配”。
7. 外部副本缺失时显示“与外部副本的一致性未知”，而不是“安全”。

互动问题：一把钥匙被称为根密钥，就能证明持有人诚实吗？不能。它只表示系统选择这把钥匙作为信任起点。学校故事是教学类比，不是密码学协议本身。

### 下一步

NCA-1.5n 已经给出有限信任边界。不要继续增加 witness 层。除非出现真实部署中的明确故障，不再扩展这一套信任基础设施。下一阶段应转入 NCA-2.0：原始观察到概念形成、关系发现、假设生成、预测验证和知识修正的最小核心认知闭环。先做可控小实验，不先做聊天外壳，不加载预训练模型或调用外部 LLM API。

---

## 2026-12-01 — NCA-2.0a 从无标签数值观察形成概念候选

### 背景复核

NCA-1.5n 建立有限信任根后，基础设施阶段先收尾，转入核心认知研究。复核历史记录发现 NCA-0.4 曾做简单数值概念聚类，在构造数据上报告 purity=100%；NCA-0.5 报告 purity/coverage/order stability=1.0，但当时“组合”只是相邻 concept ID 的组合，不是语义组合；NCA-0.6 的 drift 未触发，merge 行为不完整。当前主干代码中没有可直接复用的旧 concepts 模块，因此新建 NCA-2.0a 实现，并把历史结果视为早期玩具实验，不作为当前基准。

### 问题与拆解

核心问题：不给系统类别标签、不指定概念数量，只给一批原始数值观察，它能否形成重复模式，并把新观察映射到已形成的概念候选？还必须识别离群和歧义，避免强制归类。

拆为：
1. 设计无标签观察数据结构，只包含 ID 和数值向量。
2. 选择一个透明、确定性、无需预设簇数量的基线算法。
3. 概念候选必须有最小支持量；单例/小簇保持未确认。
4. 新观察支持 PREDICTED / UNKNOWN / AMBIGUOUS。
5. 用训练集隐藏标签之外的 held-out 数据评价；标签只由 evaluator 保存，绝不传入 learner。
6. 比较 pairwise precision/recall、留出准确率/覆盖率、输入顺序稳定性、离群拒绝和朴素基线。
7. 明确算法、数据尺度、复杂度和不能推导的结论。

### 假设与决策

假设A：在尺度相同且群组明显分离的合成数值空间中，完全链接层次聚类可以不指定簇数量而恢复重复群组。

假设B：如果输入顺序改变后分组发生变化，概念形成可能依赖偶然顺序；因此要求确定性 tie-break 和 order invariance 测试。

假设C：距离太远的观察应保持 UNKNOWN；等距接近两个概念时应保持 AMBIGUOUS。

决定：先用标准 complete-link agglomerative clustering 作为可解释基线。它不是 NCA 发明的新算法，也不代表语义理解。使用普通欧氏距离，不做自动尺度归一化，初期数据所有维度同尺度；批处理、max_observations=128。暂不实现在线更新、稳定语义 ID、概念关系图或语言输入。

### 实现

- 新增 `nca/concepts.py`：
  - `Observation(observation_id, values)`，只含 ID 和有限数值向量，无 label 字段。
  - `Concept`：成员 ID、中心向量、半径、支持量、各维度上下界。
  - `ConceptLearner`：完全链接聚类、最小支持门槛、确定性输入排序/平局处理、数量上限。
  - `predict`：PREDICTED / UNKNOWN / AMBIGUOUS。
- 新增 `tests/test_concepts.py`：14 个机制测试。
- 新增 `experiments/evaluate_concepts.py`：11 项评价断言；hidden labels 只在 evaluator 端使用。
- 新增中英文文档：`docs/NCA_20A_UNSUPERVISED_CONCEPTS.md`、`docs/NCA_20A_UNSUPERVISED_CONCEPTS.zh-CN.md`。
- CI 增加 evaluator 和 artifact：`nca-2-0a-unsupervised-concepts-results`。
- README 增加双语入口和运行命令。
- PR #13：https://github.com/xinghunbuxiu/nca/pull/13；branch `research/nca-2-0a-unsupervised-concepts`；base PR #12 的 `research/nca-1-5n-finite-trust-root`；保持 stacked PR，不合并此前 PR。

### 实验设置与证据

- 4维数值观察；3个隐藏群组，每组20条训练观察；4条孤立异常；30条留出观察；高斯噪声标准差0.4。
- learner 只看到 64 条训练观察的 ID 和数值，不知道3个隐藏群组，也没有接收标签或目标簇数。
- complete-link distance threshold=2.5；min_support=3；max_observations=128。
- 最终实现 HEAD：`2cb13027f0f654fefaf78175a5c50aaf0d3a5187`。
- PR Actions Run #212 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46660654942。
- Push Actions Run #211 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46660641270。
- 全仓库 236/236 单元测试通过；NCA-2.0a evaluator 11/11 断言通过；所有历史 CI evaluator 均通过。
- 训练数据形成3个概念，每个支持数20；pairwise precision=1.0、recall=1.0，570 true-positive pairs，0 false-positive pairs，0 false-negative pairs。
- 30/30 held-out observation 正确分配，accuracy=1.0、coverage=1.0。
- 反转和随机打乱输入顺序后，分区完全相同。
- 4条孤立训练观察保持未分配；远距离新观察返回 UNKNOWN。
- 单簇朴素基线 precision=0.3220339、recall=1.0；本算法在该合成几何数据上 precision=1.0。
- Artifact `nca-2-0a-unsupervised-concepts-results`，ID `15494127714`。

### 失败与修正（保留）

- Run #206/#207/#208 发现 `test_far_novel_observation_returns_unknown` 把 `fit()` 的返回值（concept tuple）赋给 learner 变量，导致调用 predict 时出现 tuple 没有 predict 方法。修正为先创建 learner，再调用 fit；这是测试夹具错误，不是聚类机制错误。
- Run #209/#210 的单测和 evaluator 通过后，检查 evaluator 输出发现“单簇基线”误用了模型自己的 TP/FP/FN，因而错误报告 precision=1.0。这个比较基线计算不正确，即使测试已绿也不能接受。修正为按所有已分配样本对数独立计算全放一簇的 precision，并新增 beats_single_cluster_baseline 断言。
- 修正后的 Run #211/#212 全部通过。保留前面的失败运行和评估器缺陷，不删除历史记录。

### 局限

- 这是标准几何聚类，不是新认知算法；concept 在本阶段只是有支持量的数值群组。
- 合成群组刻意分离、维度同尺度；现实重叠和分布漂移尚未测试。
- 普通欧氏距离没有自动尺度归一化；尺度变化会影响结果。
- 完全链接为批处理算法，最坏 O(n^3)；当前限制128条。
- 概念 ID 派生自最小成员 observation ID，群组成员改变时 ID 可能变化。
- 未实现流式学习、概念合并/分裂、漂移检测、缺失维度、噪声鲁棒性、关系发现、假设生成、预测验证或主动学习。
- 不证明语义理解、中文理解、因果发现或通用智能。

### 儿童学习故事素材

孩子拿到一堆没有标签的神秘积木。测量台为每块积木记录四个数字，但没有人告诉孩子它属于哪个盒子。孩子把测量结果接近的积木放在一起；离得很远的积木先标记为“还不确定”；同时接近两个盒子的积木标记为“有歧义”。

动画分镜：
1. 展示无标签积木和四个测量仪表。
2. 把测量结果相近的积木配对。
3. 只有当两个组之间所有样本都满足距离限制时才合并。
4. 孤立积木留在已确认概念之外。
5. 用学到的概念测试新积木。
6. 展示一块积木同时接近两个组，提醒孩子保留歧义。

互动问题：两块积木测量结果相似，就能证明它们意思相同吗？不能。几何相似不等于语义相同。积木故事是教学类比，不是语义理解机制。

### 下一步

NCA-2.0b 先不要急着增加语言输入或聊天界面。优先做对抗性几何实验：群组重叠、尺度变化、无关维度、缺失测量、噪声扫描和分布漂移；与单链接、质心阈值、最近邻基线比较。根据失败案例决定是否需要尺度归一化、密度机制或不确定性校准。只有在概念形成稳定后，才增加概念关系和预测性学习。

 
---

## 2026-12-01 — NCA-2.0b 概念形成对抗性评估

### 问题与拆解

NCA-2.0a 在刻意分离、同尺度的合成数据上通过，但这不足以说明概念形成稳健。本阶段不先修改生产学习器，而是攻击其数据假设：
1. 一个测量维度单位扩大 1,000 倍；
2. 加入8个高方差无关维度；
3. 让三个群组彼此重叠；
4. 扫描噪声强度；
5. 训练后移动一个群组中心；
6. 输入缺失测量；
7. 在相同数据上比较 complete-link、single-link、centroid-link。
同时确保 pairwise 指标将未分配观察按单例计入，不能把未分配样本从 recall 中删除。

### 假设与决策

- H1：原始欧氏距离会受单位尺度影响，某一维度放大后会主导距离。
- H2：只使用训练集计算的 z-score 可修复单位不一致，但不能自动识别无关维度。
- H3：无关维度和重叠分布会暴露固定阈值聚类的弱点。
- H4：分布漂移会让基于旧概念中心的预测覆盖率下降。
- H5：缺失数据必须显式拒绝，不能默默将 NaN 当作零。
- 决策：本阶段只增加 evaluator 和对照基线，不改生产 `ConceptLearner`。标准化只在 evaluator 端使用训练集统计量，不能使用测试集统计量。

### 实现

- 新增 `experiments/evaluate_concept_robustness.py`。
- 新增 `tests/test_concept_robustness.py`（4项测试）。
- 新增双语文档 `docs/NCA_20B_ADVERSARIAL_CONCEPTS.md`、`docs/NCA_20B_ADVERSARIAL_CONCEPTS.zh-CN.md`。
- CI 增加 NCA-2.0b evaluator 和 artifact `nca-2-0b-adversarial-concepts-results`。
- README 更新 NCA-2.0b 当前状态、文档链接和运行命令。
- PR #14：https://github.com/xinghunbuxiu/nca/pull/14；branch `research/nca-2-0b-adversarial-concepts`；base 为 NCA-2.0a PR #13 的 branch；open/unmerged。

### 实验结果

最终实现 HEAD：`72b72a314acfd4c78eb16873e753ad5d32bfac8d`。
- PR CI Run #232 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46662891286。
- Push CI Run #231 成功：https://github.com/xinghunbuxiu/nca/actions/runs/46662881053。
- 全仓库 240/240 单元测试通过；NCA-2.0b evaluator 8/8 assertions 通过。
- Artifact `nca-2-0b-adversarial-concepts-results`，ID `15495641487`。

关键结果：
- 基础控制组54条观察，形成4个概念（真实隐藏群组3个）；pairwise precision=1.0、recall=0.878；30/30留出样本正确分配。说明即使无对抗变化，complete-link也可能拆分群组。
- 一个维度放大1,000倍后，原始欧氏距离形成0个概念，pairwise recall=0，30/30留出样本均UNKNOWN。
- 使用训练集统计量做z-score后，形成5个概念；训练 pairwise precision=1.0、recall=0.684，但留出集30/30正确且coverage=1.0。注意：留出分类恢复，不等于训练概念分区恢复。
- 增加8个标准差4.0的无关噪声维度后，形成0个概念，54条全部未分配。
- 重叠群组（中心(0,0)/(2.4,0)/(0,2.4)，sigma=0.9）形成9个概念；precision=0.671、recall=0.231，52个错误合并对、353个漏分对。
- 分布漂移：一个群组中心从(6,0,6,0)移至(10,0,6,0)，留出覆盖率从1.0降至0.667；10/30 UNKNOWN。
- 缺失测量作为非有限数值被明确拒绝，没有自动插补。
- 链接算法对比：基础控制组上single-link和centroid-link均得到3组、precision/recall=1.0/1.0；complete-link得到4组、precision=1.0、recall=0.878。
- 噪声扫描sigma=0.2/0.4时precision/recall均1.0；sigma=0.7 recall=0.301；sigma=1.0 recall=0.120；sigma=1.4 recall=0.065。Precision仍为1.0，因为complete-link主要拆分或拒绝样本，较少错误合并。

### 失败与修正（保留）

- Run #226/#227/#228：新pairwise测试错误地把未分配观察的FN数量写成2、Recall写成1/3。检查定义后确认：两个真实同组对中一个被正确聚类，一个因第二个成员未分配而漏分，因此FN=1、Recall=1/2。修正测试预期。该失败是测试算术错误，不是实现错误。
- Run #229/#230：对抗评价器本身运行成功，但两个断言过严/评价维度错误。基础控制组真实Recall=0.878，说明 complete-link 对18条/组样本拆分，故将“控制组保持强表现”的最低Recall阈值改为0.85，并保留真实指标；z-score在训练pairwise Recall只有0.684，但held-out accuracy/coverage为1.0，所以“恢复尺度场景”断言应按留出预测指标判断，同时在结果中保留训练分区退化。
- Run #231/#232 在最终 HEAD 全部成功。前序失败运行不删除。

### 研究解释与限制

- 当前complete-link是保守算法：在这组数据上precision高，但recall损失明显；单链接和质心链接在干净控制组表现好，不能推断其在重叠、链式噪声下更优。
- z-score能修复单位不一致，但不能进行特征相关性学习。给无关维度标准化反而可能赋予它同等影响力。
- 8个无关维度令系统完全无法形成概念，表明固定阈值和原始欧氏距离对维度噪声非常脆弱。
- 重叠场景中Precision和Recall同时下降，固定阈值不能解决真实分布重叠。
- 高噪声下Recall急剧下降，complete-link宁可拆分/拒绝，也不轻易合并。
- 漂移时UNKNOWN保护了不确定性，但没有自适应能力。
- 缺失数据不支持；当前只明确拒绝。
- 仍然只是合成数值实验，不证明语义概念、语言理解、因果发现或通用智能。

### 儿童教学素材

孩子用四把尺子给积木分类。有人把其中一把尺子从厘米换成毫米，数字变大1000倍，所有积木看起来都不一样了。孩子先按训练积木的统计情况把单位调回合理范围，发现分组恢复了一部分。但后来又增加八个乱跳的测量仪表，孩子发现“把数字调成差不多大小”并不等于知道哪些仪表有用。最后积木组彼此靠近、噪声变大，孩子选择把不确定的积木放在待确认区。

动画分镜：
1. 三组积木和四个测量仪表。
2. 一把尺子数值放大1000倍，原分类崩溃。
3. 只根据训练积木计算单位缩放，留出分类恢复但训练组仍有拆分。
4. 加入八个无关噪声仪表，系统无法确认概念。
5. 让三组积木靠近并增加噪声，出现错分和漏分。
6. 移动一个群组，旧系统对新位置返回UNKNOWN。
7. 展示三种算法在当前控制组的差异，强调没有万能算法。

互动问题：把所有测量仪表的数字范围调成一样，就代表每个仪表都重要吗？不是。单位一致和信息有用是两个不同问题。积木故事只是教学类比，不是算法机制本身。

### 下一步 NCA-2.0c

根据本阶段失败，下一步先研究“无标签特征相关性/维度选择”和“尺度稳健性”，不要直接上语言。需要设计一个不使用隐藏标签的维度筛选机制，并用独立隐藏标签评价；同时加入高维无关噪声、相关冗余维度、尺度极端值、不同噪声分布。比较原始欧氏、训练集z-score、稳健尺度估计、无监督低方差/高方差筛选等。注意：低方差不等于无关，高方差也不等于有用，任何筛选规则都必须接受反例测试。


---

## 2026-12-01 — NCA-2.0c 无标签特征相关性与测量几何

### 问题与拆解

NCA-2.0b 发现：z-score 能修复某些单位尺度问题，却不能判断维度是否有用；多个高方差无关维度仍会压过信号。本阶段的问题是：在不把隐藏类别标签泄漏给预处理的前提下，能否找到更稳健的测量几何？哪些“特征相关性”问题本身无法从无标签数据中识别？

拆为：
1. 比较 raw、训练集 z-score、训练集 robust scaling。
2. 研究相关性过滤能否移除重复测量。
3. 用高方差 top-k 和低方差 top-k 构造相反方向的失败案例。
4. 使用隐藏标签只在留出集评分，不参与任何拟合。
5. 检查数据拆分是否让每个群组都出现在训练和留出部分。
6. 使用不依赖聚类标签映射的留出 pairwise distance AUC 评价几何排序。
7. 明确区分尺度估计、冗余检测与任务相关性发现。

### 假设与决策

- H1：训练集 robust scaling 在含高方差独立噪声的当前合成机制中，可能比 raw 和 z-score 更稳健。
- H2：低方差维度可以包含唯一有效信号，因此低方差筛选不应被视为通用删除规则。
- H3：高方差维度可能是无关噪声，因此高方差 top-k 不应被视为通用重要性规则。
- H4：无监督相关性过滤可以发现近似重复测量，但不能区分独立信号与独立噪声。
- H5：预处理只允许使用训练观察；留出标签仅用于评价。

决定：生产 `nca/concepts.py::ConceptLearner` 不变。所有比较均放在 evaluator 中。暂不引入监督式特征选择，也不构造一个未经验证的“无监督相关性分数”。先明确哪些可识别，哪些需要额外假设。

### 实现

- 新增 `experiments/evaluate_feature_relevance.py`：
  - raw、z-score、median/MAD robust scaling；
  - 训练集 Pearson 相关冗余过滤；
  - 最高方差 top-3、最低方差 top-3 对照；
  - signal+noise、low-variance-only、high-variance-noise、redundant 四种合成场景；
  - 留出 pairwise distance AUC，平局按0.5计；
  - 显式协议字段与边界断言。
- 新增 `tests/test_feature_relevance.py`，验证拆分覆盖、训练集拟合、相关冗余过滤、方差对照、AUC与平局定义。
- 新增中英文文档 `docs/NCA_20C_FEATURE_RELEVANCE.md`、`docs/NCA_20C_FEATURE_RELEVANCE.zh-CN.md`。
- 更新 `.github/workflows/ci.yml`，将评价器加入CI并上传 `nca-2-0c-feature-relevance-results` artifact。
- 更新 README 研究入口。
- 新分支：`research/nca-2-0c-unsupervised-feature-relevance`。
- PR #15：https://github.com/xinghunbuxiu/nca/pull/15，base 为 NCA-2.0b 分支，保持 stacked PR；open/unmerged。

### 实验设置与实测结果

- 每个场景共72条观察，固定随机拆分为50条训练、22条留出；三组隐藏群体均在两部分出现。
- 预处理与筛选不接收标签；训练统计量只由训练数据计算；留出标签只用于 AUC。
- PR CI Run #249：https://github.com/xinghunbuxiu/nca/actions/runs/46667709218，成功。
- 全仓库246项单元测试通过；所有历史评价器与新 NCA-2.0c evaluator 均通过。
- Artifact：`nca-2-0c-feature-relevance-results`，ID `15497522611`。
- 已验证 HEAD（该次CI）：`25e121f9276e8aece4af7d94e4e95fbd052194a8`。

留出 pairwise distance AUC：

| 场景 | Raw | Z-score | Robust | 相关冗余过滤 | 最高方差 top-3 | 最低方差 top-3 |
|---|---:|---:|---:|---:|---:|---:|
| 信号 + 6个高方差噪声 + 1个重复维度 | 0.470 | 0.733 | 1.000 | 1.000 | 0.448 | 1.000 |
| 仅低方差信号 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 高方差噪声 + 低方差信号 | 0.568 | 0.725 | 1.000 | 1.000 | 0.626 | 1.000 |
| 相关冗余测量 | 1.000 | 0.999 | 1.000 | 1.000 | 1.000 | 0.903 |

解释：
- Robust scaling 在这些固定数据场景中改善距离排序，但单一随机种子不能支持普遍性结论。
- 高方差 top-3 在含高方差噪声场景中低于低方差 top-3；方差大小不等于任务相关性。
- 低方差信号场景证明小数值幅度并不代表无信息；robust scaling 保留了这一信号。
- 相关冗余过滤在冗余场景将维度从5降为3，AUC仍为1.0；它只能识别近似重复维度，不能删除所有独立噪声。
- Z-score 会把噪声维度也标准化，并不会自动去噪。

### 失败与修正（保留）

- 初始 CI Run #242/#243 失败：低方差信号测试设定噪声标准差0.008，留出 AUC 实测约0.893，未达到测试断言0.95。
- 检查后确认这是测试数据生成时信号间距与观测噪声比例不足，而不是 scaler 读取了标签或使用了留出数据。
- 将该受控反例的噪声标准差从0.008调整为0.003，使“低方差但可区分”这个特定测试前提成立；随后 Run #244/#245 在HEAD `28a5464b688a4077861a54888091a0b3187cf9b4` 通过。
- 后续加入 AUC 平局计半分的独立测试，以及 evaluator 断言。失败运行保留，不删除。
- 不能把降低噪声说成算法能力提升；它只是把合成控制条件明确化。

### 局限

- 四个场景、一个固定随机种子，样本规模小。
- 没有进行多随机种子置信区间/方差估计。
- 尚未覆盖重尾噪声、极端离群值污染、强相关噪声群、维度数增长曲线和分布漂移。
- Pearson 相关过滤是线性冗余启发式，可能漏掉非线性重复关系；保留顺序也会影响被删维度。
- 仅凭无标签观测，独立通道可能是独立信号，也可能是独立噪声；没有额外结构假设、监督信号或干预，不能普遍识别任务相关性。
- Pairwise distance AUC 是几何排序指标，不是概念聚类准确率，也不是现实语义价值。
- 不修改生产学习器；不证明自然语言理解、因果发现或通用智能。

### 儿童学习故事素材

孩子有几台测量仪器。一台小仪器的数字变化很小，却能稳定地区分三种积木；另一台仪器数字跳得很大，只是随机噪声；还有两台仪器总是报出几乎相同的读数。孩子学会：变化大不代表有用，变化小不代表没用，重复测量也不等于两份独立证据。

动画分镜：
1. 展示无标签积木和多台测量仪器。
2. 小幅度仪器稳定地区分积木组。
3. 高幅度噪声仪器剧烈跳动，却不能区分组别。
4. 两台高度相关的仪器展示近似重复读数。
5. 高方差 top-k 选中噪声、低方差过滤可能删掉信号。
6. 最后展示“信息不足”：不能凭空知道独立通道究竟是独立信号还是独立噪声。

互动问题：哪台仪器数字变化最大，就一定最有用吗？不一定。仪器和积木只是教学类比，不是NCA内部机制。

### 下一步

NCA-2.0d 优先补齐 NCA-2.0c 的稳健性证据：多随机种子、重尾噪声、极端离群值污染、相关噪声、维度数扩展、分布漂移。比较 robust scaling 是否在这些变化下仍然有效；如失败则记录边界。不要急着把 robust scaling 固化进生产 ConceptLearner。独立噪声与独立信号的可识别性问题需要单独设计带明确假设的实验。


### 最终文档核对与最新 HEAD 验证

- 复核 evaluator 后发现总样本数为72（每组24），实际固定拆分是50条训练、22条留出，而不是72条训练加30条留出。已修正中英文研究文档和本日志；所有 AUC 数值均来自该50/22拆分。
- 最终 handoff/evaluator HEAD：`69ea8882d8a56a1bebb4beef8fc3e9b19ad31449`。
- Push CI Run #263：https://github.com/xinghunbuxiu/nca/actions/runs/46668126450，成功；PR CI Run #264：https://github.com/xinghunbuxiu/nca/actions/runs/46668138844，成功。
- 最新完整单测：246/246通过；NCA-2.0c evaluator 6/6断言通过；所有历史 evaluator 及 artifact 上传步骤通过。
- 最新 artifact：`nca-2-0c-feature-relevance-results`，ID `15499101877`。
- PR #15 仍为 open/unmerged；PR #1–#15 均未执行合并。


### Handoff-only HEAD verification

- Current handoff commit `e5ded8b63a91066f5f094dbd60d3f72cf12750fa` includes the updated CURRENT_STATE summary.
- Push CI Run #267 succeeded on this exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46668349300.
- 246/246 unit tests passed; NCA-2.0c evaluator and all historical experiment steps passed.
- Artifact `nca-2-0c-feature-relevance-results`: ID `15499955238`.


- 最终 CURRENT_STATE 元数据提交前的完整 push CI Run #271：https://github.com/xinghunbuxiu/nca/actions/runs/46668521571，在 HEAD `1fdf0084968a9ca7b1fc0da8fb9dceb05b41aade` 成功；246项单测通过。
- 对应 NCA-2.0c artifact ID：`15500970332`。之后仅更新本状态/日志中的CI引用，不修改实验代码或实验数据。


---

## 2026-12-01 — NCA-2.0d 多随机种子与特征几何鲁棒性

### 问题与拆解

NCA-2.0c 的 robust scaling 在单一固定种子下表现很好，但这可能来自数据生成机制。NCA-2.0d 检查其在不同随机种子、重尾噪声、极端离群值、相关噪声、高维无关维度和分布漂移下是否稳定。

拆解：
1. 多随机种子重复，观察结果的波动。
2. 重尾噪声：Student-t(df=3)。
3. 极端离群值：每个噪声坐标3.5%概率出现幅度80的污染。
4. 相关噪声：共享潜变量叠加少量独立噪声。
5. 维度扩展：30维，仅前2维携带群组信号。
6. 分布漂移：仅改变留出数据，将第0组沿x方向向第1组移动1.8。
7. 比较raw Euclidean、训练集z-score、训练集median/MAD robust scaling。

### 假设与决策

- H1：robust scaling在多随机种子和重尾噪声下可能比raw/z-score更稳健。
- H2：极端污染可能暴露robust scaling的边界；不能假设其始终优于z-score。
- H3：相关噪声与高维无关维度可能使欧氏距离几何退化，即使每维都经过缩放。
- H4：分布漂移可能让训练期尺度失效，但本阶段只测量退化，不实现漂移检测/适应。
- H5：所有拟合仅使用训练观察，隐藏标签只用于留出评分。

决定：生产ConceptLearner不改动；本阶段只新增压力评价器。固定5个随机种子，每个场景108条训练观察和108条留出观察，6个场景共30次评估。采用pairwise distance AUC中位数/均值/范围作为几何描述统计，不将其称为聚类准确率。

### 实现

- 新增 `experiments/evaluate_feature_robustness.py`。
- 新增 `tests/test_feature_robustness.py`。
- 新增双语研究文档 `docs/NCA_20D_FEATURE_ROBUSTNESS.md`、`docs/NCA_20D_FEATURE_ROBUSTNESS.zh-CN.md`。
- CI执行评价器并上传 `nca-2-0d-feature-robustness-results`。
- 排序版AUC用二分查找计分并保留平局0.5，避免多种子实验中嵌套pair比较开销。
- 分支 `research/nca-2-0d-feature-robustness`。
- PR #16：https://github.com/xinghunbuxiu/nca/pull/16，base为NCA-2.0c分支，open/unmerged。

### 实验结果（Run #284初始成功版本）

- CI Run #284：https://github.com/xinghunbuxiu/nca/actions/runs/46673969515，成功。
- 251/251单元测试通过；NCA-2.0d evaluator passed=true。
- Artifact `nca-2-0d-feature-robustness-results` ID `15502356238`。
- 5个固定随机种子，6种场景，每种方法每个场景5次留出评分。
- 下表为五个随机种子的留出AUC中位数：

| 场景 | Raw | Z-score | Robust |
|---|---:|---:|---:|
| Gaussian基准 | 0.5830 | 0.6821 | 0.9888 |
| Student-t重尾噪声 | 0.5304 | 0.6667 | 0.8732 |
| 极端离群污染 | 0.5254 | 0.6574 | 0.6616 |
| 相关噪声 | 0.5700 | 0.6316 | 0.8816 |
| 30维高维噪声 | 0.5465 | 0.6110 | 0.9472 |
| 留出分布漂移 | 0.5721 | 0.6561 | 0.9158 |

补充观察：
- 离群污染场景下robust mean AUC=0.6446，低于z-score mean=0.6521。robust median略高于z-score，但均值落后，证明robust scaling并非普遍最优。
- 漂移场景robust median从稳定Gaussian基准0.9888下降到0.9158，下降约0.073。没有漂移检测或自动适应机制。
- 重尾、相关噪声场景中robust median仍优于raw/z-score，但只对当前合成分布成立。
- 30维结果不能外推至更高维规模。

### 失败与修正（保留）

- Run #277–#281：CI workflow YAML编辑过程曾混入字面量换行转义，逐步修正步骤行格式和artifact块；失败运行保留。
- Run #282失败：排序版AUC调用 `bisect_left`，但导入遗漏，触发NameError。补充 `bisect_left` / `bisect_right` 导入后Run #284成功。
- 初始成功版后增加了更严格的评价断言：确认离群污染场景robust mean低于z-score mean，并确认漂移场景robust median低于稳定基准。该断言变化需要最新HEAD CI复核。
- 这些修正是实验工程与评价器修正，不是算法能力提升。

### 局限

- 五个固定种子仍然很少，且场景由项目人工设计。
- 没有置信区间/显著性检验，均值、中位数和范围只是描述统计。
- AUC只反映留出距离几何排序，不代表概念聚类准确率或语义理解。
- 高维场景只到30维；没有测量更大维度的时间/内存曲线。
- 没有漂移检测、未知拒绝策略或在线适应。
- Robust scaling不是特征选择；独立噪声与独立信号的可识别性问题仍未解决。
- 生产ConceptLearner没有修改；不证明自然语言理解、因果发现或通用智能。

### 儿童学习故事素材

孩子给积木分类，先在五天里重复实验。随后仪器遇到长尾噪声、偶尔爆表的坏读数、几台一起抖动的仪器、三十台测量仪和积木测量规律变化的新环境。孩子发现：一种方法在很多天表现好，也可能在特殊情况下输给另一种；环境变了，昨天的办法也不一定可靠。

动画分镜：
1. 五张不同日期的实验记录卡。
2. 重尾噪声像偶尔出现的强风。
3. 离群值像测量仪突然爆表。
4. 相关噪声像几台仪器被同一阵风吹动。
5. 三十维仪器墙中只有两台随积木组变化。
6. 测量规律变化，旧模型分数下降，出现“需要重新检查”的提示。

互动问题：一种方法五次里大多数都很好，是否意味着它在任何环境都最好？不是。实验只覆盖了测试过的环境。仪器和积木是教学类比，不是NCA内部机制。

### 下一步

NCA-2.0e 不应继续堆叠不同scaler。优先研究“何时应当拒绝形成概念/输出UNKNOWN”：用训练数据估计局部密度、距离分布或不确定边界；在留出漂移、离群值和噪声下，比较错误自信分类与UNKNOWN拒绝之间的权衡。仍先做独立评价器，不修改生产ConceptLearner，除非实验跨场景证据支持。


### 最新严格断言与双语文档验证

- 在Run #284成功后，新增严格断言：离群污染场景 robust mean AUC 必须低于 z-score mean；漂移场景 robust median 必须低于稳定Gaussian基准。不是把robust scaling预设为获胜者。
- PR CI Run #296：https://github.com/xinghunbuxiu/nca/actions/runs/46674731287，成功；对应HEAD `d00ecc8a4bc5cd54d0450b55766cb936da7a4db1`。
- 251/251单元测试通过；NCA-2.0d评价器通过；中英文研究文档、README、开发记忆更新已包含。
- 最新验证artifact：`nca-2-0d-feature-robustness-results`，ID `15501922925`。
- 当前分支后续仅更新CURRENT_STATE交接摘要；该元数据提交仍需单独跑一次最终HEAD CI。


### 最终 NCA-2.0d HEAD 验证

- PR CI Run #302：https://github.com/xinghunbuxiu/nca/actions/runs/46675077282，成功；push CI Run #301：https://github.com/xinghunbuxiu/nca/actions/runs/46675063419，成功。
- 两次均验证HEAD `92a357acb6aae8624afc2760a0d489795780599b`。
- 251/251单元测试通过；NCA-2.0d全部5项协议断言通过，其中包含“离群污染下robust mean低于z-score mean”和“漂移下robust median低于稳定基准”。
- 最终验证artifact：`nca-2-0d-feature-robustness-results`，ID `15502237521`。
- PR #16 open/unmerged；PR #1–#16均保持开放，没有合并。


- Handoff摘要提交HEAD `af7d8302b8f9c1b22ff3a3c3afa748a8828796ec` 已通过 PR CI Run #306：https://github.com/xinghunbuxiu/nca/actions/runs/46675371437 和 push CI Run #305：https://github.com/xinghunbuxiu/nca/actions/runs/46675352522。
- Run #306再次确认251/251测试通过；artifact ID `15501568745`。此后只更新最终交接中的验证引用。


---

## 2026-12-01 — NCA-2.0e: rejection and UNKNOWN boundaries (implementation under validation)

### Question

When should an unsupervised concept learner refuse to assign a concept? A useful system must lower false confident assignments without obtaining a misleading result by rejecting every observation.

### Decomposition

1. Compare the existing fixed prototype-distance boundary.
2. Estimate local support from training-only nearest-neighbor distances.
3. Estimate ambiguity from training-only distances to the nearest and second-nearest concept prototypes.
4. Test known in-distribution observations, increased noise, far directional outliers, overlap, group drift, and a novel cluster.
5. Measure coverage and false confidence together; do not optimize one metric in isolation.
6. Keep all hidden labels outside learner fitting and calibration.

### Hypotheses and decision

- H1: a fixed global radius is simple but may not match different local concept spreads.
- H2: per-concept local density may adapt to training spread but may fail on dense novel regions or after drift.
- H3: a prototype margin may reject boundary ambiguity but can be confidently wrong for a far point lying clearly in one prototype's direction.
- H4: no method should be treated as a universal winner based on a small synthetic study.

Decision: implement an isolated evaluator only. The production `nca/concepts.py` learner is unchanged. Use five fixed seeds and six held-out scenarios. Calibration uses training observations and the learner's own discovered partition only; hidden labels are used only after fitting to score the result.

### Implementation

- Added `experiments/evaluate_unknown_rejection.py`.
- Added `tests/test_unknown_rejection.py`.
- Added bilingual docs: `docs/NCA_20E_UNKNOWN_REJECTION.md`, `docs/NCA_20E_UNKNOWN_REJECTION.zh-CN.md`.
- Updated CI to execute the evaluator and upload `nca-2-0e-unknown-rejection-results`.
- Updated README and the durable development protocol.
- Branch: `research/nca-2-0e-unknown-rejection`, based on NCA-2.0d branch `research/nca-2-0d-feature-robustness`.
- PR is not yet opened at the time of this entry. No earlier PR is merged.

### Evaluation protocol

- Seeds: 17, 29, 43, 61, 79.
- 108 training observations per seed, three separated two-dimensional groups.
- Six held-out scenarios: in-distribution, noisy held-out data, far directional outliers, boundary overlap, group-specific drift, and a novel cluster.
- Fixed-distance policy: nearest prototype distance <= 2.5.
- Local-density policy: per-concept 95th percentile of training leave-one-out fifth-neighbor distances.
- Uncertainty-boundary policy: training leave-one-out 5th percentile of second/best prototype distance ratio.
- Metrics: total coverage, known coverage, selective accuracy, false-confident rate over all test observations, false-confident rate among accepted observations, and OOD recall.
- All three methods receive identical training partitions and test observations.

### Evidence status

Implementation and CI are pending. Do not cite numerical performance or call this milestone validated until the full repository test suite and the NCA-2.0e evaluator pass on the final HEAD. The protocol assertions check seed/scenario completeness, calibration structure, bounded rates, and non-zero baseline known coverage; they do not force a policy to win.

### Failure and correction record

- Removed an unused scoring stub before final validation so the evaluator has one explicit scoring path.
- Relaxed a test from assuming exactly three discovered concepts to requiring at least two; complete-link may legitimately split a hidden group, and the evaluator must not encode the hidden number of groups as a learner requirement.
- Preserve all subsequent CI failures and corrections here.

### Limitations

- Two-dimensional synthetic data only; not real-world open-set recognition.
- Concept partitions still come from the existing complete-link learner.
- Quantile thresholds are heuristics, not guaranteed confidence/error bounds.
- Margin is relative prototype ambiguity, not proof of class membership or an OOD detector.
- Density may accept dense novel regions and may reject shifted valid observations.
- No production learner change, online drift detection/adaptation, language understanding, causal discovery, or general intelligence claim.

### Child-friendly learning-story seed

Three towns appear on a map. A fixed-radius guard checks whether a visitor is too far from the town center. A local-density guard checks whether visitors were commonly seen in that neighborhood. A boundary guard checks whether the visitor is clearly closer to one town than another. A visitor can be far away yet directionally closer to one town; “closer to A” does not prove “belongs to A”.

Animation: show three towns, fixed circles, local populated zones, a dividing line, a visitor near the border, and a distant visitor on a clear direction. Ask: if a person is closer to a town, does that prove they live there? No. Relative distance and membership evidence are different. The map is a teaching analogy, not the literal NCA mechanism.

### Next question

After CI validation, inspect per-seed/per-scenario false-confidence and coverage results. Determine whether each policy fails in a different way. Do not combine policies or modify ConceptLearner unless the evidence identifies a specific, repeatable gap.


### First CI failure and research correction — Run #320

- PR CI Run #320 failed in `test_far_directional_outliers_expose_margin_only_risk`; all other 255 tests passed.
- The original boundary used the ratio `d(second prototype) / d(nearest prototype)`. On the separated training geometry, the training-only 5th percentile threshold was very high (about 4.9 in the observed seed), so the far directional outliers had a ratio around 1.5 and were rejected. The expected acceptance did not occur.
- This showed the test's proposed counterexample did not match the selected ratio calibration. It was not appropriate to weaken the assertion or pretend the failure was a software bug.
- Corrective decision: use an absolute prototype margin `d(second) - d(nearest)`, calibrated from training-only leave-one-out observations. A far point may have a large absolute margin even when both prototype distances are large. This gives a direct adversarial test of the distinction between relative prototype separation and evidence of membership.
- Updated the English and Chinese docs, evaluator, and boundary test. Run #320 remains part of the permanent failure record.
- Validation of the corrected HEAD is pending; do not treat the new hypothesis as confirmed until CI completes.


### Corrected NCA-2.0e validation — PR CI Run #340

- Final corrected implementation snapshot: `b8e5984efa5fd8b66a0dd69b7bf30a67bcf0ad70`.
- PR CI Run #340 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/46680410752.
- Full repository suite: 256/256 tests passed.
- NCA-2.0e evaluator: all 6 assertions passed; 5 seeds × 6 held-out scenarios × 3 policies.
- Artifact: `nca-2-0e-unknown-rejection-results`, ID `15505238116`.
- In-distribution: fixed distance 100.0% mean coverage, local density 94.9%, absolute margin 97.6%; all had 0% false-confident rate and 100% selective accuracy.
- Boundary overlap: fixed distance mean coverage 97.8%, false-confident rate 3.56%, selective accuracy 96.38%; local density coverage 26.4% and absolute margin 28.4%, both with zero observed errors among accepted samples. The latter two are highly conservative, not universally superior.
- Group drift: fixed distance coverage 97.6%, false-confident rate 13.56%, selective accuracy 86.10%; local density coverage 55.6%, absolute margin 62.0%, both with zero observed false-confident assignments in this finite synthetic sample.
- Far directional OOD: fixed distance mean coverage 78.9% and OOD recall 100%; local density coverage 74.9% and OOD recall 100%; absolute margin coverage 98.1%, false-confident rate 21.05%, OOD recall 0%. It accepts all 24/24 directional outliers in every seed. This is direct evidence that a large gap between two prototypes is not proof of membership.
- The corrected study demonstrates a trade-off, not a universal winner. It does not establish general OOD recognition, calibrated confidence, semantic understanding, or adaptation.
- The full result JSON is generated by CI at `experiments/results/nca_2_0e_unknown_rejection.json` and retained in the artifact. Bilingual docs now include the measured outcomes.
- PR #17 remains open/unmerged; PRs #1–#17 remain unmerged.


---

## 2026-12-02 — NCA-2.0f UNKNOWN拒绝校准稳定性研究（验证中）

### 问题与拆解
NCA-2.0e显示不同拒绝策略在噪声、重叠、漂移和远距离OOD场景中存在不同错误。但这些策略的阈值本身是否稳定尚未研究。本阶段测量训练样本量、噪声和群组不均衡变化时，训练集校准阈值的跨种子波动，以及其对已知样本覆盖和OOD接受的影响。

### 假设与决策
- H1：局部密度阈值可能随样本量减少而波动增大。
- H2：训练噪声升高可能扩大局部半径与原型间隔的估计。
- H3：群组样本不均衡可能使按概念估计的阈值稳定性不同。
这些是假设，不是预设结论。决定沿用NCA-2.0e的三种策略，增加稳定性评价器；不修改生产ConceptLearner。

### 实现
- 新增 `experiments/evaluate_rejection_stability.py`。
- 新增 `tests/test_rejection_stability.py`。
- 新增中英文研究文档。
- 条件：小/中/大均衡样本、中等样本高噪声、不均衡样本；每个条件5个随机种子。
- 指标：局部密度阈值均值的跨种子范围、原型间隔阈值范围、已知样本覆盖率、OOD接受率、选择性准确率、概念数量与支持数。
- CI新增实验步骤和Artifact上传。
- 分支：`research/nca-2-0f-rejection-stability`，基于NCA-2.0e最终handoff HEAD `314360a7781d11736f282563634718c259f73392`。

### 证据状态
验证待完成。所有阈值只由无标签训练数据估计；隐藏群组标签只在训练后用于评分。生产 `nca/concepts.py` 未修改。当前不报告任何性能结论，等待精确HEAD的完整CI。

### 局限
二维人工合成数据、每条件5个种子；尚无bootstrap置信区间、统计保证、真实数据、在线校准或漂移适应。阈值范围是稳定性诊断，不是错误概率。

### 儿童学习故事素材
孩子用少量、中等数量和大量石头测量三个石头堆的正常范围。换掉几块石头后，估计的边界可能移动；另一个石头堆样本更少，估计可能更不稳定。动画展示三盘样本、替换样本、边界移动、均衡与不均衡对比，以及访客接受/拒绝发生翻转。互动问题：如果只换了几个例子，边界就大幅改变，我们还应把它当成固定规则吗？尺子和石头只是教学类比，不是NCA内部机制。

### 下一步
检查每个条件的阈值范围与拒绝决策覆盖率；若五个随机种子不足以区分抽样波动，则增加重复重采样，而不是提前选定某个策略。


---

## 2026-12-02 — NCA-2.0f first CI failure, correction, and measured results

### Failure — PR Run #362
- Run #362 failed one test in `test_full_experiment_protocol`; 258 other tests passed.
- Cause: `fit_density_thresholds` in the NCA-2.0e evaluator requires more than five members per concept for leave-one-out 5-NN calibration. Under small/noisy training conditions, the unsupervised learner may discover a concept with only four or five members.
- This is not a reason to lower the support requirement or silently use a fallback. A density threshold based on too little support is not available evidence.
- Corrective implementation: fit density thresholds only for concepts with more than five members. When a query's nearest concept lacks a calibrated density threshold, local-density policy returns UNKNOWN with reason `insufficient_density_calibration_support`. Empty/missing threshold values are supported by summaries.
- Production `nca/concepts.py` remains unchanged.

### Successful validation — PR Run #364
- Exact tested HEAD: `364fac21f245aa4797ddd64d36b898378792f635`.
- PR CI Run #364: success; 259/259 repository tests passed; NCA-2.0f evaluator 5/5 assertions passed.
- Run: https://github.com/xinghunbuxiu/nca/actions/runs/46789340313.
- Artifact: `nca-2-0f-rejection-stability-results`, ID `15559854556`.

### Measured results
Five seeds per condition:
- Local-density threshold mean/range: small balanced 0.780/0.178; medium balanced 0.615/0.142; large balanced 0.574/0.134; medium noisy 1.089/0.260; imbalanced 0.712/0.105.
- Prototype-margin threshold mean/range: small balanced 3.447/0.643; medium balanced 3.564/0.423; large balanced 3.576/0.215; medium noisy 0.125/0.219; imbalanced 3.529/0.183.
- Known coverage fixed/local-density/margin: small 100.0/90.4/96.7%; medium 100.0/93.8/97.3%; large 100.0/96.4/96.2%; noisy 100.0/92.0/91.6%; imbalanced 100.0/93.3/97.6%.
- Directional OOD acceptance: fixed 0%, local-density 0%, prototype margin 100% in all five conditions.

### Interpretation
- Fixed distance has zero threshold variation because it is fixed; this is not learned-boundary stability evidence.
- Local density's estimated threshold changes with sample/noise conditions. It rejected the tested directional OOD set while sacrificing some known coverage.
- Prototype margin became extremely permissive under high training noise (mean threshold 0.125) and accepted all directional OOD points, despite high known coverage. The 2.0e counterexample persists.
- Small-sample margin range exceeded large-sample range in this experiment, but five seeds are not enough for a general sample-complexity claim.
- Imbalance is represented by one synthetic condition and cannot establish a causal effect.
- The study is still limited to two-dimensional synthetic clusters and one directional OOD geometry; no statistical confidence intervals or production integration.

### Research decisions and next step
Do not integrate any policy into production. The next experiment should increase repeated resampling and vary OOD direction/geometry (radial, directional, dense novel cluster, and near-boundary drift), reporting intervals and coverage/error together. Preserve NCA-2.0e's warning that margin is not an OOD detector.

### Child-friendly learning-story update
A ruler measured three groups of stones. With more stones, some measurements moved less; with noisy stones, the ruler's estimated gap shrank and mistakenly let a visitor from far away pass. Another measuring method refused visitors when it did not have enough stones to estimate a safe range. Ask: “Is it better to guess, or to say we do not have enough evidence?” The ruler and stones remain analogies, not literal NCA mechanisms.


### Final documentation HEAD verification — PR/Push Run #377
- Final handoff HEAD before this state/log-only record: `2726971c491ac2bce7bdb75cbe07303b0bbf6787`.
- Push Run #377 succeeded: 259/259 tests and NCA-2.0f evaluator 5/5 assertions.
- Artifact ID: `15561242849`.
- Run URL: https://github.com/xinghunbuxiu/nca/actions/runs/46789724617.
- This closes the first NCA-2.0f milestone. PR #18 remains open/unmerged; no PR was merged.


---

## 2026-12-02 — NCA-2.0g 重复重采样与多几何 OOD 研究启动

### 问题拆解
NCA-2.0f只用五个随机种子和一种定向远距离OOD几何。下一步必须拆开两个问题：
1. 同一训练池只改变抽样子集时，拒绝边界和概念归属是否改变？
2. 2.0e/2.0f的策略差异是否只对某一种OOD方向成立？

### 假设
- H1：重复子样本可能使局部密度阈值和概念边界产生波动。
- H2：原型间隔策略在径向、定向和密集新概念几何下可能出现不同错误。
- H3：靠近两个已知概念边界的样本应单独评估，不能直接当作OOD。
这些是假设，不预设任何策略获胜。

### 决策与实现
- 从NCA-2.0f已验证HEAD `82765245018d03824bb5c0f817f7cb69a2e58310`创建分支 `research/nca-2-0g-rejection-resampling-geometry`。
- 新增 `experiments/evaluate_rejection_resampling.py`、`tests/test_rejection_resampling.py` 和中英文研究文档。
- 六个基础种子，每个种子八次不分层80%子样本，共每个噪声条件48次拟合。
- 两种训练噪声sigma 0.35/0.70。
- 四种测试几何：定向远距离OOD、径向远距离OOD、密集新概念群、靠近边界的歧义已知样本。
- 同一基础种子下，各次拟合使用相同评估观察，以测量每个观察的拒绝/概念归属是否随训练子样本改变。
- 统计覆盖率、OOD接受率、OOD召回、选择性准确率、错误自信率、阈值范围和观察结果不稳定率。
- 校准仅使用训练子样本；隐藏标签只在拟合后评分。生产 `nca/concepts.py` 未修改。
- CI新增2.0g评价器和Artifact上传；PR目标为NCA-2.0f分支。

### 限制
子样本之间有重叠，不是独立bootstrap抽样；六个基础种子和八次重采样仍然有限。四种几何也不能覆盖所有真实未知分布。该阶段尚未验证，不报告数值结论。

### 儿童学习故事素材
孩子用一盘石头画地图，再反复藏起20%的石头重新画地图。同一个访客可能从远处东边来、从地图四周来、来自一个密集新村，或站在两个已知村庄中间。孩子记录每次重画地图后答案是否改变。互动问题：“同一个访客，只因为藏起了几块石头，答案就变了，这说明地图有什么问题？”地图和石头只是教学类比，不是NCA内部机制。

### 下一步
等待精确HEAD的全仓库CI，保留失败；通过后分别分析四种几何，不能把边界歧义和OOD混成一个标签。


### NCA-2.0g first successful validation and measured evidence

- Exact implementation HEAD: `2aad5c333e0df2de98b32a2b8616b06f847cc47d`.
- Push Run #388 and PR Run #389 succeeded. Full suite: 263/263 tests; evaluator: 5/5 assertions.
- Run #388: https://github.com/xinghunbuxiu/nca/actions/runs/46790513205.
- Artifact: `nca-2-0g-rejection-resampling-geometry-results`, ID `15560622534`.
- 6 base seeds × 8 unstratified 80% subsamples = 48 fits per noise level; 96 model fits total across clean/noisy conditions.
- Clean/noisy density threshold mean/range: 0.546/0.160 and 1.060/0.312. Margin threshold mean/range: 3.685/0.473 and 0.115/0.236. Mean concept count grew from 3 to 6.90 (range 5–9) under noise.
- Prototype margin OOD acceptance clean: directional 100%, radial 37%, dense novel 0%; noisy: 90.1%, 92.5%, 79.3%.
- Local density rejected all tested OOD geometries, but its ambiguous-known coverage was only 30.6% clean and 32.7% noisy; selective accuracy among accepted ambiguous samples was 100% and 99.2%.
- Fixed distance ambiguous-known selective accuracy was 69.6% clean and 67.9% noisy, despite 93–100% coverage.
- Noisy margin outcome instability: 8.3–17.4%; density: 1.5–4.2%.
- Interpretation: boundary ambiguity is not OOD; threshold instability is not the only source of prediction instability; concept fragmentation also increased under noise.
- No production learner changes. Results remain synthetic, two-dimensional, and finite; overlapping subsamples are not independent bootstrap replicates.


---

## 2026-12-02 — NCA-2.0h 概念形成与拒绝校准拆分

### 问题
NCA-2.0g发现噪声升高时概念数量增加，部分拒绝策略的观察结果不稳定。但仅凭这些结果无法判断不稳定性来自概念划分、阈值校准，还是两者交互。

### 拆解与假设
- H1：冻结概念结构、只重新校准阈值，可以测量阈值变化的贡献。
- H2：重新拟合概念、冻结参考校准，可以测量校准变化对新概念结构的影响。
- H3：两者同时变化时可能出现额外交互。
以上是假设，不预设哪一种模式更好，也不把消融对照当成因果证明。

### 决策与实现
- 从已验证的NCA-2.0g HEAD `b9933fe9ce62e4198127ffe1b70c787cc67bf9bb`创建分支 `research/nca-2-0h-concept-calibration-decomposition`。
- 新增 `experiments/evaluate_rejection_decomposition.py` 与 `tests/test_rejection_decomposition.py`。
- 三种模式：概念重拟合+阈值重校准；冻结参考概念+子样本重校准；概念重拟合+冻结参考阈值。
- 六个基础种子×八次不分层80%子样本；训练噪声sigma 0.35/0.70。
- 保留四种几何：定向OOD、径向OOD、密集新概念群、边界歧义已知样本。
- 新增分区Jaccard、原型最近参考漂移、覆盖率、OOD接受/拒绝和选择性准确率。
- 隐藏标签只用于拟合完成后的评分；生产 `nca/concepts.py` 不修改。
- 新增中英文研究文档、CI评价器与Artifact上传、README及交接文档。

### 方法边界
冻结参考模型是实验控制，不是生产架构建议。冻结校准模式中的全局密度阈值是参考模型逐概念阈值的中位数，属于标量消融，不等价于逐概念校准。分区Jaccard和原型漂移是几何代理，不代表语义概念身份。不同模式的差异只能提供诊断线索，不能单独证明因果关系。

### 验证状态
本日志记录实现启动；精确HEAD全仓库CI与实验结果尚待完成。不得提前报告实验数值或声称某个模式胜出。

### 儿童学习故事素材
孩子用整盘石头画村庄地图，再反复藏起一些石头。第一轮同时重画地图边界和警示牌；第二轮固定地图、只重做警示牌；第三轮改变地图却沿用旧警示牌。互动问题：“究竟哪一部分变化让访客得到不同答案？”这是受控实验的教学类比，不是NCA内部机制。

### 下一步
运行新测试和完整评价器，检查分区对照是否正确、是否出现小样本校准不足；保留失败并修正；只有精确HEAD的Push与PR CI通过后，才记录为验证完成。


### NCA-2.0h first implementation passed, then methodological flaw discovered

- Initial implementation HEAD `31fb344c7414c51c6a39a79262f7872a950bb644` passed Push Run #400 and PR Run #401.
- Full suite: 267 tests passed; NCA-2.0h evaluator 5/5 assertions passed.
- Initial artifact ID: `15567933585`.
- During result review, found a comparison flaw: frozen reference structure/calibration used all 108 training observations, while each refit used only 80% (86 observations). This gave frozen controls more training information and confounded the ablation.
- Decision: retain the first run and artifact as preliminary, but do not use its metrics as final evidence. Change reference fitting to a deterministic 80% sample with the same budget as every replicate; reference sample is replicate 0.
- This is a methodological correction, not a code-test failure. The earlier CI success remains true for that implementation, but it does not validate the fairness of its comparison.
- Corrected HEAD `ac57af714b9c334d7a007e5e839bd3e0a1b337c2` is awaiting exact-HEAD CI.


### NCA-2.0h corrected equal-budget validation and results

- Method correction: reference concepts and frozen calibration now use a deterministic 80% reference sample, the same training budget as each resample. The reference sample is replicate 0.
- Exact tested HEAD: `71d24d1426d3999cd44b415d60b1580ccf16cdd5`.
- Push Run #412: https://github.com/xinghunbuxiu/nca/actions/runs/46805879843 — success.
- PR Run #413: https://github.com/xinghunbuxiu/nca/actions/runs/46805885042 — success.
- Full repository tests: 267/267 passed. NCA-2.0h evaluator: 5/5 assertions passed.
- Artifact: `nca-2-0h-concept-calibration-decomposition-results`, ID `15568217512`.
- Clean sigma 0.35: 3 concepts; partition Jaccard 1.000; mean nearest-reference prototype drift 0.053.
- Noisy sigma 0.70: mean 6.90 concepts (range 5–9); partition Jaccard 0.632; mean prototype drift 0.412.
- Noisy local-density clear-known coverage: frozen concepts 97.6%; refit+recalibrate 95.3%; refit+frozen calibration 94.9%. All modes had 0% OOD acceptance in the three tested geometries, but ambiguous-known coverage was only 30.9–32.9%.
- Noisy prototype-margin OOD acceptance by mode (directional/radial/dense novel): frozen concepts 100.0/92.9/92.2%; refit+recalibrate 90.1/92.5/79.3%; refit+frozen calibration 92.4/92.1/82.9%.
- Interpretation: concept structure changes materially under noise and affects rejection outcomes; calibration also contributes, but no mode consistently dominates. This is diagnostic, not causal proof.
- Initial unequal-budget artifact `15567933585` remains preliminary and is not used for final interpretation.
- PR #20 remains open/unmerged; no PR merge was performed.


### NCA-2.0i implementation started — label-free concept merge diagnostics

- Research branch created from NCA-2.0h documentation HEAD `2cf79cd6da2d3a739dfee1ec57af79d5f4c53f01`.
- Added evaluator-only script `experiments/evaluate_label_free_merge.py`, tests `tests/test_label_free_merge.py`, and bilingual research notes.
- Proposal rule: mutual-nearest concept pair with minimum cross-member distance normalized by the larger median within-concept nearest-neighbor spacing; primary threshold 1.5, threshold sweep 0.75/1.0/1.5/2.0/3.0.
- Four synthetic cases × eight deterministic seeds: elongated single source concept; nearby distinct concepts; overlapping distinct concepts; well-separated negative control.
- Hidden group labels are separate from the proposal function and are used only for post-proposal pairwise scoring.
- Production `nca/concepts.py` was not changed.
- Added CI branch trigger, test/evaluator invocation, and result artifact upload.
- Initial implementation and workflow commits are on the research branch; exact-HEAD CI has not yet been inspected. Do not report experimental success before CI and evaluator output are verified.


### NCA-2.0i — validated label-free merge diagnostics

- Branch: `research/nca-2-0i-label-free-concept-merge-diagnostics`.
- PR #21: https://github.com/xinghunbuxiu/nca/pull/21 — open, unmerged.
- Exact tested implementation HEAD: `f4a4a81d6930392b28024647acab8492eca75ec5`.
- Push Run #424: https://github.com/xinghunbuxiu/nca/actions/runs/46808452718 — success.
- PR Run #425: https://github.com/xinghunbuxiu/nca/actions/runs/46808458150 — success.
- Full suite 271/271; dedicated NCA-2.0i tests 4/4; evaluator assertions 7/7.
- Final valid JSON artifact: `nca-2-0i-label-free-merge-diagnostics-results`, ID `15570081023`.
- Eight seeds per scenario. At threshold 1.5: elongated single source concept baseline count 4.625; pair F1 0.351→0.513; recall 0.214→0.349; precision 1.0; no added false positives. Nearby distinct concepts: no proposals. Well-separated distinct concepts: no proposals.
- Overlapping distinct concepts: baseline F1 0.934, post-merge F1 0.911, precision 0.888, recall 0.937→0.956, 792 false-positive pairs. At threshold 3.0 F1 fell to 0.775 and false-positive pairs rose to 2,928.
- Interpretation: one geometric signal helps a continuous elongated source distribution but can merge genuinely distinct overlapping groups. Do not modify production ConceptLearner.
- First run Push #416 at HEAD `c8203fc99315c88ea634bce34f4583a228b7325b` passed 271 tests and six assertions, but emitted an invalid JSON artifact due to a literal backslash-n suffix (artifact `15569532287`). Preserve this as an output-format defect.
- Corrected output writer to emit a real newline and added a seventh assertion to ensure overlap false-merge tradeoff is explicitly tested. Final HEAD above passes and artifact parses.
- Child-story seed: a long village map is split into pieces; nearby fragments may fit, but two distinct villages can also overlap. The child must decide when not to join maps. Analogy only, not NCA internals.
- Next phase recommendation: NCA-2.0j should test whether independent label-free evidence signals reduce false merges; if evidence conflicts, abstain rather than automatically merge.


## 2026-12-02 — NCA-2.0j multi-signal merge diagnostics and explicit abstention

### Question and decomposition
NCA-2.0i showed that one mutual-nearest geometric signal partly repairs elongated fragmentation but worsens pairwise F1 in overlapping distinct groups. Test whether local bridge support, repeated-resampling stability, and feature-space stress robustness add useful evidence. Compare each signal alone, two-of-three consensus, and all-three conservative abstention.

### Hypotheses
- H1: auxiliary signals may reduce false merges in ambiguous overlap cases.
- H2: consensus may also suppress legitimate repairs and preserve fragmentation.
- H3: signals may be correlated and confidently agree on a wrong proposal; do not call them independent evidence without measurement.

### Predeclared protocol
- Four synthetic scenarios × eight deterministic seeds (21–28).
- Geometry candidate: NCA-2.0i mutual-nearest pair, normalized gap threshold 1.5.
- Bridge: directed kNN cross-edge fraction, k=3, threshold 0.08.
- Resampling: eight 80% subsamples; member-Jaccard matching; proposal must persist in >=75%.
- Feature-space stress: anisotropic scales (0.5,2.0) and (2.0,0.5); candidate must survive both.
- Policies: geometry only; each auxiliary signal alone; two-of-three consensus; all-three conservative.
- Labels are used only for post-decision scoring. Production ConceptLearner is unchanged.

### Implementation
- Added `experiments/evaluate_multi_signal_merge.py`.
- Added `tests/test_multi_signal_merge.py`.
- Added bilingual protocol docs.
- Added CI evaluator and JSON artifact upload.
- Exact-HEAD CI pending; numerical results are not yet claimed.

### Failure and correction
- NCA-2.0i's overlap false-merge counterexample remains the motivating failure; it is not removed or reframed as success.
- During this documentation update, an initial commit accidentally replaced the historical contents of CURRENT_STATE, DEVELOPMENT_MEMORY, and DEVELOPMENT_LOG with short new text. Before finalizing the phase, the original complete files from the NCA-2.0i base commit were fetched and restored; the NCA-2.0j handoff is prepended and its log/memory notes appended. No earlier milestone record is intentionally discarded.
- NCA-2.0j does not interpret agreement among signals as proof of truth or statistical independence.

### Limitations
- Synthetic 2D data only; eight seeds and fixed thresholds are exploratory.
- Resampling stability is protocol-specific.
- Anisotropic scaling does not learn feature relevance.
- No production auto-merge and no semantic/causal/general-intelligence claim.

### Child-facing learning seed
Three clues help a child decide whether two map pieces belong together: a road bridge across the border, stability when some houses are hidden, and robustness when the map is stretched. When clues conflict, leave the pieces separate and mark “not sure.” The analogy is not the NCA mechanism itself.

### Next
Run dedicated tests and full CI. Inspect signal agreement and trade-offs per scenario. If consensus fails to reduce false merges without unacceptable loss of legitimate repairs, retain abstention and investigate better independent evidence rather than tune thresholds against hidden labels.


### NCA-2.0j — measured results and decision (validated HEAD 34ce9a5)

- Branch: `research/nca-2-0j-multi-signal-merge-abstention`; PR #22 remains open/unmerged.
- Exact tested HEAD: `34ce9a523113aff33cf790237ae6c89e0b05f348`.
- Push Run #46811311934 and PR Run #46811318139 both succeeded.
- Full repository suite 275/275; dedicated tests 4/4; evaluator assertions 5/5.
- Artifact `nca-2-0j-multi-signal-merge-abstention-results`, ID `15570528019`, valid JSON.
- Elongated scenario: baseline F1 0.363; geometry-only 0.531; bridge 0.380; stability 0.363; feature robustness 0.484; two-of-three and all-three conservative 0.363.
- Overlapping distinct scenario: baseline F1 0.850 / 782 false-positive pairs; geometry-only 0.778 / 2,534; bridge 0.850 / 782; stability 0.844 / 1,142; feature robustness 0.838 / 1,502; two-of-three 0.844 / 1,142; all-three conservative 0.850 / 782.
- Elongated candidates: bridge 1/10, stability 0/10, feature robustness 7/10. Overlap candidates: bridge 0/4, stability 1/4, feature robustness 2/4.
- Decision: no production auto-merge. Conservative all-three policy avoided added false positives but also repaired none of the elongated fragmentation. Two-of-three consensus retained false merges. Keep unresolved/abstain as the safe outcome and seek new evidence rather than tuning against hidden labels.
- The final exact-HEAD run followed a lightweight-test refactor; the earlier c638 implementation commit also passed the full evaluator and dedicated 4-test suite. The current exact HEAD passed 275 full tests and 4 dedicated tests.


## 2026-12-02 — NCA-2.0k independent-view evidence and abstention

### Problem
NCA-2.0j showed that several label-free geometric signals can agree and still falsely merge overlapping distinct groups. The next question is whether a second observation view can provide genuinely new evidence, and what its agreement can legitimately establish.

### Decomposition and hypothesis
- Generate aligned observations with two separately generated numeric views.
- Fit and propose candidate pairs from the primary view only.
- Use the secondary view only to test contradiction, overlap, or lack of contradiction.
- Include a non-identifiability control where different hidden labels have identical observable distributions in both views.
- Hypothesis: a second view can falsify some primary-view candidates when it separates the corresponding member sets; absence of separation cannot prove identity.

### Decision and implementation
- Added `experiments/evaluate_multiview_evidence.py` and `tests/test_multiview_evidence.py`.
- Added four scenarios × eight deterministic seeds.
- Evidence statuses: `CONTRADICTED_BY_SECOND_VIEW`, `NON_IDENTIFIABLE_OVERLAP`, `NO_CONTRADICTION_BUT_NOT_PROOF`, `UNRESOLVED_MISSING_VIEW`.
- Added English/Chinese protocol docs and CI artifact upload.
- Production `nca/concepts.py` unchanged; no policy commits merges to production.
- CI branch filters now explicitly include NCA-2.0k for both push and pull_request. The first workflow edit included push but omitted PR; caught by inspecting the actual YAML and corrected before the first validation run.

### Evidence status
Implementation and CI wiring are committed. Exact-HEAD tests, evaluator, and artifact are pending; no result metrics or success claim is made yet.

### Limits
- Synthetic two-dimensional views only; not real sensors or independently validated data sources.
- Separately generated views are not automatically statistically independent.
- The identical-observables control is intentionally non-identifiable from the supplied measurements; no unsupervised algorithm can infer the hidden label without additional information.
- Cross-view non-separation is not proof of identity; bridge support can also be high for overlapping distinct groups.
- No semantic understanding, causal discovery, or general-intelligence claim.

### Child-facing analogy
Two maps can check the same puzzle pieces. A second map that clearly puts them apart can say “do not join.” A blurry map that fails to separate them cannot say “they are definitely the same.” Sometimes the only honest answer is “not enough clues.” This is an analogy, not the NCA mechanism.

### Next
Run dedicated tests and full CI. Inspect whether the second view rejects primary-view false candidates in the separated-view control, and whether it abstains in overlap/identical-observation controls. Then vary view correlation and missing-view rates; do not use hidden labels to tune the evidence thresholds.


## NCA-2.0k correction — 2026-12-02

- **Problem:** Multi-view contradiction control expected the learner to generate candidates, but exact-head CI showed zero candidates. Both Push and PR runs failed the same assertion; downstream evaluator steps were skipped.
- **Decomposition:** Candidate discovery and evidence classification are separate stages. A failure in candidate discovery cannot be repaired by asserting the classifier works.
- **Hypothesis/decision:** Test the secondary-view classifier with a controlled explicit candidate pair, while separately reporting the learner's naturally generated candidate count. Do not fabricate candidates or use hidden labels to construct them.
- **Implementation:** Added _classify_secondary_evidence; changed unit tests to verify a supplied pair is contradicted and missing evidence is unresolved; removed evaluator assertions that claimed the learner had exercised contradiction/non-identifiability; added explicit empty-candidate reporting flags.
- **Evidence:** Previous exact HEAD 289cd040db47112f67d68aa2c906700ad6d3a659 failed both Push run 46817276708 and PR run 46817283476 at test_secondary_view_contradicts_candidate_in_separated_control (0 > 0 assertion). New commits must pass exact-head CI before any success claim.
- **Failure/correction:** Multiple geometry and threshold changes failed to yield candidate pairs. Preserve this as a candidate-generation failure, not a positive multi-view result.
- **Limits:** The isolated classifier test does not validate learner candidate recall or end-to-end multi-view merge safety. Production ConceptLearner is unchanged.
- **Child-facing analogy:** A referee can judge whether a supplied pair of puzzle pieces is contradicted by a second map, but this does not prove the referee's search process can find the right pair. Analogy only, not the mechanism.
- **Next:** Validate full CI and artifact, then design an independent candidate-recall experiment without hidden-label leakage.


## NCA-2.0k exact-head experiment results — 2026-12-02

- Validation: Push run 46820837567 and PR run 46820844029 passed on exact HEAD a6821b10064f2a597a6d9ad9cab24e4ce9d39b62. Artifact 15575268099 downloaded and parsed; all eight evaluator assertions passed; 4 scenarios × 8 seeds.
- Critical negative result: the separated-view control produced zero naturally generated CONTRADICTED_BY_SECOND_VIEW diagnostics. The classifier unit test uses an explicit fixture candidate and is not evidence of learner candidate recall.
- Non-identifiability evidence: in identical-observables/distinct-truth, naive overlap merge F1=.426 and 1,806 false-positive pairs; secondary non-contradiction filter F1=.310 and 1,077 false-positive pairs. Overlap is not identity proof.
- Trade-off: in primary-overlap/secondary-separated, primary geometry F1=.903 with 123 false-positive pairs; conservative secondary filter F1=.714 with 46 false-positive pairs. In overlap-both-views, F1=.722→.493 and false positives 131→58. Lower false positives came with substantial recall/F1 loss.
- Conclusion: stage tests and honest abstention are validated; end-to-end contradiction detection is not. No production integration or automatic merge.
- Next: NCA-2.0l should focus on candidate discovery/recall as its own experiment, with cluster partition diagnostics, unassigned observations, candidate pair ground-truth scoring only after proposals, and explicit separation of algorithm tuning from held-out evaluation.


## NCA-2.0l — Candidate discovery diagnostics opened (2026-12-02)

- **Problem:** NCA-2.0k's separated-view control had zero natural contradiction diagnostics. Need to know whether primary learner partitions are mixed, too fragmented, or simply not connected by the mutual-nearest candidate rule.
- **Decomposition:** separate cluster partition quality (purity/mixedness/unassigned), candidate proposal availability, and post-hoc candidate correctness. Hidden labels cannot enter fit/proposal code.
- **Hypothesis:** the combination of complete-link distance threshold and min-support can produce mixed clusters or small fragments that the current mutual-nearest proposal rule fails to connect. This is a testable diagnosis, not assumed truth.
- **Implementation:** NCA-2.0l evaluator sweeps 8 seeds × 7 center separations × 4 noise levels × 8 learner thresholds = 1,792 fits. Reports concept counts, weighted purity, mixed concepts, unassigned points, candidate counts, candidate label composition post hoc, and pairwise metrics before/after candidate merges. Production ConceptLearner unchanged.
- **Evidence:** pending exact-HEAD CI and artifact inspection.
- **Limits:** synthetic two-group 2D data; no held-out generalization; label purity is evaluator-only; no production parameter selection.
- **Child-friendly analogy:** before asking a second referee to judge whether two puzzle groups differ, first check whether the first referee has actually separated the pieces into sensible piles. Analogy only, not the algorithm.
- **Next:** inspect the full threshold/noise/separation surfaces, identify failure regimes, then design a held-out candidate proposal comparison if the diagnostics support it.


## 2026-12-02 — NCA-2.0l candidate discovery diagnostics

### Problem and decomposition
NCA-2.0k showed that a downstream second-view evidence classifier could not exercise its intended contradiction path because the primary-view candidate generator did not naturally produce the required pairs. Decompose the pipeline into (1) concept partition quality, (2) candidate availability/type, and (3) post-hoc pairwise outcome. Keep hidden labels out of fitting and proposal generation.

### Hypothesis and decision
Hypothesis: candidate discovery is sensitive to learner partition thresholds and observation noise; missing candidates, mixed concepts, and unassigned observations are distinct upstream failure modes. Decision: run a full factorial diagnostic, without modifying production `ConceptLearner` or selecting a production threshold.

### Implementation and experiment
Added `experiments/evaluate_candidate_discovery.py` and dedicated tests. Eight seeds × seven center separations × four noise levels × eight complete-link thresholds = 1,792 fits. Each fit generated candidates using the existing label-free proposal rule. Hidden labels were revealed only after proposals were fixed for purity and pairwise scoring.

### Evidence
Exact HEAD `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9`; Push Run #46824936704 and PR Run #46824952910 succeeded. Full tests and evaluator ran; 7/7 evaluator assertions passed. Artifact `nca-2-0l-candidate-discovery-results`, ID `15577685592`, valid JSON.

Across 1,792 fits, mean candidates/fit = 0.632; 674 cross-hidden-label candidates appeared in 475 fits; 678 fits had any candidate. Mean unassigned observations (out of 48) by noise sigma 0.004/0.02/0.08/0.20 = 0.04/3.73/13.80/21.57. Mean concept count = 1.66/3.30/3.29/3.01. At separation 0, all candidates were cross-hidden-label, illustrating non-identifiability rather than a recoverable target. Average post-proposal F1 deltas by noise were +0.020/+0.045/+0.043/+0.052, but these in-sample averages conceal false merges and are not held-out evidence.

### Failure, correction, and limits
The factorial sweep reveals no universal threshold. Noise increases both fragmentation and unassigned observations; mixed concepts can destroy the distinction before candidate discovery. Candidate count alone is not a quality metric. Center separation 0 is an identifiability control; hidden labels are not inferable from identical observables. This remains a synthetic diagnostic, not a generalization benchmark, not semantic concept discovery, and not evidence for automatic merging. Production `nca/concepts.py` remains unchanged.

### Next experiment
Introduce an explicit cluster-state decomposition: PURE_FRAGMENT, MIXED_CLUSTER, and INSUFFICIENT_SUPPORT/UNASSIGNED. Evaluate conservative cluster-level UNKNOWN/abstention on held-out seeds and adversarial overlap. Report both false-merge reduction and lost repair/coverage. No production integration until replicated held-out evidence supports it.

### Child-friendly analogy (analogy only, not mechanism)
Imagine sorting 48 puzzle pieces into piles. Some piles contain pieces from two different puzzles; some pieces are left on the table; some piles are pure but accidentally split into two. Before asking a second referee whether two piles belong together, first record which of these three situations happened. **Question/experiment:** if we hide the puzzle names, can the sorting process still tell “two clean piles,” “a mixed pile,” and “pieces not confidently placed” apart? Test with new shuffled sets, not the same set used to tune the rules.


## 2026-12-02 — NCA-2.0m multi-view cluster-integrity diagnostics

### Problem
NCA-2.0l separated candidate discovery from downstream evidence classification. The next unresolved issue is whether a formed primary-view concept is internally coherent, observably multimodal, unsupported, or missing another view.

### Decomposition and decision
Keep primary-view concept formation label-free. Join a secondary numeric view by observation ID. Apply a bounded two-means/silhouette diagnostic within each primary concept. Distinguish MULTIMODAL_SPLIT_SIGNAL, NO_SPLIT_SIGNAL_NOT_PROOF, INSUFFICIENT_SUPPORT, and UNRESOLVED_MISSING_VIEW. Do not treat absence of a split as proof of purity.

### Implementation
Added `experiments/evaluate_multiview_cluster_integrity.py`, dedicated tests, bilingual protocol docs, and CI artifact upload. Five scenarios × eight deterministic seeds. Production `nca/concepts.py` unchanged.

### Experiment design and guardrails
The five scenarios are pure unimodal, primary-overlap/secondary-separated mixture, overlapping secondary views (non-identifiability), insufficient support, and missing secondary view. Hidden labels are used only after the status decisions to assess mixed-cluster detection. The silhouette threshold is an evaluator parameter, not a production setting. No automatic split or merge.

### Evidence
Await exact-head CI and artifact inspection. No performance claim is made before the result JSON is reviewed.

### Limitations and next step
Two-means can split skewed/elongated unimodal data and miss overlapping mixtures. Next compare the split signal against alternative internal diagnostics and held-out seeds, reporting false split signals and missed mixtures together. If the diagnostic is unstable, retain UNKNOWN rather than promoting it to a production operation.

### Child-friendly analogy (analogy only)
A box of colored beads may contain one color arranged in a long shape, or two colors mixed together. Looking from another side can reveal two groups, but a blurry photo or too few beads cannot tell us. Not seeing two groups does not prove there is only one. **Question:** can the same sorting rule recognize two clearly separated groups while refusing to guess when the picture is missing or blurry?


---

## 2026-12-02 — NCA-2.0m multi-view cluster-integrity diagnostics

### Problem and decomposition
NCA-2.0l showed that primary-view candidate generation can produce mixed clusters and that downstream evidence cannot repair candidates that were never generated. NCA-2.0m asks whether a second observation view can expose internal cluster multimodality while preserving explicit UNKNOWN states for missing or insufficient evidence. Decompose into primary-only concept formation, ID-aligned secondary-view diagnostics, explicit abstention, and post-hoc-only hidden-label evaluation.

### Hypotheses and decisions
Hypothesis: a clear secondary-view separation may expose a mixed primary-view cluster. Competing risk: two-means/silhouette can miss overlapping mixtures or over-segment a pure but non-spherical distribution. Decision: keep the diagnostic evaluator-only; no automatic split/merge and no production learner changes.

### Implementation
- Added deterministic farthest-pair two-means and silhouette diagnostic with support threshold 8 and split threshold 0.55.
- Added five synthetic scenarios × eight seeds, 40 cases.
- Statuses: MULTIMODAL_SPLIT_SIGNAL, NO_SPLIT_SIGNAL_NOT_PROOF, INSUFFICIENT_SUPPORT, UNRESOLVED_MISSING_VIEW.
- Hidden labels used only after decisions. Production `nca/concepts.py` unchanged.
- Added evaluator, tests, bilingual protocol docs, CI artifact, README links and handoff records.
- Branch `research/nca-2-0m-multiview-cluster-integrity`; PR #25 https://github.com/xinghunbuxiu/nca/pull/25; implementation HEAD `efe6b677929914698705b532b60920f8057feffd`.

### Experiment and evidence
- Push Run #46839292279 and PR Run #46839317646 both passed on the exact implementation SHA. PR artifact `15584536158` was downloaded and parsed; six evaluator assertions passed.
- 40 cases: 16 NO_SPLIT_SIGNAL_NOT_PROOF, 8 MULTIMODAL_SPLIT_SIGNAL, 8 INSUFFICIENT_SUPPORT, 8 UNRESOLVED_MISSING_VIEW.
- Pure unimodal: 0/8 false split signals. Primary-overlap/secondary-separated mixtures: 8/8 split signals. Secondary-overlapping mixtures: 0/8 split signals.
- Mixed-cluster split-signal recall = 8/32 = 0.25 under the evaluator's aggregate definition. Low-support and missing-view cases correctly abstained; they are not successful mixture detections.
- All explicit checks passed: 5×8 case coverage, explicit statuses, low-support abstention, missing-view abstention, no positive identity status, production learner unchanged.

### Failures, corrections, and limits
- No CI failure occurred at this milestone's exact implementation SHA. The key negative result is a detection failure: overlapping mixtures in the secondary view produced no split signal. The 0/8 pure false-split count is too small and synthetic to estimate real-world false-positive risk.
- Silhouette/two-means is geometry-dependent; it can miss overlap and may split elongated/skewed unimodal distributions. A secondary view may be noisy, irrelevant, incomplete, or itself biased.
- No split signal never proves purity. A split signal is not proof of multiple semantic concepts. No automatic split/merge, semantic identity assertion, or production ConceptLearner change.

### Learning-story seed
Imagine sorting a mixed box of beads using two photographs. The first photo makes red and blue beads look piled together; a second photo with clear color separation reveals two piles. If the second photo is blurry or both colors look alike, the sorter cannot tell. “I cannot see two piles” does not mean the box contains only one kind of bead. Ask: “What should the sorter say when the photo is missing?” Correct answer: “I don't know yet.” The photos are an analogy, not the algorithm.

### Next question
NCA-2.0n: stress the two-means/silhouette diagnostic under elongated and skewed pure distributions, unequal-density mixtures, partial-overlap gradients, feature rescaling, and irrelevant dimensions. Freeze thresholds before held-out seeds and report false split, detection, abstention, and coverage separately. Do not tune with hidden labels or change production behavior.


---

## 2026-12-02 — NCA-2.0n secondary-view geometry stress (implementation pending validation)

### Problem and decomposition
NCA-2.0m demonstrated that a second-view two-means/silhouette diagnostic can detect a deliberately separated mixture but misses a secondary-overlapping mixture. Before treating this diagnostic as useful, test its geometric failure modes. Separate pure-distribution false splits from mixed-distribution detection; vary shape, density balance, overlap, nuisance dimensions, and feature scale.

### Hypotheses and decisions
Hypothesis A: elongated or skewed single distributions may be spuriously split by two-means. Hypothesis B: irrelevant dimensions and scale imbalance may hide a real separation. Hypothesis C: unequal density and partial overlap will reduce silhouette. Decision: isolate the secondary-view diagnostic by supplying each generated dataset as one hypothetical primary cluster; do not conflate this with primary ConceptLearner candidate generation. Keep the 0.55 decision threshold fixed and report a sensitivity sweep without selecting a new threshold.

### Implementation
- Added `experiments/evaluate_secondary_view_geometry_stress.py`.
- Added seven focused tests in `tests/test_secondary_view_geometry_stress.py`.
- Added bilingual protocol docs and CI evaluator/artifact steps.
- Eight scenarios × eight seeds = 64 planned cases; 3 pure controls, 5 mixed controls.
- Branch `research/nca-2-0n-secondary-view-geometry-stress`, based on NCA-2.0m docs HEAD `2ff1854699340b0454284410fba618d8cf0d9e88`.

### Experiment and evidence
Pending exact-head CI and artifact inspection. No detection or false-split rates are claimed yet.

### Limitations
This experiment isolates one geometric diagnostic and does not evaluate primary clustering, semantic concept identity, or real-world generalization. Hidden labels are only for post-hoc scoring. No production ConceptLearner modification or automatic split/merge.

### Learning-story seed
A sorter looks at a pile of beads using a picture. A long single row of one color may look like two groups from one angle; two different colors may look alike when the picture is blurry or has distracting background objects. Ask: “Can the sorter trust one picture for every pile?” The picture is an analogy, not the algorithm.

### Next question
After exact-head results, decide whether the diagnostic needs robust scaling, a density-aware test, an explicit multi-cluster alternative, or stronger abstention. Do not select changes from the same hidden-label results used for scoring.


---

## 2026-12-02 — NCA-2.0n secondary-view geometry stress: exact-head results

### Problem and decomposition
NCA-2.0m showed a strong signal in a deliberately separated secondary view but missed a secondary-overlapping mixture. NCA-2.0n isolated the same two-means/silhouette diagnostic and stressed it against elongated/skewed pure distributions, unequal density, partial overlap, nuisance dimensions, and scale imbalance. Each complete dataset was supplied as one hypothetical cluster so this tests the diagnostic, not primary ConceptLearner discovery.

### Hypotheses and decisions
A geometric split score may spuriously divide a single elongated or skewed distribution. Irrelevant dimensions and scale imbalance may obscure a real mixture. Keep the threshold fixed at 0.55, report a threshold sweep without selecting from hidden labels, and leave production unchanged.

### Implementation
- Added `experiments/evaluate_secondary_view_geometry_stress.py`, seven focused tests, bilingual protocol docs, and CI artifact upload.
- Eight scenarios × eight seeds = 64 cases: 24 pure and 40 mixed.
- Branch `research/nca-2-0n-secondary-view-geometry-stress`; PR #26 https://github.com/xinghunbuxiu/nca/pull/26.
- Exact implementation HEAD `b5d9b89a60c3389ecaedf3a5346c797b43a64040`.

### Experiment and evidence
- Push Run #46841534631 and PR Run #46841546441 passed. PR artifact `15584112638` was downloaded and parsed; all six evaluator assertions passed.
- At threshold 0.55, pure false split = 10/24 (41.7%); mixed split-signal rate = 16/40 (40.0%).
- Pure isotropic 0/8 false split; elongated 4/8; skewed 6/8.
- Mixed clear 8/8 detected; unequal density 8/8; partial overlap 0/8; seven irrelevant dimensions 0/8; scale imbalance 0/8.
- Threshold 0.75 yielded zero false splits in these 24 pure cases while retaining 16/40 mixed detections. This is a post-hoc sensitivity observation only, not a validated threshold.
- Per-scenario mean silhouette: 0.352, 0.540, 0.594, 0.827, 0.780, 0.361, 0.121, 0.488 in scenario order.

### Failure, correction, and limits
- First run at SHA `5dc67591807c639f3511fcebdb06a9ef1b008a49` failed the evaluator assertion because monotonicity was checked in the wrong direction. The seven unit tests passed; all metrics were produced; the threshold sweep assertion alone was false due to the assertion bug. Corrected the logic: if a higher threshold accepts, every lower threshold must also accept.
- Corrected HEAD `b5d9b89a60c3389ecaedf3a5346c797b43a64040` passed Push and PR CI. The failure was retained and not erased.
- The diagnostic is geometry-dependent and misses several mixed scenarios. The sample is synthetic and small; no real-world calibration or semantic identity inference is established. No production integration or automatic split/merge.

### Learning-story seed
A single long ribbon can look like two piles when viewed from above; a crooked banana-shaped line can also look like two groups. Meanwhile, two different colored piles can look like one when the camera has too much background noise. Ask: “Does a neat-looking split prove there are two kinds of things?” No. The silhouette score is a geometric clue, not a label or truth detector. The ribbon/camera are teaching analogies, not the algorithm.

### Next question
NCA-2.0o: compare robust standardization, density-aware validity, and conservative multi-signal abstention under the same frozen scenario suite. Use separate development and held-out seeds. Do not select the 0.75 threshold using the current hidden-label results.


---

## 2026-12-02 — NCA-2.0o density-gap corroboration (implementation pending validation)

### Problem and decomposition
NCA-2.0n showed that raw two-means/silhouette splits some elongated/skewed pure distributions and misses partial-overlap, irrelevant-dimension, and scale-imbalance mixtures. NCA-2.0o tests a simple corroborating signal: after two-means, project onto the centroid axis and compare the gap between nearest points in opposite groups with typical within-group spacing.

### Hypotheses and decisions
Hypothesis: a real separated mixture may contain a larger low-density gap than an arbitrary two-way partition of one continuous distribution. Counter-risk: the ratio is sample-size and geometry dependent and may fail for overlapping/non-convex mixtures. Decision: keep thresholds fixed (silhouette 0.55, gap ratio 5.0), use new seeds 71–78, and leave production unchanged.

### Implementation
- Added `experiments/evaluate_density_aware_split_abstention.py`.
- Added six tests in `tests/test_density_aware_split_abstention.py`.
- Added bilingual protocol docs and CI evaluation/artifact.
- Reuses the NCA-2.0n eight scenario families with new seeds, 64 cases.
- Branch `research/nca-2-0o-density-aware-split-abstention`, based on NCA-2.0n docs HEAD `40ea8ce474561e7e8afb01c1b9fd6344d85d0a9b`.

### Experiment and evidence
Pending exact-head CI and artifact inspection. No detection/false-split claims yet.

### Limitations
The projection-gap ratio is a one-dimensional heuristic along the centroid axis. It may miss curved, overlapping, or non-convex structure, and its value depends on sample size and within-cluster spacing. Hidden labels are post-hoc only. No production learner modification or automatic split/merge.

### Learning-story seed
Two groups of beads may leave a visible empty space between them. But if one pile is a long continuous ribbon, a sorting machine can cut it in half even though there is no real empty gap. Ask: “Does a cut always mean there were two kinds?” No. The gap is a clue, not proof. The bead/ribbon story is an analogy, not the algorithm.

### Next question
After results, determine whether the corroboration reduces false splits at an acceptable detection cost. If so, validate on a separate seed set and additional curved/non-convex controls. If not, preserve the negative result and do not keep adding ad hoc thresholds.


---

## 2026-12-02 — NCA-2.0o density-gap corroboration: exact-head results

### Problem and decomposition
NCA-2.0n showed high false split rates for elongated/skewed pure distributions and low detection for partial-overlap, irrelevant-dimension, and scale-imbalance mixtures. NCA-2.0o tests whether a projection-gap ratio can filter some false splits without reducing detections on a new seed set.

### Hypotheses and decisions
Hypothesis: a real separated mixture may leave a larger low-density gap along the two-means centroid axis than an arbitrary partition of one continuous distribution. Decision: keep silhouette threshold 0.55 and gap-ratio threshold 5.0 fixed; compare baseline and corroborated outputs; no hidden-label tuning and no production changes.

### Implementation
- Added density-gap evaluator, six focused tests, bilingual protocol docs, and CI artifact.
- Eight scenarios × eight new seeds (71–78) = 64 cases.
- Branch `research/nca-2-0o-density-aware-split-abstention`; PR #27 https://github.com/xinghunbuxiu/nca/pull/27.
- Exact implementation HEAD `8cb60adf88b9d7098bbba5dd233508a4f2e559a0`.

### Experiment and evidence
- Push Run #46843564285 and PR Run #46843586556 passed. PR artifact `15585777877` was downloaded and parsed; all five evaluator assertions passed.
- Baseline: 10/24 pure false splits (41.7%); 16/40 mixed detections (40.0%).
- Density-gap corroboration: 6/24 pure false splits (25.0%); 16/40 mixed detections (40.0%). Four false alerts filtered; no baseline detections lost in this sample.
- Elongated pure false split fell 3/8→0/8; skewed pure remained 6/8 after filtering (baseline 7/8).
- Clear and unequal-density mixtures retained 8/8 detections each. Partial-overlap, irrelevant-dimension, and scale-imbalance mixtures remained 0/8.
- These are synthetic, small-sample results. No general density-estimation or semantic identity claim.

### Failures, corrections, and limits
- No CI failure at the exact implementation HEAD. The filter is incomplete: six skewed pure cases still produce corroborated split signals; the method does not recover mixtures that fail the baseline silhouette threshold.
- The projection-gap ratio is sensitive to projection axis, sample spacing, shape, and density. It is not a general cluster validity measure.
- No production integration or automatic split/merge.

### Learning-story seed
A large pile of one kind of sand can have a narrow gap after a careless shovel cut. Two different piles can be touching and leave no visible gap. A gap is evidence to inspect, not proof of two kinds. Ask: “Can we trust the gap if the shape is curved?” The sand/shovel is an analogy, not the algorithm.

### Next question
NCA-2.0p: validate the fixed rule on an untouched seed set and add curved/non-convex and multi-lobed pure controls. Keep thresholds frozen. If performance does not generalize, record the limitation rather than adding per-case exceptions.


---

## 2026-12-02 — NCA-2.0p held-out validation of density-gap corroboration (pending validation)

### Problem and decomposition
NCA-2.0o reduced some pure false splits without losing its baseline detections, but six skewed-pure false splits remained and mixtures hidden by overlap/nuisance/scale were still missed. NCA-2.0p tests whether the fixed thresholds generalize to untouched seeds and adds pure curved, ring-shaped, and multi-lobed controls.

### Hypotheses and decisions
A centroid-axis gap may help when two groups leave a real separation, but geometric shape alone can produce multiple modes within one semantic group. Freeze NCA-2.0o thresholds (silhouette 0.55, gap ratio 5.0); do not tune on this held-out set.

### Implementation
- Added `experiments/evaluate_heldout_gap_validation.py`, six focused tests, bilingual docs, and CI artifact.
- Eight scenarios × eight new seeds (91–98) = 64 cases.
- Pure: curved arc, ring, two-lobed bridge, skewed. Mixed: clear, partial overlap, irrelevant dimensions, scale imbalance.
- Branch `research/nca-2-0p-heldout-gap-validation`, based on NCA-2.0o handoff HEAD `5d347a36d9e7b2bb1061606f9466028a8c1f2932`.

### Experiment and evidence
Pending exact-head CI and artifact inspection.

### Limitations
Synthetic held-out seeds do not establish real-world generalization. A multi-lobed pure distribution is intentionally labeled as one semantic group to test the distinction between geometric multimodality and semantic identity. Hidden labels are post-hoc only; production ConceptLearner remains unchanged.

### Learning-story seed
A winding road may pass through two wide bends but is still one road; two separate roads may run close together. A geometric split does not automatically tell us how many roads there are. Ask: “What extra evidence would tell us whether there are one or two roads?” The road is an analogy, not the algorithm.

### Next question
After results, decide whether the fixed filter generalizes. If it fails on pure curved/multilobed controls, preserve the negative result and avoid threshold exceptions. If it holds, test on an independently authored dataset before production integration.


---

## 2026-12-02 — NCA-2.0p held-out density-gap validation: exact-head results

### Problem and decomposition
NCA-2.0o reduced some false splits on a new seed set, but skewed-pure false splits remained. NCA-2.0p froze both thresholds and evaluated on untouched seeds with curved, ring, multi-lobed pure controls plus mixed controls.

### Hypotheses and decisions
Hypothesis: the fixed density-gap rule may generalize beyond the original eight scenario seeds. Counter-hypothesis: geometrically multimodal pure data will still be misread as multiple concepts. Decision: no tuning; compare baseline and corroborated alerts; hidden labels only post-hoc.

### Implementation
- Added held-out evaluator, six focused tests, bilingual docs, and CI artifact.
- Eight scenarios × eight seeds (91–98) = 64 cases; 32 pure, 32 mixed.
- Exact implementation HEAD `524157f00e29a85eb71ae76141bdbacdd11b011c`; PR #28 https://github.com/xinghunbuxiu/nca/pull/28.

### Experiment and evidence
- PR Run #46845471424 passed; artifact `15587570782` parsed; all six assertions passed. Push Run #46845447891 was pending when recorded.
- Baseline: 21/32 pure false splits (65.6%), 8/32 mixed detections (25.0%).
- Corroborated: 14/32 pure false splits (43.8%), 8/32 mixed detections (25.0%).
- The filter removed seven false alerts without adding detections.
- Pure curved arc 7/8→2/8; ring 0/8; skewed 6/8→5/8; pure two-lobed bridge 8/8→7/8.
- Only clearly separated mixed control detected (8/8); partial overlap, irrelevant dimensions, and scale imbalance each 0/8.
- Key conclusion: a strong geometric split can exist inside one evaluator-defined semantic group. Geometry alone cannot establish semantic identity.

### Failures and limitations
- No CI failure at the exact PR implementation SHA. The negative result is empirical: held-out performance is poor for the broad intended use.
- The two-lobed bridge control exposes a conceptual limitation, not merely a threshold defect. Lowering or raising a geometric threshold cannot in general infer semantic unity.
- No production integration or automatic split/merge.

### Learning-story seed
One city can have several neighborhoods separated by parks; two different cities can touch at their borders. A map's shapes do not alone tell us which places belong to one city. Ask: “What other information do we need besides distance?” The map is an analogy, not the mechanism.

### Next question
NCA-2.0q: separate geometric modes from semantic categories by requiring independent context, attributes, or predictive behavior. Test whether extra evidence improves discrimination and whether the system correctly returns UNKNOWN when such evidence is absent. Do not reinterpret geometry as semantic identity.


---

## 2026-12-02 — NCA-2.0q structured attribute evidence boundary (pending validation)

### Problem and decomposition
NCA-2.0p demonstrated that geometric multimodality is not semantic identity: a single evaluator-defined group with two geometric modes was repeatedly split. NCA-2.0q asks whether independently observed structured attributes can provide a second evidence channel when geometry disagrees. Decompose into pairwise geometry decisions, pairwise attribute decisions, explicit insufficient/conflicting evidence, and a non-identifiability control where different hidden groups have identical observable evidence.

### Hypotheses and decisions
Hypothesis: attributes shared across geometric modes may support same-candidate proposals, while differing attribute profiles may distinguish semantic groups whose geometry overlaps. Counter-risk: noisy, missing, conflicting, or colliding attributes must reduce coverage or create false candidates. Decision: compare channels separately; never call a candidate a confirmed identity; retain UNKNOWN.

### Implementation
- Added `experiments/evaluate_structured_attribute_evidence.py`.
- Added seven focused tests in `tests/test_structured_attribute_evidence.py`.
- Added bilingual protocol docs and CI evaluator/artifact.
- Seven scenarios × eight seeds (101–108) = 56 datasets; 1,128 pairs per dataset.
- Branch `research/nca-2-0q-structured-attribute-evidence`, based on NCA-2.0p validated docs HEAD `f814fd3ef804770d54872437ec5e83af8212c35f`.

### Experiment and evidence
Pending exact-head CI and artifact inspection.

### Limitations
Attribute values are supplied structured synthetic evidence, not extracted from raw language. The experiment does not establish attribute truth, source independence, or semantic understanding. In the collision control, distinct hidden groups share identical observable attributes; the comparator can only produce candidates, not know hidden identity. No production learner changes.

### Learning-story seed
Two objects may look different because one is painted and one is unpainted, yet serve the same purpose. Two objects may look alike but serve different purposes. A picture and a property card provide different clues. Ask: “What if the property card is missing or wrong?” The system should say “not enough evidence.” The cards are an analogy, not the internal implementation.

### Next question
After exact-head results, decide whether structured attributes provide useful candidate evidence and whether UNKNOWN behavior is calibrated. Any future fusion rule must preserve provenance and must not treat synthetic attribute agreement as proof of truth or source independence.


## 2026-12-02 — NCA-2.0q evaluation aggregation failure and correction

### Failure

Two exact-head CI attempts failed at the structured-attribute evaluator after all seven focused tests passed. The scenario summary attempted to sum `accuracy_when_decided` values even when every pair was UNKNOWN, producing a TypeError for int + NoneType. This was an evaluator aggregation defect, not a classifier exception and not a reason to replace UNKNOWN with a numeric score.

### Correction

- Added `_mean_metric` to average only defined numeric values and return None when a metric has no defined observations.
- Added a regression test covering an all-undefined metric and a mixture of defined/undefined values.
- Kept the original failed runs visible; reran Push and PR CI on the updated exact HEAD.

### Limitations

An undefined accuracy is not zero accuracy and must not be treated as evidence of correctness or failure. Coverage and abstention remain separately reported. Wait for the updated exact-head artifacts before stating NCA-2.0q results.


### Experiment and evidence

- Exact HEAD 58f0b19a97bb1df8bf254042a01552011e45fede passed Push Run #46848545873 and PR Run #46848555218.
- Full suite: 320 tests; NCA-2.0q focused suite: 8 tests; evaluator assertions: 6/6 passed. Artifacts: Push 15587034420, PR 15588075867; both JSON outputs parsed successfully.
- 56 datasets × 1,128 pairs = 63,168 pairs.
- Same semantic group / two distant geometry modes: geometry accuracy 0.489 and 576 false DIFFERENT candidates per dataset; attribute channel 1.0 accuracy and coverage.
- Different groups / overlapping geometry: geometry accuracy 0.490 and ~560 false SAME candidates per dataset; attribute channel 1.0 accuracy and coverage.
- Attribute collision: attribute accuracy 0.489 despite full coverage; 576 false SAME candidates per dataset. This confirms observable non-identifiability, not a threshold defect.
- Missing fields: attribute coverage 0 and accuracy undefined; conflicting profile: coverage 0.489 and decided accuracy 1.0; noisy attributes: decided accuracy 0.915, coverage 0.834, and 80 false DIFFERENT candidates per dataset.

### Interpretation and limits

Structured attributes can complement geometry only when the supplied fields are discriminative and reliable. The collision control shows that complete but non-discriminative evidence can be worse than abstention. These are synthetic pairwise comparisons, not language extraction, semantic understanding, source-truth verification, or a general identity model. No fusion policy or production ConceptLearner change is justified.



## 2026-12-02 — NCA-2.0r declared-lineage support for attribute evidence

### Problem and decomposition

NCA-2.0q showed that structured attributes can complement geometry, but the attribute values were supplied without a test of whether repeated publishers represent new evidence or copies of the same origin. Decompose into (1) represent source declarations using the existing lineage graph; (2) trace OBSERVATION roots through COPY edges; (3) preserve UNKNOWN ancestry and conflicting values; (4) compare one root, multiple declared roots, and duplicated publishers; (5) construct a spoofed-source-ID control showing that source IDs do not prove real actor independence.

### Hypothesis and decision

Hypothesis: declared lineage can prevent copy/repost inflation and conservatively identify multiple declared roots. It cannot prove physical observation, true source identity, or independence. Decision: reuse nca.lineage without changing production code. Keep all outcomes as candidate support or UNKNOWN; never call MULTI_DECLARED_ROOT_CANDIDATE independent proof.

### Implementation

- Added experiments/evaluate_lineage_aware_attribute_evidence.py and tests/test_lineage_aware_attribute_evidence.py.
- Added eight synthetic scenarios × eight seeds, bilingual protocol docs, README entry, and CI evaluator/artifact.
- Branch research/nca-2-0r-lineage-aware-attribute-evidence, based on NCA-2.0q docs/results HEAD 68ceaeff5386fd6d9cf447e9f689314aef4a868c.

### Experiment and evidence

Pending exact-head CI and artifact inspection.

### Limitations

All lineage records and actor relationships are synthetic declarations. Multiple declared roots are not proof of independent real-world sources. A signer can create false OBSERVATION declarations; cryptographic signatures authenticate declarations, not observation truth. No production integration or automatic identity resolution.

### Learning-story seed

Three websites repeat the same sentence. Are there three independent witnesses, or did two copy the first? A family tree of citations can show who copied whom, but it cannot prove that two people with different names are really different people. Ask: “What evidence would prove the observers are independent?” The family tree is an analogy, not the actual graph algorithm.

### Next question

After validating lineage-aware support accounting, test conflict-aware fusion across geometry, attributes, and declared lineage. When channels disagree or provenance is incomplete, preserve UNKNOWN rather than majority-voting or inventing independence.



### NCA-2.0r experiment and evidence

- Exact HEAD 1c5de99d7611d6a82554d88615fb004b5c3d6693 passed Push Run #46850325583 and PR Run #46850339485.
- Full suite 328 tests; focused suite 8 tests; evaluator assertions 8/8. Artifacts Push #15588703059 and PR #15587748759 both parsed, 64 cases each.
- Aggregate decisions: 32 SAME_CANDIDATE, 8 DIFFERENT_CANDIDATE, 8 UNKNOWN_CONFLICT, 8 UNKNOWN_INSUFFICIENT, 8 UNKNOWN_PROVENANCE.
- COPY reposts: publisher count 3 but declared origin count 1 per field. This prevents duplicate publishers from inflating lineage support.
- UNKNOWN lineage: zero declared origins and UNKNOWN_PROVENANCE. Conflicting supported values: UNKNOWN_CONFLICT. Missing fields: UNKNOWN_INSUFFICIENT.
- Spoofed source IDs: two declared roots but one evaluator-only actual actor; output is indistinguishable from the two-actor declaration control and independence_proven remains false.

### Interpretation and limits

This validates declared-lineage accounting only. It does not prove real-world source identity, physical observation, honesty, or independence. Cryptographic signatures authenticate declarations but do not make false declarations true. No production lineage or ConceptLearner change.



## 2026-12-02 — NCA-2.0s conflict-aware evidence fusion

### Problem and decomposition

NCA-2.0q showed geometry and structured attributes can disagree; NCA-2.0r showed declared lineage can suppress duplicate repost counting but cannot prove real source independence. The next question is how to combine channels without majority voting. Decompose into: geometry decision, attribute decision, lineage completeness, cross-channel conflict, explicit abstention, and a paired non-identifiability control.

### Hypothesis and decision

Hypothesis: a conservative policy requiring complete declared lineage and agreement between geometry and attributes will prevent some one-channel false candidates, at the cost of lower coverage. Decision: no weighted score or majority vote. Agreement produces only a CONSENSUS_*_CANDIDATE; disagreement becomes EVIDENCE_CONFLICT; missing or uncertain lineage remains UNKNOWN.

### Implementation

- Reuses existing NCA-2.0q and NCA-2.0r evaluators; no production module changes.
- Adds 11 synthetic scenarios × 8 seeds (141–148) = 88 cases, focused tests, bilingual protocol, README and CI artifact.
- Paired controls have identical observable source declarations but differ in hidden actual-actor mapping and evaluator labels.

### Experiment and evidence

Pending exact-head CI and artifact inspection.

### Limitations

Synthetic only. Geometry and attributes are not inherently independent. A consensus candidate is not identity proof. If observables are identical but hidden realities differ, the system must produce identical outputs; this is a hard information limit. No production integration.

### Learning-story seed

Two detectives bring different clues. If one says “same” and the other says “different,” taking a vote may be wrong; they should mark the case “needs more evidence.” A copied newspaper article is still one original report. Two different reporter names do not prove two different reporters. These are analogies, not the algorithm.

### Next question

Evaluate coverage-versus-error tradeoffs under held-out source dependency, noisy attributes, and incomplete lineage. Do not turn consensus into a final identity decision.



### NCA-2.0s experiment and evidence

- Exact HEAD 62c4a9ed41a810422e27b62c2098b5527a1dcdb2 passed Push Run #46851794864 and PR Run #46851817204.
- Full suite 337 tests; focused NCA-2.0s suite 9 tests; evaluator assertions 9/9. Push artifact #15589237169 and PR #15589151834 were both downloaded and parsed; summaries match.
- 88 cases: 40 CONSENSUS_SAME_CANDIDATE, 8 CONSENSUS_DIFFERENT_CANDIDATE, 8 EVIDENCE_CONFLICT, 8 UNKNOWN_CONFLICT, 8 UNKNOWN_INCOMPLETE_CROSS_CHANNEL, 8 UNKNOWN_INSUFFICIENT, 8 UNKNOWN_PROVENANCE.
- Candidate coverage 54.5%; accuracy among candidates 66.7%; 16 false SAME and zero false DIFFERENT.
- Geometry/attribute disagreement abstained. Unknown lineage, conflicting sources, missing fields, and undecided geometry each remained explicit UNKNOWN.
- Attribute collision and spoofed source IDs each yielded 8/8 false SAME candidates. The independent-root and spoofed-root controls had identical observable declarations but different hidden actor/label realities and identical fusion outputs.

### Interpretation and limits

The conservative fusion policy reduces some one-channel decisions but does not solve non-identifiability. Consensus can still be wrong when observables collide or source IDs are spoofed. The measured candidate accuracy and false SAME rate are not acceptable evidence for production identity resolution. No production integration or automatic merge.



## 2026-12-02 — NCA-2.0t exhaustive fusion state-machine validation

### Problem and decomposition

NCA-2.0s introduced conservative fusion, but a correct idea can still be implemented incorrectly in edge cases. Decompose the policy into geometry status, attribute status, lineage status, conflict precedence, and consensus eligibility. Enumerate the complete finite state space rather than sampling only hand-picked cases.

### Hypothesis and decision

Hypothesis: the current fusion function matches its documented policy for all 48 status combinations and preserves invariants under seeded fuzz inputs. Decision: compare against a separately authored specification, exhaust all combinations, then test 1,000 seeded combinations. This validates state-machine consistency, not evidence truth.

### Implementation

- Added experiments/evaluate_fusion_state_machine_validation.py and tests/test_fusion_state_machine_validation.py.
- Added 48-combination exhaustive matrix and 1,000 deterministic fuzz cases.
- Added bilingual protocol docs, README, CI evaluator/artifact, and project state/memory/log.
- Branch research/nca-2-0t-fusion-state-machine-validation, based on NCA-2.0s.

### Experiment and evidence

Pending exact-head CI and artifact inspection.

### Limitations

A correct state machine can still make wrong candidate proposals when evidence channels collide or are correlated. This stage cannot repair NCA-2.0s false SAME candidates. No production integration.

### Learning-story seed

Before a referee uses a rulebook, test every possible combination of “same,” “different,” and “unknown.” A referee who handles only easy examples may make mistakes on edge cases. The truth table is a testing tool, not the mind itself.

### Next question

After validating the fusion state machine, test whether its candidate coverage and error rates remain stable under held-out correlated channel errors, noisy attributes, and source-dependency perturbations. Do not equate correct software execution with correct knowledge.



## 2026-12-02 — NCA-2.0t exact-head results

- Exact HEAD 53be721b66da16de159b7ee3e4c4ce7f42581a63: Push CI #46853052947 and PR CI #46853084990 passed, 73/73 workflow steps each.
- Full suite 345 tests; focused NCA-2.0t suite 8 tests.
- Exhaustive matrix 48/48 matches independent specification; 1,000 seeded fuzz cases pass; all 8 evaluator assertions pass.
- Push artifact #15589847386 and PR artifact #15590248463 downloaded and parsed; JSON outputs match.
- State counts: 1 SAME candidate, 1 DIFFERENT candidate, 2 EVIDENCE_CONFLICT, 15 UNKNOWN_CONFLICT, 15 UNKNOWN_INSUFFICIENT, 12 UNKNOWN_PROVENANCE, 2 UNKNOWN_INCOMPLETE_CROSS_CHANNEL.

### Interpretation

The implementation conforms to its finite decision table for all enumerated inputs. This is a software correctness result, not evidence truth. Upstream signals can still be correlated, spoofed, or observationally indistinguishable. No production identity logic was changed and no production decision is authorized.



## 2026-12-02 — NCA-2.0u correlated upstream evidence stress

### Problem

NCA-2.0s showed that two channels can agree incorrectly under identical observable collisions or spoofed lineage. NCA-2.0t proved the fusion state machine follows its policy, but this does not make upstream evidence independent. Need isolate the effect of correlated channel errors from changes in individual channel quality.

### Hypothesis and decomposition

Hold each channel's marginal error rate constant at 12%; vary only the probability of a shared error shock. Also include 5% missingness per channel. Balanced hidden SAME/DIFFERENT labels are evaluation-only. Declared lineage is marked complete in all cases, while actual source dependency remains hidden from the algorithm.

### Decision and implementation

Use a mixture model: with probability rho both channels share one Bernoulli(0.12) error; otherwise each has an independent Bernoulli(0.12) error. Ten seeds × five rho settings × 2,000 pairs = 100,000 pairs. Record candidate coverage, accuracy, false SAME/DIFFERENT and false consensus. Add eight focused tests and CI artifact. No production code changes.

### Experiment

Pending exact-head CI and artifact inspection.

### Limits

This is a synthetic stress model, not a real-world error estimate. It measures sensitivity to dependence under a deliberately simple error model; it does not estimate the real dependence between geometry and attributes or validate the source independence claim.

### Learning-story seed

Two witnesses may repeat the same rumor. Counting them as two independent confirmations is wrong if both copied the same original. The experiment changes how often both channels share the same mistake while keeping each one's personal error rate fixed. This story is an analogy, not the mathematical mechanism.

### Next

Compare observed false consensus to the theoretical joint-error baseline, inspect coverage/accuracy tradeoffs, then test whether any additional evidence can detect dependency without using hidden labels.



### NCA-2.0u first validation failure and correction

- First exact-head Push run #46855392235 failed the full suite (353 tests; 5 errors) because the evaluator's aggregate assertion inspected each 2,000-pair seed batch against a ±2.5 percentage-point marginal-error tolerance. One or more small batches deviated by sampling noise even though the 20,000-pair correlation-group marginals were within target (observed group means approximately 0.118–0.123).
- The joint-error-rate monotonicity and false-consensus monotonicity assertions passed in that run. The failure was in the overly granular marginal-check criterion, not evidence that the shared-error mixture changed the theoretical marginal rate.
- Corrected the criterion to inspect aggregated 20,000-pair group marginals with a ±1 percentage-point tolerance; retained per-run empirical rates for transparency.
- Five test methods had each rerun the entire evaluator and surfaced its deliberate SystemExit as test errors. Changed the test fixture to run the deterministic experiment once per test class and reuse the result.
- The first failure remains part of the research record. Revalidation on the updated exact HEAD is pending.

 
## 2026-12-02 — NCA-2.0u exact-head results and validation closure

- Exact tested HEAD: `a4d4ccd6d05029fad940a8feb280ec8968029748`.
- Push CI #46856008292 and PR CI #46856014830 both succeeded. Each passed 353 full tests, the 8-test NCA-2.0u focused suite, and all 8 evaluator assertions.
- Push artifact #15591626113 and PR artifact #15591876160 were downloaded, parsed as JSON, and byte-matched (SHA-256 `16b98929912a9a66bd12f353ca576e7c0d7316de155ceb6e9c647329678b1cde`).
- False consensus rate by rho: 0.00=1.250%, 0.25=3.805%, 0.50=6.025%, 0.75=8.405%, 1.00=10.910%. This is an 8.73× increase from independent to fully shared errors.
- Marginal geometry/attribute error rates remain near 12%. Candidate coverage rises 71.09% to 90.37%, while candidate accuracy falls 98.24% to 87.93%.
- All 8 assertions pass, including complete 50-run matrix, 100,000 cases, monotonic joint-error/false-consensus behavior within declared tolerances, candidate invariants, and unchanged production modules.

### Interpretation and limits

This is synthetic sensitivity evidence, not a real-world error-rate estimate. It demonstrates that agreement does not establish independence: correlated upstream errors create false consensus even when marginal channel error rates stay fixed and declared lineage is complete. It does not estimate real channel dependence or prove a general dependency detector. No production fusion or learning logic changed. PR #34 remains open and unmerged.

### Preserved first failure and correction

The initial exact-head Push run #46855392235 failed because the marginal-rate assertion was applied to each 2,000-pair seed batch, and multiple test methods each reran the full evaluator. The correction evaluates marginal rates over each 20,000-pair correlation group (±1 percentage point) while retaining per-run measurements, and reuses one deterministic evaluator result per test class. The original failed run remains preserved as evidence; the corrected exact HEAD is the one validated above.


## 2026-12-02 — NCA-2.0v observable provenance identifiability

### Research question and prior-work boundary

NCA-2.0k/r/s already tested non-identifiability in numeric views, declared lineage, source-ID spoofing, and conflict-aware fusion. Repeating those controls would add little. NCA-2.0v carries the same identifiability question through the existing Ed25519 signed-lineage and dual-signed collection-event implementations.

### Protocol

- Build one deterministic signed observable packet and reuse it unchanged in three hidden worlds.
- World 1: two real actors and two upstream roots.
- World 2: one real actor controls both source IDs and both channels share one upstream root.
- World 3: two real actors share one upstream root.
- Decision path receives only signed envelopes and the source-ID/key registry. Hidden actor/upstream mappings are evaluator-only and read after decisions.
- Require identical canonical packet bytes and identical decisions across all hidden worlds.
- Require UNKNOWN_INDEPENDENCE when signatures and collection witnesses validate but real operator/upstream independence is not observable.
- Add controls for declared COPY ancestry, UNKNOWN ancestry, missing witness signatures, replay, tampered signatures, and unknown keys.

### Implementation

- Added experiments/evaluate_observable_provenance_identifiability.py.
- Added 10 focused tests in tests/test_observable_provenance_identifiability.py.
- Added English and Chinese protocol documents.
- Added CI test/evaluator/artifact step and enabled push/PR workflow triggers for the stacked 2.0v branch.
- Reused existing nca/lineage.py, nca/signed_lineage.py, nca/witness.py, and nca/signatures.py. No production module changed.

### Exact-head validation

- Exact HEAD d3d1da6077a93b8eb79e5ea1cf59a2ef5c7132de.
- Push CI #46873917231 and PR CI #46873926887 both succeeded, 77/77 steps each.
- Each workflow passed 363 full tests and all 10 focused tests; all 13 evaluator assertions passed.
- Push artifact #15599656694 and PR artifact #15599312797 were downloaded and parsed. Their JSON payloads are byte-identical: 4,149 bytes, SHA-256 aa60a024f57f00aeb80c0d2d80ce6055a37f428e48d8605c4b868d1a04afc9fe.
- The single observable packet was 3,740 bytes with SHA-256 e0d0e87b6ccec28171862913a26594839faeafcbc4c2eca4d83ae299641fdc7e in every world.
- Hidden actor counts were 2, 1, 2; hidden upstream counts were 2, 1, 1. All three decisions were exactly UNKNOWN_INDEPENDENCE.
- The signed declarations and both dual-signed collection events verified. Nevertheless observations_proven, claim_truth_proven, and independence_proven all remained false.
- Declared copy control: three publishers, one origin. UNKNOWN ancestry stayed INCOMPLETE_LINEAGE. Missing witness, replay, tampered signature, and unknown-key controls were rejected.
- PR #35 remains open and unmerged.

### Interpretation and limits

The experiment establishes that the existing signatures and dual-signed witness mechanism authenticate declared statements and enrolled keys, but do not identify whether distinct source IDs correspond to distinct real-world operators or independent upstream data. Identical observable bytes require identical decisions. UNKNOWN_INDEPENDENCE is therefore the evidence-honest result under this observation model. This is a deterministic synthetic mechanism experiment, not a real-world independence detector or statistical fraud estimate.

### Next

Investigate what additional observable trust evidence could actually reduce this ambiguity, and make every added assumption explicit: independent identity enrollment, capture-device attestation, separately retained raw observations, administrative-domain separation, or external audit. Do not assume any of these are already implemented or automatically trustworthy. Do not change production fusion/learning logic without a separate threat model and validation.
