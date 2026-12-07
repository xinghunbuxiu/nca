"""Deterministic, fail-fast DAG workflow execution over the in-process dispatcher."""
from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass
from typing import Any, Iterable

from nca.capability_graph import validate_and_order
from nca.in_process_dispatcher import ExecutionResult, InProcessDispatcher


class WorkflowError(ValueError):
    pass


@dataclass(frozen=True)
class WorkflowResult:
    workflow_id: str
    trace_id: str
    order: tuple[str, ...]
    executions: dict[str, ExecutionResult]
    outputs: dict[str, dict[str, Any]]
    failed_task_id: str | None
    blocked_task_ids: tuple[str, ...]

    @property
    def succeeded(self) -> bool:
        return self.failed_task_id is None


def _read_path(value: Any, path: list[str]) -> Any:
    current = value
    for part in path:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise WorkflowError(f"source output path does not exist: {'.'.join(path)}")
    return copy.deepcopy(current)


class InProcessWorkflowExecutor:
    """Executes a validated DAG serially; data mappings are always explicit.

    A binding has exactly: from_task, from_path (array of object keys),
    to_task, and to_field (one top-level input key). Bindings may only read
    from a direct dependency of the destination task.
    """

    def __init__(self, dispatcher: InProcessDispatcher) -> None:
        self.dispatcher = dispatcher

    def run(
        self,
        tasks: Iterable[dict[str, Any]],
        *,
        inputs: dict[str, dict[str, Any]] | None = None,
        bindings: list[dict[str, Any]] | None = None,
        workflow_id: str | None = None,
        trace_id: str | None = None,
        config: dict[str, Any] | None = None,
    ) -> WorkflowResult:
        rows = list(tasks)
        order = validate_and_order(rows, self.dispatcher.registry)
        by_id = {row["task_id"]: row for row in rows}
        if inputs is not None and not isinstance(inputs, dict):
            raise WorkflowError("inputs must be an object keyed by task_id")
        base_inputs = {} if inputs is None else copy.deepcopy(inputs)
        unknown_inputs = set(base_inputs) - set(by_id)
        if unknown_inputs:
            raise WorkflowError("inputs contain unknown task IDs: " + ", ".join(sorted(unknown_inputs)))
        for task_id, payload in base_inputs.items():
            if not isinstance(payload, dict):
                raise WorkflowError(f"input for task {task_id!r} must be an object")

        if bindings is not None and not isinstance(bindings, list):
            raise WorkflowError("bindings must be an array")
        rows_bindings = [] if bindings is None else copy.deepcopy(bindings)
        by_target: dict[str, list[dict[str, Any]]] = {task_id: [] for task_id in by_id}
        occupied: set[tuple[str, str]] = set()
        for index, binding in enumerate(rows_bindings):
            if not isinstance(binding, dict) or set(binding) != {"from_task", "from_path", "to_task", "to_field"}:
                raise WorkflowError(f"bindings[{index}] must contain exactly from_task, from_path, to_task, to_field")
            source, target = binding["from_task"], binding["to_task"]
            path, field = binding["from_path"], binding["to_field"]
            if source not in by_id or target not in by_id:
                raise WorkflowError(f"bindings[{index}] references an unknown task")
            if source not in by_id[target].get("depends_on", []):
                raise WorkflowError(f"binding source {source!r} must be a direct dependency of {target!r}")
            if (not isinstance(path, list) or any(not isinstance(p, str) or not p for p in path)
                    or not isinstance(field, str) or not field):
                raise WorkflowError(f"bindings[{index}] has an invalid path or destination field")
            slot = (target, field)
            if slot in occupied:
                raise WorkflowError(f"multiple bindings target {target!r}.{field}")
            if field in base_inputs.get(target, {}):
                raise WorkflowError(f"binding destination {target!r}.{field} conflicts with supplied input")
            occupied.add(slot)
            by_target[target].append(binding)

        run_id = workflow_id or "workflow:" + uuid.uuid4().hex
        trace = trace_id or "trace:" + uuid.uuid4().hex
        executions: dict[str, ExecutionResult] = {}
        outputs: dict[str, dict[str, Any]] = {}
        failed_task = None
        blocked: tuple[str, ...] = ()

        for task_id in order:
            task = by_id[task_id]
            payload = copy.deepcopy(base_inputs.get(task_id, {}))
            for binding in by_target[task_id]:
                source_output = outputs[binding["from_task"]]
                payload[binding["to_field"]] = _read_path(source_output, binding["from_path"])
            dependencies = task.get("depends_on", [])
            parent_id = (executions[dependencies[0]].envelope["execution_id"]
                         if len(dependencies) == 1 else None)
            result = self.dispatcher.invoke(
                task["capability_id"], task["version"], payload,
                trace_id=trace, parent_execution_id=parent_id,
                workflow_id=run_id, config=config,
            )
            executions[task_id] = result
            if not result.envelope["status"] == "SUCCEEDED":
                failed_task = task_id
                position = order.index(task_id)
                blocked = tuple(order[position + 1:])
                break
            outputs[task_id] = copy.deepcopy(result.output)

        return WorkflowResult(
            workflow_id=run_id, trace_id=trace, order=tuple(order),
            executions=executions, outputs=outputs,
            failed_task_id=failed_task, blocked_task_ids=blocked,
        )
