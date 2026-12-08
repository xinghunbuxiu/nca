# NCA Capability Dependency Graph v0.1

Status: Structural DAG validator and deterministic topological compiler implemented; remote CI validation pending.

## 1. Model

A workflow task is a named invocation slot pinned to an exact Capability version:

- `task_id`: unique identity within this graph;
- `capability_id`: logical capability identity;
- `version`: exact semantic version, never an implicit "latest";
- `depends_on`: task IDs whose outputs must be available first.

This graph captures data/control prerequisites between task invocations. It does not model Brain feedback, retry loops, or backtracking. Those belong to a bounded Cognitive State Machine.

## 2. Validation and compilation

`nca/capability_graph.py` provides:
- duplicate task ID rejection;
- strict task fields and semantic-version syntax;
- unknown dependency and self-dependency rejection;
- duplicate dependency rejection;
- cycle detection;
- deterministic Kahn topological ordering using a lexical priority queue;
- optional exact-version registry check requiring every dependency to be ACTIVE;
- normalized detached graph projection.

The topological order is deterministic even if input task order changes. Independent tasks may be parallelized by a future scheduler, but this module does not execute them.

## 3. Complexity

For V task vertices and E dependency edges:
- structural validation and adjacency construction: O(V + E), excluding input validation costs;
- topological ordering: O((V + E) log V) with the deterministic heap tie-break;
- memory: O(V + E).

Compilation should happen once per workflow definition/version and be cached by workflow digest. Do not re-run DAG compilation for each low-level capability call.

## 4. Files

- `nca/capability_graph.py`
- `tests/test_capability_graph.py`
- CI step: `Run NCA capability dependency DAG tests`

## 5. Limitations

- No persistent workflow catalog or signed workflow definition.
- No dataflow mapping between output fields and downstream input fields yet.
- No conditional edges, fan-in merge semantics, dynamic task expansion, or loop constructs.
- No execution scheduler, parallel executor, cancellation propagation, or retries.
- Optional registry validation checks status at compile time; a production Coordinator must re-check authorization/status at execution time to close time-of-check/time-of-use races.
