"""Run the SEG-11 source-independence factorial."""
import json
from pathlib import Path

from experiments.segmentation11_source_independence_factorial import build_source_independence_factorial


def main():
    result = build_source_independence_factorial()
    if not result["all_checks_pass"]:
        raise SystemExit("source-independence factorial invariant failure")
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_source_independence_factorial_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# SEG-11 Source-Independence Factorial — Results 01", "",
        "**Evidence class:** project-authored controlled fixtures only.", "",
        "| Scenario | Independent roots | Root sources | Observed sources | Derived sources | Exceptions |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, item in result["scenarios"].items():
        lines.append(
            f"| {name} | {item['independent_root_event_count']} | "
            f"{item['independent_root_source_count']} | {item['observed_source_count']} | "
            f"{item['derived_event_source_count']} | {item['source_identity_exception_root_count']} |"
        )
    lines += [
        "", "## Interpretation", "",
        "- Independent event roots are counted independently of source identity; two roots may share one source.",
        "- A root event with conflicting source IDs is source-ambiguous, not multiple independent roots.",
        "- A derived event's source remains visible as observed provenance but is not promoted to an independent root source.",
        "- Missing root source identity remains unresolved and contributes zero known root sources.",
        "", "This fixture validates accounting invariants only. It does not establish natural-language segmentation or independent human evidence. P2 remains blocked.", "",
    ]
    (out / "seg11_source_independence_factorial_01.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"all_checks_pass": result["all_checks_pass"], "scenarios": {
        name: {key: item[key] for key in (
            "independent_root_event_count", "independent_root_source_count",
            "observed_source_count", "derived_event_source_count", "pass"
        )} for name, item in result["scenarios"].items()
    }}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
