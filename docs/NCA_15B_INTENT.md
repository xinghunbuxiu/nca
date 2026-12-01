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
