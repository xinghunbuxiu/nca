# DIALOGUE-TASKS-01 — evidence-bounded dialogue task execution

**Status: implemented prototype; narrow task grammar only.**

## Scope

The dialogue layer recognizes three explicit task forms:

- Summary: `总结一下` / `总结当前记录`
- Comparison: `比较 A 和 B`
- Evidence explanation: `解释为什么 A 需要 B` / `解释为什么 A 属于 B`

Task recognition is separate from the intent gate. A recognized request is routed as `TASK`, while its exact original text remains an immutable raw observation and the task result is returned as a separate cognition record.

## Execution contracts

- Summary lists stored facts and counts unresolved observations. It excludes the task command itself from the unresolved-content count.
- Comparison requires recorded facts for both named subjects. It reports shared and subject-specific recorded propositions; if either side has no evidence, it abstains.
- Explanation queries the existing symbolic inference engine and returns its proof chains. It does not invent causal explanations. Unknown and conflicting evidence remain explicit outcomes.

## Non-goals and limitations

- This is not open-domain task understanding or general natural-language understanding.
- It does not execute external actions, browse, calculate arbitrary expressions, or generate free-form prose.
- Comparison is currently exact-subject and exact-relation matching; it does not infer synonymy or semantic equivalence.
- “Why” is interpreted as “show the available proof path” only for the two supported relations. It is not causal reasoning.
- The grammar is intentionally small and must not be used to claim normal-chat parity.

## Validation

Regression tests cover summary with unresolved input, evidence-backed comparison, comparison abstention, traceable derived explanation, and refusal to invent a missing explanation. Passing tests establish only these exact behaviors.
