# NCA-1.5a — Chinese Fact Corpus and Annotation Protocol

## Research question
Can the existing finite Chinese parser extract exact structured facts, and can it reject unsupported or ambiguous sentences? This milestone establishes a measuring instrument; it does not improve the parser or claim general Chinese understanding.

## Corpus
- `data/nca_1_5a_corpus.jsonl`: 20 project-authored examples; no third-party text copied.
- 12 supported fact statements, 4 unsupported statements, 4 ambiguous statements.
- Every record has a stable ID, fixed train/test split, provenance, phenomenon label, and manually authored gold annotation.
- The split constrains future parser development. The current parser has no fitting stage; do not tune against test rows.

## Annotation
Each record contains `id`, `split`, `sentence`, `source`, `rights`, `gold_status`, `gold_fact`, and `phenomenon`. Gold facts specify subject, canonical relation, object, and polarity. They annotate extraction, not external truth. This corpus is a parser fixture, not an authoritative knowledge base.

## Metrics
Run `python -m experiments.evaluate_chinese_corpus`.
- Precision = exact gold facts / all parser-accepted facts.
- Recall = exact gold facts / all supported gold examples.
- Unsupported rejection rate = rejected unsupported examples / all unsupported examples.
- Ambiguous rejection rate = rejected ambiguous examples / all ambiguous examples.
- Exact match requires subject, relation, object, and polarity to match.
- Ambiguous acceptances are reported separately, never silently counted as correct.
The evaluator reports aggregate and train/test counts and never changes parser rules or memory.

## Interpretation and boundaries
A small authored corpus diagnoses only this finite grammar. Accepting `苹果是水果` reveals that generic `是` cannot currently distinguish description, identity, and class membership. Do not improve the score by relabeling or deleting hard cases.

This milestone evaluates sentence-to-fact extraction only. A later inference experiment must supply gold facts directly and evaluate held-out compositional queries separately. Parser errors are not inference errors; a correctly extracted statement is not thereby proven true.

Twenty examples cannot estimate broad Chinese performance, dialect coverage, or domain transfer. Entity normalization is currently exact surface trimming only. Next: inspect every false acceptance and design a bounded entity-normalization experiment without tuning on held-out examples.

## Measured baseline (Actions run #71)

On the 20-example authored corpus, the unchanged NCA-0.7 parser accepted 16 examples and produced 12 exact facts:
- Precision: 0.75 (12/16).
- Recall: 1.00 (12/12 supported examples).
- Unsupported rejection: 0.50 (2/4).
- Ambiguous rejection: 0.50 (2/4).
- Train split: 10 exact facts among 14 examples; 2 ambiguous acceptances.
- Test split: 2 exact facts among 6 examples; 2 unsafe acceptances.

False acceptances are informative:
- `有人说巴黎位于法国。` is parsed as though the whole prefix `有人说巴黎` were the subject.
- `猫为什么需要水？` is parsed as a declarative REQUIRES fact because the pattern matches a substring shape without recognizing the causal-question intent.
- `苹果是水果。` and `苹果是红色的。` are accepted by the generic copula template despite being marked ambiguous in this corpus.

This is a diagnostic baseline on 20 authored examples, not a population estimate. The two unsafe acceptances occur in the held-out split; do not tune against these test examples. The next parser change should be motivated by a general rule (e.g. reject interrogative intent and reported-speech framing), then evaluated on a newly authored test set.
