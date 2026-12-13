# 原型57：突触电导与膜电位整合

## 目标

原型55–56描述了一个局部抑制回路及其突触前温度调制，但尚未描述突触输入如何改变接收神经元的电状态。本原型引入最小的单区室被动膜模型，明确计算漏电流、兴奋性突触电流、抑制性突触电流和膜电位变化。

## 生物物理依据

神经元膜可近似表示为电容；跨膜离子通道表现为电导。离子电流取决于电导与膜电位相对反转电位的差值。化学突触打开受体通道后改变膜电导，因此突触后电位是分级变化，而不是每次输入都直接产生动作电位。多个输入在空间和时间上整合。

抑制性输入不必总是使膜电位更负。如果抑制性反转电位接近静息电位，增加抑制性电导可以主要降低膜电阻、削弱同时到来的兴奋性输入，即分流抑制（shunting inhibition）。

## 方程

`C_m dV/dt = g_L(E_L - V) + g_E(E_E - V) + g_I(E_I - V)`

采用显式 Euler 离散积分：

`V_next = V + (dt / C_m) × [g_L(E_L - V) + g_E(E_E - V) + g_I(E_I - V)]`

输入单位：
- 电容：`µF/cm²`
- 电导：`mS/cm²`
- 电位：`mV`
- 时间：`ms`
- 电流密度：`µA/cm²`

这些单位使方程量纲一致。参数由调用者显式提供；测试参数只用于验证符号和数值，不宣称代表某类 POA 神经元的实测参数。

## 当前边界

- 单区室、被动膜；不含树突空间传播或轴突区室。
- 每步由调用者提供兴奋性和抑制性电导；尚未实现突触电导的上升/衰减动力学。
- 不含电压门控 Na⁺、K⁺、Ca²⁺ 通道，不生成动作电位。
- 阈值仅作为观察参考，越过阈值不会自动触发 spike。
- 不将原型56的无量纲释放代理直接冒充为生理电导。两者之间需要明确、可校准的突触映射参数和实验数据。
- 显式 Euler 步长受总电导约束，代码在可能造成单步过冲时拒绝更新。

## 测试

验证兴奋性电导引起去极化、负反转电位下的抑制性输入引起超极化、接近静息电位的抑制性反转电位产生分流、重复输入的时间累积、电流方程、阈值观察、参数校验、积分稳定性与 reset。

## 参考文献

- Hille, B. *Ion Channels of Excitable Membranes*.（膜电导与离子电流的经典教材）
- NCBI Bookshelf, *Ion Channels and the Electrical Properties of Membranes*: https://www.ncbi.nlm.nih.gov/books/NBK26910/
- Jozsa & Lui, *Neuroanatomy, Neuron Action Potential*, NCBI Bookshelf (updated 2026): https://www.ncbi.nlm.nih.gov/books/NBK546639/
- Kaczmarek, L. K. (2020), *Excitable Membrane Properties of Neurons*: https://doi.org/10.1093/oxfordhb/9780190669164.013.20
