"""Run the first compositional sentence-understanding examples."""
from nca.language_understanding import SentenceUnderstandingModel


def main() -> None:
    model = SentenceUnderstandingModel()
    examples = (
        "我爱你", "我爱吃苹果", "今天好高兴，因为快要过年了。",
        "她帮助过他", "我爱你，火星正在唱歌",
    )
    for text in examples:
        result = model.understand(text)
        print(f"\n{text}\nstatus={result.status}")
        for frame in result.frames:
            print(f"  {frame.kind}: {frame.predicate} {dict(frame.roles)}")
        for relation in result.discourse_relations:
            print(f"  {relation.relation}: {relation.source_clause} -> {relation.target_clause}")
        if result.unknown_segments:
            print(f"  unresolved={result.unknown_segments}")


if __name__ == "__main__":
    main()
