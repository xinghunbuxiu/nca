# NCA-1.5b — Conservative Chinese Utterance-Intent Gate

## Question
Can a deterministic pre-parser gate prevent questions, reported speech, conditionals, uncertainty, and bare nominal copulas from being treated as ordinary facts?

## Design
\`nca.intent.classify_intent\` detects finite surface cues for QUESTION, REPORTED, CONDITIONAL, UNCERTAIN, AMBIGUOUS, or DECLARATIVE. \`parse_sentence\` consults this gate before existing extraction templates. Non-declarative and ambiguous inputs produce no Fact. The gate does not judge truth.

## Evaluation
A newly authored 16-example corpus is stored in \`data/nca_1_5b_intent_corpus.jsonl\` (6 train, 10 held-out test). It covers supported facts, questions, reported claims, conditionals, uncertainty, and bare-copula ambiguity. Run \`python -m experiments.evaluate_chinese_intent\`.

## Limitations
Finite markers and prefixes can miss paraphrases, embedded clauses, quotations, and domain-specific ambiguity. The bare-copula heuristic may reject valid identity statements. This is not general Chinese intent understanding. The small corpus is a mechanism check, not a population benchmark.

## Next
Measure false rejection on valid copular statements using a new controlled corpus, without changing held-out examples.


## Measured results (Actions run #77)

On the newly authored 16-example corpus (6 train, 10 held-out test):
- Four supported declarative facts were extracted exactly (2 train, 2 test).
- Extraction precision: 1.00 (4/4); recall: 1.00 (4/4).
- Unsupported rejection: 1.00 (10/10).
- Ambiguous bare-copula rejection: 1.00 (2/2).
- No unsafe acceptances or false rejections occurred in this small corpus.

This is a deliberately narrow mechanism check with examples aligned to the finite rules. It is not evidence of broad Chinese intent understanding or statistical generalization.

The original NCA-1.5a corpus was also re-evaluated after the gate:
- Precision 0.9231 (12 exact / 13 accepted); recall 1.00 (12/12).
- Unsupported rejection 1.00 (4/4).
- Ambiguous rejection 0.75 (3/4): the descriptive copula `苹果是红色的。` remains accepted even though the corpus labels it ambiguous.
- The gate initially rejected `法国的首都是巴黎。` because the substring `首都是` contains the character `是`. This false rejection exposed an overlap between the capital relation and the bare-copula heuristic. The guard was corrected to exempt the explicit `首都是` relation, and the full CI then passed.

The first implementation CI run #74 failed because an old NCA-1.5a test asserted that known unsafe acceptances must remain present. That assertion tested historical parser behavior, not evaluator correctness. It was replaced with a neutral integrity/range check; the historical baseline artifact remains unchanged. The separate NCA-1.5a baseline JSON continues to preserve the pre-gate measurements.
