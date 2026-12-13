# 原型53：温度传入的中继通路

## 目标

在不捏造突触权重或神经元放电参数的前提下，把皮肤冷/温传入和核心温度相关输入路由到不同的中枢目标群，保留来源与通路。

## 生理依据

研究支持皮肤冷、温传入经不同的脊髓—外侧臂旁核—视前区路径：冷传入涉及外侧臂旁核外侧亚区（LPBel），温传入涉及背侧亚区（LPBd），二者向视前区（尤其内侧视前核 MnPO）传递信息。视前区本身也含对局部脑温敏感的神经元，并整合外周与中枢温度信息。

重要限制：上述详细通路证据主要来自啮齿动物研究。人体热防御回路的部分细节尚未明确，不能将动物通路直接当作已完整证实的人体线路。核心/脑温相关输入也不是单一、唯一的“核心温度专线”。

## 实现

- 皮肤冷敏输入：皮肤温度传入 → 脊髓背角 → LPBel → MnPO冷响应目标群。
- 皮肤温敏输入：皮肤温度传入 → 脊髓背角 → LPBd → MnPO温响应目标群。
- 核心冷/温输入：作为深部身体/脑局部温度输入单独送达视前区目标群，不伪造一条唯一解剖路径。
- 信号幅度原样通过；不添加未经校准的权重、阈值、放电频率或延迟。
- 同时存在的通道各自保留，不做平均、抵消或单值化。

## 边界

这是解剖约束的路径路由原型，不是神经动力学模型。目标群名称是功能性占位符，不声称对应单一细胞类型。没有模拟兴奋/抑制突触、神经递质、局部回路、主观温感或效应器输出。后续只有在确定具体细胞群与突触证据后，才增加交互机制。

## 科学参考

- Morrison & Nakamura (2019), *Central nervous system circuits that control body temperature*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6397692/
- Romanovsky (2018), *Regulation of body temperature by the nervous system*, https://pmc.ncbi.nlm.nih.gov/articles/PMC6034117/
- Nakamura (2018), *Afferent pathways for autonomic and shivering thermoeffectors*, https://pubmed.ncbi.nlm.nih.gov/30454594/
- Crandall & González-Alonso (2022), *Human temperature regulation under heat stress in health, disease, and injury*, https://journals.physiology.org/doi/full/10.1152/physrev.00047.2021

## 测试

覆盖冷/温皮肤输入的通路分离、核心输入独立、同时输入保留、空输入、通道校验、tick顺序与reset。
