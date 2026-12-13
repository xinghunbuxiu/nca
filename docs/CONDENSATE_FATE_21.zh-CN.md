# 凝结水沉降、地表滞留与再蒸发原型 21

## 研究目标

原型18/19把过饱和水汽转成空气柱中的液态凝结水，但尚未定义液态水的去向。本原型建立一个最小的质量去向模型：悬浮小液滴沉降到地表，地表按显式滞留容量保存液态水，超过容量的部分作为地表径流离开当前表层，滞留水可在水汽压差驱动下重新蒸发进入空气。

## 过程

1. **沉降**：采用 Stokes 低雷诺数球形液滴终端速度：
   `v = 2 (rho_l-rho_a) g r^2 / (9 mu)`。
2. **空气柱沉降比例**：假设液滴在有限空气柱内充分混合，时间步内沉降比例为 `f = 1-exp(-v*dt/z)`。该式是混合柱一阶移除近似，不是逐滴轨迹。
3. **地表滞留**：沉降水加入地表液态水储量；超过调用者给定的滞留容量时，超额部分计入 runoff。
4. **再蒸发**：以地表饱和水汽压减去空气实际水汽压的正差乘以质量传输系数，计算潜在蒸发；实际蒸发受地表液态水储量限制，质量从地表移出并等量加入空气水汽。

## 质量账本

```
initial vapour + airborne condensate + surface liquid
= final vapour + airborne condensate + surface liquid + runoff
```

蒸发是地表水向空气水汽的内部转移，不是外部损失；沉降也是空气液滴向地表的内部转移。只有本阶段定义的 runoff 离开当前地表储水控制体，仍保留为显式输出，后续应接入坡面/地表水路由。

## 科学边界

- Stokes 阻力只用于球形、低雷诺数小液滴；本实现要求液滴 Reynolds 数不超过 0.1，超出即拒绝，不静默套用。
- 空气柱按充分混合处理；无垂直速度分布、湍流再悬浮、蒸发冷却液滴、碰并、破碎和粒径谱。
- 采用单一代表性液滴半径，不代表真实云滴谱；液滴半径必须作为场景参数，不应假装通用常数。
- 地表滞留容量由场景显式给定；不同土壤、岩石、叶片、建筑表面需要不同的表面储水模型。
- 本阶段 runoff 只是离开表层的质量通量，不是降雨生成或河流模型。
- 再蒸发沿用压力差 bulk 传输系数；当前未在本函数内联立表面蒸发潜热冷却与地表温度更新，后续统一热量耦合时必须把同一蒸发质量的潜热从表面能量扣除。
- 当前不生成雨滴、降水或云，也不假设凝结水必然落到地面；这里只描述代表性小液滴的沉降去向。

## 验证

新增 `nca/condensate_fate.py` 和 `tests/test_condensate_fate.py`。测试覆盖 Stokes 适用范围、沉降随时间增加、零凝结物边界、地表容量与径流、表面水再蒸发、无正压差时不蒸发、总质量守恒和非法输入。


## Verification record

Prototype 21's initial CI runs exposed a scalar/object diagnostic defect and three invalid test expectations (air pressure below surface saturation, omitted same-step deposition in the surface-water balance, and floating-point capacity comparison). These were corrected without adding model clamps or changing the physical transfer rules. Final HEAD `a3c392da9ad9d1eb25444f6e5146d16bcbc91e13` passed full CI Run #1781.
