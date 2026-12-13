# 原型47：身体表面信号的空间整合

## 目标

原型46已经得到每个表面扇区、每种受体通道的时间响应。本原型研究这些局部响应如何形成可保留空间结构的身体信号场，而不是直接把它命名为疼痛、舒适、危险等主观感受。

## 实现

新增 `nca/body_signal_integration.py`：

- 保留每个扇区的变化敏感与持续敏感幅度，不把两类通道混成一个数。
- 分别计算每个通道的活动扇区数、峰值、平均幅度。
- 使用扇区中心方向的幅度加权圆形向量，给出粗略空间分布方向；相反方向的信号可能抵消，但原始扇区场仍完整保留。
- 记录环形相邻扇区同时活动的关系，供后续研究空间扩散/组合。
- 不生成情绪、疼痛、舒适、危险等语义标签，也不触发行为。

## 测试

覆盖通道隔离、多个区域同时活动、相反区域向量抵消但保留局部活动、相邻区域关系、扇区配置不匹配。

## 科学边界

躯体感觉系统存在空间组织和不同感受器通道；真实皮肤感受野、外周神经与中枢通路具有复杂的非均匀结构，不能等同于本原型的等角扇区环形拓扑。

参考：
- *The gentle touch receptors of mammalian skin* (2015): https://pmc.ncbi.nlm.nih.gov/articles/PMC4580402/
- *The Mechanosensory Neurons of Touch and their Mechanisms of Activation* (2021): https://pmc.ncbi.nlm.nih.gov/articles/PMC8276791/
- *Physiology, Sensory Receptors*, NCBI Bookshelf: https://www.ncbi.nlm.nih.gov/books/NBK539861/

扇区数、活动阈值和几何方向均为计算实验设计，不是人体真实解剖参数。平均幅度和方向只是读数，不等于主观体验或认知。当前模型仍只整合机械触觉输入，未接入温度、化学刺激、组织损伤、内脏状态或中枢调制。
