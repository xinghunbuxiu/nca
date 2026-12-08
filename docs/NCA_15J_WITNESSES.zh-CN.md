# NCA-1.5j — 独立见证者与采集事件声明

## 研究问题
签名证据谱系只能证明密钥持有者签署来源声明。能否要求采集者与另一个已登记来源共同签署同一采集事件，并检测缺失见证、事件内容不一致和批次内重放？

## 设计
采集事件绑定 event_id、evidence_id、claim_id、collector_source_id、witness_source_id、observed_at、nonce 和采集方法。采集者签署 COLLECTOR 角色，见证者签署 WITNESS 角色；两份签名必须覆盖相同事件字段。验证要求事件对应已验证 NCA-1.5i 谱系中的 OBSERVATION 记录。event_id 与 nonce 在本次验证批次内去重。

实现：nca/witness.py；测试：tests/test_witness.py；评价：experiments/evaluate_witness.py。

## 关键边界
双签名只证明两个受信密钥签署了同一事件声明。签署者可能串通；source_id 的现实身份依赖外部可信注册；observed_at 只是签名日期，不是可信时间戳；nonce/event_id 去重只在本次验证批次内有效，不能阻止跨批次重放。它不证明物理观察发生、主张真实或来源独立。没有接入可信传感器、外部时间戳、透明日志或 FactMemory。

## 儿童学习故事
一个观察员写下“我在操场看到了下雨”，另一个见证员共同签署“我见证了这次记录过程”。如果两个人签署的时间或证据编号不同，系统会发现不一致。但两个孩子也可能一起编故事；签名不能替代真正的观察。

动画：采集员与见证员分别签署同一事件；缺少一方签名被拒；重复编号被识别；最后展示“两个人签字”仍不等于事实已经证实。
互动问题：两个人都签字，是否就一定证明他们亲眼看到了同一件事？

## 实验命令
python -m unittest tests.test_witness -v
python -m experiments.evaluate_witness
