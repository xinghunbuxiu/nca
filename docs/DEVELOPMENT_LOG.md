## 2026-12-14 — 原型103：细胞信号传播机制审计与路径汇合验证

- 审计 CellSignalNetwork、TemporalCellSignalNetwork 与 AdaptiveCellularTouchSensor，确认已有即时单跳和逐 tick 逐跳两种机制，不重复造轮子。
- 新增分叉传播汇合测试：同一原始来源经两条路径到达 junction，事件路径分别保留，节点活动按有界求和汇总。
- 新增 transmission=0 的边界测试。
- 明确来源追踪缺口：source_cell 不能区分同一来源细胞在不同时间产生的独立刺激；汇总活动无法反推事件级幅度。
- 本轮不改运行时传播实现，不接入注意或记忆。下一步先设计并验证唯一 stimulus_event_id 的来源契约。

## 2026-12-14 — 原型102：连续空间距离与空间区域分组

- 保持五个二维连续位置不变，扫描欧氏距离阈值0.1/0.4/0.5/1.0，观察连通区域合并。
- 增加刚体旋转不变性、零阈值分离、非法阈值与区域数量单调性测试。
- 使用区域最大成员强度排序，容量1选取一个区域；不将成员强度求和。
- 本原型不改生产注意机制、不写入记忆；坐标与阈值均为合成模型参数。
- 下一步应区分“几何相邻”与“组织/细胞连接导致的信号传播”，不能将前者直接推断为后者。

## 2026-12-14 — 原型101：空间注意分组的分辨率敏感性

- 固定五个角度位置（0°、20°、44°、179°、-179°），对照8、16、32个周向扇区。
- 分别统计局部位置组与环形相邻空间区域组的数量。
- 检查同一物理位置布局是否因离散网格变化而改变分组结果，并覆盖环形边界相邻性。
- 本原型只检查表示层，不改生产注意机制、不写入记忆；扇区数量和角度均为合成实验参数。
- 后续需要比较连续距离/邻域定义与离散扇区定义，不能把当前分组规则直接当作生理机制。

## 2026-12-14 — 原型100：空间区域注意的弱信号连带效应

- 用三个可控合成输入场景，比较单通道、局部位置组、空间活动区域在容量1下的选择结果。
- 测量区域选中后随强信号进入的弱邻近信号，以及被遗漏的独立高优先级信号。
- 覆盖单个弱邻居、连续区域扩张、两个独立强竞争区域三类布局。
- 复用原型99的分组算法与现有 AttentionSelector，不改生产注意机制，不写记忆。
- 弱/显著阈值仅用于合成实验的分析标签，不是生理阈值。
- 初步研究方向：检查区域整体选中是否需要区域内二级竞争或局部抑制；不能把减少遗漏直接等同于注意质量提高。

## 2026-12-14 — 原型99：比较注意竞争的三种粒度

- 保持原型98的单通道选择器不变，新增选择层实验，比较单受体通道、同扇区局部位置组、环形邻接的空间活动区域。
- 增加分离扇区和相邻扇区两种几何接触布局，避免只用一种空间布局得出结论。
- 组优先级取组内最大通道优先级，不求和，避免仅因组内通道数量较多而重复累加相关活动；这只是保守实验规则。
- 以各模式自己的候选单位计量容量，同时报告底层通道数量、遗漏数量和覆盖扇区数；不把不同单位的容量误称为等成本预算。
- 本原型仅研究注意选择，不写入记忆账本、不改生产注意机制。
- 下一步应核对两种布局的真实输出，并扩展接触位置/强度组合，检查组边界、平局和遗漏是否稳定；再决定是否值得把注意粒度接入编码链路。

## 2026-12-14 — 原型98：多点触觉输入与有限注意竞争

- 构造同一身体同时与两个空间分离物体发生几何接触的场景，两个接触映射到不同身体扇区。
- 保留 `BodySignalIntegrator` 的空间活动场作为独立观察，不将其压缩成全身标量送入注意。
- 比较注意容量 0/1/2/4 下的受体通道选择与记忆线索数量。
- 确认现有容量按单个受体通道计量，而不是按身体位置/接触事件计量；容量1可能只记录某个位置的一种通道。
- 发现同优先级由 signal_id 字典序确定性打破平局；输入顺序无关，但可能造成稳定空间偏置，暂不将其解释为生物注意规律。
- 未注意通道仍不进入个体记忆。
- 下一步应比较单通道、局部位置组和空间活动区域三种注意粒度，不应直接预设哪种更像人类。

## 原型97端到端输入修正：使用具身世界的真实几何接触输出

- 集成测试不再直接构造 PerceivedObject；改由 `EmbodiedWorld.execute(Body, MotorCommand)` 根据身体与物体几何重叠生成感知输出。
- 感知输出进入 AdaptiveCellularTouchSensor，再进入原型97注意/编码入口。
- 账本断言检查模拟器内部物体 ID 不会泄漏给个体。
- 结合前一轮的释放帧检索测试，链路现在覆盖几何接触→局部受体→注意→经历账本→记忆痕迹→后续身体信号触发的延迟检索。
- 仍是二维简化物理模型，不是现实人体力学或神经生理复现。
## 原型97验证加强：使用后续触觉帧触发延迟检索

- 修正集成测试：不再直接把第一次记忆痕迹的 cue_signature 传回检索。
- 先记录接触帧，再让同一受体经历刺激释放；释放产生新的变化敏感信号帧。
- 第二帧经相同注意入口选出跨帧稳定的通道 cue，再在延迟 tick 检索第一次接触经历。
- 这样验证的是“后续身体信号作为检索线索”，而非仅验证把旧 cue 手工传入 retrieve。
- 仍然只是结构化通道匹配，不代表语义回忆或内容真实性。
## 2026-12-14 — 原型97：机械触觉帧接入注意与情景编码

### 研究问题
已有触觉受体输出能否以保留来源的方式进入有限容量注意，并且只有被注意的身体信号进入情景记忆？

### 实现
- 新增 `nca/sensory_attention.py`，将感官观察映射为稳定的受体通道 cue ID，再调用既有 `AttentionSelector`。
- 区分跨帧稳定的 cue 身份与每次出现的 frame/event 身份；记忆线索可重复，来源仍指向具体经历事件。
- 机械感受器的 activation 与 change_magnitude 分别作为注意 magnitude/change 输入；零活动通道不进入注意。
- 追加 SENSORY_SIGNAL 账本事件，仅写入注意选中的观察；再调用既有 `encode_attended_signals` 写入 MemoryAccessibility。
- 新增5项集成测试，覆盖接触→受体→注意→账本→记忆→延迟检索、未注意隔离、静默通道和来源身份。

### 认知边界
- encoding_strength 仍由实验输入，不从注意优先级推导。
- cue ID 是通道/位置索引，不代表语义理解；延迟命中是结构化 cue 检索，不是回忆真实性证明。
- 本轮不修改关联传播、不启动原型96，也不宣称完整认知闭环。

### 验证
提交后以最新 main HEAD 对应的 GitHub Actions 完整 CI 为准；若出现失败，保留失败记录并修正。

## 2026-12-12 — 具身条件学习最小原型 01

### 研究问题
个体能否从自己的身体反馈中形成线索—结果联系，并在下一次遇到相似线索时产生预期；当前强烈生理需求是否能改变过去形成的回避倾向？

### 分解与假设
- 无经历时，不应对线索拥有学习所得的预期。
- 直接进食后的身体反馈可形成线索—结果联系。
- 预期应与当前身体状态分开保存。
- 严重饥饿应提高再次尝试概率，但不能保证一定尝试。
- 预期不能改变身体；只有实际行动后的世界/身体反馈能改变身体。
- 相互矛盾的结果必须保留，不能把刺激固定标成“安全”或“危险”。

### 设计决策
新增独立的具身学习原型，不改写现有文本事实解析和监督式规则学习模块。线索只用不透明的感官签名，不预装物品类别和用途。当前只实现单一个体的直接经历；观察学习、语言传播、真实生理模型和因果推断明确留作后续，不假装已经具备。

行动选择不使用单一加权奖励分数，而是保留两个竞争的随机行动通道：饥饿需求和预期缓解激活尝试通道；预期不适激活暂缓通道，且其影响随当前饥饿紧迫程度减弱。通道激活量分别可审计，参数是实验假设，不是生物学常数。

### 实现
- 新增 `nca/embodied_learning.py`：身体饥饿状态、实际身体反馈、不可变经历记录、线索条件预期、可解释决策轨迹和概率行动选择。
- 新增 `tests/test_embodied_learning.py`：覆盖无经历、正向反馈、不适反馈、严重饥饿覆盖回避倾向、线索隔离、矛盾经历、决策不修改身体、实际反馈修改身体、输入校验和死亡后停止学习。
- 新增 `docs/EMBODIED_LEARNING_01.zh-CN.md`：记录实验范围、科学边界、运行方式和下一步。
- 未修改既有认知模块；未引入外部依赖、预训练模型或网络调用。

### 实验与证据
GitHub Actions Run #1631（代码提交 `0dc3e75e2fd7fcc64add2361c07c4a635ad3b70e`）和 Run #1632（记录提交）均执行到本次新增的 10 个具身学习测试，全部通过。两次全量测试均在既有 `tests/test_segmentation09_adjudication_policy.py` 导入 `nca.segmentation09_adjudication_policy` 时失败，原因是当前 main 中缺少该模块；后续 benchmark、robustness 和中文语料步骤因此跳过。不能把全量 CI 标记为成功。概率策略参数尚未校准，结果只验证机制实现，不证明人类行为真实性。

### 局限
当前只覆盖单一个体、一个简化生理需求、直接经历和精确线索匹配。没有完整生命世界、观察者记忆、交流、情境识别、因果归因或主观体验。单次身体不适只形成经历联系，不代表发现了毒性或真实因果关系。

### 儿童学习故事素材
一个孩子第一次尝试一种外观线索，身体后来舒服或不舒服。第二次再看到相似线索，过去的经历让他犹豫或愿意接近。但如果他已经非常饿，仍可能再次尝试。故事必须显示：预期只是根据过去经历作出的猜测，真正结果要等再次行动后才知道。

### 下一步
先单独复核本次 10 项测试，并处理或恢复缺失的 SEGMENTATION-09 模块，使全量 CI 恢复；不要删除其测试。随后设计观察者通道，严格区分亲身经历与旁观经历；观察者不能获得行动者未表现出来的内部身体状态。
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


## 2026-12-12 — SEGMENTATION-09 adjudication policy implementation

### 触发原因
具身学习原型提交后，全量 CI 暴露出 2026-12-05 已提交的 `tests/test_segmentation09_adjudication_policy.py` 引用了不存在的实现模块。追查该测试的提交记录（`48d7ccb`）确认当时只提交了测试，没有提交对应实现；因此这是未完成的既有功能，不是具身学习代码引入的回归。没有删除或跳过测试。

### 实现范围
新增 `nca/segmentation09_adjudication_policy.py`，按现有测试契约实现：
- 对候选查询进行输入验证，拒绝未知来源、重复来源、重复目标、非法预算和来源校准状态不匹配。
- 将共享 `group_id` 的相关来源视为一个独立来源组，避免相关模型重复计票。
- 分开计算来源分歧、可靠性/校准不确定性和弃权不确定性，保留可审计分项。
- 未校准来源和高后验方差会提高人工/独立仲裁优先级，但不把其回答视为错误或真相。
- 以目标 ID 稳定排序；限制预算、排除已仲裁/待处理目标，并在一个批次中每个 context 最多选一项。
- 生成盲仲裁包，不暴露来源回答或分数；明确要求独立判断。
- 返回 `source_agreement_treated_as_truth=False`。

### 边界
该模块只负责选择“哪些项目值得独立仲裁”，不负责判定答案，不把多数票、模型一致或模型校准分数当作事实。可靠性分项是透明的工程优先级启发式，尚未通过真实仲裁结果校准。

### 验证
本次提交后由 GitHub Actions 全量运行。只有所有原有测试、具身学习测试和既有 benchmark 步骤均通过，才记录 CI 成功。


## 2026-12-12 — 观察者记忆通道原型 02

### 研究问题
个体如何保存他人行为的观察经历，同时不读取行动者的隐藏身体状态？

### 实现
- 新增 `ObservedEvent`：仅包含事件 ID、行动者 ID、感官线索签名、观察到的动作签名和可见结果签名。
- 新增 `Individual.observe`、`observations` 和 `observed_pattern_for`。
- 观察记忆与直接身体经历分开；观察结果仅按线索统计，不解释语义和因果。
- 新增 5 项测试，覆盖来源隔离、无人观察的死亡不自动传播、可见结果冲突保留、隐藏身体反馈不可读取、重复/非法/死亡后写入拒绝。

### 科学边界
这是观察记录与来源隔离，不等于完整观察学习。当前不模拟注意、动作表征、情绪感染、动机变化，也不让观察直接改变行动选择。模拟记录不代表机器具有主观体验。

### 验证
GitHub Actions Run #1635（commit `a379aea498fa69c3820cdb324236d1feabbeec06`）全量成功：标准库测试、受控学习基准、多随机种子鲁棒性测试、中文事实解析语料和中文意图门控语料全部通过。


## 2026-12-12 — 观察后自身反应与预期原型 03

### 研究问题
观察者看到他人的动作和可见结果后，如何把自己的反应与行动者的隐藏状态区分，并在再次遇到线索时产生预期？

### 实现
- 新增 `ObserverReaction`：记录观察者自己的不适和唤醒反馈，由观察者自身身体/情绪模拟提供。
- 新增 `ObservedAffectEpisode` 和 `ObservedAffectExpectation`，将观察后自身反应与具体观察事件、线索关联。
- 只能对自己已经观察过的事件记录自身反应；同一事件不能重复登记。
- 决策轨迹分别保留 DIRECT 预期不适与观察后自身预期不适，避免来源混淆。
- 观察后自身预期可影响暂缓行动通道，但不会直接改变饥饿或把观察结果解释成因果。
- 新增 4 项测试，覆盖反应来源、预期形成、行动倾向变化、未观察事件拒绝和未知线索无预期。

### 科学边界
这是简化的观察后自身反应联结，不等于完整观察学习。反应值是模拟输入，不代表主观体验；一次观察不证明物品有害或行动者的真实身体状态。

### 验证
GitHub Actions Run #1635（commit `a379aea498fa69c3820cdb324236d1feabbeec06`）全量成功。随后 Run #1636（commit `23edd65129c477fd149da015db951108c21622d4`）全量成功，且新增测试确认观察来源不能伪装为 DIRECT。


## 2026-12-12 — 交流信号与共同注意关联原型 04

### 研究问题
在没有预装词典和语言含义时，孩子如何从照顾者发出的声音/手势与共同出现的对象之间形成初步联系？

### 实现
- 新增 `CommunicationEvent`，记录说话者、信号模式、共同出现的对象感官线索和 COMMUNICATED 来源。
- 新增 `Individual.receive_communication` 与 `communication_associations_for`。
- 每个接收者独立保存收到的交流事件；未收到信息的人不会自动获得记忆。
- 只统计信号与参照线索的共同出现，不预装词义，不传输说话者的信念、证据或真伪判断。
- 冲突参照和无参照信号均保留，不强制指定唯一含义。
- 新增 5 项测试，覆盖接收隔离、重复共现、不同信号关联同一参照、冲突/无参照保留、私有知识不自动传递。

### 科学边界
共同注意、词汇学习和社会交流是复杂发育过程。当前只是最小共现记忆机制，不等于理解词义、掌握语言或知道对象的真实属性。


### 验证补充
GitHub Actions Run #1638（commit `d0753e9b5c4bdb8d1200c8b72cfe388395cb920d`）全量成功。标准库测试、受控学习基准、多随机种子鲁棒性测试、中文事实解析语料、中文意图门控语料全部通过；本次新增的 5 项交流记忆测试均通过。


## 2026-12-12 — 感知经历驱动的临时概念形成原型 05

### 研究问题
个体没有物体名称、类别标签和世界实体 ID 时，能否仅凭自己的感知经历，暂时判断不同观察是否可能来自同一个对象？

### 实现
- 新增 `nca/concept_formation.py`：`PerceptualObservation`、`ConceptLearner`、`ConceptAssignment`。
- 感知输入只包含个体可见特征签名、感知位置和观察序号；不接收世界实体 ID、语义标签或隐藏属性。
- 匹配使用特征重合度与短时空连续性两类弱证据。
- 匹配充分则加入既有临时概念；没有足够证据则建立新概念；多个候选分数接近则标记 AMBIGUOUS，观察保留为未归属记录。
- 内部 concept-N 只是个体记账 ID，不代表真实实体身份。
- 新增 7 项测试，覆盖局部特征重合、远距离相似物体、近距离歧义、视角特征变化导致证据不足、时间间隔、重复/乱序输入和隐藏世界身份隔离。

### 科学边界与风险
该原型是离散特征输入上的保守数据关联，不是视觉感知、物体永久性、跨视角识别或人类概念形成的完整模型。仅靠特征相似和位置连续，仍可能把相邻相似物误关联，也可能把同一物体因视角变化拆成两个概念。当前选择显式保留不确定性，不伪装成已解决问题。感知位置是个体估计，不是世界真值坐标。

### 验证
代码、测试和中文设计说明已提交 main。实现提交 `ece6cfc6e16880de6e24bb0eac23b89aa90b685b`，测试提交 `822c02a1e6d78306ca7005082a4a31faa069b5ed`，说明提交 `127b60ee96f0ae6cc86ccedcfc0521054627f6a5`。GitHub Actions Run #1642 在记录时处于 in_progress；尚未宣称 CI 通过。


## 2026-12-12 — 概念形成原型 05b：逐帧感知与短时运动连续性

### 发现的问题
原型 05 把每次观察都当作单独时间步，无法表达同一时刻同时看到多个对象；仅比较上一次位置，也无法稳健追踪持续移动中的对象。该接口不足以表示连续感知场景。

### 实现
- 扩展 `ConceptLearner.observe_frame(sequence, observations)`，允许一帧包含多个感知记录。
- 一帧内采用保守的一对一关联：一个感知不能更新多个概念，一个概念不能吸收同一帧多个感知。
- 根据同一概念最近两次感知位置估计短时运动趋势，预测下一帧可能位置。
- 在配置的短时间间隔内允许跨过未观察帧；不读取世界隐藏位置或实体身份。
- 候选接近、多个检测争用同一概念时保留 AMBIGUOUS。
- 保留原 `observe` 单感知接口作为便捷入口。
- 新增 5 项测试：同帧多对象、连续移动、短时遮挡间隔、一个轨迹被多个检测争用、非法帧输入原子性。

### 科学边界
运动预测只是个体已有感知历史上的短期预测，不等于物体永久性或可靠重识别。视角改变导致特征完全不同、长时间遮挡、交叉运动和突然加速仍未解决。当前系统还没有从图像学习特征，也没有形成对象语义。

### 验证
GitHub Actions Run #1647（commit `77ff0fba33e065614e0f24af096314088fb6ad7f`）全量成功：标准库测试、受控学习基准、多随机种子鲁棒性、中文事实解析语料和中文意图门控语料全部通过。

### 下一问题
从“被动观察”转向“主动探索”：当两个临时概念假设难以区分时，个体能否根据自己已有的不确定性选择一次能区分它们的动作？动作结果必须由世界/身体模拟反馈，认知模块不能提前读取隐藏答案。

## 2026-12-12 — 主动探索原型 06：亲历动作结果驱动的探索选择

### 研究问题
当个体保留多个临时感知假设时，能否利用自己过去执行动作后的感知结果，选择一个可能区分这些假设的身体运动命令？

### 实现
- 新增 `nca/active_exploration.py`：`MotorCommand`、`PerceptualHypothesis`、`ActionExperience`、`ActiveExplorer`。
- 运动命令只包含低层运动参数，不预装动作名称、技能或用途。
- 预测仅检索个体本人曾执行相同命令、且起始感知特征相似的经历；没有支持时返回未知。
- 对多个临时假设预测动作后的感知特征，选择预测结果差异较大的命令；证据强弱会影响排序。
- 认知模块不执行动作，也不读取世界实体身份、隐藏属性或未来结果。调用方必须先让身体/环境模拟器执行，再把实际感知反馈写入经历。
- 新增 7 项测试，覆盖无经验不预测、经验预测、区分性动作选择、未知结果不编造、冲突经验降低置信度、经历时序和无预装语义用途。

### 科学边界
这是离散感知特征上的最小动作—结果检索模型，不是完整主动知觉或运动控制。当前只支持相同命令参数的经验检索，未学习连续动作空间和身体动力学；也未整合生理需求、疲劳、疼痛、风险、注意力与行动能力约束。模拟反馈不是主观体验。

### 验证
测试提交 `6e7bc21e1eeec7f5b1e652b0eef3ecbebfa68e11` 的 GitHub Actions Run #1651 全量成功。实现与文档提交 `d3ba3c83326e8a27c99a72aa1d3e2547888cc7b3` 对应 Run #1652，需确认最终结果。
## 2026-12-12 — 身体—环境交互原型 07：二维运动与接触反馈

### 研究问题
如何让低层身体命令在一个独立模拟环境中产生实际状态变化，并只把感官结果交给个体？

### 实现
- 新增 `nca/embodied_world.py`：`Body`、模拟器内部的 `PhysicalObject`、感官输出 `PerceivedObject`、`WorldStep` 和 `EmbodiedWorld`。
- 身体移动受单步最大位移限制；接触由身体与物体几何距离决定；接触强度超过物体阻力时，物体发生有限位移。
- 感知输出包含数值量化的视觉响应、距离响应和接触瞬间的触觉响应，不提供物体 ID、阻力或表面物理参数。
- 接触反馈在碰撞发生时采样，即使物体在同一步被推开，也不会丢失触觉结果。
- 新增 7 项测试，覆盖运动限幅、接触判定、未接触无触觉、阻力阈值、接触反馈时序、隐藏属性隔离和内部 ID 唯一性。
- 新增 `docs/EMBODIED_WORLD_07.zh-CN.md`。

### 科学边界
这是确定性的二维玩具物理模型，不是人体动力学或真实材料模型。没有重力、摩擦、旋转、复杂碰撞、遮挡、完整视觉/触觉、疼痛或生理消耗。当前还没有自动把世界感知帧接入概念学习器，也没有把主动探索器的选择自动送给身体执行器；闭环编排仍需实现。

### 验证
- 模拟器提交 `53d280a` 的 Run #1656 成功。
- 接触瞬时触觉修正提交 `b73598c` 的 Run #1657 成功。
- 新增测试提交 `64d4985` 的 Run #1658 成功。
- 状态归档提交 `846e8e3` 已推送 main；等待其对应 CI 完成后更新最终验证状态。

### 下一问题
建立显式实验编排器：初始感知帧进入 `ConceptLearner`，候选运动命令由 `ActiveExplorer` 评估，选定命令交给 `EmbodiedWorld` 执行，执行后的真实感知再进入概念与动作经历。必须保留多对象帧的边界，不能把不同物体的感知特征随意拼成一个对象状态。

## 2026-12-12 — 具身实验编排器原型 08

### 研究问题
如何把逐帧感知、临时概念、亲历动作预测和二维身体执行接成可重复实验，同时不把不同对象合并，也不读取世界隐藏身份？

### 实现
- 新增 `nca/embodied_experiment.py`：`EmbodiedExperiment`、`ExperimentStep`、`ExplorationStep`。
- 初始感知帧由身体在不移动时采样，并逐个转换为 `PerceptualObservation` 送入 `ConceptLearner`。
- 每次动作明确指定一个当前感知目标。动作执行后，只有当概念学习器把新感知明确关联到同一临时概念时，才记录 DIRECT 动作前后感知经历。
- 目标消失、无感知或关联不明确时，不写入虚构的动作结果。
- `choose_and_step` 把经验支持的主动探索选择送入身体执行；没有支持预测时不执行动作。
- 多对象帧逐对象转换，未聚合特征；编排器不读取模拟器对象 ID 或物理参数。
- 新增 `tests/test_embodied_experiment.py` 六项测试及 `docs/EMBODIED_EXPERIMENT_08.zh-CN.md`。

### 科学边界与发现
- 当前概念学习器能追踪临时感知对象，但不能自动从同一个对象生成多个竞争解释。因此 `choose_and_step` 的竞争假设仍由实验调用者明确提供；不能把两个不同对象冒充为同一对象的两种解释。
- 追踪成功依赖特征相似和短时空间连续性，仍可能误关联或漏关联；这不是可靠的物体身份识别。
- 当前闭环是确定性二维实验编排，不是完整感官、真实身体或自主认知。
- 观察到“未知”时保留未知，不以世界隐藏状态补全。

### 验证
- 初始实现、测试和文档已连续提交到 main；随后修正测试场景的运动幅度与可见范围。
- 等待最新 main 对应 GitHub Actions 全量 CI 完成；本记录不提前宣称通过。

### 下一研究问题
研究同一感知对象的竞争解释如何从个体自己的观察证据中产生、保留、预测并修正。不得通过世界标签、隐藏实体身份或人工预设语义注入答案。


### 验证补充
- 首轮编排测试暴露测试场景本身的问题：目标在初始帧不可见，以及动作幅度导致特征变化超过当前概念追踪阈值。已修正测试几何与位移，不降低概念匹配门槛来迁就测试。
- 修正后的测试提交 Run #1665 成功；归档与状态更新后的 main HEAD `f1b44a01173a67bb087322f88f9f8ceab82038a1` 对应 Run #1666 全量成功。
- Run #1663/#1664 在修正前失败，保留为真实失败记录；不把它们覆盖成成功。


## 2026-12-12 — 竞争性对象连续性假设原型 09

### 问题拆解
原型 08 的主动探索器虽然支持多个竞争假设，但编排器仍要求实验调用者手工提供假设。这意味着已有概念学习器产生的 AMBIGUOUS 候选没有真正进入行动选择。此次只解决这条断链，不扩展到语义或因果解释。

### 实现
- 在 `ConceptLearner` 增加 `feature_profile_for(concept_id)`，公开该临时概念基于自身观察形成的描述性特征档案。
- 在 `EmbodiedExperiment` 增加 `hypotheses_for_observation`，只对当前 `AMBIGUOUS` 感知记录，从其候选概念档案派生多个 `PerceptualHypothesis`。
- 增加 `choose_and_step_for_observation`，让主动探索直接使用个体已有的候选，不再要求调用者手写假设。
- 歧义目标动作后允许与任一候选轨迹重新关联；只有新感知被明确分配给候选之一，才记录 DIRECT 动作结果。
- 无候选、候选不足或缺乏经验预测时不执行探索动作；未知状态保留。
- 保留原有显式假设接口，供受控实验使用。
- 新增文档 `docs/AMBIGUOUS_CONTINUITY_HYPOTHESES_09.zh-CN.md`，更新原型 08 文档的后续说明。

### 证据与测试
- 增加概念特征档案来源测试。
- 增加同一条歧义感知派生两个候选假设的测试。
- 增加歧义目标动作后候选轨迹解析的测试。
- 增加无竞争候选时不编造假设的测试。
- 本次改动仍需等待最新 main 的全量 CI 结果；不得以单个提交的早期成功代替最终 HEAD 验证。

### 科学边界
- 竞争假设只代表“当前感知是否延续某条既有感知轨迹”，不代表物体类别、用途、材料、语义或因果解释。
- 特征档案是历史感知的描述性统计，不是物体本质；候选分数不是校准概率。
- 动作后追踪仍依赖当前有限的特征相似和空间连续性，可能误关联。
- 不能据此声称系统已获得一般假设生成、物体识别或自主认知。

### 下一问题
研究重复观察与动作反馈如何帮助个体区分相对稳定的感知特征、随视角/距离变化的特征，以及由自身动作引起的变化。必须先做可测量的最小实验，不能预装颜色、材料、类别等语义解释。


### 验证补充
- 概念档案 API、歧义候选派生、候选目标追踪和文档更新均已提交 main。
- 最新原型 09 代码/文档提交 `244437d3ba966c1552e60810d001256f233f2bfd` 对应 GitHub Actions Run #1677 全量成功。
- 中间提交 Run #1673、#1674、#1675 也成功；保留各次独立验证记录。


## 2026-12-12 — 感知特征重复与变化描述原型 10

### 研究问题
在同一条临时感知轨迹里，个体反复观察到哪些特征？哪些特征只在部分观察中出现？在没有预装语义的情况下，先建立可复核的描述统计，而不是直接解释变化原因。

### 实现
- 新增 `nca/perceptual_variation.py`。
- 输入仅为个体自己的 `PerceptualObservation` 序列。
- 对实际出现过的每个特征统计出现次数、观察总数和频率。
- 样本不足标记 INSUFFICIENT；其余按显式阈值标记 RECURRENT、OCCASIONAL、INTERMITTENT。
- 不读取世界实体 ID、模拟器隐藏属性或动作执行器内部状态；不生成从未观察到的特征。
- 新增 `tests/test_perceptual_variation.py` 六项测试和 `docs/PERCEPTUAL_VARIATION_10.zh-CN.md`。

### 科学边界
- RECURRENT 只是样本中的高频，不等于物体本质或跨视角不变属性。
- OCCASIONAL 不等于噪声；INTERMITTENT 不说明变化原因。
- 当前观察输入没有可独立操纵的视角、遮挡、距离条件记录，因此不能把特征变化归因于某个因素。
- 分析依赖前序临时概念关联；误关联会污染统计。
- 阈值是工程实验参数，不是心理学定律或校准概率。

### 验证
代码、测试、协议文档已分别提交 main；随后更新状态与开发日志。必须以最后一次归档提交对应的 GitHub Actions 全量结果作为最终验证，不以中间提交结果代替。

### 下一研究问题
建立个体可感知的上下文记录，并设计控制变量实验：相似起始感知下改变一个低层动作，或相同动作在不同起始感知下重复执行，比较实际反馈是否稳定。先验证可重复性，再讨论行动造成的变化；不得读取世界隐藏参数来解释结果。


### 验证补充 — 原型 10

- 首轮测试暴露测试夹具与阈值不一致：4 条样本中某特征出现 1 次，频率为 0.25，并不满足 OCCASIONAL 的 <= 0.20 条件。
- 将夹具扩展为 5 条观察，使频率分别为 0.8、0.2、0.4；随后发现并修正高频特征的断言计数。
- Runs #1681–#1685 在标准库测试阶段失败，均保留为真实失败记录。
- 修正后的 GitHub Actions Run #1686（commit `83e237dfa42258a8df951ad5b9a8fe4c5b0ac9e1`）全量成功。
- 当前结果只验证描述统计实现及其测试，不验证真实视觉特征、物体不变性或因果推断。


## 2026-12-12 — 相同起始感知下的动作结果对照原型 11

### 研究问题
在起始感知特征完全相同的经历中，不同低层动作后的感知结果是否相似、不同或混合？

### 实现
- 新增 `nca/action_contrast.py`：仅比较两个不同 MotorCommand 的本人直接经历。
- 只有 before_features 完全相同的经历才可配对；在每个起始感知组内按 sequence 一对一配对。
- 对 after_features 使用 Jaccard 相似度，分别保留 SIMILAR、DIFFERENT、MIXED 和样本不足状态。
- 不跨不同起始感知配对，不读取世界隐藏状态，不填补缺失结果。
- 新增六项测试与 `docs/ACTION_CONTRAST_11.zh-CN.md`。

### 科学边界
相同离散感知特征不代表完整环境状态相同。未观测环境因素仍可能影响结果；顺序配对也不是随机化实验。因此不同结果只代表观察关联，不证明动作因果效应。Jaccard 阈值是工程参数。

### 验证
本原型代码、测试和协议文档已提交 main；等待最新归档提交的全量 CI。前序原型 10 的最终归档提交 Run #1688 全量成功。

### 下一研究问题
在模拟环境中重复同一起点下的不同动作试验，随机化或平衡执行顺序，并只记录个体可感知的上下文。评估结果在重复试验中是否稳定，再讨论因果证据；不得把模拟器隐藏参数传入认知模块。


## 2026-12-13 — 随机化动作顺序与重复匹配试验原型 12

### 研究问题
从相同初始可感知条件出发，分别执行两个动作，并在多组独立实验中随机化先后顺序，检查动作后感知结果是否可重复。

### 实现
- 新增 `nca/controlled_action_trials.py`。
- 每组两个命令各执行一次，分别由工厂创建全新的 EmbodiedExperiment。
- 每组内随机化命令顺序，跨组平衡 A-first/B-first，并保存随机种子。
- 目标通过初始感知帧索引选择；仅记录个体实际感知的起始特征、结果特征和跟踪状态。
- 拒绝重复使用同一个实验实例；不读取模拟器隐藏属性。
- 新增五项测试与 `docs/CONTROLLED_ACTION_TRIALS_12.zh-CN.md`。

### 科学边界
实验工厂负责重建条件，编排器无法认证隐藏世界状态完全相同。只能根据个体可感知的起始特征进行匹配。随机化降低顺序偏差但不能排除未观测混杂；跟踪失败是缺失结果，不能当作无效应。

### 验证
实现、测试和协议文档已提交 main。等待最新归档提交的完整 GitHub Actions 结果。

### 下一研究问题
将原型 12 的独立试验结果与原型 11 匹配对照整合，逐项报告起始感知匹配数、失配数、跟踪失败数和结果差异分布；不得把不同起点强行配对，也不得用单一均值抹去混合结果。


### 验证补充 — 原型 12

- 首轮 Runs #1695–#1698 在标准库测试阶段失败。原因是测试夹具采用默认概念关联阈值，移动造成一个距离量化档变化后，追踪器没有达到匹配阈值；编排器因此正确地把结果记录为跟踪失败，而不是伪造经历。
- 只调整测试夹具：明确使用适合该受控几何场景的较低概念匹配阈值；没有暗中修改生产环境的概念匹配策略。
- 修正后的 GitHub Actions Run #1699 在代码/测试提交 `b20ff061d58e3e358cadad827e62f712581cbee7` 上全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/48998186468
- 最终归档提交仍需单独确认 CI。


## 2026-12-13 — 世界、生命与感官客观参数基线 01

### 方向纠偏
- 停止把观察、探索、比较、受控试验等设计成个体必须执行的学习流程。它们不应是预置任务；行为应由身体状态、先天机制、当前刺激、欲望、行动能力、经历和社会环境共同产生。
- 当前阶段转为定义世界客观规律、生命生理机制和感官物理机制的参数。参数定义世界如何运行，不向个体灌输世界知识。
- 明确视觉不是机械碰撞：视觉依赖光传播、物体对光的吸收/反射/散射/透射、眼睛成像和视网膜感光；碰撞/接触属于机械交互与触觉。

### 新增设计文档
- `docs/WORLD_LIFE_SENSORY_PARAMETERS_01.zh-CN.md`
- 覆盖统一时间、天文轨道与日照、季节形成、地理气候、植物生理与物候、植物化学组成、味觉/嗅觉受体、机械接触、视觉/听觉/嗅觉/味觉/触觉及内部感受参数。
- 每个参数要求定义单位、量纲、范围、初始值来源、更新规则、耦合关系、访问边界和不确定性；不允许无单位任意数值伪装真实生理参数。
- 植物周期由物种生理、光周期、温度经历、水分、养分和发育状态共同影响，不由月份或季节标签直接切换。
- 个体只能接收身体真实感官交互产生的信号，不能读取植物种类、毒性、营养值、材质、实体 ID 等隐藏属性。

### 当前实现检查
- `nca/embodied_world.py` 仍是二维玩具模型：圆形身体/物体、位置、单步移动上限、接触强度、阻力、单一表面响应和固定视觉距离。
- 它没有天文、气候、植物、光传播、视场角、视觉分辨率、遮挡、真实材料动力学或感官受体；只能作为早期几何接触测试夹具，不能称为世界模型。

### 验证与提交
- 纠偏前 main HEAD：`0af438d7f6ab36360016d1b00d556f450eb1c2e1`；其 GitHub Actions Run #1701 全量成功。
- 本次仅新增设计文档，提交：`27c53ff6d0e2d87813d9329bcb1e6eb4645e8171`。
- 新提交的 CI 尚待确认；不得提前标记通过。

### 下一步
先审查参数模型的科学依据与最小可实现边界，再实现统一单位/时间基准和天文日照计算。暂不扩展新的认知实验流程，也不把季节、植物名称或感官语义写入个体知识。


### 科学依据复核补充 — 2026-12-13
- 设计文档增加科学资料来源：USNO/NASA/NOAA 的天文季节机制、2025 年光周期—温度交互综述、植物物候温度/低温积累资料、NEI 视觉生理说明。
- 进一步明确：植物低温需求与生长度日等机制是物种特异的，不能强加给所有植物；地球轴倾角等数值只能属于地球场景配置，不能作为所有行星的固定常量。
- 参数来源优先实测与同行评审研究；缺少证据时标 UNKNOWN，不为方便实现编造生理数值。
- 更新提交：`b2acf528a6e2e880012495f5dd4e0fb339b304ac`；对应 CI 待验证。


## 2026-12-13 — 天文与太阳照射原型 01

### 实现
- 新增 `nca/astronomy.py`：`Star`、`PlanetOrbit`、`SurfaceLocation`、`SolarIllumination` 和 `compute_solar_illumination`。
- 使用 SI 单位：恒星光度 W、质量 kg、半长轴 m、自转周期 s、时间 s；角度使用 rad。
- 公转周期由两体质量、半长轴和万有引力常数按开普勒第三定律计算，不再把公转周期作为与质量/轨道无关的自由参数。
- 用数值迭代求解开普勒方程，计算真实近点角、轨道距离、太阳赤纬、当地时角、太阳高度角和大气层顶直射辐照度。
- 水平面直射辐照度在太阳位于地平线以下时为零。此输出不是气温或地表温度。
- 新增 `tests/test_astronomy.py`，覆盖春分赤道正午、夜间、轴倾角、椭圆轨道近日点/远日点、经度、非法参数和非有限时间。

### 科学边界
- 这是理想化牛顿二体开普勒轨道和几何日照计算，不含轨道摄动、大气衰减、云层、地形遮挡、漫射光、多恒星和地表热惯性。
- 行星轴倾角、轨道相位、自转周期等均为场景参数；地球数值不能自动推广到其他行星。
- 未将任何天文真值注入个体认知；该模块属于世界模拟器。

### 验证与修正
- 初版测试 Run #1709 成功；随后发现轨道周期不应与半长轴和中心质量彼此独立，修正为按开普勒第三定律派生。
- 过渡提交 Run #1710 失败，因为实现接口更新先于测试夹具更新；该失败保留。
- 更新测试夹具后 Run #1711（commit `0fc12ed3572e4e9cb53057df28b680a72448e05d`）全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/49001685539
- 文档提交：`fda8535b36deb5fa87af9cf0d63926fba238ecc1`；归档提交后的 CI 需再次确认。

### 下一步
建立局部地表的能量输入边界：太阳直射辐照度如何经表面反照率、入射角、热容量和热交换影响地表温度。暂不引入植物行为脚本或个体学习任务。


## 2026-12-13 — 地表能量平衡原型 01

### 实现
- 新增 `nca/surface_energy.py`：`SurfaceThermalProperties`、`SurfaceThermalState`、`SurfaceEnergyForcing`、`SurfaceEnergyStep` 和 `advance_surface_temperature`。
- 以单位面积热容量、短波反照率、热红外发射率、感热传递系数和 SI 单位热通量计算地表薄层温度变化。
- 能量项包括吸收直射/散射短波、吸收大气向下长波、地表热辐射、感热、潜热和地中热通量。
- 大气、蒸发/凝结和地中热通量作为外部过程输入；本模块不伪造这些环境过程。
- 新增 `tests/test_surface_energy.py`，覆盖反照率、太阳加热、热容量、潜热冷却、非法参数和非物理温度步进拒绝。

### 失败与修正
- Runs #1716–#1718 暴露测试夹具问题：测试用极大正向短波通量期待温度步进被判为不稳定，但显式欧拉计算得到的是极高但仍为正的温度；当前模型并未定义任意温度跃变上限，因此该断言不成立。
- 将测试改为极大正向潜热流出，验证步进结果跌破绝对零度时被拒绝；不增加没有物理依据的任意温度变化阈值。
- 修正提交：`3ce299b003dc56952783c0ed36052d1a4cb145c5`；Run #1719 待验证。

### 科学边界
- 这是局部灰体表层的集总能量平衡，不是完整气候模型。
- 输入通量必须由对应环境过程提供；目前尚无大气辐射、水循环、蒸发、地中热传导和地表空间网格。
- 显式欧拉积分需要调用方选择适当时间步；当前只拒绝非有限/非正时间步及导致非物理非正温度的步进，不宣称自动保证所有条件下数值稳定。

### 下一步
把太阳几何日照输出与地表能量模块建立明确的环境层接口，再设计空气/地表热交换和水分过程的最小物理模型。个体仍不读取这些隐藏参数，只能接收身体感官信号。


## 2026-12-13 — 大气短波传输与局部环境连接原型

### 实现
- 新增 `nca/shortwave_atmosphere.py`：使用宽波段光学厚度、单次散射反照率和向下散射比例，按 Beer–Lambert 近似计算直射衰减。
- 被消光的直射能量拆分为大气吸收、向下散射和向上散射；测试检查三部分与剩余直射能量之和守恒。
- 新增 `nca/local_environment.py`：连接天文日照、大气短波传输和地表热量更新。
- 空气温度、向下长波、潜热和地中热通量保持显式外部输入；当前不声称已实现完整大气或水循环。
- 新增两组测试，覆盖大气辐射传输、能量分配、昼夜、低太阳高度角、经度差异和地表升降温。

### 失败与修正
- 大气短波原型首次测试中，零太阳高度分支的返回字段数量错误；随后修正。
- 局部环境首轮夜间测试把零发射率表面当作可辐射冷却表面，测试物理前提错误。改为使用非零热红外发射率，没有修改物理模型迎合测试。
- 修正后的全量 CI Run #1729 成功：https://github.com/xinghunbuxiu/nca/actions/runs/49002576369
- Run #1728 的失败记录保留，原因是测试夹具发射率为零，不能产生夜间辐射冷却。

### 模型边界
- 大气是平行平板、宽波段、单次散射近似；不包含云、多次散射、光谱依赖、折射和地形遮挡。
- 局部地表热模型仍由调用方提供空气温度、向下长波、潜热和地中热通量。
- 尚无空间网格、风、水汽、云、降水、蒸发、径流、渗透和土壤水分。
- 这些世界参数不会直接进入个体认知；未来需通过光、热、湿度、接触等身体受体转换成感官输入。

### 下一步
优先建立最小水分过程与地表储水/蒸发边界，再形成空气和地表之间的热湿交换。植物生理应等光、水、温度和土壤输入有来源后再接入，不能按日期硬切换物候阶段。


## 2026-12-13 — 土壤水分桶原型 01

### 实现
- 新增 `nca/soil_hydrology.py`：单层土壤储水状态、容量、入渗上限、饱和排水速率和排水指数。
- 降水与潜在蒸发需求作为外部天气/能量过程输入。
- 每个时间步分别计算入渗、径流、受储水限制的蒸发、饱和度相关排水和最终储水量。
- 以质量收支残差显式验证水量守恒。
- 新增 7 项测试，覆盖降水入渗、超量降水径流、饱和土壤、蒸发水量限制、饱和度排水关系、质量守恒和非法参数。

### 测试失败与修正
- 首轮测试发现“饱和土壤只产生径流”的测试夹具仍启用了排水，因此实际储水下降 1 kg/m²；这是测试前提错误，不是模型质量损失。
- 测试中将排水系数明确设为零，隔离验证饱和土壤的降水径流。
- 首轮失败 Run #1734、文档归档后仍失败 Run #1735 均保留；修正后的 Run #1736 全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/49002850083

### 科学边界
- 这是单层水桶模型，不是完整土壤水文；无多层土壤、地下水、毛细上升、坡面汇流、截留、积雪和冻融。
- 入渗能力、饱和排水率和指数必须按土壤场景标定，不能把测试值当作真实土壤常数。
- 降水与潜在蒸发目前由外部输入，尚未由大气和能量过程计算；土壤水分也尚未反馈植物生理。


## 2026-12-13 — 土壤蒸发与地表潜热耦合原型

### 问题与物理关系
- 先前土壤水桶计算实际蒸发质量，但地表能量模块的潜热通量仍由调用者独立输入，两者可能不一致。
- 对同一面积和同一时间步，实际蒸发质量 (m_e) 转为质量通量 (E=m_e/\\Delta t)，潜热通量为 (LE=E L_v)。单位分别为 kg·m⁻²·s⁻¹、J·kg⁻¹ 和 W·m⁻²。
- 土壤可用水限制实际蒸发；不能把潜在蒸发需求直接当成实际蒸发。

### 实现
- 新增 `nca/soil_surface_coupling.py`：同一时间步推进土壤水量与局部地表温度；实际蒸发由土壤水桶给出，自动换算为地表潜热通量。
- 新增 `tests/test_soil_surface_coupling.py`：验证量纲换算、干土无蒸发、含水量限制冷却和非法参数拒绝。
- 参考汽化潜热取约 20 °C 液态水的 2.45 MJ/kg 近似值，并明确允许替换；温度依赖仍待后续实现。

### 科学边界
- 潜在蒸发、空气温度、向下长波和地中热通量仍是外部输入。
- 尚无空气湿度、风场、边界层传输、凝结、云和降水生成；这不是完整水循环或天气模型。
- 本模型的地表和土壤仍是单一局部柱状近似，未考虑植被蒸腾、冠层截留、多层土壤及空间水热输运。

### 提交与验证
- 实现提交：`3646042e08524444c0040e963dca3383738708f5`。
- 测试提交：`5e7cd8bb18490575d57c6c68b29dc77e0f3ad228`。
- 文档归档和最新 HEAD 的 CI 结果待确认；在 Actions 完成前不标记验证通过。

### 下一步
建立最小局部空气热湿状态与地表交换，让蒸发需求由可用能量、空气水汽压差和传输能力共同约束；先验证质量与能量收支，再考虑云和降水。不能用随意指定的湿度/蒸发函数冒充天气过程。


## 2026-12-13 — 有限局部空气柱与地表热湿交换原型

### 实现
- 新增 `nca/local_air.py`：局部空气柱属性（干空气密度、柱厚度、定压比热近似）、空气温度、水汽质量和水汽潜热能量状态。
- 新增 `nca/soil_air_coupling.py`：用一个共享时间步推进土壤、地表和空气。空气温度不再作为单独的地表调用参数，而是从空气状态读取。
- 感热通量按地表模型 (H=h(T_s-T_a)) 计算，空气显热储量增加 (H\\Delta t)，地表端同一通量从表面能量中扣除。
- 土壤实际蒸发质量从土壤储量扣除，并以相同质量加入空气水汽储量；汽化潜热单独记入水汽潜热能量储量。
- 新增五项测试：感热等量反向交换、蒸发水质量传递、干土无水汽增加、潜热能量记账、空气温度状态对地表感热通量的反馈。

### 测试夹具修正
- 首次设定的蒸发需求会在 10 秒步长内产生过大的潜热通量，使显式地表温度步进跌破绝对零度；该输入不是本阶段要验证的合理局部交换条件。
- 将一般耦合测试的潜在蒸发率降至 (10^{-5}) kg·m⁻²·s⁻¹；干土测试保留较高需求以验证零可用水时蒸发仍为零。
- 生产模型未增加无依据的温度钳制或隐藏兜底。

### 科学边界
- 当前为空间封闭的有限空气柱，没有水平风、平流、湍流扩散、垂直分层和空气柱质量变化。
- 没有饱和水汽压、相对湿度诊断、凝结、云、降水或露水；水汽暂时只累积。
- 潜在蒸发仍是外部输入；空气湿度和风速尚未反过来限制蒸发需求。
- 向下长波仍是外部输入；水汽潜热储量与空气干空气显热分开记账。只有感热内部交换严格等量反向，整个环境系统并非封闭能量系统。

### 下一步
实现水汽热力学状态：饱和水汽压随温度变化、由空气柱干空气质量计算水汽分压/相对湿度，并定义达到饱和后的凝结质量边界。先测试水汽质量守恒和潜热释放，再把饱和差与传输能力用于限制实际蒸发；不提前生成云和降水。


## 2026-12-13 — 水汽热力学与凝结质量边界原型 18

### 研究问题
有限局部空气柱中的水汽质量如何决定分压和相对湿度？当水汽超过该温度下的饱和容量时，如何在质量守恒条件下凝结，并将潜热返还空气显热状态？

### 实现
- 新增 `nca/vapour_thermodynamics.py`：Buck 液态水饱和水汽压近似，适用范围明确限制为 0–50 °C。
- 水汽分压使用理想气体关系 (e=m_vR_vT/z)，水汽饱和质量为 (m_{v,s}=e_s(T)z/(R_vT))。
- `AirMoistureState` 独立保存空气温度、水汽质量和液态凝结水质量。
- 过饱和时联立求解最终温度和剩余水汽质量，凝结潜热增加空气柱干空气显热；凝结水质量从水汽库转入液态水库。
- 返回水质量守恒残差与潜热释放—显热增加残差。
- 新增 8 项测试；首轮夹具将 0.03 kg/m² 错当成 10 m 空气柱的过饱和水汽，实际仅约 17% RH。修正至 0.18 kg/m²，并修正温度求解器对适用范围上界的处理。失败记录保留，不修改物理模型去迎合错误夹具。

### 科学边界
- Buck 关系仅用于液态水 0–50 °C；冰面/混合相饱和压未实现。
- 汽化潜热使用固定参考值 2.45 MJ/kg。
- 凝结液体目前仅是储量，不模拟成核、微滴粒径、碰并、云、沉降或降水。
- 这是独立热湿平衡函数，尚未并入 `advance_soil_surface_air` 的统一步进。现有空气状态的潜热储量与新湿度状态还没有完成状态合并。
- 空气柱无平流、湍流、风场、垂直分层和水汽辐射效应。

### 验证
原型18代码、测试、协议文档分别提交 main。初次测试发现测试水汽量不足，已修正测试夹具；后续以最新归档 HEAD 对应的 GitHub Actions 全量结果为准。


## 2026-12-13 — 空气—地表水热统一耦合原型 19

### 研究目标
将土壤水桶、地表能量、有限空气柱水汽状态和过饱和凝结放进同一共享时间步；水分储量和潜热/显热交换必须对应同一批实际质量。

### 实现
- 新增 `nca/unified_water_energy.py` 与 `tests/test_unified_water_energy.py`。
- 蒸发需求不再由外部直接指定，而由地表饱和水汽压与空气实际水汽分压之差乘显式质量传输系数得到。负压差不产生蒸发。
- 土壤水桶继续限制实际蒸发，实际蒸发质量从土壤扣除，按同一质量加入空气水汽。
- 同一蒸发质量乘汽化潜热并除以步长，成为地表潜热通量；地表太阳/长波等其他通量仍可使地表净升温，因此蒸发冷却应与无蒸发的同条件对照，而非断言绝对温度必然下降。
- 地表感热通量等量反向更新空气干空气显热。
- 感热更新后若空气过饱和，调用原型18求解凝结质量与潜热温升；水汽转为液态凝结储量。
- 返回跨土壤/水汽/凝结水储量的质量残差，以及蒸发、感热、凝结内部交换残差。

### 测试修正
- 首轮测试错误断言有蒸发时地表绝对温度必须下降；但同一步仍有太阳短波和向下长波，净能量可以为正。
- 修正为与完全相同外部边界、但关闭蒸发的对照步比较，验证蒸发确实降低温度增量。
- 首轮失败 Run #1760/#1761 保留；修正后 Run #1762 全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/49057246340

### 科学边界
- 质量传输系数目前显式输入；尚未从风速、湍流、粗糙度和边界层阻力推导。
- 降水、向下长波和地中热通量仍是外部边界。
- 空气柱仍无水平平流、湍流扩散、垂直温湿分层。
- 凝结液体只记储量，不生成云、雨或雪。
- Buck 饱和压仍限于液态水 0–50 °C，汽化潜热仍为固定参考值。

 
## 2026-12-13 — 近地层水汽传输阻力原型 20

### 研究目标
原型19的蒸发质量传输系数仍由调用者直接指定，无法从局部风速与地表特性得到。本原型建立一个假设清晰的近地层 bulk 传输估计，避免把任意系数当成真实环境参数。

### 实现
- 新增 `nca/atmospheric_transfer.py`：基于中性层结对数廓线，使用测量高度、风速、动量粗糙度长度和水汽标量粗糙度长度计算空气动力阻力。
- 将水汽压差通过 `rho_v=e/(R_v T_air)` 转为水汽密度差，再除以空气动力阻力，得到质量通量；输出可直接传入原型19的压力型质量传输系数。
- 新增 `tests/test_atmospheric_transfer.py`，覆盖解析值、风速响应、高度响应、粗糙度响应、量纲关系和非法输入。
- 新增 `docs/ATMOSPHERIC_TRANSFER_20.zh-CN.md`。

### 科学边界
- 采用中性层结、水平近似均匀的 bulk aerodynamic 近似；不是湍流解析。
- 未包含 Monin–Obukhov 稳定度修正、位移高度、冠层内风场、阵风、空间风场和自由对流。
- 静风不适用；粗糙度需来自实际地表配置或测量。
- 压差换算暂用同一空气参考温度；表面与空气温差较大时需升级为水汽密度差形式。
- 原型20目前只计算传输系数，不自动改写原型19调用接口，也不生成风场。

### 下一步
先验证原型20的全量 CI，再把它接入原型19，明确输入风速/粗糙度配置及适用条件；随后再研究凝结液态水的沉积、保留和再蒸发，不直接添加降雨。


## 2026-12-13 — 凝结水去向原型 21

### 实现
- 新增 `nca/condensate_fate.py`：使用 Stokes 低雷诺数球形液滴终端速度，估计空气柱内悬浮凝结水沉降到地表的比例。
- 沉降水进入地表液态储量；超过显式滞留容量的水作为 runoff 输出，不直接生成降雨或河流。
- 地表液态水按表面饱和水汽压与空气实际水汽压差及质量传输系数计算再蒸发，实际蒸发受地表储量限制，并等量加入空气水汽。
- 返回沉降速度、液滴 Reynolds 数、沉降量、再蒸发量、径流量和跨空气/地表储量的质量守恒残差。
- 新增 9 项测试，覆盖 Stokes 适用边界、沉降时间响应、零凝结物、地表容量、再蒸发、无正压差边界、质量守恒和非法输入。
- 新增 `docs/CONDENSATE_FATE_21.zh-CN.md`。

### 科学边界
- Stokes 阻力只适用于低 Reynolds 数；本实现超过 0.1 即拒绝。
- 假设液滴在有限空气柱内充分混合，采用单一代表性半径；没有垂直风场、湍流再悬浮、液滴粒径谱、碰并和破碎。
- 地表滞留容量需按土壤/岩石/叶片/建筑表面分别确定。
- 再蒸发尚未把潜热损失反馈到地表温度；后续必须与统一热量步进耦合。
- runoff 是当前表层控制体的显式输出，尚未进入坡面汇流或河网。

### 下一步
先完成原型21全量 CI 验证；随后将原型20的风/粗糙度传输系数和原型21的地表水再蒸发接入原型19的统一时间步，并把再蒸发潜热同步扣除地表能量，防止水量与能量重复记账。


### 测试问题与修正
- 初始实现的质量账本把浮点数 `surface_after` 当作状态对象访问，修正为直接使用储量标量。
- 无蒸发测试最初输入的水汽质量并未使空气水汽压超过表面饱和水汽压；改用确实高于表面饱和压的测试状态。
- 地表蒸发测试遗漏了同一时间步从空气沉降到地表的水，修正为把沉降量计入表面储量比较。
- 容量边界测试加入浮点误差容差；没有修改生产模型的物理计算来迎合测试。
- 修正后的最终归档 HEAD `a3c392da9ad9d1eb25444f6e5146d16bcbc91e13`，GitHub Actions Run #1781 全量 success：https://github.com/xinghunbuxiu/nca/actions/runs/49063626486


## 2026-12-13 — 统一局部水循环与地表热量闭合原型 22

### 实现
- 更新 `nca/unified_water_energy.py`：把原型20的中性近地层传输估计、原型21的悬浮凝结水沉降/地表滞留/溢流接入统一时间步。
- 将单一水汽压差传输需求在地表水膜与土壤之间分配：水膜优先蒸发，剩余需求交给土壤水桶，避免重复计算两个独立的完整蒸发通量。
- 同一时间步的水膜蒸发与土壤蒸发合并为一个潜热通量；相同水质量进入空气水汽。
- 更新地表能量和空气感热后，执行过饱和凝结；新形成的凝结水在时间步末沉降，新沉降水从下一步开始参与蒸发，避免漏记同一步潜热冷却。
- 统一水账本覆盖土壤、空气水汽、悬浮凝结水、地表水膜、降水、土壤径流/排水和地表溢流。
- 更新 `tests/test_unified_water_energy.py`，验证水膜/土壤共享传输需求、风速响应、凝结沉降、总水量守恒、内部能量账本和参数一致性。
- 新增 `docs/UNIFIED_WATER_ENERGY_22.zh-CN.md`。

### 测试记录
- 原型22代码提交时，旧测试仍使用原型19的旧调用参数，Run #1785 失败；按新物理接口更新测试，不保留旧接口兼容分支。
- 更新测试后 Run #1786 全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/49063862855
- 原型21最终归档 HEAD Run #1783 全量成功：https://github.com/xinghunbuxiu/nca/actions/runs/49063696081

### 科学边界
- 传输系数依然是中性层结 bulk 估计。
- 沉降依然是单一代表性半径的 Stokes 近似；新沉降水从下一时间步开始蒸发。
- 水膜仅是单层地表储水状态，未区分不同材料/植物叶面。
- 降水、向下长波和地中热通量仍是外部边界；没有云微物理、降水生成、水平风场、垂直湍流结构和河网。

### 下一步
把当前单层水膜和土壤水桶拆成真实地表类型与土壤垂向结构前，先研究地表/叶面/裸土的物理边界差异及水分滞留机制，避免把一个通用容量参数错误地用于所有表面。


## 2026-12-13 — 连续参数化地表斑块原型 23

### 研究判断
地表差异不应通过给每个对象写死“土壤/岩石/叶片”类别和默认参数实现。应将测量得到的连续物理参数组合成斑块配置；没有数据的参数保持由场景显式提供，不伪造通用常数。

### 实现
- 新增 `nca/surface_patch.py`：
  - `SurfacePatchProperties` 组合现有热学属性、地表液态水滞留容量、动量粗糙度长度和水汽标量粗糙度长度。
  - `SurfacePatchState` 组合表面温度和地表液态水储量。
  - `transfer_properties` 根据斑块粗糙度与当前风速/测量高度/空气温度生成空气动力传输输入。
  - `validate_state` 拒绝超过该斑块滞留容量的初始水膜状态。
- 更新 `nca/unified_water_energy.py`：统一水热过程现在接收单一斑块属性/状态对象与风速/测量高度，不再让调用方分别传入热学属性、水膜容量、粗糙度，避免这些参数来自不同表面配置。
- 新增 `tests/test_surface_patch.py`：验证反照率、热容量、粗糙度对物理响应的影响，以及状态容量与参数边界。
- 更新 `tests/test_unified_water_energy.py`：验证斑块粗糙度在统一水热过程中确实改变阻力和蒸发量；验证超过容量的初始状态被拒绝。
- 本轮第一次统一接口改造 CI Run #1792 失败，原因是测试调用仍保留旧的分离参数接口；测试更新到新的斑块接口后 Run #1793 成功。随后补充集成粗糙度对照测试，最终 HEAD 的 CI 待确认。
- 新增的斑块模块和测试不提供预设地表材料库。

### 科学边界
- 目前是单一均匀斑块，不包含斑块面积分数、边界交换或空间网格。
- 水分滞留容量仍为显式经验/实测参数，不能从粗糙度直接推导。
- 尚无接触角、毛细滞留、孔隙结构、表面润湿滞后、叶片倾角/叶面积指数和冠层内部风场。
- 现有热学仍为单层集中参数；粗糙度传输仍为中性层结 bulk 模型。
- 参数缺乏可靠来源时应标记未知或由实验场景明确给定，不得把测试值当作自然界通用数据。

### 下一步
建立斑块面积分数与多斑块能量/水分通量汇总机制。不同斑块分别保留自己的温度、水膜和热学属性，再通过同一局部空气柱交换；不能先把参数简单平均成一个“平均地表”，否则非线性辐射、蒸发和温度响应会丢失。


## 2026-12-13 — 异质地表斑块面积加权原型 24

### 研究判断
原型23已把单个斑块定义为连续物理参数组合。下一步不能把多个斑块的属性先平均成一个均质地表，因为辐射和温度响应存在非线性。正确顺序是逐斑块计算，再按面积分数汇总通量。

### 实现
- 新增 `nca/surface_mosaic.py`：
  - `SurfacePatchElement`：斑块 ID、面积分数、独立属性和状态。
  - `SurfacePatchForcing`：每个斑块对应的外部能量强迫。
  - `advance_surface_mosaic`：分别推进每个斑块温度，保留独立状态，再按面积分数汇总吸收短波、吸收/发射长波、感热、潜热、地中热和净能量通量。
- 新增 `tests/test_surface_mosaic.py`，覆盖斑块独立温度、面积加权短波守恒、单斑块等价性、面积分数约束、ID/强迫映射约束。
- 新增 `docs/SURFACE_MOSAIC_24.zh-CN.md`。
- 原型24初始代码与类型修正 CI Run #1799、#1800 均成功；测试新增后的最终归档 HEAD CI 待确认。

### 科学边界
- 当前仅做斑块独立能量步进与面积加权通量汇总。
- 没有斑块间横向热传导、液态水流、遮阴、空气动力尾流或局地微气候。
- 没有将多斑块蒸发/感热按面积加权后反馈到共享空气柱。
- 每个斑块仍使用单层集中参数；外部辐射和空气强迫场仍由调用者提供。

### 下一步
将每个斑块的实际蒸发和感热通量汇总到同一个局部空气柱。必须先分别计算各斑块的水汽压差、空气动力阻力、可用水和潜热，再汇总质量/能量通量；共享空气状态不可被每个斑块重复更新。


## 2026-12-13 — 异质地表与共享空气柱耦合原型 25

### 实现
- 新增 `nca/surface_mosaic_air.py`：
  - `MosaicWaterPatch`：每个空间斑块的表面斑块、土壤水状态/参数、降水、风速和测量高度。
  - `MosaicPatchEnergyForcing`：每个斑块独立的辐射和地中热强迫。
  - `advance_surface_mosaic_shared_air`：分别计算每个斑块水汽压差、空气动力传输、地表水膜蒸发、剩余土壤蒸发和表面能量；再将实际蒸发质量与感热通量按面积加权，更新共享空气柱一次。
  - 共享空气柱在所有斑块通量汇总后只执行一次凝结平衡。
  - 水量账本以区域面积为基准，覆盖各斑块土壤/水膜、共享空气水汽/凝结水、降水、土壤径流和排水。
- 新增 `tests/test_surface_mosaic_air.py`，覆盖斑块独立蒸发、湿/干斑块差异、面积加权感热、共享空气单次凝结、总水量守恒和内部能量交换。
- 新增 `docs/SURFACE_MOSAIC_SHARED_AIR_25.zh-CN.md`。
- 最终测试与归档 HEAD 的 CI 待确认。

### 科学边界
- 共享空气柱完全水平混合；无水平平流、湍流空间结构、斑块尾流和微气候。
- 中性层结 bulk 传输；无稳定度修正。
- 每斑块单层土壤桶和单层水膜。
- 凝结水仍留在共享空气柱，没有按斑块的沉降/截留属性分配。
- 外部辐射强迫可按斑块不同，但阴影和局地微气候仍未模拟。

### 下一步
把共享空气柱的凝结水按各斑块的物理沉降/截留机制分配，并保证各斑块储水、溢流和空气悬浮水的面积加权质量守恒；不允许简单平均不同斑块的滞留容量。


## 2026-12-13 — 异质地表凝结物沉降与截留原型 26

### 实现
- 新增 `nca/surface_mosaic_condensate.py`：
  - 复用 Stokes 低 Reynolds 数终端沉降近似计算共享空气柱沉降量。
  - 在水平充分混合假设下，每个斑块单位自身面积接收相同沉降质量。
  - `PatchCondensateCapture` 显式提供斑块收集效率，不按材料标签猜测。
  - 捕获水进入斑块水膜；超过滞留容量的水成为溢流；未捕获水记为未截留径流输出。
  - 空气悬浮凝结水扣除沉降总量；区域水账本对斑块储量与径流按面积分数加权。
- 新增 `tests/test_surface_mosaic_condensate.py`，覆盖均匀沉降、不同收集效率、容量溢流、总水量守恒、零凝结物及面积/映射校验。
- 新增 `docs/SURFACE_MOSAIC_CONDENSATE_26.zh-CN.md`。
- 测试与归档 HEAD CI 待确认。

### 科学边界
- Stokes 小液滴、低 Reynolds 数、充分混合空气柱近似。
- 未捕获水当前统一记作径流/未截留输出；没有液滴弹跳、飞溅、冠层穿透。
- 没有沉降液滴与表面之间的显热交换。
- 没有地表水膜向土壤渗透和斑块间坡面汇流。
- 收集效率必须来自测量/可靠文献或明确标注的实验假设。

### 下一步
将斑块水膜的蒸发、向土壤渗透和沉降液滴显热接入统一能量/水量步进。先处理热平衡与水量分配，再扩展到叶片截留和植物蒸腾，不能直接把所有地表水都当成土壤水。


## 2026-12-13 — 原型 27：水膜入渗与液滴显热

### 实现
- 更新 `nca/surface_mosaic_air.py`：
  - 每个斑块在土壤蒸发/排水与水膜蒸发后，将剩余水膜转入同一斑块土壤。
  - 入渗受 `infiltration_capacity_kg_m2_s * dt` 和土壤剩余储水容量共同限制。
  - 入渗作为斑块内部转移计入区域水量账本，不重复计为径流或外部降水。
  - `MosaicPatchExchange.film_infiltration_kg_m2` 记录实际入渗量。
- 更新 `nca/surface_mosaic_condensate.py`：
  - 新增显式液滴温度输入。
  - 捕获液滴与表层热容量进行瞬时混合平衡，更新斑块表面温度。
  - 输出区域面积加权液滴显热交换；符号约定为正值进入表面、负值离开表面。
- 更新测试：新增剩余水膜入渗限制/质量守恒检查；凝结物测试验证较冷液滴使表面降温且热流方向为负。
- 代码测试 CI Run #1824 success。Run #1820–#1823 的失败来自新热交换测试对热流符号的错误断言，物理实现保持不变，修正测试后全套 260 项通过。
- 本原型文档及状态归档 CI 待确认。

### 科学边界
- 水膜入渗使用单层桶容量与最大入渗率近似；没有 Richards 非饱和流、湿润锋、土壤水势梯度。
- 当前时间分裂为先蒸发/排水、后水膜入渗；较大步长下会有算子分裂误差。
- 液滴接触假定瞬时达到表面层与液滴的热容量加权平衡。
- 没有液滴撞击持续时间、飞溅、液滴温度分布、相变、径流携带显热。
- 没有将水膜入渗热、土壤温度剖面和地下热通量连成多层土壤能量模型。

### 下一步
建立土壤垂向层次：各层储水、温度、热容量、导热率和层间水热通量；再把水膜入渗作为最上层边界通量。必须同时满足逐层水量与能量守恒，避免把单层土壤桶无限扩展成不真实的万能储水器。


## 2026-12-13 — 原型 28：多层土壤水热输运

### 实现
- 新增 `nca/layered_soil.py`：每层独立厚度、孔隙度、残余含水率、van Genuchten 参数、饱和导水率、热导率、干土体积热容量、含水量和温度。
- 水分层间通量使用 van Genuchten 保水曲线、Mualem 非饱和导水率、界面导水率调和平均和 Darcy 总水头梯度；允许向下排水与向上毛管再分配。
- 顶部入渗/蒸发作为显式质量边界，底部采用明确的自由排水（单位向下水力梯度）边界。
- 热量层间通量使用 Fourier 定律和界面热导率调和平均；湿土热容量包含液态水显热容量。
- 输出逐层水量残差、整体水量残差、层间等量反向热交换、逐层能量变化和整体能量残差。
- 新增 `tests/test_layered_soil.py` 与 `docs/LAYERED_SOIL_28.zh-CN.md`。

### 测试修正记录
- 首轮 CI 因测试误用 pytest 而失败；仓库 CI 使用标准库 unittest，已改为 unittest。
- 第二轮测试将内部层间热交换的总能量误断言为单侧界面热量；正确关系是上层损失与下层获得等量反向、封闭两层合计为零。修正断言，未修改物理实现迎合错误测试。
- 最终归档 HEAD 的 CI 结果待确认。

### 科学边界
- 显式层中心有限体积近似，不是非线性隐式 Richards 求解器；大时间步需进行数值稳定性和时间步收敛检查。
- 无侧向水流、地下水位/毛管上升边界、水汽迁移、冻融潜热及随水迁移的热量输送。
- van Genuchten--Mualem 参数必须来自测量、可靠文献或明确标记的实验配置，不能按土壤名称自动猜值。
- 当前未接入 surface mosaic / unified atmosphere 主步进；地表水膜可先作为顶部入渗质量边界输入，后续再做统一耦合。


## 2026-12-13 — 原型 29：地表斑块、多层土壤与共享空气耦合

### 实现
- 新增 `nca/layered_soil_surface_mosaic.py`，以独立耦合路径接入，不破坏旧的单层土壤桶原型。
- 每个异质斑块分别拥有地表水膜/温度，以及多层土壤的独立水力/热学参数与状态。
- 降水先进入地表水膜；水膜先蒸发；剩余水膜只向第一层入渗，入渗上限由显式第一层饱和导水率与剩余孔隙空间共同限制；超过地表滞留容量的水作为地表径流输出。
- 剩余蒸发需求由第一层土壤供给；土柱内部继续执行 Darcy 水势梯度传输，底部自由排水作为外部输出。
- 地表与第一层土壤之间采用每斑块显式提供的界面热导通系数。同一界面热量从地表扣除、加入土壤顶边界；底部热通量仍是显式边界。
- 各斑块蒸发与感热按面积加权，共享空气柱只更新一次，凝结平衡只执行一次。
- 新增 `tests/test_layered_soil_surface_mosaic.py` 与 `docs/LAYERED_SOIL_SURFACE_MOSAIC_29.zh-CN.md`。

### 测试修正
- 首轮集成测试暴露水量账本重复扣除了蒸发：蒸发质量已经作为空气水汽增加计入最终总量，不能再作为外部损失扣一次。已修正账本，未降低测试标准。
- 最终归档 HEAD CI 待确认。

### 科学边界
- 当前采用显式算子分裂；界面热导通系数必须由测量、可靠资料或明确标注的实验配置提供。
- 入渗上限使用第一层饱和导水率作为简化限制，不是完整地表入渗理论。
- 无侧向水流、根系吸水、植物蒸腾、土壤水汽扩散、随水显热输送、冻融及地下水位边界。


## 2026-12-13 — 原型30：植物根系吸水、体内储水与叶片能量交换

### 实现
- 新增 `nca/plant_hydraulics.py`：建立多层土壤水势驱动的根系吸水、植物有限储水池、茎叶供水、叶片蒸腾和叶片集中参数能量平衡。
- 将 `nca.layered_soil.py` 的 van Genuchten–Mualem 土壤水势/导水率计算公开为 `soil_pressure_head_and_conductivity`，植物模型直接复用，不复制土壤保水曲线公式。
- 根系分层比例、每层根土导度、植物储水容量与干/满水势、茎叶导度、LAI、叶片水汽导度、叶片热容量、长波发射率、短波吸收率和感热传输系数全部显式输入。
- 根系吸水先进入植物储水；蒸腾再从储水扣除并等量加入空气水汽。蒸腾受叶—气水汽压差、茎叶供水和现有储水限制。
- 叶片能量包括吸收短波、净长波、感热和实际蒸腾潜热，剩余能量改变叶片温度。
- 新增 `tests/test_plant_hydraulics.py` 与 `docs/PLANT_HYDRAULICS_30.zh-CN.md`。

### 守恒与边界
- 分别输出逐层根系吸水、植物储水残差、土壤水量残差、蒸腾进入空气的水量和叶片能量残差。
- 该函数只把水汽加入空气湿度状态，不自行执行区域空气混合/凝结；多植株必须先汇总面积加权通量，再更新共享空气一次。
- 当前是单植物储水池、线性根土/茎叶导度、固定显式叶片水汽导度和单温度叶片能量近似；没有根际动态、木质部栓塞、动态气孔、光合作用、碳分配、根系生长、叶片角度分布、冠层遮阴和辐射传输。
- 该模型目前作为独立耦合模块，尚未并入原型29的斑块调度器；测试参数是实验夹具，不是自然界通用参数。

### 验证状态
- 初次 CI 暴露测试代码中的转义换行错误；修正后暴露测试夹具使用了不存在的空气比热字段名，均按真实接口修正，没有放宽测试。
- 最终验证 HEAD `6c31eb20fc768e4e0196995fa99a88f3dbc07619`，GitHub Actions Run #1855 全部成功（标准库测试、受控学习基准、多随机种子稳健性、中文事实解析和意图门控）：https://github.com/xinghunbuxiu/nca/actions/runs/49072529497。


## 2026-12-13 — 原型31：植物群落竞争与共享土壤—空气耦合

### 实现
- 新增 `nca/plant_community.py`：多个植物 cohort 共享同一多层土壤剖面与空气水汽状态，各自保留根系分布、植物储水和叶片温度。
- 所有 cohort 基于同一时间步开始时的土壤水势同时计算分层取水请求；先对每个 cohort 的跨层总请求按储水剩余容量限幅，再按每层可用水与总请求比例分配，避免遍历顺序优先和植物储水溢出。
- cohort 面积分数将个体基准储水/通量转换为共享斑块面积基准；总面积分数不能超过1。
- 各 cohort 蒸腾分别计算，面积加权汇总后只更新共享空气水汽一次。
- 新增 `tests/test_plant_community.py` 和 `docs/PLANT_COMMUNITY_31.zh-CN.md`。

### 测试与修正
- 首轮 CI 测试发现测试土壤接近残余含水量，土壤水势比植物干旱水势更低，因此物理上没有根系吸水；将测试状态改为确实存在正向土壤—植物水势梯度，不改动模型物理规则。
- 增加跨层总请求不得超过植物剩余储水容量的回归测试。
- 最终代码/测试提交 HEAD `04ca8c12ef47a148015e57ead0d2174be7de8236` 的 Run #1864 成功；最终文档归档 HEAD `7d0ffeab23c674c776c370985ca87262e5654ff4` 的 Run #1865 全部成功（标准库测试、受控学习基准、多随机种子稳健性、中文事实解析和意图门控）：https://github.com/xinghunbuxiu/nca/actions/runs/49074326290。

### 科学边界
- 当前 cohort 代表互斥地面占地份额，不等于垂直冠层叶面积重叠；无冠层遮阴、辐射传输和叶片角度分布。
- 多株共享同一均匀土壤剖面，没有根系空间重叠图、根际局地耗水、侧向水流或根系动态。
- 分层可用水按各 cohort 潜在请求同比例分配，是明确的数值竞争规则，不是完整根系吸水微观理论。
- 空气水汽只在群落汇总后更新一次；空气显热、凝结与原型29地表调度器的统一耦合仍未实现。


## 2026-12-13 — 原型32：冠层分层短波辐射传输

### 实现
- 新增 `nca/canopy_radiation.py`：按顶部至底部顺序推进冠层各层的直射和散射短波。
- 每层显式输入 LAI、直射/散射有效消光系数、叶片短波吸收率和未吸收截获能量的向下再分配比例。
- 截获短波分别记为叶片吸收、向下再分配和向上损失；返回冠层底部透射以及直射/散射独立能量残差。
- 新增 `tests/test_canopy_radiation.py` 与 `docs/CANOPY_RADIATION_32.zh-CN.md`。

### 科学边界
- 一维垂直 Beer–Lambert 有效参数模型；无三维叶片几何、太阳方位角、叶倾角分布、光谱分辨、多次散射往返和长波辐射传输。
- 当前输出层级地面面积吸收通量，尚未自动分配给各植物 cohort 的叶片热量模型，也未与共享空气步进耦合。
- 消光系数、LAI、吸收率与再分配比例必须来自测量、可靠文献或明确标注的实验配置，不按植物名称猜测。

### 验证
- CI 最终归档 HEAD 待确认。


## 2026-12-13 — 原型33：垂直冠层—植物水力—共享空气耦合

### 实现
- 新增 `nca/canopy_plant_air.py`：每个垂直冠层层次对应一个植物水力层，所有层共享同一多层土壤剖面与同一空气柱。
- 明确区分原型31的互斥地面占地比例与垂直冠层重叠。没有将 `PlantCohort.area_fraction` 错用于冠层层次。
- 光学层与植物层按 ID、LAI、叶片短波吸收率一一校验。冠层输出是地面面积通量，按 `absorbed_ground / (LAI * absorptance)` 换算为叶片模型输入；叶片模型乘回吸收率与 LAI 后，吸收能量与冠层光学账本一致。
- 各垂直层依据同一初始土壤状态计算根系取水请求；先限制各自植物储水容量，再按土层可用水量同比例分配。
- 各层蒸腾和感热分别计算，汇总后只更新共享空气水汽一次、空气温度一次；随后只执行一次凝结平衡。
- 新增 `tests/test_canopy_plant_air.py` 与 `docs/CANOPY_PLANT_AIR_33.zh-CN.md`。

### 验证
- 测试覆盖地面/叶面积辐射换算、共享空气蒸腾单次记账、叶片感热单次更新、土壤/植物/空气水量账本、垂直层重叠语义、LAI不匹配拒绝及多层根系竞争。
- 最终 HEAD `81679df0377dc0ee2082c88b496ffab4d37ef39c`，GitHub Actions Run #1876 全部成功：https://github.com/xinghunbuxiu/nca/actions/runs/49075543286

### 科学边界
- 当前一个光学层对应一个植物水力层，不支持单层内多个功能类型混合。
- 冠层内部长波辐射传输、冠层垂直空气温湿梯度、湍流与平流尚未实现。
- 根系仍使用水势梯度与逐层同比例分配近似，没有根系空间几何与根际局地耗水。
- 空气湿度状态没有水汽焓储量字段，因此不宣称土壤—植物—空气系统总焓闭合。
- 本原型没有调用原型29的完整土壤—地表—空气步进；若同一步直接串行调用两个完整调度器，会重复推进共享空气。下一步必须建立统一调度顺序，将地表与冠层通量合并后更新空气一次。



## 2026-12-13 — 原型34：土壤—地表—垂直冠层—共享空气统一调度

### 实现
- 新增 `nca/unified_environment.py`：以地表斑块为地面控制单元，可让部分斑块没有冠层，所有斑块与冠层共享区域空气柱。
- 为 `advance_layered_soil_surface_mosaic` 和 `advance_canopy_plant_air` 增加 `finalize_air_exchange` 延迟选项。统一调度时，两个子模型只返回局部状态与交换量，不提交共享空气更新或凝结。
- 明确单步顺序：先处理地表降水、水膜蒸发、入渗、土壤蒸发和土壤热水；再基于更新后的土壤状态计算根系吸水与植物蒸腾；随后按地表面积份额汇总地表蒸发和植物蒸腾，汇总地表与叶片感热；共享空气只更新一次，凝结只执行一次。
- 统一水量账本覆盖斑块土壤、地表水膜、植物储水、空气水汽和凝结水；外部水项仅为降水、地表径流和土柱底部排水。
- 新增 `tests/test_unified_environment.py`、`docs/UNIFIED_ENVIRONMENT_34.zh-CN.md`。

### 验证
- 测试覆盖地表蒸发与植物蒸腾汇总、地表与叶片感热合并、统一水量守恒、裸地与冠层斑块共存、延迟共享空气更新。
- GitHub Actions Run #1883 全部步骤成功：https://github.com/xinghunbuxiu/nca/actions/runs/49089130601

### 科学边界
- 使用显式算子分裂：先地表土壤，再根系吸水；步长较大时次序会影响结果。
- 各局部交换都使用本步初始共享空气状态估算，尚未在单步内迭代求解反馈。
- 空气仍为水平充分混合柱，无冠层垂直温湿梯度、湍流、平流和斑块尾流。
- 空气湿度状态尚无水汽焓储量，因此不声称土壤—植物—空气总焓严格闭合。
- 当前是统一单步调度，不是隐式同步求解器。


### Prototype 34 deferred-ledger verification
- Corrected deferred submodel diagnostics so local water-balance residuals include the submodel's virtual outgoing vapour transfer even though the shared air state is deliberately not committed there. This preserves closed local ledgers without double-updating shared air.
- Added assertions that the deferred canopy vapour ledger closes; CI Run #1889 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/49089278412


## 2026-12-13 — 原型35：垂直分层空气控制体

- 新增 `nca/stratified_air.py`：每个空气层有独立高度范围、干空气质量、显热容量、温度、水汽与凝结水状态。
- 新增相邻层显热和水汽交换接口；按层间温度差、比湿差和显式给定导度计算通量，两侧控制体等量反向更新。
- 局地显热/水汽输入可指定进入某一层，为后续叶片层—空气层映射提供接口；交换后逐层执行凝结平衡。
- 对每层显热与水汽交换施加显式稳定性/正值限制；超限报错，不自动裁剪通量或伪造默认参数。
- 新增 `tests/test_stratified_air.py` 与 `docs/STRATIFIED_AIR_35.zh-CN.md`。
- 科学边界：尚未接入原型34调度器；无风场、湍流闭合、平流、冠层尾流、顶部边界通量或凝结物沉降；水汽跨层质量守恒，但尚未追踪水汽潜热焓随质量迁移，不宣称完整湿空气焓守恒。交换导度和层结构必须显式提供。
- 本次 CI 以最终文档/状态归档提交对应的 main push workflow 为准，待检查。


### 原型35验证修正与最终验证
- 首轮 CI 暴露测试夹具没有为相邻空气层显式声明接口；本模型要求每个相邻层对都有参数记录，即使物理上不交换，也必须显式使用零导度，避免把“未配置”误当成“零传输”。测试夹具已按接口契约修正。
- 凝结测试初始水汽量曾导致潜热释放把温度推到 Buck 液态水关系适用范围之外；调整实验夹具至模型有效温度范围内，没有放宽物理约束。
- 最终 main HEAD `4e55f1fcbbdc82029de3165fa59000221117ec9c`；GitHub Actions Run #1898 全部成功（标准测试、受控学习基准、多随机种子稳健性、中文事实解析和意图门控）：https://github.com/xinghunbuxiu/nca/actions/runs/49090829643。


## 2026-12-13 — 原型36：冠层叶片—垂直分层空气耦合

### 实现
- 扩展 `advance_canopy_plant_air`，可为每个植物冠层层次传入独立的空气状态和空气层属性。原有单空气柱调用方式保持不变；分层模式要求延迟空气提交。
- 新增 `nca/stratified_environment.py`：
  - 地表蒸发与感热进入最低空气层。
  - 每个冠层植物层通过显式映射 ID 连接一个空气层，使用该层本地温度/水汽状态计算蒸腾与叶片感热。
  - 保留同一地表斑块内各冠层层次对共享多层土壤的同时根系竞争。
  - 按地表斑块面积份额汇总局地水汽/显热源，之后统一调用原型35执行层间交换和逐层凝结。
- 新增 `tests/test_stratified_environment.py` 与 `docs/STRATIFIED_ENVIRONMENT_36.zh-CN.md`。
- 测试覆盖地表/叶片源的空气层路由、层间交换顺序和等量反向、映射缺失校验及整体水量守恒。

### 测试修正
- 首轮 CI 有一项测试在构造阶段就触发预期的参数校验，断言却放在构造之后；已把断言包住实际触发异常的构造语句。模型校验本身保持不变。

### 科学边界
- 仍无湍流闭合、冠层风场、平流、冠层叶片边界层、凝结物沉降/截留/再蒸发。
- 水汽跨层质量守恒，但未显式追踪水汽潜热焓随质量跨层迁移，不宣称完整湿空气总焓守恒。
- 采用地表→植物→空气层交换/凝结的显式算子分裂；单步内不迭代空气对叶片/地表的反馈。
- 空气层厚度与层间导度必须由调用者提供，不提供未经验证的默认物理参数。
- 最终归档提交 CI 待确认。


## 2026-12-13 — 原型37：分层空气水汽潜热输送与湿空气能量账本

### 实现
- 更新 `nca/stratified_air.py`：以同一显式常数 `L_v` 将水汽储能记为 `m_v * L_v`；层间水汽质量预算同步产生等量潜热能量转移，方向和符号与水汽质量一致。
- 每层增加局地水汽源潜热、层间水汽潜热、前后水汽潜热储能、显热储能变化及湿空气能量残差；区域输出初始/最终水汽潜热储能、局地水汽源潜热和总能量残差。
- 凝结仍由既有联合平衡求解器处理：水汽减少的 `dm * L_v` 与空气显热增加的潜热量配对；液态凝结水采用液态参考态零潜热储能。
- 局地蒸发/蒸腾源只增加空气水汽潜热储能，不再次直接加热空气显热。地表/叶片模型已在其能量方程中承担蒸发潜热扣除，避免重复计能。
- 新增 `docs/STRATIFIED_AIR_ENERGY_37.zh-CN.md`，记录参考态、守恒关系和模型边界。

### 测试
- 新增跨层水汽潜热能量等量反向测试。
- 新增局地蒸发水汽源潜热储能测试，验证不产生额外空气显热。
- 新增凝结潜热转换测试，验证水汽潜热储能减少量与显热增加量一致。
- 原型37代码提交 `f3578cdca0ac4d03b5100b456e342e5e183c8087` 对应 Run #1908 success；测试提交 `e50a8afe578bf43eb18bb7811140b04edfeec586` 对应 Run #1909 success；文档与开发日志归档 Run #1911 success；最终状态归档 HEAD `fa815927f1f2ca6166a4f3210cea556e560832fd` 对应 Run #1912 success。

### 科学边界
- `L_v` 在所有层和本步内取同一常数；未处理其温度依赖、冰相相变或混合相云水。
- 不包含水汽显热、液滴显热、完整湿空气状态方程、压力功、动能、位能或凝结物沉降/截留/再蒸发能量。
- 本原型闭合的是分层空气的干空气显热变化与水汽潜热储能变化，不等于土壤—植物—空气全域总焓闭合；根系吸水、植物储水和土壤水的完整焓账本仍未实现。
- 湍流闭合、风场、水平/垂直平流仍未实现；空气层间导度仍须显式提供。

### 下一步
- 将凝结液态水的温度/显热、沉降和地表/冠层截留纳入同一能量账本，再研究温度相关潜热与水汽显热；不能提前宣称完整湿空气焓守恒。

## 2026-12-13 — 原型38：凝结液滴沉降、表面接触与显热守恒

### 实现
- 更新 `nca/surface_mosaic_condensate.py`：保留显式输入的液滴温度和 Stokes 沉降/斑块截留流程，为沉降液滴、既有水膜、基底表面及径流建立显热账本。
- 既有水膜按与基底表面同温处理，其热容量 `m_film * cp_water` 加入接触混合热容量；捕获液滴与基底/水膜进行瞬时完全混合。
- 容量溢流在接触混合后离开，按混合后温度计算径流显热；未捕获液滴不与表面换热，按输入液滴温度输出显热。
- 新增每斑块表面储能变化、径流显热和能量残差，以及区域面积加权对应账本。水的比热采用显式模块常数 4186 J/(kg K)。
- 新增 `docs/CONDENSATE_SENSIBLE_ENERGY_38.zh-CN.md`，记录能量参考、接触顺序、守恒式和科学边界。

### 测试
- 新增冷液滴降温与既有水膜热容量测试。
- 新增容量溢流携带显热测试、未捕获液滴显热输出测试。
- 新增斑块遍历顺序不影响区域能量账本测试。
- 首轮测试 Run #1916 发现容量上限处浮点减法产生微小超限，导致 `SurfacePatchElement` 状态校验正确拒绝；已改为 `final_storage = min(available, capacity)`，再以 `available - final_storage` 计算溢流，未降低校验要求。修复提交 `aedbb083c209f199fa8b9a8a63125d2191fcd957` 的 Run #1920 全部 CI 步骤成功：https://github.com/xinghunbuxiu/nca/actions/runs/49094400234。最终文档归档 HEAD CI 待确认。

### 科学边界
- 液滴温度由调用者提供，不从空气温度推断；单一代表性温度，不包含液滴粒径/温度分布。
- 假设液滴瞬时完全混合接触，既有水膜与基底同温；无撞击持续时间、飞溅、反弹、局部热阻、膜内温度梯度。
- 本算子不执行蒸发、入渗、相变或径流路由；集成时需与其他步进器协调，避免重复推进。
- 只闭合沉降/接触过程的局部显热，不代表完整空气—冠层—土壤总焓守恒。

## 2026-12-13 — 原型59：交流符号与个体概念的跨情境接地

### 研究问题
个体能否把实际接收到的声音/手势信号，与自己通过感知形成的临时概念关联起来，并在不同场景中重复验证，而不是把一次共同出现直接当成理解？

### 设计决策
- 复用原型05 `ConceptLearner` 的个体私有临时概念；不读取世界实体 ID、隐藏标签或说话者私有状态。
- 复用原型04的交流共现思想，但将其从“信号—原始参照线索计数”推进到“信号—个体概念候选”关联。
- 一次暴露只有零个候选时记为未接地；多个候选时记为歧义；恰好一个候选才增加支持。
- 同一信号必须达到最低支持次数并跨越最低数量的不同场景，才报告 `GROUNDED`。同一信号若支持多个概念，保持 `AMBIGUOUS`，不以多数票强行决定。
- 阈值是实验参数；不同场景签名不等于独立证据，重复同一说话者也不自动成为独立证据。

### 实现
- 新增 `nca/symbol_grounding.py`：`GroundingExposure`、`ConceptSupport`、`GroundingAssessment`、`SymbolGroundingLearner`。
- 新增 `tests/test_symbol_grounding.py`：跨场景接地、单次/单场景不足、冲突概念、无参照、多候选、不同语言信号指向同一概念、重复暴露校验，以及与 `ConceptLearner` 的端到端集成。
- 新增 `docs/SYMBOL_GROUNDING_59.zh-CN.md`：记录数据边界、判定规则、科学边界与未实现能力。
- 更新 `CURRENT_STATE.md`，记录当前研发方向与下一项验证问题。

### 验证
- 代码、测试、文档分别提交后，最终集成测试提交为 `3cc6bbbb7d79c9aa583649a0c1be852105fab611`。
- GitHub Actions Run #2005（https://github.com/xinghunbuxiu/nca/actions/runs/49110249737）完成并成功；标准库测试、受控学习基准、多随机种子稳健性、中文事实解析语料、中文意图门控语料全部通过。

### 边界与下一步
- `GROUNDED` 仅表示达到实验设定的重复共现和跨场景门槛，不代表完整词义理解、主动语言使用或自由对话。
- 当前没有主动指称、主动澄清、语境消歧、多义词建模、发音生成或语法。
- 下一步验证：在未参与训练的新场景中使用已接地信号识别个体自己的概念；若出现冲突，保留不确定性并研究主动澄清机制。


## 2026-12-13 — 原型60：新场景中的符号指称与概念识别

### 研究问题
个体能否把已经形成的信号—概念关联应用于训练时未出现的新场景，并区分“目标不在当前感知中”与“信号未知/证据不足”？

### 设计决策
- 不重新训练或复制概念，只读取个体自己的 `SymbolGroundingLearner` 与当前感知系统提供的候选概念。
- 只有当已接地概念出现在当前候选集合中，才报告解析成功。
- 已接地概念不在候选中时报告 `NOT_IN_CURRENT_PERCEPTION`，不将其误判为说话者错误或对象不存在。
- 无候选、未知/证据不足、概念冲突分别保留独立状态。
- 允许知识增长后重新评估过去未解决的场景，但不修改原始尝试记录。

### 实现与测试
- 新增 `nca/referential_interpretation.py`：`ReferenceAttempt`、`ReferenceResolution`、`ReferentialInterpreter`。
- 新增 `tests/test_referential_interpretation.py` 六项测试，覆盖新场景迁移、目标未被感知、遮挡/无候选、未知信号、歧义关联、知识增长后的历史重评及输入校验。
- 新增 `docs/REFERENTIAL_INTERPRETATION_60.zh-CN.md` 并更新 `CURRENT_STATE.md`。
- 最终测试提交 `df785469c519727682933f65634c2784f84934f7`，GitHub Actions Run #2010 成功：https://github.com/xinghunbuxiu/nca/actions/runs/49110690199。

### 科学与认知边界
- 本原型只验证内部概念候选上的符号关联迁移，不等于理解说话者意图或自然语言语义。
- 当前未实现多义词语境消歧、主动澄清、指示动作理解、语言生成、句法或自由对话。
- 下一步研究：个体如何发现感知不足，并通过主动澄清获得新的可观察证据，而不是直接读取交流者的私有知识。


## 2026-12-13 — 原型61：主动澄清与可观察指示证据

### 研究问题
当个体在新场景中无法确定交流信号指向哪个概念时，能否主动发起澄清，并利用自己实际感知到的新证据缩小不确定性，而不直接读取交流者的私有目标？

### 设计决策
- 只有 `UNRESOLVED`、`AMBIGUOUS`、`NO_PERCEIVED_CANDIDATES` 和 `NOT_IN_CURRENT_PERCEPTION` 状态会触发澄清请求；已解决的指称不重复询问。
- 将指示动作视为接收者观察到的二维空间射线，而不是“说话者指向的真实对象”标签。
- 仅使用接收者感知到的候选概念位置；不读取世界实体 ID、说话者私有目标或隐藏状态。
- 对射线夹角设置最大容差；两个候选几乎共线时保留歧义，只有最优候选与次优候选有足够角度间隔才接受。
- 角度容差是实验参数，不是人类手势识别精度的实测值。

### 实现
- 新增 `nca/clarification.py`：`ClarificationProtocol`、`ClarificationRequest`、`PointingObservation`、`ClarificationResult` 等。
- 新增 `tests/test_clarification.py` 九项测试。
- 新增 `docs/CLARIFICATION_61.zh-CN.md`。
- 每个澄清请求和手势观察都有唯一事件 ID；重复事件拒绝；结果保留请求、事件和场景来源。

### 边界与下一步
- 当前只处理二维静态指示方向；没有视觉关键点提取、三维手势、动态手臂轨迹、眼神联合、说话者意图推断或自然语言问题生成。
- 当前模块尚未将澄清事件并入通用长期经历/来源图，也没有完整对话循环。
- 下一步：把观察、请求、回应、解释和后续修正组织成不可覆盖的情节记录，并在留出场景中测试多轮澄清、误导性指示与目标缺失。


## 2026-12-13 — 原型62：可追溯情节记忆与来源链

### 研究问题
个体如何保留当时的感知、收到的交流、自己发出的澄清请求、后来观察到的证据和最终解释，并在新证据出现后重新评估旧认识，而不覆盖历史？

### 设计决策
- 使用只追加事件账本，不提供修改/删除既有事件的接口。
- 每个事件保存唯一 ID、连续序号、事件类型、来源类别、父事件和 JSON 负载。
- 父事件必须先存在，形成按时间追加的来源有向无环图。
- 直接感知、接收交流、观察手势、内部推断、系统动作分开标记；记录不代表内容必然为真。
- 禁止将世界实体 ID、说话者私有目标和隐藏世界状态混入个体事件负载。
- 采用版本化 JSON，以便后续可视化后台、迁移和备份；不提前绑定数据库。

### 实现
- 新增 `nca/episode_memory.py`：`EpisodeLedger`、`EpisodeEvent`、事件类型和证据来源枚举。
- 支持事件追加、父子查询、确定性 JSON 导出与恢复。
- 负载防御性复制，防止外部修改已记录历史。
- 新增 `tests/test_episode_memory.py` 九项测试。
- 新增 `docs/EPISODE_MEMORY_62.zh-CN.md`。

### 边界与下一步
- 当前只是可移植事件账本，还没有自动接入认知流程，也没有长期记忆检索、压缩/遗忘、加密或跨设备同步。
- 下一步实现认知交互编排器，将感知、交流、指称、澄清、手势观察、解释和后续重评串成真实事件链；新知识只能追加重评事件，不能覆盖原解释。


## 2026-12-13 — 原型63：认知交互闭环与情节记忆自动记录

### 研究问题
将概念形成的上游结果、符号接地、新场景指称、主动澄清、可观察手势和可追溯记忆连成一个可运行流程，避免各原型只能单独调用、无法观察完整认知过程。

### 设计决策
- 建立单一 `CognitiveInteractionSession` 编排器，不引入多个自主 Agent。
- 上游概念分配必须与实际感知记录对应；符号暴露和指称候选必须引用已记录的个体概念。
- 每次认知解释都链接其来源感知/交流事件；澄清解释同时链接原始指称尝试和新手势观察。
- 澄清只解决当前交互，不自动覆盖全局符号接地；多义词和语境依赖仍需独立实验。
- 后续新证据导致旧尝试变化时，追加重评事件，不修改原事件。

### 实现
- 新增 `nca/cognitive_session.py`，连接 `ConceptAssignment`、`SymbolGroundingLearner`、`ReferentialInterpreter`、`ClarificationProtocol` 与 `EpisodeLedger`。
- 自动记录感知、交流、指称、澄清请求、手势观察、解释与重评事件。
- 新增 `tests/test_cognitive_session.py` 六项集成测试。
- 新增 `docs/COGNITIVE_SESSION_63.zh-CN.md`。

### 验证与边界
- 集成测试覆盖完整歧义—澄清闭环、事件来源链、JSON 恢复、旧判断重评不覆盖原始事件、未知概念拒绝、已解决时不多余提问。
- 当前仍是结构化感知输入上的确定性模型，不包含原始图像/声音解析、语音生成、自然语言问题生成或自由对话。
- 下一步：构造留出交互评估集，单独测量正确解析、误判、拒答/不确定、澄清收益和来源完整度；在模型验证前不做展示型后台。


## 2026-12-13 — 原型64：留出场景评估与误导性证据

### 研究问题
在不把正确答案传入模型的前提下，检验当前认知闭环面对新场景、歧义、遮挡、目标缺失和误导性指示时会如何表现。

### 实现
- 新增 `nca/cognitive_evaluation.py`：六个固定留出场景，标签只由评估器在模型输出后检查。
- 新增 `tests/test_cognitive_evaluation.py` 四项测试。
- 新增 `docs/COGNITIVE_EVALUATION_64.zh-CN.md`。
- 指标分开计算：已解析样本准确率、错误确定率、保留不确定率、澄清正确率。

### 结果解释
- 初始指称阶段：1个唯一解析、3个不确定/不可见状态；唯一解析样本正确，但样本量只有1，不能据此声称有真实泛化能力。
- 澄清阶段：诚实指示可解析；误导性指示仍会被接受，两个演示用例中澄清正确率为1/2。
- 这说明空间指示只能作为证据，不能直接等同于真相。当前模型没有说话者诚实性判断，也没有独立感知证据交叉校验。

### 下一步
研究证据来源依赖性：重复同一来源不应伪装成独立证据；对方指示后，个体应继续依赖自己实际感知到的对象属性/行为进行核验。再扩充随机化留出测试，报告混淆矩阵与不确定性；当前六例只验证机制。


## 2026-12-13 — 原型65：证据来源依赖性评估

### 研究问题
如何避免把同一来源的重复陈述误认为多份独立证据，并保留相互矛盾的观察？

### 实现
- 新增 `nca/evidence_assessment.py`：`ClaimEvidence`、`EvidenceAggregator` 和定性评估状态。
- 通过显式 `dependence_group` 将可能来自同一事件/传播链的证据归组；组内重复只计一个来源组，组内正反矛盾保留为冲突。
- 独立支持和反驳同时存在时，不强行得出结论。
- 新增 `tests/test_evidence_assessment.py` 八项测试。
- 新增 `docs/EVIDENCE_ASSESSMENT_65.zh-CN.md`。

### 边界与下一步
- 独立性由上游来源追踪明确提供；不同字符串 ID 不自动代表独立证据。
- 当前尚未与情节记忆和认知会话自动连接。
- 下一步将指示动作记录为假设性证据，再将后续直接感知作为新证据；同一手势的重复转述共享依赖组。新证据触发重评事件，不覆盖原始解释。


## 2026-12-13 — 原型66：证据评估接入认知情节记忆

### 研究问题
指示动作是否应仅作为暂定证据？后续个体直接感知能否支持或反驳该假设，并且同一手势的重复转述不会被累计成独立证据？

### 实现
- `CognitiveInteractionSession` 接入 `EvidenceAggregator`，不增加新的自主 Agent。
- 指示结果仍可产生当前交互的澄清解释，但该解释标记为 `PROVISIONAL`；同时产生带显式依赖组的 GESTURE 证据。
- 新增 `record_direct_evidence`：要求引用已记录的个体感知事件，并由上游明确提供证据极性及依赖组；将定性评估追加为 `EVIDENCE_ASSESSMENT` 事件。
- 新事件关联原始指称和后续感知，旧指称事件保持不变。
- 新增集成测试覆盖后续直接观察反驳、重复转述共享依赖组、原始事件不可变及 JSON 账本往返。

### 边界
- 直接观察的 SUPPORTS/REFUTES 极性目前是实验调用者提供的结构化输入，不是模型从原始视觉特征自动推断出来的。
- 同一依赖组才合并；系统不会根据不同 source_id 猜测独立性。
- 账本 JSON 能保存证据事件，但尚未实现从持久化账本恢复完整 CognitiveInteractionSession 内部状态。
- 这不是欺骗识别、通用语义理解或原始视觉感知。

### 下一步
建立留出对抗评估，系统改变手势可靠性、后续直接观察、转述次数和依赖组配置，测量错误确定率与证据状态转移；再决定是否扩展模型。后台可视化继续等数据结构和评估稳定后再做。


## 2026-12-13 — 原型67：依赖感知证据对抗评估

### 研究目标
验证证据聚合是否会把重复转述当作独立证据，能否保留相互矛盾的观察，并暴露依赖组元数据错误带来的风险。

### 实现
- 新增 `nca/evidence_adversarial_evaluation.py`，提供九个固定对抗场景及独立结果报告。
- 新增 `tests/test_evidence_adversarial_evaluation.py`，覆盖重复转述1/10/100次、依赖组被错误拆分、独立直接支持/反驳、矛盾保留、单条证据不足及确定性。
- 新增 `docs/EVIDENCE_ADVERSARIAL_EVALUATION_67.zh-CN.md`。

### 评估解释
- 同一手势转述1/10/100次且共享依赖组，均保持 INSUFFICIENT；重复数量没有放大证据权重。
- 两个独立直接观察可以形成 SUPPORT 或 REFUTE；正反证据并存时保留 CONFLICTED。
- 故意将同一来源错误拆成10个依赖组时，系统输出 SUPPORTED。这是来源元数据失真的失败注入，暴露上游依赖组标注是当前信任边界。
- 九个场景是机制测试，不是统计学基准或现实认知能力证明。

### 下一步
不再让调用者自由填写依赖组字符串。研究如何从情节来源图计算事件的共同根来源，并让转述沿来源链继承依赖关系；同时继续把证据极性自动判断与人工结构化输入区分开。


## 2026-12-13 — 原型68：基于情节来源事件的证据依赖计算

### 研究目标
移除调用者自由填写依赖组字符串的接口，避免同一来源因转述者不同或错误元数据而被拆成多份独立证据。

### 实现
- ClaimEvidence 改为保存 origin_event_ids，不再接受自由填写的 dependence_group。
- EpisodeLedger.evidence_origin_ids 沿显式 evidence_origin_event_ids 继承来源；普通时间/因果父边不自动视为证据来源。
- 直接感知和手势观察默认以自身事件为来源；无来源证据被保留但不计入独立支持/反驳。
- 来源集合存在交集的证据合并为同一依赖连通分量，覆盖多来源集合的部分重叠。
- record_direct_evidence 从被引用的感知事件计算来源，不再接受依赖组参数。

### 验证范围
- 更新证据聚合、认知会话和对抗评估测试。
- 新增来源继承、时间父边隔离、多来源合并、未知来源拒绝独立计数测试。
- 11个对抗场景覆盖重复转述、独立直接证据、冲突、重叠来源和缺失来源。

### 边界
- 来源继承仍需转述事件显式记录来源 ID；尚未自动发现现实世界传播关系。
- 证据极性仍是结构化输入，不是从原始感官数据自动推断。
- 来源集合交叠是保守依赖近似，不构成统计独立性证明。


## 2026-12-13 — 原型69：跨个体交流与证据来源继承

### 研究目标
验证来源令牌能否随交流从个体 A 传播到 B、C；验证转述者加入自身观察后，是否保留上游来源和本地来源；避免不同传播路径把同一原始观察重复计数。

### 实现
- 新增 CognitiveInteractionSession.prepare_communication：外发消息只能引用发送方本地账本中的既有事件，来源由账本解析。
- 新增 record_received_communication：接收方将发送者标识、消息签名和来源令牌作为接收经历记录。
- 新增 record_communicated_evidence：将收到的陈述作为交流证据参与评估。
- EpisodeLedger 新增 origin_namespace，根来源令牌由命名空间与本地事件 ID 组成，防止不同个体本地 ID 相同造成来源碰撞。
- JSON schema 升级为 2，并持久化来源命名空间。
- 测试覆盖 A→B→C 继承、同源多路径、转述者加入独立观察、无效本地来源拒绝及序列化稳定性。

### 重要边界
- 来源令牌是传输的来源声明，不是密码学认证；接收方不能仅凭令牌验证发送者诚实或识别伪造。
- 当前消息接口是结构化模拟，不是自然语言/语音通信。
- 证据极性仍由调用者提供，尚未从原始感知自动推断。
- schema 2 不自动迁移 schema 1 账本。


## 2026-12-13 — 原型70：从本地感知测量检验交流命题

### 实现
- 新增 `nca/proposition_grounding.py`：属性级测量、可观察命题和保守比较器。
- `PerceptualObservation` 可附带结构化测量；认知会话的直接/交流证据极性由测量比较得出，不再接受调用者传入 polarity。
- 接收的消息作为待核验命题，不会因为“有人说了”就成为支持证据；支持/反驳来源只取自接收者本地感知。
- 缺失、单位/属性不匹配、低置信度或重复匹配测量均记为 UNDETERMINED。

### 科学边界
- 这是可观察属性谓词比较，不是自然语言理解、单位换算、传感器校准或因果推断。
- 0.7 置信度门槛是实验参数，不是生理学实测值。

- 原型70补充验证：结构化命题随通信信封传递；接收者以本地测量核验，评估事件不继承发送者来源，避免把转述来源误作自身感知。


## 2026-12-13 — 原型71：交流命题身份隔离

### 研究问题
不同交流消息能否因为调用者复用了同一个 claim_id，就被错误累计为同一命题的支持证据？同一命题的证据可以累积，但属性、比较符、数值或单位不同的命题不能混入同一证据桶。

### 实现
- `CognitiveInteractionSession` 在接收者本地维护 claim_id 到首个已核验 `ObservableProposition` 的绑定。
- 相同 claim_id 后续只有在属性、操作符、数值和单位完全一致时才允许继续评估。
- 若命题不一致，在证据聚合前拒绝，避免支持/反驳状态被不同命题污染。
- 只有本地测量核验调用成功后才建立绑定；失败不会留下半成品绑定。
- 新增 `docs/COMMUNICATED_PROPOSITION_IDENTITY_71.zh-CN.md` 与回归测试。

### 边界
- 这是结构化命题身份约束，不是自然语言等价判断或语义归一化。
- 不同 claim_id 仍可能表达语义重复的命题；等价单位换算尚未实现。
- 绑定目前仅存在于会话内存，JSON 恢复尚不能重建完整会话索引。

### 下一步
在保持命题身份隔离的前提下，评估同一命题面对多次本地感知时的支持、反驳、冲突与未知状态；特别检查重复读取同一感知事件是否被错误计为独立证据，以及不同时间/不同来源的真实新观察是否能分别保留。


## 2026-12-13 — 原型71：多感官交叉核验
- 为感知测量增加通道标识 modality；同一属性和单位允许多个不同通道提供读数。
- 新增跨模态评估：区分通道一致支持、通道一致反驳、通道冲突、单通道与信息不足。
- 冲突时不做数值平均、不生成正反证据；通道一致时仍只生成一条绑定本地感知事件的证据，避免把通道数误作独立来源数。
- 新增单元和认知会话集成测试；本原型不代表真实传感器融合或人体感官校准。


## 2026-12-13 — 原型72：感官转导信号接入情节记忆

### 研究问题
已有机械感受器和热传入模块产生的局部活动，能否不经过实验者语义命名，直接进入个体自己的感知/情节记录？

### 实现
- 新增 `nca/sensory_signal_bridge.py`，把自适应机械感受器输出和区域热传入场输出映射为统一的原始信号记录。
- 机械信号保留变化敏感/持续通道和身体表面扇区位置；不把细胞间传播副本重复计入。
- 热信号保留皮肤/核心位置、冷/暖敏感通道、身体坐标和激活值。热场会为已知位置显式输出四种通道（无活动通道也保留为0），因此适配器保留完整场，不只保留本帧非零输入。
- 新增 `SENSORY_SIGNAL` 情节事件与 `CognitiveInteractionSession.record_sensory_signals`；每帧是一个 SELF_PERCEPTION 来源根，内部通道不被误计为独立证据。
- 不生成 `PerceptualMeasurement`，不赋予疼痛/舒适/危险/冷热等主观或语义标签。

### 首轮失败与修正
- 新测试文件先于会话接入代码提交，触发的中间 CI 报告缺少 `record_sensory_signals`；后续会话接入提交已补齐。
- 热场积分器对每个已知位置输出完整四通道矩阵，初始测试错误地期待仅返回两条显式输入；改为断言八条通道记录中恰有两条活动信号。
- 上述失败均保留在 Actions 历史，不将中间运行视为最终验证。

### 局限
本原型只是现有实验转导输出到情节账本的结构桥接，不是实时人体传感器，不代表神经生理校准，也不产生真实主观体验。视觉、听觉和跨模态空间融合尚未接入。


## 2026-12-13 — 原型73：从身体信号经历中学习时间关联

### 实现
- 新增 `nca/temporal_signal_association.py`：按模态、通道、身体位置区分信号；零 lag 评估同时关联，正 lag 评估先后关联。
- 计算来源活动时目标通道的条件出现率，并与目标基线率比较；输出支持数、观测机会数、联合出现数、条件率、基线率和 lift。
- 零激活保留为观测缺席；缺失 tick 不插值；按最小支持数和 lift 阈值筛选。
- 新增五项测试和中文设计文档。

### 边界
这是离散合成信号上的描述性统计，不是因果发现。tick 不是毫秒；通道定义和激活阈值仍来自实验模型。没有干预实验，不能声称一个通道导致另一个通道。


## 2026-12-13 — 原型74：从重复经历形成并修正暂时性预期

### 研究问题
重复出现的感官时间关联，能否形成一个可被后续经验修正的暂时预期？必须避免把未采样的通道当成明确的零活动。

### 实现
- 新增 `nca/temporal_expectation.py`：将原型73筛出的重复时间关联转成 `TemporalExpectation`，记录条件/目标信号、lag、支持数、命中、未命中、未观测、经验置信度、状态、建立/更新 tick 和来源事件 ID。
- 后续源通道激活时排定预测窗口；目标明确激活计为命中，目标明确采样但为零计为未命中，目标未采样或预测 tick 被跳过则计为未观测。
- 未命中更新经验置信度，低于实验门槛时标记 WEAKENED；未观测不改变置信度。重复 event_id 被拒绝。
- 修正 `nca/temporal_signal_association.py`：统计只在源和目标键均被采样的配对上计算条件率；目标基线只使用实际采样目标键的帧。缺失键不会再被当作 False。

### 失败与修正
- 初次 CI 发现事件来源变量未定义，修正为显式空来源集合；原型73目前没有把 event_id 传给 learner，因此不伪造账本血缘。
- 测试表明单次未命中后是否降级取决于显式 weaken_below 门槛；测试改为设定 0.8 阈值，不把任意一次失败都硬编码为降级。
- 单通道测试帧的 tuple 构造错误已修正。保留这些中间失败，不把它们标成通过。

### 局限
当前是精确键匹配的离散统计原型；tick 不是物理时间，置信度是样本命中比例，不是主观信念或校准概率。初始预期尚未接入 EpisodeLedger，source_event_ids 暂为空。未实现遗忘、位置泛化、不同采样频率对齐或因果识别。


## 2026-12-13 — 原型75：预期记忆与情节账本连接

### 研究问题
原型74形成的暂时预期，是否能追溯到真实的感官经历，并在保存/恢复后继续更新，而不是只保存在内存对象里？

### 实现
- 扩展 `EpisodeEventType`，增加 `TEMPORAL_EXPECTATION`。
- `TemporalExpectationMemory.learn_from()` 可接收 EpisodeLedger 和 tick→sensory event ID 映射；逐帧验证事件类型与 source_tick，拒绝缺失或错误的来源引用。
- `CognitiveInteractionSession.learn_temporal_expectations()` 从真实账本构建映射，并将每个预期作为内部推断事件追加到情节账本。预期事件直接链接其训练窗口内的感官帧，并通过 `evidence_origin_event_ids` 保留来源根。
- 后续命中、明确未命中和未观测均把触发/结果事件 ID 加入预期来源链；新状态以新的预期事件快照追加，旧事件不修改。未发生变化时不重复追加。
- `observe_ledger_event()` 从已有感官事件重建信号帧；`to_json()/from_json()` 保存预期、待兑现预测、最后 tick 和事件去重集合。

### 验证
新增端到端测试：8 帧经验形成 A→B 预期；检查预期父事件、来源事件 ID 和 evidence origins；分别序列化恢复 EpisodeLedger 与 TemporalExpectationMemory；恢复后读取新账本感官事件，观察到 B 命中，并追加包含新旧事件关系的预期快照。

### 失败与修正
开发中间 CI 暴露字符串转义造成的 Python 语法错误，已根据 job log 修复；中间失败保留在 Actions 历史中，最终以最新 main commit 的 CI 结果为准。

### 局限
当前预期学习窗口将 learner 的全部输入帧作为训练来源集合，尚未精确裁剪到每条关联的逐样本贡献。预期状态是可追溯的统计快照，不是主观体验、因果知识或真实概率。账本和预期记忆目前分开序列化，调用方需成对保存/恢复；尚未提供原子化存储事务。


## 2026-12-13 — 原型76：长期预期稳定性与证据新鲜度

### 研究目标
区分长期累计经验、近期验证和长期缺少验证；避免把没有新证据解释成反证或遗忘，并检验持续新反证能否修正既有预期。

### 实现
- `TemporalExpectation` 增加最近有效证据 tick 与近期命中/未命中窗口；累计命中、未命中和历史置信度不因时间流逝而衰减。
- 新增 `TemporalEvidenceFreshness`：超过实验窗口没有有效结果时标记 STALE；未观测不会刷新有效证据时间，也不改变累计置信度。
- 新命中/未命中更新累计统计与近期窗口；近期支持可恢复 CURRENT，持续反证可降低置信度并标记 WEAKENED。
- 认知会话预期快照记录近期统计和证据新鲜度；预期记忆 JSON schema 升级到 2 并持久化新字段。
- 明确限定：tick 是离散实验序号；STALE 不代表遗忘。当前没有记忆检索/淘汰机制。

### 验证
- 新增长期无观测、重新支持、连续反证、近期窗口和序列化恢复测试。
- 以最新 main 对应的 GitHub Actions 结果作为最终验证；中间失败不视为通过。


## 2026-12-14 — 原型77：记忆留存、可及性与线索唤起

### 研究问题
低频访问的经历是否可以变得难以主动回想，但在特殊线索出现时仍可重新唤起？回想行为是否会改变后续检索难度，同时不破坏原始经历？

### 实现与设计边界
- 新增 `nca/memory_accessibility.py`，将 append-only EpisodeLedger 与可及性层分离。
- 每条记忆痕迹保存不透明线索签名、编码 tick、编码强度、检索次数和最近检索 tick。
- 可及性随离散实验 tick 下降；匹配线索强度与可及性共同决定检索分数。低可及性不等于删除。
- 成功回想会增强后续可及性，并在账本追加 MEMORY_RETRIEVAL 事件，父事件指向原始经历。
- JSON 序列化保存可及性参数与记忆痕迹，可在恢复账本后继续检索。
- 编码强度和线索目前由实验输入提供，尚无自动重要性判断或语义联想模型。

### 验证与局限
测试覆盖低可及性不删除经历、强匹配线索唤起久远记忆、无关线索不能召回、回想强化、账本来源链和序列化恢复。tick/衰减率/练习增益均为实验参数，不代表现实时间或人类记忆常数。当前不实现存储淘汰，因此不宣称模拟完整遗忘。


## 2026-12-14 — 原型78：经历共现驱动的记忆联想

### 认知问题与假设
- 一条当前线索可能通过过去经历中共同出现的其他线索，间接唤起相关经历。
- 联想路径必须由个体真实记录的经历形成，不使用预置语义词典，也不把共现解释为因果。
- 联想激活需要有限跳数和逐跳衰减；每条路径都应能追溯到提供共现关系的经历。
- 联想回忆属于内部记忆活动，不能被误记为当前外界感知。

### 实现
- 在 `MemoryAccessibility` 增加 `retrieve_associative()`，从编码经历的线索共现派生关联图。
- 每条边保留提供共现关系的情节事件 ID；结果包含激活强度、路径、可及性和来源事件。
- 使用最大激活路径和有界 BFS 式扩散；每跳乘以实验衰减因子，最多允许 8 跳。
- 关联图不单独持久化，由已保存记忆痕迹派生，避免派生数据与原始经历不一致。

### 验证与限制
- 测试覆盖单线索唤起、两跳跨经历联想、无关经历隔离、逐跳衰减/跳数边界和序列化恢复。
- 关联是经验共现，不是因果、语义相似或事实证据；线索目前仍由实验输入提供。
- 目前只返回联想候选，不自动把回忆加入外界感知，不自动判定记忆真实性。
- 情绪/生理状态尚未自动参与编码；需要后续从可观测身体变化研究注意与记忆编码，不直接写入事故或重要性标签。

### 下一步
构造对照实验：相同初始线索下，比较普通经历与出现强烈身体状态变化的经历，观察编码后哪些细节更容易被保留/唤起；必须把“注意到什么”“编码了什么”“后来是否提取准确”分开测量，并避免将情绪强度等同于记忆准确性。


## 2026-12-14 — 原型80：注意选择进入记忆编码

### 研究问题
原型79可以在有限容量下选择注意信号，但注意到不等于形成记忆。需要建立注意与编码之间的明确边界，并确保未注意信息不会泄漏进个体记忆。

### 实现
- 新增 `nca/attentional_encoding.py`：`encode_attended_signals` 将注意结果接入既有 `MemoryAccessibility`。
- 只有 `AttentionResult.attended` 中的信号 ID 会成为记忆线索；未注意 ID 不进入记忆痕迹。
- 没有注意到任何信号时，不创建记忆痕迹。
- 编码强度保持为独立实验变量，不由注意优先级自动推导。
- 新增测试覆盖未注意信号隔离、零注意不编码、注意优先级与编码强度分离、非法输入拒绝。

### 验证
GitHub Actions Run 49134180434 在文档提交 `95b9c1103f6df31276dd61f4568059d140e77618` 上成功；实现提交 `9ee2118070cb715752ac8c5e38645a21562eef61` 与测试提交 `d72fe4ee55c9ebd4312cdccee1c3fb43e85e9847` 的对应 CI 也成功。

### 局限
- 编码强度仍由实验输入提供，尚未从身体状态或唤醒变化自动产生。
- 线索仍是不透明信号 ID；未实现原始视觉/声音特征抽取。
- 尚无延迟提取准确率评估器或错误回忆生成机制。
- 个体记忆账本与外部实验真值必须分离；评估器可以知道未注意刺激，个体不能访问。

### 下一步
构造延迟提取对照实验：评估器保留完整刺激真值，个体只保留已注意并编码的线索。随后用部分线索进行提取，分别测量正确提取、遗漏和错误回忆；不得将“可被唤起”当作“回忆准确”。


## 2026-12-14 — 原型81：延迟回忆准确性评估

### 研究问题
记忆线索成功唤起候选，不代表候选内容正确。需要在不向个体泄漏实验真值的前提下，分别测量正确回忆、遗漏和错误回忆。

### 实现
- 新增 `nca/recall_evaluation.py`，提供实验者侧 `ExperimentGroundTruth` 与 `evaluate_delayed_recall`。
- 真值保存完整刺激 ID、目标 ID 和呈现 tick；它不接入个体的 EpisodeLedger、MemoryAccessibility、注意或编码接口。
- 个体提交回忆候选后，评估器才对照真值：目标项目未报告为 OMISSION，目标项目被报告为 CORRECT，报告的非目标项目为 FALSE_RECALL。
- 明确未注意/未编码的真实目标若未被报告，只计遗漏；错误回忆必须是一个实际提交的非目标项目。
- 分开保留目标数、回忆数、正确数、遗漏数、错误回忆数，并计算目标回忆率与回忆精确率。

### 验证范围
新增六项测试覆盖三类结果、未注意项目分类、空回忆、延迟 tick、重复/非法项目、目标集合约束，以及实验真值不进入个体账本和记忆序列化。

### 局限
当前回忆候选仍由实验流程提交，尚未由记忆检索器自动形成；本原型评估错误报告，但不生成错误记忆。ID级结构化结果不代表真实人类记忆准确率。

### 下一步
把线索检索候选与个体最终报告分成两个阶段，验证部分线索下的候选竞争、延迟和重复提取；实验真值仍只在最终评估阶段可见。


## 2026-12-14 — 原型82：检索候选到个体回忆报告

### 研究问题与假设
原型81的评估器只负责实验者侧核对；个体需要先从自己的记忆候选形成报告。检索候选不应直接等同于最终报告。候选数量有限，报告内容必须能追溯到已编码经历，不能读取实验真值。

### 实现
- 新增 `nca/recall_report.py`：调用既有 `MemoryAccessibility.retrieve()`，按检索分数排序并以 candidate_limit 截断候选。
- 可配置 cue_strength，控制当前线索对可及性衰减的补偿；每个回忆项目由入选记忆痕迹中的已编码 cue 支持。
- 同一项目跨经历出现时采用最强单条支持，不将多个相关经历的分数直接相加，避免把重复共现误作独立确定性。
- 最终报告记录候选事件、候选分数、回忆项目及其来源事件；低于 minimum_item_score 的项目不输出。
- 报告形成不访问 ExperimentGroundTruth，不修改账本或记忆，也不触发回想强化副作用。

### 验证
- 新增六项测试，覆盖候选排序/容量、多个候选竞争、分数不累加、弱支持抑制、无关线索无输出、报告过程无状态副作用和非法参数。
- 首轮测试暴露两项测试假设错误：检索默认 cue_strength=1 会抵消可及性差异；测试误把支持分数当成 1.0。随后显式暴露 cue_strength，并用不同编码强度构造可区分候选；修正断言后通过。
- 中间 CI Runs 49136411290、49136415510、49136434014、49136462043、49136479346 失败；保留失败历史，不视为通过。
- 最新 CI Run 49136531178 在 main HEAD `8e4f9ea49667c8b3a3f7a32f6869399db18e289c` 成功。

### 局限
- 当前输出是信号 ID 级结构化报告，不是自然语言回忆或语义重建。
- 候选竞争是确定性排序与容量截断，不是神经竞争或完整意识模型。
- 只会报告编码痕迹中已有的项目，不会自动生成虚构内容；错误回忆生成尚未实现。
- 检索分数是启发式分数，不是正确概率或主观确信度。
- 关联经历的支持来源目前不做独立性推断；重复出现不会累加分数。

### 下一步
构造严格隔离的端到端延迟回忆实验：个体用部分线索形成 RecallReport，冻结报告后，实验者才用 ExperimentGroundTruth 调用评估器。分别操纵延迟、线索强度、候选容量和编码强度，测量正确回忆、遗漏及错误回忆。先验证正常检索与报告的行为，再单独研究错误回忆产生条件；不能把噪声注入当作真实记忆机制。

### 学习故事种子
一个孩子只看见桌上的红色圆物体，后来看见红色线索，脑中先出现几段相关经历。因为一次只能认真处理有限的内容，他最终说出自己记得的部分；没有想起来的部分不代表从未发生。旁观老师只有在孩子回答后，才拿出完整记录核对。


## 2026-12-14 — 原型83：端到端延迟回忆实验

### 研究目标
把有限注意、注意后编码、记忆可及性、候选检索、回忆报告和实验者侧评估接成一条可重复链路。实验真值必须留在实验者侧，不能提前进入个体账本或记忆。

### 实现
- 新增 `nca/delayed_recall_experiment.py`，提供实验者侧编排函数 `run_delayed_recall_trial`。
- 个体侧按 AttentionSelector 处理完整感官输入，但只有被注意的信号 ID 进入情节事件和记忆编码。
- 延迟后，个体只使用自己的 MemoryAccessibility 和给定线索形成 RecallReport。
- 报告形成后先冻结回忆项目，并保存个体账本/记忆 JSON 快照；之后才构建 ExperimentGroundTruth 并调用外部评估器。
- 实验参数包含注意容量、编码强度、记忆衰减率、延迟 tick、线索、线索强度、候选容量和报告阈值。
- 新增四项集成测试，验证完整链路、未注意目标的遗漏、延迟造成的不可及、真值字段隔离和目标集合合法性。

### 验证
- 代码提交 `cf405b95185d93b3b8a9a6b8c886f16842904356` 对应 CI Run 49194476501 成功。
- 测试提交 `c57eb9366cf1b04a88f2f2c280897db010406b7a` 对应 CI Run 49194479594 成功。
- 文档提交 `7837e36720bcac7b6d41702833d1fdcc1e59fde4` 对应 CI Run 49194483715 成功。

### 局限
- 编排函数本身属于实验者侧；当前是同一进程内的接口隔离，不是进程/权限级安全边界。
- 当前信号 ID 是结构化刺激，不是原始视觉/听觉解码。
- 实验是确定性单次经历；尚未包含多次经历、干扰项目、个体差异或随机试次。
- 报告只能复述已编码 cue，可产生遗漏但不能自然产生错误回忆。
- tick 与全部权重/阈值是实验参数，不代表真实生理常数。

### 下一步
先做受控参数对照：固定刺激集合和随机种子，逐项改变注意容量、编码强度、延迟与线索强度，输出逐试次结果及分母。随后加入多段相关经历和干扰项，观察候选竞争是否改变遗漏率。错误回忆机制单独建模，不以随机添加错误 ID 代替解释。


## 2026-12-14 — 原型84：受控参数对照实验

### 研究问题与实现
- 新增 `experiments/delayed_recall_sweep.py`：固定四个信号、固定部分线索和其余参数，分别对注意容量、编码强度、延迟和线索强度做单因素三水平对照，共 12 个确定性试次。
- 每个试次保存目标数、报告数、正确数、遗漏数、错误回忆数、目标回忆率、回忆精确率及实际报告项目。
- 新增 `tests/test_delayed_recall_sweep.py`，检查单因素控制、分母一致性和 12 个条件的预期程序输出。
- CI 新增受控回忆 sweep 命令；实测 JSON 保存于 `experiments/results/nca_84_delayed_recall_sweep.json`。

### 实测结果
- 注意容量 1/2/4 时，正确回忆分别为 1/4、2/4、4/4。
- 编码强度 0.25/0.5/0.8 时，正确回忆分别为 0/4、0/4、4/4。
- 延迟 0/10/50 tick 时，正确回忆分别为 4/4、4/4、0/4。
- 线索强度 0/0.5/1 时，正确回忆分别为 0/4、4/4、4/4。
- 12 个试次错误回忆均为 0；这与报告只能复述已编码 cue 的机制一致，不证明现实中不存在错误回忆。

### 首轮失败与修正
- 初次阈值设为 0.7，CI 测试发现所有条件均无法报告。原因是部分线索对四项目痕迹的 Jaccard 相似度仅为 0.25，导致最大候选分数也不可能达到 0.7。
- 将固定候选/项目阈值调整为 0.2，并新增逐条件输出断言；修正后的标准测试和完整 CI 通过。此前失败保留在 Actions 历史，不视为成功。

### 局限与下一步
- 每个条件只有一个确定性试次；没有重复抽样、个体差异或统计置信区间。
- 延迟 0/10 的结果存在阈值天花板；线索强度 0.5/1 也存在天花板。
- 编码强度 0.5 到 0.8 的跳变由当前阈值和相似度共同决定，不能解释为真实记忆的生理断点。
- 下一步优先增加多段相关经历和干扰项目，观察候选竞争与来源混淆是否造成遗漏；之后再做多试次和参数交互。不要先随机制造错误回忆。


## 2026-12-14 — 原型85：多段经历与回忆竞争

### 研究问题
同一部分线索可能同时匹配多个已编码经历。若有限候选容量允许多个经历进入同一回忆报告，非目标经历的细节是否会混入当前目标回忆？同时，同一项目跨经历出现时，来源链是否完整保留？

### 实现
- 新增 `nca/multi_episode_recall.py`：多段经历按时间顺序独立经过注意选择和记忆编码；随后由个体记忆按部分线索检索竞争候选。
- 目标经历 ID 只用于报告冻结后的实验者评估，不进入注意、编码、检索、回忆报告或个体状态快照。
- 修正 `nca/recall_report.py`：同一项目出现在多个已选经历中时，`source_event_ids` 保留所有实际来源；支持分数仍取最强单一来源，不累加重复经历造成虚假确定性。
- 新增 `experiments/multi_episode_recall_85.py` 复现实验和 `experiments/results/nca_85_multi_episode_recall.json` 结果文件。
- 新增 `tests/test_multi_episode_recall.py`，并扩展回忆报告来源链测试；CI 执行完整实验和相关测试。
- 设计文档：`docs/MULTI_EPISODE_RECALL_85.zh-CN.md`。

### 实验结果
- 三段经历：episode-a 与 episode-b 共享 place:park，episode-c 使用 place:station；所有经历中的三个信号均被注意并编码，以隔离检索竞争变量。
- 候选容量1：只检索 episode-a，正确3项、错误回忆0项、遗漏0项，精确率100%。
- 候选容量2：检索 episode-a 和 episode-b，正确3项、错误回忆2项、遗漏0项，精确率60%。两个非目标细节来自 episode-b，均不是凭空生成，而是另一段真实编码经历的内容。
- place:park 的来源事件完整保留为 episode-a 和 episode-b；分数仍为最强单项分数，不累加。
- episode-c 因线索不匹配未进入候选集。
- 机器可读结果保存于 `experiments/results/nca_85_multi_episode_recall.json`。

### 失败与修正
- 首轮 CI 发现来源链测试仍期待只保留最高分来源；该断言与本轮“完整来源追踪”目标冲突，已更新为保留所有被选中且包含该项目的来源。
- 下一轮 CI 发现测试错误地把 episode ID 本身当作实验真值泄漏；事件 ID 是个体记忆的正常来源标识，真正必须隐藏的是 target designation。修正测试后，区分“来源事件身份可见”和“目标角色不可见”。
- 两项修正后的完整 CI Run 2226 成功；新增可复现实验和结果归档后 Run 2227 成功。早期失败历史保留，不标记为成功。

### 局限
- 这是确定性机制验证，不是人类受试者实验。
- 错误回忆是相对于实验者指定的目标经历而言：混入的细节确实来自另一段经历。它不是从未经历过的虚构内容。
- 尚未模拟自然语言重建、事件时间来源归属、细节绑定错误、情绪影响或随机个体差异。
- 候选排序是当前启发式分数与确定性截断，不是主观确信度或概率。

### 下一步
研究来源归属与细节绑定：多个经历共享对象/地点线索，但细节在时间、对象或关系上不同。个体回忆某个细节时，能否把它归属到正确经历？先让报告显式输出“内容—来源—上下文”绑定，再测试竞争和冲突；不要把跨经历混合与完全虚构混为一谈。


## 2026-12-14 — 原型86：回忆来源归属与上下文绑定

### 研究问题
多段经历共享对象线索时，回忆项目能否保留其来源经历和该经历自己的上下文？当同一细节确实出现在多段经历中，系统是否保留来源不确定性，而不是强行选择一个来源？

### 实现
- `EpisodeExperience.context_signal_ids` 为每段经历提供结构化上下文信号；上下文 ID 必须属于该段经历的信号集合。
- 上下文只有通过有限注意选择后才进入个体账本；未注意到的上下文不补写。
- 新增 `RecallSourceBinding`，将回忆项目绑定到来源事件及其来源局部上下文。
- `RecallEvidence.attribution_status` 仅在唯一来源时为 `UNIQUE`；多来源时为 `AMBIGUOUS`，同时保留每个来源各自的上下文。
- 目标经历身份仍只在报告冻结后用于外部评估；个体状态中保存的是正常经历来源，不保存目标角色。
- 新增5项来源/上下文测试、可复现实验脚本和逐项目 JSON 结果；CI 纳入标准测试、回归测试与实验运行。

### 实测结果
- episode-a 的蓝色细节唯一绑定厨房/早晨；episode-b 的红色细节唯一绑定办公室/傍晚。
- 两段经历共有的划痕细节及杯子对象都保留双来源，归属状态为 AMBIGUOUS；两段上下文没有被合并。
- 目标经历5项全部被回忆，遗漏0；报告混入另一经历的3项真实内容，按目标经历评估为错误回忆3项。这些不是凭空生成。
- 结果文件：`experiments/results/nca_86_recall_source_attribution.json`。

### CI 与边界
- 最终 main HEAD `90d12eef89ec9c2301a7f66f9c2b707225064ccc` 的 CI Run #2239 成功，完整标准测试、原有认知评估及新增来源归属测试/实验步骤全部通过。
- 早期代码、测试、脚本、文档提交对应的 CI Run #2233–#2238 均成功；最终包含新增 CI 命令的 Run #2239 成功。没有把未执行新增步骤的早期成功运行冒充最终验证。
- 这是结构化机制验证，不是人类实验。上下文仍由实验输入提供，不代表系统已从连续感官流中自动理解场景。

### 下一步
在保留来源不确定性的基础上，研究相似事件中的细节错配：对象相同但属性随经历改变时，能否发生“内容记得、来源却绑定错误”？分别度量唯一正确归属、来源不确定、错误归属和目标相关的内容混入；不把它们统称为虚构记忆。


## 2026-12-14 — 原型87：相似经历中的细节来源错配

### 研究问题
同一对象出现在两段经历中、属性不同。当上下文线索激活竞争经历时，内容是否可以保持正确，但主观来源归属发生错配？必须将真实来源、当前归属、不确定和未经历过的虚构内容分开。

### 实现
- 新增 `nca/source_attribution.py`，把来源归属从内容检索/真实来源链中分离。
- `RecallReport.candidate_contexts` 保存所有已激活候选经历的上下文；归属机制可选择一个并未提供该细节、但被共同线索激活的竞争经历。
- 每个 `SourceAttribution` 同时保存 `actual_source_event_ids` 与 `attributed_source_event_ids`，状态区分 ATTRIBUTED、AMBIGUOUS、UNRESOLVED。
- 来源归属基于当前上下文线索与候选上下文的 Jaccard 相似度，不读取实验者目标身份，不修改回忆内容和真实来源链。
- 新增6项测试、可复现实验 `experiments/source_misbinding_87.py`、结果 `experiments/results/nca_87_source_misbinding.json` 和 CI 步骤。

### 实测
- 两段经历都包含杯子：episode-a 蓝色/厨房/早晨，episode-b 红色/办公室/傍晚。
- 控制试验给红色细节错误的厨房上下文线索，因此归属 episode-a；真实来源仍是 episode-b。
- 傍晚时间也被错误归属 episode-a；真实来源仍是 episode-b。
- 杯子对象真实来源有两个，当前线索无法区分，状态保留 AMBIGUOUS。
- 来源归属7项：正确4、错配2、不确定/未解决1。
- 内容层：目标4项全部回忆，遗漏0；另有3项来自竞争经历的真实内容。没有任何从未呈现的虚构信号。

### 失败与修正
- 首轮测试发现归属机制只在细节的真实来源集合内比较上下文，导致其不可能选择错误竞争经历；这使模型无法表达来源错配。
- 修正为比较所有已激活候选经历上下文，并单独保存真实来源链；因此可以观察到归属错配，而不篡改历史证据。
- 首轮失败 Run #2245–#2248 保留；修正后完整 CI Run #2249 成功，所有602项标准测试及全部实验步骤通过。

### 局限
- 当前上下文线索是实验脚本直接输入，误导性线索是受控操作；这不是自主生成的错误记忆。
- 相似度只是启发式值，不代表主观确信或生理量。
- 内容层的3项额外回忆来自另一段真实经历，不是虚构内容。

### 下一步
原型88：让当前上下文线索由个体当下感知状态和被激活的记忆线索形成，而不是实验者逐项指定；测试真实来源链能否在来源归属正确、不确定和错配时始终保留。


## 2026-12-14 — 原型88：由当下感知形成来源归属上下文

### 研究问题
原型87的误导上下文由实验脚本直接注入。本轮检验能否让上下文来自个体当下实际注意到的感官信号，而不是由实验者直接指定来源线索。

### 实现
- 新增 `nca/context_formation.py`：`derive_current_context_cues` 从每个回忆项目对应的当前 `AttentionResult` 中提取已注意到的感官信号，生成来源归属所需的当前上下文。
- 当前待归属项目自身从其上下文帧中排除，避免项目内容反过来成为证明自身来源的循环线索。
- 注意筛选沿用有限容量 `AttentionSelector`；未被注意的信号不会进入当前上下文。
- 新增6项测试、可复现实验 `experiments/current_context_formation_88.py`、协议 `docs/CURRENT_CONTEXT_FORMATION_88.zh-CN.md`，并加入 CI。

### 试验设计
- 两段经历：episode-a 为杯子/蓝色/厨房；episode-b 为杯子/红色/办公室。
- 当前注意到厨房时，蓝色细节可归属 episode-a。
- 回忆红色细节时当前注意到厨房，会把真实来自 episode-b 的红色细节主观归属到 episode-a；真实来源链不变。
- 当前同时注意到厨房与办公室时，共同杯子对象保持来源不确定。
- 三种当前上下文均由感官帧经过注意结果派生，不再向来源归属函数手工传入上下文 cue。

### 局限
- 当前是离散信号帧到上下文 cue 的最小连接，不是连续视觉流或语义场景理解。
- 每个回忆项目使用独立当前注意帧以隔离机制；尚未建模连续共享的当前感知状态。
- 尚未让记忆联想参与当前上下文形成。这样做是刻意的：不能直接读取真实来源绑定来给归属答案，否则会发生来源真值泄漏。
- 相似度和注意参数仍是实验启发式，不是生理常数或置信概率。

### 下一步
原型89：研究不读取真实来源绑定的前提下，能否从当前感知与独立的联想记忆痕迹形成上下文；必须防止待归属项目通过自身来源上下文自我确认，并继续区分当前感知、记忆唤起与推断。


## 2026-12-14 — 原型89：当前感知与独立联想记忆共同形成上下文

### 研究问题
检验当前感知线索能否沿已有经历共现关系唤起其他记忆，并将独立记忆中的线索纳入回忆来源判断上下文，同时避免直接读取本轮回忆候选的真实来源信息。

### 实现
- 新增 `nca/context_memory_association.py`：`derive_context_from_perception_and_memory` 从当前注意帧提取感知线索，并调用现有 `MemoryAccessibility.retrieve_associative` 进行联想扩散。
- 结果分开保存 `perceptual_cues`、`associative_memory_cues`、`associative_memory_event_ids`；仅在来源归属前通过 `combined_cues` 合并。
- 排除本轮 RecallReport 候选经历、关联路径经过这些候选经历的记忆，以及包含本轮已回忆项目的记忆痕迹，防止来源循环证明。
- 新增7项测试、可复现实验和中文协议；CI 增加专门测试及实验步骤。

### 实验
- 回忆候选：episode-a（杯子/蓝色/厨房）与 episode-b（杯子/红色/办公室）。
- 独立环境记忆：ambient-kitchen（木纹/厨房/窗边光线）和 ambient-office（金属/办公室/荧光灯）。
- 当前木纹感知可唤起厨房记忆；当前金属感知可唤起办公室记忆；两种线索同时出现时两个记忆都参与，来源归属保留歧义。
- 独立记忆偏向可以使红色细节被主观归属到厨房经历，但真实来源仍保持 episode-b。

### 局限
- 独立环境记忆仍是实验者构造的结构化输入；未实现真实连续感知的自主编码。
- 共现联想不代表因果、语义相似或真理；扩散跳数和阈值是实验参数。
- 当前采用保守排除策略隔离目标来源；现实记忆系统可能会使用相关来源经历，但必须另行区分“来源证据”与“关联线索”。
- 该实验不代表自然语言理解或人类级场景识别。

### 下一步
原型90：不再手工指定“厨房环境记忆/办公室环境记忆”这类语义化标签，研究如何从实际连续感官帧的共同出现和时间邻近中形成可联想的记忆痕迹；同时测量时间间隔、重复次数、注意门控对联想强度的影响，并继续保留来源依赖关系。


### 原型89首轮失败与修正记录
- 首轮 CI Runs #2262–#2264 中，4项测试失败。原因不是联想图无法激活，而是排除规则过宽：把所有本轮已回忆信号都视为禁止 cue，连独立环境记忆中可合法共享的地点线索也被过滤。
- 已修正为只排除当前正在归属的项目本身；仍然排除本轮回忆候选事件及联想路径中经过这些候选事件的记忆。保留首轮失败，不删除或改写失败历史。
- 修正后需要以最终 main HEAD 的 CI 结果作为完成依据。

- 第二轮 CI Run #2268 仍有4项失败：候选记忆已激活，但 cue 收集阶段继续过滤所有已回忆信号，误删独立记忆共享的地点上下文。已再次收窄为仅排除当前待归属 signal_id；共享地点线索保留。Run #2268 保留。

- 在 Run #2275 成功后，实验脚本补充了显式的“当前感知与独立记忆不匹配”场景：木纹联想可将真实来自 episode-b 的红色细节错配到 episode-a；真实来源保持不变。该实验扩展和文档更新提交后需再次验证最终 HEAD。


## 2026-12-14 — 原型90：从注意到的感官共现形成联想

### 研究问题
不再由实验者直接写入语义化场景关系，检验有限注意筛选后的感官信号，能否仅凭同帧共现与跨帧时间邻近形成可审计的联想。

### 实现
- 新增 \`nca/sensory_association.py\`：\`SensoryAssociationBuilder\` 接收按 tick 排序的感官帧，只读取每帧的 \`AttentionResult.attended\`。
- 同帧信号形成同步共现证据；不同帧的信号在时间窗口内形成时间邻近证据，权重随 tick 距离指数衰减。
- 重复共现提高有界关联强度；每条关联分别记录同步次数、时间邻近次数、加权时间证据和来源帧 ID。
- 未被注意的信号不会形成关联；不把关联解释成因果、语义相似或事实。
- 新增7项测试、控制实验和中文协议，并将测试与实验加入 CI。

### 验证设计
- 对照同帧共现与相邻帧共现，验证时间邻近证据较弱。
- 对照一次与重复共现，验证重复增强。
- 验证未注意信号和超出时间窗口的信号不形成关联。
- 验证来源帧可追溯，并防止同一跨帧无序信号对被重复计数。

### 局限
- 输入仍是结构化感官信号 ID，不是原始视觉、听觉或内感受特征。
- 当前仅形成成对关联，尚无更高阶组合、联想竞争或主动预测。
- tick、时间窗口、时间尺度、重复增益均为实验参数，不是生理常数。
- 尚未建模联想边随时间减弱；未重复不能直接等同于遗忘。

### 下一步
原型91：把这些感官关联接入可检索的记忆痕迹，验证当前感知能否通过自主形成的关联唤起过去的其他感官片段；必须保留来源帧和来源事件依赖，且不把联想唤起当作当前感知或事实。


### 原型90首轮 CI 失败与修正记录
- Runs #2283–#2288 的标准测试失败：新增测试夹具把 \`AttendedSignal\` 按5个位置参数构造，但其实际构造函数只接受4个字段。修正测试夹具后，标准测试通过。
- Run #2289 的实验步骤仍失败：实验脚本存在相同的构造参数错误。修正实验夹具后，最终源码 HEAD 的 Run #2290 全部成功。
- 以上失败均保留；不把修复前的失败运行计作成功验证。


## 2026-12-14 — 原型91：当前感知触发关联记忆检索

### 研究问题
把原型90由注意到的感官共现形成的关联边接入既有记忆层，检验当前感知能否唤起过去的其他感官片段，同时严格区分当前感知、联想线索和记忆候选。

### 实现
- 新增 `nca/sensory_associative_recall.py`：以当前 `AttentionResult.attended` 为扩散起点，沿原型90的感官关联边传播激活。
- 每跳激活乘以关联强度与传播系数；最大跳数和最低激活阈值限制传播范围。
- 当前感知信号、关联激活信号、记忆候选分开输出。
- 每个记忆候选保留直接匹配的当前感知线索、通过关联匹配的线索，以及关联边来源帧 ID；记忆事件 ID 保留在候选本身。
- 复用 `MemoryAccessibility.retrieve`，不新建第二套记忆系统，也不自动把检索候选写成事实。
- 新增7项测试、可复现实验、中文协议及 CI 步骤。

### 验证设计
- 当前触觉线索经关联唤起过去颜色/声音记忆。
- 同一候选同时命中直接感知与关联线索时，两个通道分别记录。
- 未注意信号不能成为扩散起点。
- 弱关联、最低激活阈值和跳数上限控制唤起。
- 多跳唤起保留来源帧链。

### 局限
- 当前仍使用结构化信号 ID 和受控关联边，不含原始感官特征提取。
- 检索输出是记忆候选，不代表当前场景事实，也不证明记忆内容真实。
- 多路径竞争、抑制和误唤起概率尚未实现；传播参数为实验控制，不是生理常数。

### 下一步
原型92：研究多个同时激活的记忆候选如何竞争、抑制或共同保留；检查强度接近时能否维持歧义，强度差异明显时是否出现偏向，并确保检索优势不覆盖来源事实。


## 2026-12-14 — 原型92：多个记忆候选的竞争与歧义保留

### 研究问题
同一当前感知可能唤起多段经历。候选激活不同，是否应该总选最高分？本轮建立可审计的竞争描述，保留强弱差异、近似平局、显式支持/冲突关系与未解决关系。

### 实现
- 新增 `nca/sensory_recall_competition.py`：消费原型91结果，不访问隐藏世界状态或修改记忆账本。
- 候选按检索分数排序，输出相对分数、排名和来源帧；所有达到最低分阈值的候选均保留。
- 分差达到实验阈值时为 DOMINANT；接近时默认为 AMBIGUOUS；只有明确声明支持关系时才为 CO_ACTIVATED；明确冲突保留证据且不强制选边。
- 支持/冲突关系由实验输入明确提供并携带证据 ID；未声明的候选对标记关系未解决，不从 cue 相似度推断语义矛盾。
- 新增9项测试、可复现实验与中文协议。

### 局限
- 分数是检索启发式值，不是心理确信概率或记忆真实性。
- 支持/冲突尚非自动语义理解；本轮不实现神经抑制、候选删除或虚构记忆生成。
- 所有参数均为实验控制，不是生理常数。

### 首轮验证
- 代码、测试、实验和协议已提交 main；CI 接入与最终 HEAD 验证待完成。
- 若 CI 发现失败，追加记录，不覆盖本条或历史失败。

### 下一步
原型93研究重复提取、近期经验与当前身体状态对多个记忆候选激活的影响，明确区分可及性变化与记忆内容/来源改变。


### 最终验证补记
- 最终 main HEAD `5230f7104ae30ae4f73617df82c52868cb4ea7b4` 的 GitHub Actions Run #2306（`49212538662`）成功；标准测试、全部既有实验以及原型92新增测试和实验步骤均成功。
- 原型92的单文件提交阶段 Run #2300–#2303 也均成功；最终以包含 CI 工作流接入的 Run #2306 为准。


## 2026-12-14 — 原型93：反复回忆与记忆可及性

### 研究问题
验证实际回忆是否提高后续记忆可及性，同时保持原始经历内容、编码线索和来源不变。单独隔离回忆次数，不混入近期新经历与身体状态。

### 实现与实验
- 复用 `MemoryAccessibility` 既有机制，不另建记忆系统。
- 明确区分候选搜索 `retrieve` 与实际回忆 `recall`：前者不改变回忆次数；后者追加有来源父事件的 MEMORY_RETRIEVAL 事件并增加 retrieval_count。
- 固定同一经历、编码参数和 tick 50 评估时刻，比较不回忆、tick 40 回忆一次、tick 20/30/40 回忆三次。
- 新增8项测试、受控实验、中文协议和 CI 步骤。检查可及性、来源事件、原始 payload、编码参数与痕迹数量。

### 解释边界
- 回忆强化是当前模型公式行为，不是人类神经生理定律。
- 当前 retrieval_count 未区分回忆成功程度、注意投入、间隔与难度。
- 可及性提高不代表记忆更准确或主观确信度提高；本轮不生成内容重构或错误记忆。
- 衰减率和回忆增益是实验参数。

### 下一步
原型94单独研究近期新经历对旧记忆检索竞争的影响；身体状态再作为独立变量引入，避免混淆。


### 原型93首轮测试失败与修正
- 首轮标准测试发现错误断言：测试要求 tick 10、20、30 的可及性数值跨时间单调上升，但模型同时存在时间衰减，后续时刻即使增加一次回忆，数值也可能低于较早时刻。
- 这不是机制异常，而是测试混淆了“时间造成的衰减”和“同一时刻回忆造成的增益”。修正为每个回忆时刻分别比较回忆前后同 tick 的可及性，并继续验证最终同一评估时刻的条件对照。
- 失败记录：Run #2310（实验文件提交阶段）与 #2311（协议提交阶段）均在标准测试阶段失败；修正后的验证待完成。失败记录保留。


### 原型93最终实验结果与 CI 验证
- 同一 tick 50 的可及性：不回忆 0.073876；回忆一次 0.241754；回忆三次 0.491733。
- 一次回忆与三次回忆的最后回忆时刻均为 tick 40，三次回忆条件在更早时刻增加了两次实际回忆。
- 三个条件的原始经历 payload、cue_signature、encoding_tick、encoding_strength 均保持不变；痕迹数量均为1；回忆事件分别为0、1、3，且每个回忆事件的父事件均指向原始经历。
- 修正后的测试提交 Run #2315 成功；包含测试、实验、协议与 CI 的最终验证 HEAD `974e8af89df533fe2f0c13f1142198bba2279492` 的 Run #2317 成功（646项标准测试及全部实验步骤通过）。


## 2026-12-14 — 原型94：近期经历对旧记忆检索竞争的影响

### 研究问题
较新的经历是否会在共享线索下更容易进入回忆候选？旧经历是否会被覆盖，还是只是在有限候选容量下暂时落选？

### 机制核查与实现
- 检查现有 `MemoryAccessibility.retrieve`，确认系统没有独立的近期奖励参数；时间优势来自 `accessibility` 的年龄衰减，以及候选排序的 accessibility 次级键。
- 检索分数公式为 cue similarity × (accessibility + cue_strength × (1 - accessibility))。当 cue_strength=1 时，分数本身不体现可及性差异，但排序次级键仍偏向可及性更高的近期记忆。
- 新增 `tests/test_recent_memory_competition_94.py`、`experiments/recent_memory_competition_94.py` 和 `docs/RECENT_MEMORY_COMPETITION_94.zh-CN.md`；未增加重复的生产记忆机制。
- 固定旧经历 tick 0、新经历 tick 40、共同评估 tick 50、相同 cue 和 encoding_strength=0.9，关闭 rehearsal 以隔离年龄效应。
- 测试覆盖近期候选领先、候选容量造成的暂时遗漏、旧经历仍保留、cue_strength=1 的分数抵消与次级排序、关闭衰减后的年龄效应消失，以及原始内容/来源不变。

### 实测结果与验证
- 正常衰减（decay_rate=0.04，tick 50）：旧经历可及性/分数 0.121802；新经历 0.603288；新经历排名第一。
- cue_strength=1：两条检索分数均为 1.0，但排序仍因 accessibility 次级键将新经历排前。
- 关闭衰减（decay_rate=0）：两条可及性均为 0.9，年龄优势消失；本次稳定排序由 event_id 决定。
- 候选容量1只返回新经历；容量2同时返回新旧经历。旧经历 payload、记忆痕迹和账本事件数未被覆盖。
- 新增7项回归测试全部通过；原型94实验步骤通过。
- GitHub Actions Run #2325（ID 49214207463）在提交 `30a9835277b9dc6f887d63fe3c9919612252cebd` 上成功；完整工作流成功。

### 当前预期解释边界
- 近期记忆排前不等于旧记忆被破坏；候选容量为1时，旧经历只是没有出现在本轮 shortlist。
- 排序靠前不代表更真实、更准确或更重要。
- 这是对当前确定性公式的验证，不是人类生理定律；没有引入主动抑制、重巩固或内容重构。

### 下一步
原型95研究部分重叠线索下，记忆年龄与线索匹配度如何共同决定排序，并检查排序翻转条件。


## 2026-12-14 — 原型95：线索匹配度与记忆新近性的竞争

### 研究问题
当前感官线索只与多段经历部分重叠时，较新的经历是否仍然优先？更高的线索匹配度能否抵消近期优势？两因素是否能产生可解释的排序翻转？

### 实现
- 复用 `MemoryAccessibility.retrieve`，没有新增重复的记忆检索机制。
- 新增 `tests/test_cue_match_vs_recency_95.py`、`experiments/cue_match_vs_recency_95.py`、`docs/CUE_MATCH_VS_RECENCY_95.zh-CN.md`。
- 固定当前线索 rain/roof/indoor，旧经历 tick 0 编码且匹配度0.75，新经历 tick 40 编码且匹配度0.25；两者编码强度0.9，评估 tick 50。
- 比较 cue_strength 0、0.1、0.2、0.5、1.0，并增加新经历高匹配、旧经历低匹配的反向条件。
- 将 cue similarity、accessibility、retrieval score 分开记录；检索过程不修改账本或记忆痕迹。
- CI 加入独立测试与实验步骤。

### 实测结果与验证
- cue_strength=0：新经历虽然只有0.25匹配度，但可及性0.603288，使分数0.150822，高于旧经历0.75匹配度、可及性0.121802对应的0.091352；新经历领先。
- cue_strength=0.1：新经历仍领先；cue_strength=0.2：旧经历分数0.223081，新经历0.170658，排序翻转。0.5和1.0条件也由旧经历领先。
- 反向条件中，新经历同时拥有较高匹配度0.75和较高可及性0.603288，明显领先旧经历。
- 新增7项回归测试全部通过；实验输出同时保留 cue_similarity、accessibility 和 retrieval_score。
- 最终 main HEAD `072594cdc2d3bd0e52c0c334db80d920cc6fda8d` 的 GitHub Actions Run #2333（ID 49218117248）成功；完整工作流标准测试660项及新增原型测试、实验步骤通过。

### 解释边界
- 当前匹配度是结构化 cue 的 Jaccard 重叠，不是语义理解。
- cue_strength 是当前检索公式的实验权重，不是生理常数，也不等同于注意力。
- 检索排名不是事实判断，不证明回忆内容真实。
- 本轮不引入情绪、身体状态、主动抑制、重巩固或内容重构。

### 下一步
原型96研究同一当前线索经由不同联想路径激活记忆时，路径来源与线索匹配如何共同影响候选；防止多个相关路径被误算成多份独立证据。


## 2026-12-14 — NCA 认知架构一致性审计

### 审计问题
原型93—95连续研究记忆检索排序，是否已经偏离 NCA 的认知研究目标？整个仓库是否形成从身体感受、注意、经历编码到记忆与行动的真实数据流？

### 审计范围
审查 main 基线 `193266be67fc616ab6804c1b41940dd9fd0c03a6` 的代码树、身体/感官模块、注意与编码、情景账本、记忆检索/关联、来源归属、CI 和交接文档。基线 Run #2335 成功；该结果只说明当前自动化测试和实验通过，不证明系统已经形成认知闭环。

### 结论
NCA 总体研究方向没有偏离，但多个局部机制的数量增长快于跨模块集成。当前应暂停原型96和新的记忆排序扩展，先建立实际数据流并打通最小端到端路径。

### 主要发现
- 仓库并非只有记忆检索：已有简化具身世界、机械与温度感受、身体信号整合、注意、情景记忆、来源判断和行动学习原型。
- 身体信号桥接、注意选择、注意编码和情景账本分别存在，但没有统一自动编排入口；编码目前只记录 attended signal ID，encoding_strength 仍由实验者输入。
- 原型78从记忆痕迹共现构造关联；原型90/91从注意到的感官帧构造关联。两者来源不同，不应粗暴合并，但职责与使用边界尚未统一。
- 原型91计算关联 activation 后，将线索合并交给普通 retrieve；激活强度没有直接进入最终候选评分，需要后续验证。
- 当前检索没有把身体/情绪状态作为已实现输入；原型93—95只是检验现有公式的程序行为。
- CURRENT_STATE.md 存在大量历史快照，顶部状态曾落后于实际 main HEAD；本轮在文件顶部增加单一审计交接摘要，保留历史内容。

### 决策
暂缓原型96。先绘制实际调用图，定义感官帧与来源契约，打通一个机械触觉场景的物理接触→受体响应→身体信号→注意→经历事件→记忆痕迹→延迟检索链路。端到端验证前，不宣称形成完整认知个体。

### 本轮变更
仅增加 `docs/COGNITIVE_ARCHITECTURE_AUDIT_96.zh-CN.md` 并更新交接/开发记录；未修改运行时代码、模型参数或既有测试。

### 下一步
从代码实际调用关系出发绘制数据流图，列出每个转换的输入、输出、来源 ID、调用方和未连接环节；之后再制定最小集成实现。
