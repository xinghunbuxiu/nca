"""Budget-gated orchestration for provider-backed learning actions.

The budget reservation is durably appended before provider lifecycle STARTED.
This is a single-writer local reference integration, not distributed exactly-once.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt,
    ExternalLearningActionRequest,
    LearningProviderProtocolError,
    ProviderCapabilities,
    UsageMeasure,
    authorize_external_learning_action,
)
from nca.learning_provider_lifecycle import (
    ProviderLifecycleError,
    ProviderLifecycleEventWriter,
    ProviderOutcomeUnknown,
    execute_provider_learning_action,
)
from nca.learning_usage_budget_persistence import (
    LearningUsageBudgetPersistenceError,
    PersistentLearningUsageBudget,
)


class BudgetedProviderExecutionError(ValueError):
    pass


@dataclass(frozen=True)
class BudgetedProviderExecution:
    receipt: ExternalLearningActionReceipt
    remaining_budget: dict[tuple[str, str], int]


def execute_budgeted_provider_learning_action(
    *,
    request: ExternalLearningActionRequest,
    capabilities: ProviderCapabilities,
    available_permissions: tuple[str, ...],
    invoke,
    archive: KnowledgeArchive,
    event_writer: ProviderLifecycleEventWriter,
    budget: PersistentLearningUsageBudget,
) -> BudgetedProviderExecution:
    """Reserve budget durably, invoke once, then settle or retain the reservation.

    Provider lifecycle and budget must share the same event-ledger instance so
    recovery can inspect their ordered events in one append-only stream.
    """
    if not isinstance(event_writer, ProviderLifecycleEventWriter):
        raise BudgetedProviderExecutionError("event_writer must be ProviderLifecycleEventWriter")
    if not isinstance(budget, PersistentLearningUsageBudget):
        raise BudgetedProviderExecutionError("budget must be PersistentLearningUsageBudget")
    if budget.event_ledger is not event_writer.ledger:
        raise BudgetedProviderExecutionError("budget and provider lifecycle must share one event ledger")
    if not isinstance(archive, KnowledgeArchive):
        raise BudgetedProviderExecutionError("archive must be KnowledgeArchive")
    if not callable(invoke):
        raise BudgetedProviderExecutionError("invoke must be callable")

    try:
        preflight = authorize_external_learning_action(
            request=request,
            capabilities=capabilities,
            available_permissions=available_permissions,
            remaining_budget_by_measure=budget.projection.remaining(),
        )
        if preflight.get("authorized") is not True:
            raise BudgetedProviderExecutionError("provider action was not authorized")
        budget.reserve(
            operation_id=request.operation_id,
            maximum_usage=request.maximum_billable_usage,
        )
    except (LearningProviderProtocolError, LearningUsageBudgetPersistenceError) as exc:
        raise BudgetedProviderExecutionError(str(exc)) from exc

    try:
        receipt = execute_provider_learning_action(
            request=request,
            capabilities=capabilities,
            invoke=invoke,
            archive=archive,
            event_writer=event_writer,
        )
    except ProviderOutcomeUnknown:
        budget.mark_unknown(operation_id=request.operation_id)
        raise
    except ProviderLifecycleError:
        # If STARTED was never durably recorded, the provider was not invoked.
        # Otherwise preserve the full reservation: the external outcome is unclear.
        try:
            state = event_writer.inspect(operation_id=request.operation_id)["state"]
        except ProviderLifecycleError:
            raise
        if state == "NOT_STARTED":
            zero_usage = tuple(
                UsageMeasure(item.metric, 0, item.unit)
                for item in request.maximum_billable_usage
            )
            budget.settle(
                operation_id=request.operation_id,
                actual_usage=zero_usage,
            )
        else:
            budget.mark_unknown(operation_id=request.operation_id)
        raise

    budget.settle(
        operation_id=request.operation_id,
        actual_usage=receipt.actual_usage,
    )
    return BudgetedProviderExecution(
        receipt=receipt,
        remaining_budget=budget.projection.remaining(),
    )
