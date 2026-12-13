# 原型52：中枢温度信号整合

## 目标

将原型51的区域温度传入摘要送入独立的中枢整合层，测试时间累积，同时保留外周皮肤输入与核心温度反馈的区别。

## 生理依据

哺乳动物体温调节涉及分布式传入与中枢网络。皮肤冷、温传入可经脊髓及外侧臂旁核等通路到达下丘脑视前区；视前区也接收来自脑及深部组织的温度信息。皮肤输入能够在核心温度改变之前提供环境热挑战的前馈信息。核心温度相关输入则参与反馈调节。

这些输入不是简单地相加成单一温度值。已知通路中存在不同中继和神经元群，具体整合方式具有回路与效应器特异性，且部分细节仍在研究中。

## 实现

- 对皮肤冷敏、皮肤温敏、核心冷敏、核心温敏四路输入分别维护内部活动状态。
- 皮肤通道标记为 cutaneous_ascending，核心通道标记为 core_temperature_feedback。
- 每tick采用一阶状态更新：state_next = state + rate * (input - state)。
- 保留每路输入均值、峰值、内部活动及活动变化，不将冷敏与温敏信号相减。
- 输入必须包含完整四路通道摘要，来源tick必须严格递增。
- integration_rate 是实验参数；tick是抽象时间步，不对应真实神经元时间常数或传导延迟。

## 边界

本原型是独立的信号处理实验，不模拟真实脊髓、臂旁核、视前区的细胞类型、突触、递质或抑制/兴奋回路。皮肤与核心路径名称用于区分输入来源，不表示已重建其解剖结构。没有输出出汗、血管舒缩、寒战或行为，也不生成主观冷热体验。

## 科学参考

- Nakamura (2018), *Afferent pathways for autonomic and shivering thermoeffectors*, https://pubmed.ncbi.nlm.nih.gov/30454594/
- Romanovsky (2018), *Regulation of body temperature by the nervous system*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6034117/
- Morrison & Nakamura (2019), *Central nervous system circuits that control body temperature*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6397692/
- Tan & Knight (2018), *Central Mechanisms for Thermoregulation*, https://www.annualreviews.org/content/journals/10.1146/annurev-physiol-020518-114546

## 测试

覆盖四路输入隔离、时间积分与撤除恢复、相反通道并存、来源tick顺序、缺失/重复/非法通道拒绝、reset。
