# 原型50：皮肤与核心温度传入信号

## 目的

将身体实际温度与个体可接收的温度信号分离。传感器只读取身体状态中的皮肤温度和核心温度，不读取环境温度或世界隐藏状态。

## 生理依据

- 皮肤温度感受由多类外周传入神经承担，温感和冷感并非同一个通道。不同温度敏感离子通道具有不同的温度响应范围，且非 TRP 机制也可能参与。
- 核心/内脏温度信息与皮肤温度信息共同进入体温调节神经网络；视前区/下丘脑相关神经元也具有温度敏感性。
- 皮肤传入信息可在核心温度改变前参与体温调节，因此不能只监测核心温度。

参考：
- Schepers & Ringkamp (2010), *Thermoreceptors and thermosensitive afferents*, https://pubmed.ncbi.nlm.nih.gov/19822171/
- Morrison & Nakamura (2019), *Central Mechanisms for Thermoregulation*, https://pmc.ncbi.nlm.nih.gov/articles/PMC4870994/
- Vriens, Nilius & Voets (2014), *Peripheral thermosensation in mammals*, https://www.nature.com/articles/nrn3784
- Xiao & Xu (2021), *Temperature Sensation: From Molecular Thermosensors to Neural Circuits and Coding Principles*, https://doi.org/10.1146/annurev-physiol-031220-095215
- Romanovsky (2018), *Regulation of body temperature by the nervous system*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6034117/

## 当前实现

- 两个输入部位：皮肤、核心。
- 每个部位两条独立方向通道：冷敏、温敏。
- 每条通道拥有独立阈值和增益；激活量限制在 0 到 1。
- 参数由调用者显式提供，缺少任一通道配置即拒绝初始化。
- 输出保留部位、通道、局部温度与激活量，不合成为单一“冷热分数”。

## 边界与限制

- 阈值和增益是实验参数，不是人体测量值，也不代表 TRPM8、TRPV1 等单一分子的真实动力学。
- 线性截断函数只是最小可测试编码近似，不模拟离子通道门控、动作电位、神经纤维适应或传导延迟。
- 核心温度在此作为中枢/深部温度输入代理；没有模拟具体的下丘脑细胞群或神经回路。
- 没有调节行为或效应器输出。下一步应验证信号是否能在不读取真实温度的情况下进入独立的中枢整合层。
