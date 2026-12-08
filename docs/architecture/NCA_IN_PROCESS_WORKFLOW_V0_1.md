# NCA In-Process Workflow Executor v0.1

## Purpose

The workflow executor runs a validated Capability task DAG serially through
`InProcessDispatcher`. It is a deterministic, fail-fast orchestration adapter,
not the Brain state machine or a distributed scheduler.

## Task and data contract

Tasks use the graph contract: `task_id`, `capability_id`, exact `version`,
and optional `depends_on`. The graph is validated against the dispatcher's
registry before execution; every referenced exact version must be ACTIVE.

Initial inputs are supplied as an object keyed by task ID. Data dependencies
are never inferred from matching field names. Each mapping must explicitly
declare exactly:

- `from_task`: an immediate dependency of the destination task
- `from_path`: an array of object keys to read from that task's output
- `to_task`: destination task ID
- `to_field`: one top-level field in the destination input object

A destination field may be bound only once and may not also be supplied in
that task's initial input. Missing source paths are workflow configuration
errors; they are not converted into successful empty values.

## Execution and trace

- Tasks execute serially in deterministic topological order.
- Every capability invocation rechecks ACTIVE status through the dispatcher.
- All task executions share one workflow ID and trace ID.
- When a task has exactly one dependency, its execution envelope records that
  dependency's execution ID as parent. For multiple dependencies the envelope
  parent is left unset because the current envelope schema supports one parent;
  the workflow result retains task-level execution records and the DAG is the
  authoritative dependency relation.
- The first failed execution stops the workflow. Later topological tasks are
  reported as blocked and are not invoked.
- The result includes order, per-task ExecutionResult, successful outputs,
  failed task ID, and blocked task IDs.

## Limitations

No parallel scheduling, retry, compensation, conditional edges, loops,
cognitive feedback, durable workflow journal, distributed leases, cancellation,
remote workers, automatic schema_ref validation, or dynamic DAG expansion is
implemented. A mapping error discovered after an upstream task runs raises
WorkflowError; durable recovery/resume is not yet provided.

## Example

```python
result = executor.run(
    tasks,
    inputs={"read": {"source": "  Hello NCA  "}},
    bindings=[
        {"from_task": "read", "from_path": ["article"],
         "to_task": "clean", "to_field": "text"},
    ],
)
```
