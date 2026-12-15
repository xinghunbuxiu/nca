# 测试目录说明

测试按研究能力归类。新增的认知核心回归测试放在 `tests/cognition/`；
历史阶段的探索性测试暂时保留在 `tests/` 根目录，避免一次性移动大量
文件导致导入路径、历史实验和 CI 回归范围发生变化。后续按能力逐组迁移，
迁移时必须同步更新导入路径并验证完整测试发现，不做纯粹的机械搬家。

## 当前认知核心测试

| 文件 | 测试对象 | 主要验证内容 |
|---|---|---|
| `cognition/test_learning_understanding_flow.py` | 学习→共享记忆→理解的端到端闭环 | 两条前提被学习、关联召回、形成 DERIVED 推理；推理事件保留查询/前提/检索引用；完整性计数正确 |
| `../test_learning_understanding.py` | LearningUnderstandingSystem 回归 | 原始输入保留、解析失败、来源独立性/同源重复、证据冲突、推理状态、序列化恢复、个体隔离、事件链 |
| `../test_memory_accessibility.py` | MemoryAccessibility | 编码、线索召回、关联扩散、可访问性变化、检索强化、序列化及非法输入 |
| `../test_proposition_grounding.py` | 命题落地 | 文本命题解析与结构化命题边界 |
| `../test_symbol_grounding.py` | 符号落地 | 符号与命题表示的约束 |
| `../test_referential_interpretation.py` | 指称解释 | 指称关系解析与解释边界 |
| `../test_revision.py` | 增量规则修订原型 | 反例对规则的削弱、撤销、恢复及快照恢复；这是独立旧原型，不等同于当前知识修订链 |

## 其他历史测试

根目录其余 `test_*.py` 是按研究阶段逐步增加的历史实验回归，涵盖早期学习器、
中文语料与意图门控、记忆竞争/召回、注意与感知，以及更早的身体/环境/物理
原型和数值几何审计。它们不是当前认知核心的组成模块，也不能据此推断这些
模拟已经纳入当前学习/理解模型。

查看某个文件的具体断言即可确认它实际测试的行为；文件名和本索引用于定位，
不替代测试本身。

## 运行

在仓库根目录执行：

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

只运行当前端到端认知闭环：

```bash
python -m unittest tests.cognition.test_learning_understanding_flow -v
```

只运行学习/理解核心的完整回归：

```bash
python -m unittest tests.test_learning_understanding tests.test_memory_accessibility -v
```
