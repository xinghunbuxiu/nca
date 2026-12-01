# NCA-1.5m — 节点回执链头的独立锚定与交换

## 研究问题

能否让另一个节点保存某个 retainer 回执链头的签名证据，以便日后比较它重新展示的历史？如果 retainer 展示旧前缀，我们究竟能证明什么？

## 协议

1. 节点 A 生成 NCA-1.5l 定义的签名回执链。
2. 见证节点 B 收到一条回执信封，并使用注册的 retainer 公钥验证其签名。
3. B 签署 head attestation，包含完整回执信封、信封哈希、回执序号、账本身份和检查点链头字段。
4. B 独立保存自己的 attestation 签名链；不同见证节点分别保存自己的副本。
5. 验证器验证 A 当前展示的回执链、每个见证节点的 attestation 链，以及内嵌 retainer 回执的签名。
6. 验证器将当前展示的回执链头与同一账本上已被见证的最高回执序号进行比较。

实现：`nca/receipt_head_anchors.py`。测试：`tests/test_receipt_head_anchors.py`。评价器：`experiments/evaluate_receipt_head_anchors.py`。

## 状态

- `MATCHES_ATTESTED_HEAD`：当前链头哈希与独立见证的回执信封完全一致。
- `BEHIND_PREVIOUSLY_ATTESTED_HEAD`：当前展示的是一个有效旧前缀，低于见证节点之前保留的链头。这证明当前展示落后，但无法区分传输缺失和物理存储回退。
- `UNANCHORED_NEW_HEAD`：当前链头比所有收到的见证记录都新，需要其他节点独立保留。
- `RETAINER_EQUIVOCATION`：retainer 对同一回执序号签署了不同信封。
- `WITNESS_VIEW_REGRESSION`：见证节点后来签署了一个较低序号的 retainer 回执观察。
- `INCOMPLETE_WITNESSES`：配置的见证节点没有全部提供记录。
- `NO_EXTERNAL_HEAD_ANCHOR`：没有有效的外部链头见证。
- `INVALID_WITNESS_CHAIN` / `INVALID_WITNESS_ATTESTATION`：见证链或 attestation 绑定无效。

## 安全边界

- 见证签名只能证明某个密钥签署了 attestation，不能证明见证节点真的持久保存了信封，也不能证明见证节点诚实。
- 当前展示的有效旧前缀低于已见证链头，说明展示落后；但无法确定原因。网络延迟、传输不完整、节点离线恢复和存储回退都可能造成这种现象。
- 如果同一 retainer 序号出现不同信封，且两份信封都通过 retainer 注册密钥的签名验证，则构成签名声明 equivocation 的证据。但没有可信顺序证据时，不能确定哪个版本先被实际提供。
- 当前展示的链头比所有见证都新，只能说明尚未锚定，不能判为无效。
- 见证身份和公钥注册表仍是可信输入。不同 source_id 不证明现实世界独立。
- 尚无节点发现、网络传输、真实持久存储、quorum、共识、拜占庭容错、可信时间戳或 FactMemory 集成。
- `rollback_proven` 和 `independence_proven` 始终为 false。

## 实验

运行 `python -m unittest tests.test_receipt_head_anchors -v` 和 `python -m experiments.evaluate_receipt_head_anchors`。测试使用临时生成密钥和机制用例，不代表真实网络节点实验。

## 儿童学习故事

图书馆 A 请图书馆 B 保存一张密封并签名的借阅记录末页。后来 A 拿出一张更旧的末页。B 可以说：“这张比我保存的那张旧。”但 B 无法知道 A 是丢了后面的纸、还没同步，还是有人把存储回退了。

动画分镜：① 图书馆 A 把第8页回执交给 B；② B 签名并保存副本；③ A 后来只拿出第5页；④ B 比较后标记“比之前见证的记录旧”；⑤ 屏幕列出“离线 / 传输不完整 / 存储回退”三个尚不能确定的原因。

互动问题：知道页码更旧，就能知道它为什么缺失吗？不能。图书馆故事是教学类比，不是密码学实现。
