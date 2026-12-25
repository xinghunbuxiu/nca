# Distributional Meaning Learner 03 — Occurrence-level Context Groups

The previous implementation collapsed every use of a surface into one vector. This version retains each occurrence as an independent offset-aware character-context vector and groups uses with deterministic greedy complete-link cosine clustering.

The learner receives raw observations and candidate surfaces only. It receives no dictionary, pretrained embeddings, semantic labels, neural network, or LLM. Candidate discovery remains an upstream dependency.

This demonstrates preservation and deterministic grouping of occurrence contexts under a configured threshold. It does not establish that clusters correspond to real word senses. Results depend on corpus composition, window size, and threshold. Similar contexts can merge different senses; sparse contexts can split one sense. The authored 苹果 fixture is a smoke test only, not natural-language evidence. No synonymy, antonymy, role assignment, sentence understanding, or normal dialogue claim is supported.

A valid next evaluation requires independently adjudicated occurrence annotations on held-out, rights-cleared natural text. Do not download corpora before license, consent, privacy, redistribution, and preprocessing terms are reviewed.
