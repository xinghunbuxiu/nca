# 原型46：身体表面双通道适应性感觉

## 目的

把原型45的变化敏感与持续敏感机械感受通道，接入原型43的局部身体表面扇区。验证同一局部刺激的开始、保持、解除是否产生不同时间响应。

## 实现

- 新增 `nca/cellular_touch_adaptation.py`：每个表面扇区分别维护变化敏感（change-sensitive）和持续敏感（sustained）两个独立受体状态。
- 每次 `read` 都推进全部扇区的两个通道。无接触时输入应变为零，因此解除刺激不会因“没有对象记录”而丢失。
- 同一扇区多个接触的应变代理采用最大值，不做累加；不同扇区独立。
- 每个通道输出扇区、通道类型、tick、输入应变、信号幅度与适应状态；正信号沿该通道的相邻扇区连接进行一跳传播。
- 感知层只读取 `contact`、`mechanical_strain` 与 `body_surface_location`，不读取模拟器对象ID或世界全局状态。

## 验证

测试覆盖无接触、刺激开始、持续保持、刺激解除、扇区独立、多对象合并、非接触过滤与 reset。

## 科学依据与边界

哺乳动物皮肤存在不同适应特性的低阈值机械感受器。快速适应受体对刺激变化更敏感，慢速适应受体在持续刺激期间仍可保持活动；不同受体亚型具有不同的机械调谐特性。

参考：
- *The gentle touch receptors of mammalian skin* (2015): https://pmc.ncbi.nlm.nih.gov/articles/PMC4580402/
- *The Mechanosensory Neurons of Touch and their Mechanisms of Activation* (2021): https://pmc.ncbi.nlm.nih.gov/articles/PMC8276791/
- Tactile mechanoreceptor modeling review (2022): https://pmc.ncbi.nlm.nih.gov/articles/PMC9201416/

本原型是离散tick上的算法抽象。扇区数、阈值、增益、适应速率、适应深度和传播率均为实验参数，不是人体解剖结构或校准生理参数。几何应变仍是原型43的重叠深度代理，不等同于真实组织应变。这里也没有模拟离子通道动力学、动作电位或真实神经传导速度。
