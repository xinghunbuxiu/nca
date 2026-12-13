# 原型 42：细胞机械感受与局部信号传播

## 目标

把“物体碰撞次数直接等于身体感觉”的错误抽象拆开，建立最小的两段模型：

1. 身体局部受到机械形变，机械感受结构把形变转成受体信号。
2. 受体信号沿显式细胞连接向邻近节点传播，并在每一条连接上衰减。

## 科学依据

机械转导（mechanotransduction）是细胞把机械刺激转成电或生化信号的过程。机械敏感离子通道可响应膜张力等机械作用；不同通道具有不同结构和门控机制。触觉、听觉、本体感觉等均涉及机械转导，但并非所有感觉都由机械转导产生。

参考：
- Jin, Jan & Jan (2020), *Mechanosensitive Ion Channels: Structural Features Relevant to Mechanotransduction Mechanisms*, Annual Review of Neuroscience, https://doi.org/10.1146/annurev-neuro-070918-050509
- Xiao (2024), *Mechanisms of mechanotransduction and physiological roles of PIEZO channels*, Nature Reviews Molecular Cell Biology, https://doi.org/10.1038/s41580-024-00773-5
- NCBI Bookshelf, *Physiology, Sensory Receptors*, https://www.ncbi.nlm.nih.gov/books/NBK539861/

## 原型边界

- strain 是局部膜/组织形变代理量，不是直接的碰撞计数。
- threshold、gain 是实验参数，不是人体细胞的真实标定值。
- 当前只实现阈值转导和单跳连接传播；没有声称模拟真实离子通道动力学、动作电位、突触、神经网络或意识。
- duration_ms 暂时只作为刺激元数据，未伪造时间响应曲线。
- 网络传播必须经过显式连接；未连接的细胞不会收到信号。
- 这只是机械感觉的最小原型。视觉、听觉、嗅觉、温度和化学感受需要各自不同的物理输入与转导机制，不能共用碰撞模型。

## 下一项验证

先将真实几何接触产生的局部形变代理量接入受体细胞，再验证接触位置不同是否产生不同的局部信号，以及信号是否只沿连接传播。不能把模拟器隐藏的接触总数直接交给认知个体。
