# 原型49：身体核心—皮肤双区热量交换

## 为什么先做被动热平衡

现有身体模型已经具备外界接触、局部形变和触觉信号，但没有真正的体内热状态。人体体温不是单纯的“温度标签”：核心与皮肤之间持续交换热量，身体代谢产生热量，皮肤又通过传导、对流、辐射和蒸发与环境交换热量。

因此先建立能量守恒的被动生理底层，再考虑主动调节。不能一开始就写死“温度偏高就出汗、偏低就发抖”，因为那些属于后续神经—生理调节回路。

## 实现

新增 `nca/body_thermal_physiology.py`。

模型有两个热区：

- 核心区：以核心温度和面热容量描述。
- 皮肤区：以皮肤温度和面热容量描述。

三个能量过程：

1. 代谢热输入核心区。
2. 核心与皮肤按温差和内部热导交换热量。
3. 皮肤与环境按温差和外部热导交换热量。

通量单位为 W/m²，面热容量单位为 J/(m²·K)，温度为 K，时间为秒。核心—皮肤之间的热量在两个区的能量方程中一增一减，整体求和时严格抵消。

## 当前边界

- 这是被动两区热模型，不是完整人体热调节模型。
- 没有模拟血流调节、出汗、寒战、呼吸热交换、衣物、辐射或局部肢体温度差异。
- 所有热容量和热导率由调用者显式提供；测试数值仅用于验证方程行为，不代表人体实测参数。
- 使用显式Euler积分，步长过大可能不稳定；当前检测非物理温度并拒绝该步，不会偷偷裁剪结果。
- 不输出“热”“冷”“舒服”“危险”等主观语义，也不直接触发行为。

## 验证

6项测试检查：核心向皮肤传热、环境反向加热皮肤、代谢热输入、整体能量守恒、无梯度静止状态、非法参数拒绝。

## 参考资料

1. Osilla et al., *Physiology, Temperature Regulation*, StatPearls (2023). https://www.ncbi.nlm.nih.gov/books/NBK507838/
2. Crandall & González-Alonso, *Human temperature regulation under heat stress in health, disease, and injury*, Physiological Reviews (2022). https://pmc.ncbi.nlm.nih.gov/articles/PMC9394784/
3. *Bioheat Transfer Basis of Human Thermoregulation: Principles and Applications* (2022). https://pmc.ncbi.nlm.nih.gov/articles/PMC8823203/
4. *Toward the development of an in silico human model for indoor environmental design* (2016). https://pmc.ncbi.nlm.nih.gov/articles/PMC5114289/
5. ASHRAE Handbook, Chapter 9: Thermal Comfort, Two-Node Model. https://handbook.ashrae.org/handbooks/F25/SI/F25_Ch09/F25_Ch09_si.aspx
