# NCA Development Log

Chronological, append-only research history. New entries go at the top. Do not rewrite history to make the project look more successful.

## 2026-12-01 — Durable development memory established

### Research question
How can NCA learn useful combinations of supplied features without treating a narrow rule-learning experiment as general understanding?

### Decomposition
- Keep the existing single-feature learner as a baseline.
- Enumerate bounded combinations of input features.
- Require minimum support and precision before accepting a rule.
- Test whether a combination can be useful when its individual features are insufficient.
- Keep training and held-out evaluation separate.
- Record the limits of feature discovery.

### Design decision
NCA-1.1 implements bounded combination-rule learning. NCA-1.2 is planned to investigate automatic selection of informative feature combinations from supplied, labeled examples. Feature discovery remains an internal learning capability of the single NCA core.

### Existing implementation evidence
- NCA-1.1 implementation: `nca/combination.py`
- NCA-1.1 tests: `tests/test_combination.py`
- NCA-1.1 scope: `docs/NCA_11_COMBINATION.md`
- Verified CI run: https://github.com/xinghunbuxiu/nca/actions/runs/46593509769
- Verified head commit: `31215ca27bbe2ca2c81daa46888f7e8fbcca7921`

### Experiment observation
In the constructed test dataset, each of two features alone had 75% precision and failed the 0.8 acceptance threshold, while their pair had support 3 and 100% precision. The learner accepted the pair and rejected the insufficient single-feature rule.

### Interpretation and limits
This demonstrates the bounded combination-selection mechanism on a deliberately constructed synthetic dataset only. It does not show that NCA can extract features from raw Chinese text, discover semantic concepts, infer causality, or generalize to arbitrary real-world data.

### Learning-story seed
A child-friendly analogy: imagine two clues on separate cards. Either clue alone can point to more than one answer, but seeing both clues together can narrow the answer. The computer is not magically understanding the world; it is checking which clue combinations worked in the examples it was taught.

Possible animation scenes:
1. Show a pile of labeled example cards.
2. Show clue A and clue B separately; each points to mixed answers.
3. Put A and B together; the examples now mostly point to one answer.
4. Show a new card and ask the learner whether both clues are present.
5. Explain that the result is only as trustworthy as the examples.

### Next question
Can NCA-1.2 automatically rank and select useful feature combinations while controlling search size and overfitting, and can it outperform the single-feature baseline on a separate held-out set?

---

## Earlier milestones summarized from verified project history

- **NCA-0.7:** finite-pattern Chinese fact extraction and evidence-backed fact queries. It is not general Chinese understanding.
- **NCA-0.8:** bounded IS_A transitivity and REQUIRES inheritance with evidence chains. It is not open-ended reasoning.
- **NCA-0.9:** supervised single-feature rule induction with held-out evaluation.
- **NCA-1.0:** incremental observation and rule revision, with append-only examples and JSON snapshot/restore.
- **NCA-1.1:** bounded feature-combination rule induction, with support, precision, provenance, conflict, and unknown handling.

The detailed original scope documents and source code remain the authoritative evidence for these milestones. This summary is a navigation aid, not a substitute for them.
