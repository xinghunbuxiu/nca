# 原型97：身体感官帧进入注意与情景编码

## 研究目标

连接已有机械触觉转导、感官信号桥、有限容量注意与情景记忆编码。此原型只解决数据流和来源标识，不声称获得了完整的人类感觉或记忆机制。

## 实际数据流

```text
EmbodiedWorld.execute(Body, MotorCommand) → PerceivedObject → AdaptiveCellularTouchSensor → AdaptiveCellularTouchResult
  → touch_signals() → SensorySignalObservation → encode_sensory_frame()
  → AttentionSignal → AttentionSelector.select()
  → EpisodeLedger: SENSORY_SIGNAL（只写入被注意的观察）
  → encode_attended_signals() → MemoryAccessibility: MemoryTrace
  → 延迟 retrieve(相同身体通道/位置 cue)
```

## 身份与来源边界

- `frame_id` 标识某一次感官帧；账本事件为 `sensory:{frame_id}`。
- `sensory_signal_id` 标识可跨帧重复出现的“模态 + 通道 + 身体位置”；同一受体通道在后续时刻可成为相同检索线索。
- 发生时间保留在 `source_tick`；记忆痕迹关联到该帧账本事件 ID。
- 机械受体的 `activation` 与 `change_magnitude` 分别映射为注意输入的 magnitude 与 change_magnitude。热信号暂时没有独立变化量，默认是 0。
- 零激活且零变化的通道不被当成活动信号送入注意。
- 账本只保存注意选中的信号及其原始模态/通道/位置/激活信息；未注意 ID 不进入个体账本和记忆痕迹。
- 编码强度仍是实验输入，不从注意优先级推断；本原型没有引入情绪或身体稳态调节对编码的影响。

## 验证范围

测试从 EmbodiedWorld 的几何接触计算产生 PerceivedObject，不再手工伪造接触感知；随后经过受体、注意和记忆编码。释放刺激形成新的感官帧，再用该帧的注意线索延迟检索先前接触经历。同时验证隐藏世界对象 ID 不泄漏、未注意信号隔离、静默通道不被注意、跨帧 cue 身份稳定和重复通道拒绝。

## 解释限制

- 这是简化的离散触觉模型，不是生物解剖或神经生理复现。
- 稳定 cue 身份只是工程化的受体通道索引，不代表大脑已形成语义概念。
- 延迟检索命中表示结构化 cue 匹配成功，不表示回忆内容被验证为真实。
- 这不是完整的身体→注意→记忆闭环；尚未自动纳入身体整体状态、情绪、注意竞争中的历史状态、自然场景解释、行动反馈或记忆重构。
