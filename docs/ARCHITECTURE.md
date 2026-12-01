# NCA Architecture Baseline

## 1. Authority model

NCA has one central cognitive core. It owns the current task state, selects which memory to retrieve, evaluates candidate explanations, decides what to ask or test next, and produces the final answer or an explicit unknown.

There are no peer agents with independent goals or final decision authority.

## 2. Internal cognitive functions

These are modules inside one core, not separate agents:

- Input interpretation
- Working state
- Evidence and long-term memory
- Association and retrieval
- Hypothesis generation and evaluation
- Planning and information selection
- Learning and revision
- Output and uncertainty reporting

The module boundaries are hypotheses for engineering and experimentation, not claims that they reproduce human cognition.

## 3. Subordinate nodes

Future helper nodes may provide bounded capabilities such as:
- replicated or distributed storage;
- indexed retrieval;
- deterministic computation;
- data conversion;
- tool execution;
- independent verification of a narrowly specified result.

A helper returns data plus provenance. The central core remains responsible for interpreting it and deciding whether to use it.

## 4. Portability

The cognitive state must be serializable independently of the machine running the core. A future implementation should define a versioned state format and test save/restore equivalence. Physical node identity must not be confused with cognitive identity.

## 5. Initial implementation constraints

- Python standard library first.
- CPU-only.
- Offline deterministic tests.
- No pretrained embeddings or hidden model downloads.
- Explicit data schemas and provenance.
- Avoid premature distributed infrastructure: prove the single-machine core first.

## 6. Research sequence

1. Establish reproducible engineering and evaluation baseline.
2. Define evidence/fact representation and provenance.
3. Parse a deliberately limited subset of Chinese sentences into structured claims.
4. Retrieve and answer questions only from supported evidence.
5. Add compositional inference with contradiction and uncertainty handling.
6. Test generalization on held-out data and adversarial cases.
7. Only then evaluate distributed memory/helper nodes.
