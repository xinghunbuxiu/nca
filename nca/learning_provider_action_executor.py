"""Bridge provider-backed actions into the bounded learning decision controller.

Provider request construction, response interpretation, and controller-cost
projection remain injected policies. This module never creates assessments.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_action_review import ObservedLearningAction
from nca.learning_action_selection import LearningActionOption
from nca.learning_budgeted_provider_executor import execute_budgeted_provider_learning_action
from nca.learning_decision_cycle import LearningActionExecution
from nca.learning_provider_lifecycle import (
    ProviderLifecycleEventWriter, ProviderOutcomeUnknown,
)
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt, ExternalLearningActionRequest,
    ProviderCapabilities, UsageMeasure,
)
from nca.learning_usage_budget_persistence import PersistentLearningUsageBudget


class ProviderActionExecutorError(ValueError):
    pass


@dataclass(frozen=True)
class ProviderLearningArtifacts:
    artifact_types: tuple[str, ...]
    evidence_candidates: tuple[dict, ...]


RequestBuilder = Callable[[LearningActionOption, tuple, KnowledgeArchive], ExternalLearningActionRequest]
ProviderInvoker = Callable[[ExternalLearningActionRequest], ExternalLearningActionReceipt]
ArtifactExtractor = Callable[[LearningActionOption, tuple, ExternalLearningActionRequest, ExternalLearningActionReceipt, KnowledgeArchive], ProviderLearningArtifacts]
ControllerCostProjector = Callable[[LearningActionOption, ExternalLearningActionReceipt], int]


def build_budgeted_provider_action_executor(
    *,
    capabilities: ProviderCapabilities,
    available_permissions: tuple[str, ...],
    invoke: ProviderInvoker,
    build_request: RequestBuilder,
    extract_artifacts: ArtifactExtractor,
    project_controller_cost: ControllerCostProjector,
    archive: KnowledgeArchive,
    event_writer: ProviderLifecycleEventWriter,
    budget: PersistentLearningUsageBudget,
) -> Callable[[LearningActionOption, tuple], LearningActionExecution]:
    """Create the controller's ActionExecutor from explicit provider policies.

    Provider usage and the controller's scalar planning-cost ledger are separate.
    The injected cost projector maps a receipt into the controller's declared
    cost unit; unlike provider metrics must never be summed together.
    """
    if not isinstance(capabilities, ProviderCapabilities):
        raise ProviderActionExecutorError("capabilities must be ProviderCapabilities")
    capabilities.validate()
    if not isinstance(available_permissions, tuple):
        raise ProviderActionExecutorError("available_permissions must be a tuple")
    if not callable(invoke) or not callable(build_request):
        raise ProviderActionExecutorError("invoke and build_request must be callable")
    if not callable(extract_artifacts) or not callable(project_controller_cost):
        raise ProviderActionExecutorError("artifact extraction and cost projection must be callable")
    if not isinstance(archive, KnowledgeArchive):
        raise ProviderActionExecutorError("archive must be KnowledgeArchive")
    if not isinstance(event_writer, ProviderLifecycleEventWriter):
        raise ProviderActionExecutorError("event_writer must be ProviderLifecycleEventWriter")
    if not isinstance(budget, PersistentLearningUsageBudget):
        raise ProviderActionExecutorError("budget must be PersistentLearningUsageBudget")
    if budget.event_ledger is not event_writer.ledger:
        raise ProviderActionExecutorError("budget and provider lifecycle must share one event ledger")

    def execute(option: LearningActionOption, questions: tuple) -> LearningActionExecution:
        if not isinstance(option, LearningActionOption):
            raise ProviderActionExecutorError("option must be LearningActionOption")
        option.validate()
        if not isinstance(questions, tuple):
            raise ProviderActionExecutorError("questions must be a tuple")

        request = build_request(option, questions, archive)
        if not isinstance(request, ExternalLearningActionRequest):
            raise ProviderActionExecutorError("request builder returned an invalid request")
        request.validate()
        if request.provider_id != capabilities.provider_id:
            raise ProviderActionExecutorError("request provider does not match configured capabilities")
        if request.required_permission not in option.required_permissions:
            raise ProviderActionExecutorError(
                "provider permission is not declared by the selected learning action"
            )
        if request.required_permission not in available_permissions:
            raise ProviderActionExecutorError("provider permission is not available to this executor")

        lifecycle = event_writer.inspect(operation_id=request.operation_id)
        if lifecycle["state"] == "NOT_STARTED":
            result = execute_budgeted_provider_learning_action(
                request=request, capabilities=capabilities,
                available_permissions=available_permissions, invoke=invoke,
                archive=archive, event_writer=event_writer, budget=budget,
            )
            receipt = result.receipt
        elif lifecycle["state"] in {"SUCCEEDED", "FAILED"}:
            payload = lifecycle["terminal_payload"]
            if payload.get("request_digest") != request.request_digest:
                raise ProviderActionExecutorError(
                    "persisted provider outcome does not match rebuilt request"
                )
            try:
                actual_usage = tuple(
                    UsageMeasure(item["metric"], item["amount"], item["unit"])
                    for item in payload["actual_usage"]
                )
                receipt = ExternalLearningActionReceipt(
                    operation_id=request.operation_id,
                    idempotency_key=request.idempotency_key,
                    provider_id=request.provider_id,
                    provider_version=request.provider_version,
                    request_digest=request.request_digest,
                    status=lifecycle["state"],
                    started_at=payload["started_at"],
                    finished_at=payload["finished_at"],
                    actual_usage=actual_usage,
                    response_archive_digest=payload.get("response_archive_digest"),
                    provider_request_id=payload.get("provider_request_id"),
                )
                receipt.validate_against(request, capabilities)
            except (KeyError, TypeError, ValueError) as exc:
                raise ProviderActionExecutorError(
                    "persisted provider receipt cannot be reconstructed safely"
                ) from exc
            reservations = [
                item for item in budget.projection.reservations
                if item.operation_id == request.operation_id
            ]
            if len(reservations) != 1:
                raise ProviderActionExecutorError(
                    "completed provider action must have exactly one durable budget reservation"
                )
            if reservations[0].state in {"RESERVED", "UNKNOWN"}:
                budget.settle(
                    operation_id=request.operation_id,
                    actual_usage=receipt.actual_usage,
                )
            elif reservations[0].state != "SETTLED":
                raise ProviderActionExecutorError("provider budget reservation has an invalid state")
        else:
            raise ProviderOutcomeUnknown(
                "provider action is unresolved; reconcile externally before resuming"
            )
        actual_cost = project_controller_cost(option, receipt)
        if type(actual_cost) is not int or actual_cost < 0:
            raise ProviderActionExecutorError("controller cost projection must return a non-negative integer")

        if receipt.status == "SUCCEEDED":
            artifacts = extract_artifacts(option, questions, request, receipt, archive)
            if not isinstance(artifacts, ProviderLearningArtifacts):
                raise ProviderActionExecutorError("artifact extractor returned an invalid result")
            if not isinstance(artifacts.artifact_types, tuple):
                raise ProviderActionExecutorError("artifact_types must be a tuple")
            if any(not isinstance(value, str) or not value.strip() for value in artifacts.artifact_types):
                raise ProviderActionExecutorError("artifact_types must contain non-empty strings")
            undeclared_artifacts = set(artifacts.artifact_types) - set(option.produces_artifact_types)
            if undeclared_artifacts:
                raise ProviderActionExecutorError(
                    "provider returned artifact types not declared by the selected learning action"
                )
            if len(set(artifacts.artifact_types)) != len(artifacts.artifact_types):
                raise ProviderActionExecutorError("artifact_types must be unique")
            if not isinstance(artifacts.evidence_candidates, tuple):
                raise ProviderActionExecutorError("evidence_candidates must be a tuple")
            candidates = artifacts.evidence_candidates
            evidence_ids = []
            for candidate in candidates:
                if not isinstance(candidate, dict):
                    raise ProviderActionExecutorError("each evidence candidate must be a dictionary")
                evidence_id = candidate.get("evidence_id")
                criterion_id = candidate.get("criterion_id")
                if not isinstance(evidence_id, str) or not evidence_id.strip():
                    raise ProviderActionExecutorError("each evidence candidate requires evidence_id")
                if not isinstance(criterion_id, str) or criterion_id not in option.covers_gap_ids:
                    raise ProviderActionExecutorError("candidate criterion must be covered by the selected action")
                evidence_ids.append(evidence_id)
            if len(set(evidence_ids)) != len(evidence_ids):
                raise ProviderActionExecutorError("evidence candidate IDs must be unique")
            status = "SUCCEEDED"
        else:
            candidates = ()
            evidence_ids = []
            artifacts = ProviderLearningArtifacts((), ())
            status = "FAILED"

        observed = ObservedLearningAction(
            action_id=option.action_id, execution_status=status,
            actual_artifact_types=artifacts.artifact_types,
            evidence_ids=tuple(evidence_ids), actual_cost=actual_cost,
        )
        observed.validate()
        return LearningActionExecution(observed=observed, evidence_candidates=tuple(candidates))

    return execute
