"""Version-pinned Capability dependency DAG validation and compilation.

The graph models task dependencies only. Cognitive feedback, retries, and
backtracking belong to the Brain state machine, not this DAG.
"""
from __future__ import annotations

import heapq
import re
from copy import deepcopy
from typing import Any, Iterable

from nca.capability_registry import (
    CapabilityNotFound, InMemoryCapabilityRegistry,
)


CAPABILITY_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)(?:-[0-9A-Za-z.-]+)?(?:\\+[0-9A-Za-z.-]+)?$")


class CapabilityGraphError(ValueError):
    """Base error for invalid capability dependency graphs."""


class CapabilityDependencyCycle(CapabilityGraphError):
    """Raised when the dependency graph contains a cycle."""


class InactiveCapabilityDependency(CapabilityGraphError):
    """Raised when a task depends on a capability version that is not ACTIVE."""


def validate_and_order(
    tasks: Iterable[dict[str, Any]],
    registry: InMemoryCapabilityRegistry | None = None,
) -> list[str]:
    """Validate a task DAG and return a deterministic topological order.

    Each task has task_id, capability_id, version, and optional depends_on.
    If registry is provided, every exact capability version must be ACTIVE.
    """
    if isinstance(tasks, (str, bytes, dict)):
        raise CapabilityGraphError("tasks must be an iterable of task objects")
    rows = list(tasks)
    if not rows:
        return []

    by_id: dict[str, dict[str, Any]] = {}
    for index, task in enumerate(rows):
        if not isinstance(task, dict):
            raise CapabilityGraphError(f"tasks[{index}] must be an object")
        allowed = {"task_id", "capability_id", "version", "depends_on"}
        required = {"task_id", "capability_id", "version"}
        missing, extra = required - task.keys(), task.keys() - allowed
        if missing:
            raise CapabilityGraphError(
                f"tasks[{index}] missing fields: {', '.join(sorted(missing))}"
            )
        if extra:
            raise CapabilityGraphError(
                f"tasks[{index}] unknown fields: {', '.join(sorted(extra))}"
            )
        task_id = task["task_id"]
        if not isinstance(task_id, str) or not task_id.strip() or len(task_id) > 160:
            raise CapabilityGraphError(f"tasks[{index}].task_id is invalid")
        if task_id in by_id:
            raise CapabilityGraphError(f"duplicate task_id: {task_id}")
        if (not isinstance(task["capability_id"], str)
                or not CAPABILITY_ID_RE.fullmatch(task["capability_id"])):
            raise CapabilityGraphError(f"tasks[{index}].capability_id is invalid")
        if (not isinstance(task["version"], str)
                or not SEMVER_RE.fullmatch(task["version"])):
            raise CapabilityGraphError(f"tasks[{index}].version must be semantic version")
        dependencies = task.get("depends_on", [])
        if (not isinstance(dependencies, list)
                or any(not isinstance(dep, str) or not dep.strip() for dep in dependencies)):
            raise CapabilityGraphError(f"tasks[{index}].depends_on must be an array of task IDs")
        if len(dependencies) != len(set(dependencies)):
            raise CapabilityGraphError(f"tasks[{index}].depends_on contains duplicates")
        by_id[task_id] = {
            "task_id": task_id,
            "capability_id": task["capability_id"],
            "version": task["version"],
            "depends_on": list(dependencies),
        }

    indegree = {task_id: 0 for task_id in by_id}
    dependents = {task_id: [] for task_id in by_id}
    for task_id, task in by_id.items():
        for dependency in task["depends_on"]:
            if dependency not in by_id:
                raise CapabilityGraphError(
                    f"task {task_id!r} depends on unknown task {dependency!r}"
                )
            if dependency == task_id:
                raise CapabilityDependencyCycle(f"task {task_id!r} depends on itself")
            indegree[task_id] += 1
            dependents[dependency].append(task_id)

        if registry is not None:
            try:
                registered = registry.get(task["capability_id"], task["version"])
            except CapabilityNotFound as exc:
                raise InactiveCapabilityDependency(
                    f"{task['capability_id']}@{task['version']} is not registered"
                ) from exc
            if registered.status != "ACTIVE":
                raise InactiveCapabilityDependency(
                    f"{task['capability_id']}@{task['version']} status is {registered.status}, not ACTIVE"
                )

    # Heap ordering makes output stable regardless of input task ordering.
    ready = [task_id for task_id, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    ordered: list[str] = []
    while ready:
        current = heapq.heappop(ready)
        ordered.append(current)
        for dependent in sorted(dependents[current]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(ordered) != len(by_id):
        cyclic = sorted(task_id for task_id, degree in indegree.items() if degree > 0)
        raise CapabilityDependencyCycle(
            "dependency cycle detected among tasks: " + ", ".join(cyclic)
        )
    return ordered


def normalized_graph(tasks: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a detached, stable task representation after structural validation."""
    rows = list(tasks)
    order = validate_and_order(rows)
    by_id = {row["task_id"]: row for row in rows}
    return [
        {
            "task_id": task_id,
            "capability_id": by_id[task_id]["capability_id"],
            "version": by_id[task_id]["version"],
            "depends_on": sorted(by_id[task_id].get("depends_on", [])),
        }
        for task_id in order
    ]
