# Distributional Meaning Learner 01

Status: first executable unsupervised contextual-similarity prototype. Not sentence understanding.

## Mechanism

- Input: raw observation ID/text pairs plus candidate surfaces from an upstream boundary proposer.
- For each candidate occurrence, record the immediately adjacent left and right characters, including BOS/EOS.
- Build candidate-context co-occurrence counts and positive pointwise mutual information (PPMI) vectors.
- Compare candidate vectors with cosine similarity.
- No dictionary definitions, semantic labels, pretrained embeddings, neural network, or LLM are used.

## What this tests

Whether recurring surface candidates that appear in similar local contexts acquire more similar distributional representations than candidates with different contexts. The test corpus is a small authored diagnostic: 猫 and 狗 share several contexts; 汽车 appears in a different set.

## Limits

This is a deliberately small distributional-semantic baseline. It learns contextual substitutability, not grounded meaning. Antonyms, role-reversed terms, homonyms, and unrelated items used in the same contexts can receive high similarity. Immediate-character windows are weak context features. It does not parse sentences, infer predicates, understand requests, or support normal conversation.

The authored test is a code-path check, not natural-language evidence. Next work must compare wider context windows and context diversity, then use independently sourced and rights-cleared text with conversation/document-level splits and blinded evaluation.
