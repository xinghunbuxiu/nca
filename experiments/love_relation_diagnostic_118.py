"""Run Prototype 118: inspect whether object meaning affects 爱."""
from nca.language_understanding import SentenceUnderstandingModel


def main() -> None:
    model = SentenceUnderstandingModel()
    for text in ("我爱你", "我爱科学", "我喜欢科学", "我爱吃苹果"):
        result = model.understand(text)
        print(f"\\n{text} [{result.status}]")
        print("  tokens:", [(t.surface, t.category, t.semantic_type) for t in result.tokens])
        for frame in result.frames:
            print(f"  frame: {frame.kind}; predicate={frame.predicate}; roles={dict(frame.roles)}")


if __name__ == "__main__":
    main()
