"""Inspect invariant relational slots and changing lexical evidence."""
from nca.language_understanding import SentenceUnderstandingModel
from experiments.relation_observation_119 import extract_relation_observation


def main() -> None:
    model = SentenceUnderstandingModel()
    examples = ("我爱你", "我爱科学", "我喜欢科学", "我不爱你", "我爱吃苹果")
    for sentence in examples:
        result = model.understand(sentence)
        print(f"\n{sentence} [{result.status}]")
        if not result.frames:
            print("  no relation frame")
            continue
        item = extract_relation_observation(result)
        print("  slots:", item.structural_roles)
        print("  source:", item.source, item.source_evidence)
        print("  predicate:", item.predicate, item.predicate_evidence)
        print("  complement:", item.complement, item.complement_evidence)
        print("  polarity:", item.polarity)


if __name__ == "__main__":
    main()
