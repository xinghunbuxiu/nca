# 原型58：电压门控钠、钾通道与动作电位

## 目标

在原型57的被动膜电导模型之上，加入电压依赖的钠、钾通道门控，使动作电位由膜电位、通道状态和离子电流之间的反馈自然产生，而不是由阈值标签或预设波形生成。

## 生物物理机制

- 钠通道用两个门控变量描述：激活变量 (m) 与失活变量 (h)。去极化通常使 (m) 快速增加，同时使 (h) 逐渐降低。
- 钾通道用激活变量 (n) 描述，去极化使其较慢增加。
- 最大电导分别为 \\(\bar g_{Na}m^3h\\) 与 \\(\bar g_Kn^4\\)。
- 离子电流采用向外为正的约定：(I_{ion}=g_{ion}(V-E_{ion}))。
- 膜电位满足：
  [
  C_m\frac{dV}{dt}=I_{applied}-I_{Na}-I_K-I_L
  ]
- 每个门控变量满足：
  [
  \frac{dx}{dt}=\alpha_x(V)(1-x)-\beta_x(V)x
  ]

门控变量不是“钠/钾数量”，而是对通道群体开放状态的动力学描述。

## 数值实现

- 门控变量采用 Rush–Larsen 一阶更新，在单步内固定旧膜电位时精确更新门控状态。
- 膜电位采用显式 Euler 更新。
- 对经典 HH 速率函数在 (V=-40\,mV)（(m) 激活）和 (V=-55\,mV)（(n) 激活）处的可去奇点，使用稳定的极限表达，避免 0/0。
- 时间步长限制为不大于 0.05 ms；示例和测试采用 0.01 ms。
- 每步记录膜电位、门控变量、瞬时电导、钠/钾/漏电流与外加电流。

## 参数来源与适用范围

内置的 `squid_giant_axon_1952_parameters()` 明确对应 Hodgkin–Huxley 经典鱿鱼巨轴突参数化：(C_m=1\,\mu F/cm^2)、(ar g_{Na}=120\,mS/cm^2)、(ar g_K=36\,mS/cm^2)、(g_L=0.3\,mS/cm^2)，以及经典反转电位。

这些不是哺乳动物神经元参数，更不是小鼠视前区（POA）神经元的测量值。模型类本身接受显式参数，后续若要模拟特定哺乳动物细胞，必须依据该细胞类型的电压钳数据、通道亚型和实验条件建立独立参数集，不能直接沿用鱿鱼参数。

## 当前边界

- 单个等电位区室：可以产生动作电位，但不能模拟动作电位沿轴突传播。
- 只有经典 Na、K 与漏电流；未包含钙通道、其他钾通道亚型、泵/交换体、温度依赖性或离子浓度随时间变化。
- 没有模拟轴突初始段、树突、髓鞘或细胞形态。
- 外加电流由调用者输入；原型56的无量纲释放代理尚不能直接作为突触电流。
- 本阶段证明的是经典机制在可配置数值模型中能产生动作电位，不代表已获得目标模拟个体的真实神经元参数。

## 测试

覆盖速率函数奇点、静息门控初始化、钠通道激活/失活趋势、离子电流方程、动作电位自发涌现、门控范围、参数校验和 reset。

## 参考文献

- Hodgkin, A. L. & Huxley, A. F. (1952). *A quantitative description of membrane current and its application to conduction and excitation in nerve*. Journal of Physiology, 117, 500–544. DOI: https://doi.org/10.1113/jphysiol.1952.sp004764
- Hodgkin, A. L. & Huxley, A. F. (1952). *Currents carried by sodium and potassium ions through the membrane of the giant axon of Loligo*. Journal of Physiology, 116, 449–472. DOI: https://doi.org/10.1113/jphysiol.1952.sp004717
- Rinzel, J. & Ermentrout, G. B. (1998). *Analysis of neural excitability and oscillations*. In Methods in Neuronal Modeling. The classical HH formulation and parameter set are reproduced in the appendix of the linked review: https://journals.physiology.org/doi/10.1152/jn.1998.80.2.903
- Original HH article full text: https://pmc.ncbi.nlm.nih.gov/articles/PMC1392413/
