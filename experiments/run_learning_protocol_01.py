"""LEARNING-PROTOCOL-01: demonstrate task/protocol/material separation."""
from nca.cognition import Observation
from nca.learning_protocol import (
    LearningEvent, LearningProtocol, LearningProtocolLedger, LearningTask,
)


def main() -> None:
    protocol = LearningProtocol(
        protocol_id="general-learning",
        version="1.0",
        stages=(
            "ORIENT", "OBSERVE", "REPRESENT", "HYPOTHESIZE", "PREDICT",
            "TEST", "REVISE", "CONSOLIDATE", "TRANSFER", "REPORT",
        ),
    )
    task = LearningTask(
        task_id="learn-chinese-article-001",
        protocol_id=protocol.protocol_id,
        protocol_version=protocol.version,
        objective="学习中文，并从提供的文章中形成可检验认识",
        scope="仅限本次文章与独立测试句；不代表掌握中文",
    )
    ledger = LearningProtocolLedger(protocol, (task,))
    article = Observation.create(
        "article-001",
        "春天来了。小草发芽，花儿开放。",
        "user-provided-material-001",
        "text",
    )
    ledger.append(LearningEvent(
        "event-material-001", task.task_id, "MATERIAL_ATTACHED",
        observation=article,
    ))
    for index, stage in enumerate(("ORIENT", "OBSERVE", "REPRESENT", "HYPOTHESIZE"), start=1):
        ledger.append(LearningEvent(
            f"event-step-{index}", task.task_id, "STEP_RECORDED",
            note=f"记录 {stage} 阶段的执行结果；具体推理由后续能力模块提供",
            stage=stage,
            evidence_observation_ids=("article-001",),
        ))
    ledger.append(LearningEvent(
        "event-pause-001", task.task_id, "PAUSED", note="等待独立检验材料"
    ))
    before_resume = ledger.state(task.task_id)
    ledger.append(LearningEvent("event-resume-001", task.task_id, "RESUMED"))
    ledger.append(LearningEvent(
        "event-test-plan-001", task.task_id, "STEP_RECORDED",
        note="记录需要新句子进行迁移检验；本协议不自动生成测试题",
        stage="TEST",
        evidence_observation_ids=("article-001",),
    ))
    restored = LearningProtocolLedger.restore(ledger.snapshot())
    state = restored.state(task.task_id)
    assert before_resume.status == "PAUSED"
    assert state.status == "ACTIVE"
    assert state.attached_observation_ids == ("article-001",)
    assert state.completed_stages == ("ORIENT", "OBSERVE", "REPRESENT", "HYPOTHESIZE", "TEST")
    assert restored.snapshot() == ledger.snapshot()
    print("PROTOCOL", protocol.protocol_id, protocol.version)
    print("TASK_OBJECTIVE", task.objective)
    print("MATERIAL_COUNT", len(state.attached_observation_ids))
    print("RECORDED_STAGES", ",".join(state.completed_stages))
    print("TASK_STATUS", state.status)
    print("EVENT_COUNT", state.event_count)
    print("SNAPSHOT_REPLAY_IDENTICAL", restored.snapshot() == ledger.snapshot())
    print("MASTERY_CLAIM false")
    print("LIMIT: protocol bookkeeping only; no autonomous language parsing, hypothesis generation, or test generation")


if __name__ == "__main__":
    main()
