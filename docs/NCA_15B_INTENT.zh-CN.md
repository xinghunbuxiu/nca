# NCA-1.5b — 保守型中文表达意图门控

## 研究问题
能否用确定性的前置判断，避免事实解析器把疑问、转述、条件、不确定表达和名词系词歧义当成普通事实？

## 设计
新增 \`nca.intent.classify_intent\`，根据有限表层线索识别 QUESTION、REPORTED、CONDITIONAL、UNCERTAIN、AMBIGUOUS、DECLARATIVE。\`parse_sentence\` 在原有事实模板前先经过门控。非陈述和歧义输入不产生 Fact。门控不判断陈述真假。

## 评价
新增 16 条项目原创语料 \`data/nca_1_5b_intent_corpus.jsonl\`，6 条 train、10 条 held-out test，覆盖明确事实、疑问、转述、条件、不确定表达和名词系词歧义。运行 \`python -m experiments.evaluate_chinese_intent\`。

## 局限
有限标记词和句首前缀可能漏掉改写、嵌套分句、引号和领域歧义。名词系词启发式可能拒绝有效的同一性陈述。这不是通用中文意图理解。小语料只用于机制检查，不是总体能力基准。

## 下一步
用新的受控语料测量有效系词陈述的误拒绝，不修改已有 held-out 样本。
