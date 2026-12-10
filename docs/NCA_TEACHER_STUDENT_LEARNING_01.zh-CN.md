# NCA Teacher–Student Learning Model 01

## Decision

NCA is trained as a student under a teacher-led curriculum before it is expected to conduct open-ended research. The teacher supplies the learning material, lesson objective, exercises, and corrective feedback. NCA studies, attempts the exercises, receives feedback, revises its understanding, and is tested on unseen examples.

This is a staged learning policy, not a claim that NCA currently understands natural language.

## Roles

- **Teacher:** selects and supplies material, defines the current learning objective, prepares exercises, reviews submissions, explains errors, and decides what to teach next.
- **Student (NCA):** processes the supplied material, records its own attempt, answers without copying the exercise answer, uses feedback to revise, and completes transfer exercises.
- **Material:** the knowledge being taught. It must remain separate from the reusable learning procedure.
- **Learning procedure:** the reusable sequence of study, attempt, feedback, revision, and assessment. It must not contain domain facts or prewritten answers.

The teacher may be a human or an explicitly declared external model. A model-generated answer is not silently treated as a verified fact.

## Teaching progression

1. **Symbols and sound notation:** recognize written symbols and their notation. Actual pronunciation learning requires audio input/output and cannot be claimed from text-only tests.
2. **Words:** connect a written form to one or more meanings, with ambiguity retained where the material gives multiple senses.
3. **Word combinations:** learn how component words combine and where the combined meaning differs from a literal sum.
4. **Sentences:** understand who/what, action or relation, objects, negation, time, and conditions as expressed by the sentence.
5. **Paragraphs:** connect sentences, references, sequence, contrast, and cause.
6. **Articles:** identify topic, main claims, supporting explanations, scope, and what the text does not establish.
7. **Guided independent learning:** NCA proposes a learning question or next exercise, but the teacher still selects and reviews the path.
8. **Open learning:** only after repeated transfer success may NCA use search engines and model consultation under explicit source and review rules.

Progression is based on demonstrated capability, not a fixed number of lessons or a single score. A student may revisit an earlier stage.

## Per-lesson cycle

1. Teacher supplies material and a bounded objective.
2. NCA studies the material and records what it believes it has learned.
3. Teacher supplies exercises that test recall, distinction, contextual use, and transfer as appropriate to the current stage.
4. NCA submits answers independently.
5. Teacher reviews each answer, distinguishes correct, incomplete, incorrect, and not-yet-assessable work, and explains why.
6. NCA revises the relevant understanding and submits corrections.
7. Teacher gives a delayed or unseen transfer exercise.
8. The result and the teacher's reasoning are retained as learning history. Failed attempts are not overwritten.

A passing result on memorized examples is insufficient. The teacher should vary surface wording and context to test whether the learned relationship transfers.

## Assessment discipline

- Do not require advanced uncertainty, hypothesis, or evidence-audit behavior from a beginner.
- Do not label every unspecified field as an error. An omission matters only relative to the lesson objective and the teacher's assessment.
- Distinguish exposure, recall, comprehension, contextual use, and transfer; do not collapse them into one mastery flag.
- Do not let the learner grade its own answer as correct without an independent review criterion.
- Preserve the original answer, teacher feedback, corrected answer, and later transfer result.
- An answer supplied by the teacher is teaching feedback, not independent evidence that the domain claim is true.
- Do not use search or an LLM as a crutch in the beginner stages. The teacher supplies the curriculum.

## Current material audit

The existing `data/lexicon/starter_zh_en.json` is a 54-entry bilingual starter seed, not a Chinese or English dictionary. It supports basic lookup and component-to-word indexing only.

It is not yet a suitable first literacy curriculum because:
- entries do not provide Pinyin or pronunciation media;
- entries do not provide example sentences or contextual contrasts;
- some entries have multiple senses but the data does not model sense-level distinctions;
- the English entry `bird` has a Chinese translation `鸟`, but the corresponding Chinese entry is absent.

Therefore the current lexicon must not be presented as a completed language course. It can remain a small vocabulary fixture while a properly structured teacher-supplied curriculum is prepared.

## First implementation boundary

The first teaching implementation should support one bounded lesson end to end:
- teacher-supplied material and objective;
- teacher-authored exercise prompts;
- an immutable student submission;
- teacher-authored item-level feedback and correction guidance;
- a revised submission linked to the original;
- an unseen transfer exercise and recorded result.

It should not implement autonomous grading, open-ended semantic interpretation, search, model consultation, or automatic advancement between stages. Those are later capabilities and require separate experiments.

## Acceptance criteria

A teaching-cycle test is successful only if it demonstrates that:
1. the lesson material and learning procedure are stored separately;
2. the learner's original answer is preserved;
3. teacher feedback is tied to the exact answer and exercise item;
4. revision does not overwrite the original attempt;
5. an unseen transfer item can be assessed separately from memorized recall;
6. the system does not claim semantic understanding or mastery merely because a record was stored.

