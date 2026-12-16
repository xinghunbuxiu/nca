# Prototype 120：关系句、动作句与状态句的角色结构比较

## 问题

Prototype 119 使用 source/predicate/complement 作为关系观察槽位。该观察方式不能默认推广到动作句和状态句。本实验检查当前解析器已输出的原生角色结构。

## 受控样本

| 句子 | Frame kind | 原生角色 |
|---|---|---|
| 我爱你 | AFFECTIVE_RELATION | experiencer / relation / target |
| 我帮助你 | ACTION | agent / patient |
| 我很高兴 | STATE | experiencer / state |

## 方法

实验仅读取 `SemanticFrame`，保留 frame kind、predicate、角色名称和值、极性、修饰、时间和体貌。结构签名只使用原生角色名称，不做角色映射或统一归一化。

## 结果与解释

三类句子呈现三种不同的角色签名。动作句没有被强行补出 relation 槽位；状态句也没有被改写成目标对象关系。即使不同结构有相同的槽位数量，也不代表槽位语义相同。

当前可以提出的最弱共同表示是：一个 frame 保存谓词/状态标识、原生角色槽位及极性、修饰、时间、体貌等信息。这只是数据表示接口上的共同点，不是已证实的统一深层语义结构。

## 结论边界

- 不把句法位置相似当作语义角色相同。
- 不把 agent/patient 改名成 source/complement。
- 不预设所有谓词共享同一种论元结构。
- 本实验只覆盖当前有限解析器支持的三个样本，不证明普遍语言规律。
- 不修改生产解析器、学习链、记忆链。

## 运行

```bash
python experiments/frame_role_structure_120.py
python -m unittest tests.test_frame_role_structure_120 -v
```