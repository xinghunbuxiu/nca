# 原型45：机械感受器适应机制

## 本轮目标

原型42—44已经建立局部机械刺激、受体响应及离散时间传播。本原型进一步区分两类机械感受通道的时间响应：

- **变化敏感（phasic / rapidly adapting 抽象）**：对连续样本之间的形变变化作出响应，稳定保持时响应消退；刺激解除时也会产生变化响应。
- **持续敏感（tonic / slowly adapting 抽象）**：对形变水平保持响应，同时内部适应状态逐步增加，使输出逐渐减弱，但在持续刺激下仍保留非零响应。

两者使用独立状态，不共享适应状态。

## 科学依据

- Abraira & Ginty, *The sensory neurons of touch*, Neuron (2013)：综述皮肤低阈值机械感受传入神经元的不同亚型及其对持续机械刺激的适应特征。  
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4450345/
- *The Mechanosensory Neurons of Touch and their Mechanisms of Activation* (2021)：讨论不同机械感受终末与传入神经元的调谐属性，包括快速适应和慢速适应响应。  
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8485761/
- *Skin and Mechanoreceptor Contribution to Tactile Input for Perception: A Review of Simulation Models* (2022)：比较不同受体对 ramp-and-hold 形变的时间响应及其空间感受野。  
  https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2022.862344/full

## 算法

变化敏感通道：

`signal_t = min(1, gain × |strain_t - strain_(t-1)|)`

持续敏感通道：

当有效刺激存在时：

`adaptation_t = adaptation_(t-1) + rate × (1 - adaptation_(t-1))`

当刺激解除时，适应状态逐步恢复：

`adaptation_t = adaptation_(t-1) × (1 - rate)`

`signal_t = min(1, drive_t × (1 - depth × adaptation_t))`

其中 `drive_t = max(0, strain_t - threshold) × gain`。

## 参数边界

- 输入形变、阈值、增益和适应参数均为无量纲实验参数。
- `rate` 与 `depth` 不对应真实生理时间常数。
- tick 不等于毫秒；本原型没有模拟动作电位频率、离子通道动力学或真实神经元放电。
- 变化敏感通道使用离散差分近似刺激变化，不等于真实受体的完整机械滤波过程。
- 持续敏感通道使用一阶适应状态近似，不等于 Merkel 细胞、Ruffini 终末或特定传入纤维的生物物理模型。
- 快速/慢速适应是功能响应类型，不应把每个真实受体简单视为绝对单一行为；真实受体结构与传入纤维共同塑造响应。

## 测试

`tests/test_receptor_adaptation.py` 验证：
1. 变化敏感通道对刺激开始和解除响应，稳定刺激期间响应消退。
2. 持续敏感通道在稳定刺激下仍保留活动，但逐渐减弱。
3. 两类通道对相同刺激序列留下不同时间轨迹。
4. reset 清除历史刺激和适应状态。
5. 非法参数与非法输入被拒绝。

## 下一步

将两种适应通道接入局部身体表面感受结构，并检验不同刺激模式是否形成可区分的多通道活动轨迹。不能把算法输出直接称为主观触觉体验。
