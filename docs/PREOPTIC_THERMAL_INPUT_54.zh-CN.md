# 原型54：视前区温度输入分解

## 目标

将视前区单元的局部温度响应与外周温度传入造成的突触驱动分开表示。当前不推导合并放电率。

## 科学依据

视前区/下丘脑前部存在局部温敏神经元。许多温敏神经元的放电随局部脑温变化；温敏神经元也会接收皮肤和脊髓温度传入，皮肤降温可改变其基础放电与局部温度敏感性。

一项小鼠研究发现，TRPM2相关温度调节作用可通过突触去抑制增强温敏神经元的突触驱动，而不只是神经元自身通道直接感温。这说明“局部温度感受”和“网络突触输入”必须分开考虑。

## 实现

- 每个视前区实验单元有独立的局部温度参考值和实验增益。
- 局部温度分量仅作为可配置的无量纲代理输出。
- 外周传入分量保留每条中继信号的目标群与幅度，不求和。
- 两种分量可以同时存在，彼此不会覆盖。
- 不计算膜电位、动作电位频率、兴奋/抑制平衡或体温调节效应器输出。

## 参数边界

参考温度和增益均为实验参数，不是人体实测细胞阈值。局部温度采用Kelvin输入；抽象tick不代表真实神经时间。当前单位不是特定已鉴定的细胞类型，也不声称局部温度响应必然是线性机制。

## 科学参考

- *A synaptic temperature sensor for body cooling* (2020), https://pmc.ncbi.nlm.nih.gov/articles/PMC7613177/
- Morrison & Nakamura (2019), *Central nervous system circuits that control body temperature*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6397692/
- *Central neural pathways for thermoregulation* (2011), https://pmc.ncbi.nlm.nih.gov/articles/PMC3051412/
- Crandall & González-Alonso (2022), *Human temperature regulation under heat stress in health, disease, and injury*, https://pmc.ncbi.nlm.nih.gov/articles/PMC9394784/

## 测试

覆盖单元参数差异、局部温度输入、外周输入独立保留、双输入共存、空外周输入、非法输入、tick顺序和reset。
