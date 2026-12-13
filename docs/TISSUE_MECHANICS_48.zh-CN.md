# 原型48：身体表层组织的时间依赖性力学响应

## 目标

把外界接触产生的几何形变代理量，与身体表层组织内部的时间状态区分开。外部载荷变化后，组织内部机械状态不必在同一tick瞬间同步；卸载后也可能逐步恢复。这个中间层为后续“外界作用—组织变化—感受器信号”链条提供可检验环节。

## 实现

新增 `nca/tissue_mechanics.py`：

- 每个身体表面扇区维护独立的内部形变状态。
- 更新方程：`x[t+1] = x[t] + alpha * (u[t] - x[t])`。
- `u` 是当前感知帧的局部外部形变代理量；同一扇区多处接触取最大值，不累加。
- `x` 是一阶时间滤波后的内部状态；接触消失时输入归零，状态逐步回落。
- 可将内部状态写回新的 `PerceivedObject` 副本，供既有触觉感受器链路使用；不增加世界隐藏属性的访问权限。
- 每个扇区互相独立，tick是抽象步，不对应秒或毫秒。

## 科学边界

软生物组织通常表现出时间依赖的黏弹性行为，包含即时响应、延迟响应、应力松弛和延迟恢复等现象。但不同组织、加载方式和时间尺度需要不同本构模型；一阶滤波只是单一松弛过程的简化近似，不等同于已辨识的人体皮肤参数，也不是完整的Kelvin–Voigt、Maxwell或标准线性固体模型。

本原型**不**计算真实应力、损伤、疼痛、舒适或组织修复；`response_rate`为实验参数，不能解释为人体组织的真实恢复速率。

## 可证伪测试

- 恒定载荷下，内部状态逐步接近外部输入。
- 卸载后，内部状态逐步回落，而不是瞬间归零。
- 不同扇区互不串扰。
- 没有接触的帧仍推进状态，使卸载过程可被模拟。
- 输入范围、扇区数量和参数非法时拒绝输入。

## 参考资料

1. *Biomechanics of soft biological tissues and organs, mechanobiology, homeostasis and modelling* (2025). https://pmc.ncbi.nlm.nih.gov/articles/PMC11775666/
2. *Damage Mechanics of Biological Tissues in Relation to Viscoelasticity* (2023). https://pmc.ncbi.nlm.nih.gov/articles/PMC9791672/
3. *Existing and Potential Applications of Elastography for Measuring the Viscoelasticity of Biological Tissues In Vivo* (2021). https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2021.670571/full
4. *Characterizing and Engineering Biomimetic Materials for Viscoelastic Mechanotransduction Studies* (2022). https://pmc.ncbi.nlm.nih.gov/articles/PMC9419958/
