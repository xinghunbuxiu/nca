# 测试目录说明

## 目录原则

- `tests/cognition/`：当前学习模型、理解模型及共享认知记忆的主线回归。
- `tests/` 根目录：历史研究阶段的测试，暂不整体搬迁。历史实验保留原路径，避免无意义改名破坏导入、实验记录和 CI。
- `experiments/`：可重复运行的研究实验/评估入口，不等同于单元测试。
- `docs/`：研究假设、方法、实验结果和阶段记录。

目前先按能力建立索引。只有在确认模块归属、依赖关系、CI 调用和文档链接后，才逐组迁移历史测试。

## A. 当前学习与理解主线

| 测试文件 | 测试什么 |
|---|---|
| `cognition/test_learning_understanding_flow.py` | 端到端：共享记忆、线索召回、多跳推导、来源撤回/恢复/更正、依赖推理重评估、替代证明路径、历史不可变及序列化恢复 |
| `test_learning_understanding.py` | 学习/理解系统：输入保留、解析、来源独立性、重复输入、证据冲突、直接/推导/未知回答、个体隔离、知识修订、事件链完整性 |
| `test_memory_accessibility.py` | 记忆编码与可访问性：cue 关联、召回、激活变化、恢复与非法状态；新增重复成功回忆的边际强化递减控制测试。多候选排序、容量截断、近因性与 cue-match 权衡已由 prototype 92–95 覆盖，不在此重复实现 |
| `test_episode_memory.py` | EpisodeLedger：事件追加、父事件引用、来源链、序列化、恢复及非法事件拒绝 |
| `test_experience_memory.py` | 早期经历记忆模型：经历存储、关联与回忆行为 |
| `test_learning.py` | 早期学习器：样本输入、学习更新和学习行为回归 |
| `test_facts.py` | Fact/FactMemory：事实结构、规范化、存储与查询 |
| `test_inference.py` | 规则推理：事实匹配、直接回答、组合推导、冲突和未知状态 |
| `test_evidence_assessment.py` | 证据聚合：来源依赖、支持/反驳、证据不足与冲突状态 |
| `test_evidence_adversarial_evaluation.py` | 对抗证据评估：来源误导、相关性/独立性边界及保守判断 |
| `test_proposition_grounding.py` | 命题文本到结构化命题的解析边界 |
| `test_symbol_grounding.py` | 符号落地与符号/命题表示约束 |
| `test_referential_interpretation.py` | 指称解释与指称关系解析 |
| `test_revision.py` | 早期增量规则修订原型；不等同于当前 FactMemory 的知识修订链 |

## B. 语言、中文语料与交互解释

| 测试文件 | 测试什么 |
|---|---|
| `test_chinese_corpus.py` | 中文事实语料解析评估 |
| `test_chinese_intent.py` | 中文表达意图分类/门控评估 |
| `test_intent.py` | 早期意图识别与门控规则 |
| `test_clarification.py` | 信息不足或表达不明确时的澄清行为 |
| `test_segmentation09_adjudication_policy.py` | SEGMENTATION 研究中的裁决策略和证据判定规则 |

## C. 记忆检索、来源归属与上下文形成（历史研究线）

| 测试文件 | 测试什么 |
|---|---|
| `test_multi_episode_recall.py` | 多经历条件下的记忆召回 |
| `test_recall_evaluation.py` | 召回效果评估指标与结果 |
| `test_recall_report.py` | 召回过程报告与可解释输出 |
| `test_recall_source_attribution.py` | 召回结果的来源归属 |
| `test_source_attribution_87.py` | 来源归属错误与来源绑定回归 |
| `test_context_formation_88.py` | 当前上下文的形成 |
| `test_context_memory_association_89.py` | 感知/上下文与关联记忆的连接 |
| `test_sensory_association_90.py` | 感觉输入触发关联 |
| `test_sensory_associative_recall_91.py` | 感觉触发的联想回忆 |
| `test_sensory_recall_competition_92.py` | 多个记忆候选之间的召回竞争 |
| `test_retrieval_dynamics_93.py` | 检索激活随过程变化的动力学 |
| `test_recent_memory_competition_94.py` | 近期记忆对召回竞争的影响 |
| `test_cue_match_vs_recency_95.py` | 线索匹配与时间近因性的比较 |\n| `test_retrieval_success_gate_96.py` | 区分候选激活与成功回忆：阈值控制、失败尝试不强化、成功回忆事件与可及性变化 |
| `test_partial_cue_reinstatement_97.py` | 同一线索部分唤起多段经历时，片段归属、未恢复内容、独立成功回忆及来源不混合 |
| `test_recall_content_origin_98.py` | 区分直接回忆、推理补充与既有预期；检查来源误归属不会覆盖真实来源、推理继承前提来源 |
| `test_sensory_signal_bridge.py` | 感觉信号到后续认知处理的桥接 |
| `test_temporal_expectation.py` | 时间预期与预期事件状态 |
| `test_temporal_signal_association.py` | 时间信号的关联处理 |


| `test_recall_provenance_audit_99.py` | Prototype 99：将直接回忆、推理记录和预期内容绑定到 RecallReport / EpisodeLedger；拒绝伪造来源、错误交集/并集、内容错配、缺失推理事件及错误预期事件 |


| `test_recall_snapshot_history_100.py` | Prototype 100：新经历改变未来检索候选时，验证旧回忆快照不可变、每次检索独立记录来源闭包及 JSON 恢复 |
| `test_recall_rehearsal_effect_101.py` | Prototype 101：重复成功回忆对后续可及性与召回结果的影响、原始经历/历史快照不变、来源不增加及 JSON 状态恢复 |
| `test_rehearsal_competition_bias_102.py` | Prototype 102：只重复回忆竞争经历之一时，共同线索下的候选排序变化、另一经历不被强化、细节来源隔离及快照不可变 |
| `test_recall_learning_boundary_103.py` | Prototype 103：竞争经历重复回忆后，新显式输入是否独立进入学习模型、回忆事件是否污染新知识内容与来源链 |\n| `test_temporal_proposition_boundary_104.py` | Prototype 104：区分模型步长与命题有效时间，审计同一对象跨时点状态变化是否被功能关系查询压成冲突 |
| `test_lexical_entity_identity_boundary_105.py` | Prototype 105：审计感知概念、符号指称与语言事实之间是否能区分同类不同个体，检查主语字符串是否造成错误冲突 |\n| `test_reference_proposition_pipeline_boundary_106.py` | Prototype 106：审计已有事件级指称解析是否真正连接语言解析/知识候选管线，检查 Fact 主语和事件来源链是否保留指称引用 |
| `test_reference_annotation_event_boundary_107.py` | Prototype 107：验证独立指称注释事件连接解析与指称父链，但不修改 Fact、不生成新的证据来源根或改变命题真值 |
| `test_reference_reassessment_lifecycle_108.py` | Prototype 108：验证指称重评的追加式生命周期、多次状态变化、原始观察不可回写，以及事件序号与认知时间的边界 |
| `test_historical_knowledge_snapshot_109.py` | Prototype 109：验证来源 ACTIVE/WITHDRAWN/ACTIVE 历史前缀重放、证据状态恢复，以及认知时间与未来状态隔离 |
| `test_historical_knowledge_availability_110.py` | Prototype 110：验证后续新知识不污染早期知识视图，后续反向证据不改写早期命题修订状态 |
| `test_historical_understanding_query_111.py` | Prototype 111：验证历史理解查询只检索历史前缀知识，后续冲突不污染历史回答，查询事件不写回未来账本 |
| `test_historical_ledger_replay_fidelity_112.py` | Prototype 112：验证规范 JSON 前缀重放保留事件字段、来源闭包、历史来源状态与认知步数，检查序列化往返和非法前缀边界 |
| `test_cognitive_tick_prefix_mapping_113.py` | Prototype 113：验证同一认知 tick 可对应多个不同账本前缀，知识状态可在 tick 内变化，并区分派生时间坐标与事件显式元数据 |
| `test_historical_state_cutoff_semantics_114.py` | Prototype 114：验证 AT_EVENT、AT_TICK_START、AT_TICK_END 的包含边界，以及未封闭 tick 末状态不可判定 |

## D. 注意、感知与信号处理（历史研究线）

| 测试文件 | 测试什么 |
|---|---|
| `test_attention.py` | 注意机制基础行为 |
| `test_attentional_encoding.py` | 注意对输入编码的影响 |
| `test_sensory_attention.py` | 感觉输入与注意整合 |
| `test_sensory_attention_competition_98.py` | 多接触点注意竞争 |
| `test_sensory_attention_competition_100.py` | 空间注意溢出 |
| `test_sensory_attention_granularity_99.py` | 注意粒度比较 |
| `test_sensory_attention_resolution_101.py` | 空间注意分辨率 |
| `test_sensory_attention_distance_102.py` | 连续空间距离对注意的影响 |
| `test_bounded_perception.py` | 有界感知能力与感知范围 |
| `test_perceptual_variation.py` | 感知差异与变化 |
| `test_temporal_cell_signals.py` | 细胞时间信号身份与状态 |
| `test_mechanical_stimulus_events.py` | 机械刺激事件表示 |
| `test_state_dependent_sensation_106.py` | 状态依赖的感觉变化 |
| `test_sensory_cascade_107.py` | 感觉级联处理 |
| `test_receptor_adaptation.py` | 受体适应 |
| `test_thermal_afferents.py` | 温度传入信号 |
| `test_thermal_afferent_relay.py` | 温度传入信号中继 |
| `test_thermal_signal_integration.py` | 温度信号整合 |
| `test_presynaptic_thermal_modulation.py` | 突触前温度调制 |
| `test_preoptic_thermal_input.py` | 视前区温度输入原型 |
| `test_cellular_sensation.py` | 细胞层感觉原型 |
| `test_cellular_touch.py` | 细胞触觉原型 |
| `test_cellular_touch_adaptation.py` | 细胞触觉适应 |
| `test_disinhibitory_circuit.py` | 去抑制回路原型 |
| `test_hodgkin_huxley.py` | Hodgkin–Huxley 神经膜电生理模型 |
| `test_membrane_integration.py` | 膜电位整合原型 |

## E. 身体、生理与具身原型（历史研究线）

| 测试文件 | 测试什么 |
|---|---|
| `test_embodied_learning.py` | 具身学习原型 |
| `test_embodied_experiment.py` | 具身实验流程 |
| `test_embodied_world.py` | 具身世界状态原型 |
| `test_embodied_regulation.py` | 具身调节机制 |
| `test_embodied_regulation_experiment.py` | 具身调节实验 |
| `test_body_signal_integration.py` | 身体信号整合 |
| `test_body_thermal_physiology.py` | 身体热生理原型 |
| `test_tissue_mechanics.py` | 组织力学原型 |

> 以上是历史探索代码的测试范围，不属于当前以学习和理解为核心的最小模型，也不应被解释为已经实现真实生理机制。

## F. 环境、生态、水热与天文模拟（历史研究线）

| 测试文件 | 测试什么 |
|---|---|
| `test_astronomy.py` | 天文/太阳位置相关计算 |
| `test_atmospheric_transfer.py` | 大气传输过程 |
| `test_shortwave_atmosphere.py` | 大气短波辐射 |
| `test_stratified_air.py` | 分层空气状态 |
| `test_stratified_environment.py` | 分层环境状态 |
| `test_local_environment.py` | 局部环境状态 |
| `test_local_air_coupling.py` | 局部空气耦合 |
| `test_surface_energy.py` | 地表能量收支 |
| `test_unified_environment.py` | 统一环境原型 |
| `test_unified_water_energy.py` | 水与能量统一过程 |
| `test_vapour_thermodynamics.py` | 水汽热力学 |
| `test_condensate_fate.py` | 凝结水去向 |
| `test_layered_soil.py` | 分层土壤 |
| `test_soil_hydrology.py` | 土壤水文 |
| `test_soil_surface_coupling.py` | 土壤与地表耦合 |
| `test_layered_soil_surface_mosaic.py` | 分层土壤与地表拼块耦合 |
| `test_surface_mosaic.py` | 地表拼块 |
| `test_surface_patch.py` | 地表局部区域 |
| `test_surface_mosaic_air.py` | 地表拼块与空气耦合 |
| `test_surface_mosaic_condensate.py` | 地表拼块与凝结水耦合 |
| `test_canopy_radiation.py` | 植被冠层辐射 |
| `test_canopy_plant_air.py` | 冠层、植物与空气耦合 |
| `test_plant_community.py` | 植物群落 |
| `test_plant_hydraulics.py` | 植物水力学 |
| `test_central_thermal_integration.py` | 中枢热调节整合原型 |

## G. 几何、接触、材料与数值求解审计（历史研究线）

| 测试文件 | 测试什么 |
|---|---|
| `test_circle_contact_geometry_111.py` | 圆形接触几何 |
| `test_contact_arc_material_coverage_112.py` | 接触弧的材料覆盖 |
| `test_circle_boundary_overlap_profile_114.py` | 圆边界重叠剖面 |
| `test_spatial_coupling_comparison_113.py` | 空间耦合方法比较 |
| `test_spatial_contact_resolution_108.py` | 空间接触解析 |
| `test_local_tissue_state_109.py` | 局部组织状态 |
| `test_material_coordinate_state_110.py` | 固定材料坐标状态 |
| `test_mechanical_contact_boundary_audit_115.py` | 机械接触边界审计 |
| `test_deformable_boundary_116.py` | 可变形边界原型 |
| `test_convex_qp.py` | 凸二次规划求解器 |
| `test_segment_contact_cuts_117b.py` | 线段接触切分 |
| `test_segment_circle_clearance_117c.py` | 线段与圆的精确间隙几何 |
| `test_radial_boundary_separation_117d.py` | 整体边界分离 |
| `test_linear_constraint_audit_117e.py` | 线性约束审计 |
| `test_matrix_rank_audit_117f.py` | 矩阵秩审计 |
| `test_matrix_rank_reference_117g.py` | 独立矩阵秩参考验证 |
| `test_qp_numerical_sensitivity_117h.py` | QP 数值敏感性 |
| `test_qp_row_scaling_audit_117i.py` | QP 行缩放审计 |
| `test_qp_coupled_row_scaling_117j.py` | QP 耦合行缩放 |
| `test_qp_kkt_audit_117k.py` | KKT 条件审计 |

## H. 学习器评估、探索策略与通用回归

| 测试文件 | 测试什么 |
|---|---|
| `test_active_exploration.py` | 主动探索策略 |
| `test_action_contrast.py` | 行为/动作对比实验 |
| `test_combination.py` | 组合学习原型 |
| `test_concept_formation.py` | 概念形成原型 |
| `test_feature_discovery.py` | 特征发现 |
| `test_cognitive_evaluation.py` | 认知能力评估框架 |
| `test_cognitive_session.py` | 认知会话状态 |
| `test_benchmark.py` | 基准测试入口 |
| `test_robustness_sweep.py` | 多随机种子/噪声鲁棒性评估 |
| `test_delayed_recall_experiment.py` | 延迟回忆实验 |
| `test_delayed_recall_sweep.py` | 延迟回忆参数扫描 |
| `test_smoke.py` | 项目基础导入/运行烟雾测试 |

## 运行方式

在仓库根目录执行：

```bash
python -m pip install -e .
# 全部回归
python -m unittest discover -s tests -v
# 当前学习/理解主线
python -m unittest tests.cognition.test_learning_understanding_flow -v
python -m unittest tests.test_learning_understanding tests.test_memory_accessibility -v
```

本索引是按现有测试文件和研究主题建立的导航，不替代具体断言。若文件内部测试范围发生变化，应同步更新本页。历史实验的通过只表示对应模拟/数值模型通过其测试，不代表真实生物机制或通用认知能力已被验证。


## 当前研究审计文档

| 文档 | 内容 |
|---|---|
| `docs/INFERENCE_DEPENDENCY_PROPAGATION_AUDIT.zh-CN.md` | 多层推理依赖传播的现状审计、语义约束、实施顺序与验收场景；明确区分已实现的单层重新评估和未实现的级联传播 |
| `docs/RELATION_FORMATION_127.zh-CN.md` | Prototype 127：从连续感知经历形成无语义命名的关系结构；区分共现、先后、几何关系与因果，定义输入、状态、反例和验收标准 |
| `docs/RELATIONAL_CONFIGURATION_127.zh-CN.md` | Prototype 127 实现结果：从已追踪概念的同帧位置派生相对几何配置，保留变化历史和追踪歧义 |

| `test_historical_query_determinism_115.py` | Prototype 115：验证相同历史账本在重复查询与独立 JSON 恢复后语义回答一致，同时区分随机事件 ID 与认知结论 |
| `test_query_rehearsal_evidence_boundary_116.py` | Prototype 116：验证理解查询触发的回忆强化只改变既有记忆可及性，不新增来源/输入/知识候选/证据评估/知识修订，也不改变独立证据组与语义回答 |


## I. 中文组合式句子理解模型

| 测试文件 | 测试什么 |
|---|---|
| test_sentence_understanding.py | Prototype 117：中文词法扫描与有限组合式句子理解；覆盖人称角色、情感关系/行为偏好、否定、情绪状态、程度、时间、临近将来、原因说明、未知片段与词典扩展。明确不代表通用中文理解。 |

| test_love_relation_diagnostic_118.py | Prototype 118：诊断“爱”在不同对象上的解释是否真正使用词汇语义类型；记录当前谓词表面规则造成的关系类别塌缩，不把现状断言为正确语义。 |

| test_relation_observation_119.py | Prototype 119：验证关系观察层保留 source/predicate/complement 槽位、词法类型、动作补足内部证据与极性；暴露词典扩展未进入组合器的断层。 |
| test_frame_role_structure_120.py | Prototype 120：比较关系句、动作句与状态句的原生角色结构，避免把槽位数量相似误当成深层语义相同。 |
| test_cross_track_regularities_121.py | Prototype 121：统计不同对象轨迹之间的特征重复、变化、测量分布与同观察共现；不执行类别聚类或语义命名。 |


## D. 概念形成的跨经历诊断

| 测试文件 | 测试什么 |
|---|---|
| `test_cross_track_regularities_121.py` | Prototype 121：跨对象轨迹特征分布、测量维度隔离、共现与来源追溯；不生成类别 |
| `test_feature_value_diagnostic_122.py` | Prototype 122：跨上下文特征稳定性、轨迹可辨别性代理、行动预测成功/失败保留及输入来源校验；不定义概念本质 |


## G. 概念形成与预测误差诊断

| 测试文件 | 测试什么 |
|---|---|
| `test_cross_track_regularities_121.py` | Prototype 121：跨对象轨迹特征分布、测量维度隔离、共现与来源追溯；不生成类别 |
| `test_feature_value_diagnostic_122.py` | Prototype 122：跨上下文特征稳定性、轨迹覆盖代理、行动预测成功/失败保留；不定义概念本质 |
| `test_prediction_discrepancy_123.py` | Prototype 123：对照预测前提与实际条件，区分上下文、行动、线索变化及记录前提匹配时的结果偏差；不自动修正认识 |


## G. 概念形成、预测误差与证据依赖诊断

| 测试文件 | 测试什么 |
|---|---|
| `test_evidence_dependency_124.py` | Prototype 124：逐对区分已记录依赖、双方明确声明独立与依赖未知；结果一致性独立保留，不做多数票或可信度累计。 |


## J. 输入驱动的发散式理解

| 测试文件 | 测试什么 |
|---|---|
| `test_divergent_understanding_126.py` | Prototype 126：输入触发多类型候选、显式反馈路径、属性绑定、冲突保留、事件角色匹配、来源真实性边界、迭代预算、确定性与非法输入校验。 |


## K. 从经历形成关系结构

| 测试文件 | 测试什么 |
|---|---|
| `test_relational_configuration_127.py` | Prototype 127：不输入关系语义标签，从 ConceptLearner 的已解析概念轨迹自动派生同帧相对几何配置；验证重复/变化状态、整体平移不变性、单次共现不足、追踪歧义保留和来源观察追溯。 |


## L. 整体认识到语言表达

| 测试文件 | 测试什么 |
|---|---|
| `test_language_realization_129.py` | Prototype 129：从语言中立认识结构确定性生成中文表达；验证角色/属性绑定、否定、冲突、部分与未知状态、不支持结构拒绝猜测、来源引用及输入不可变性。 |


## M. 无语义标签的关系模式形成

| 测试文件 | 测试什么 |
|---|---|
| `test_signal_relations_130.py` | Prototype 130：从连续数值信号变化中形成同向/反向关系模式；验证重复证据、历史保留、零变化/缺失值边界、时间顺序及不预设实体/动作/角色/谓词语义。 |


## N. 语言提及的局部指称绑定

| 测试文件 | 测试什么 |
|---|---|
| `test_reference_binding_131.py` | Prototype 131：每次语言提及独立绑定当前感知候选；验证未知/单候选/多候选、同词面隔离、追加式重新评估与证据保留。 |


## E. 个体遗传与代际认知生长

| 测试文件 | 测试什么 |
|---|---|
| `test_cognitive_inheritance_132.py` | Prototype 132：同时接收 3000 个单字符刺激但不制造两两关系；后续独立序列经历形成关联；双亲结构继承、跨父代路径重组、子代独立学习、两代传递路径和 100→50→25 配对缩减；不测试语义理解 |
