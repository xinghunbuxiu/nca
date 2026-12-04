"""A transparent first-stage bilingual lexicon learner.

This module learns a finite lexical inventory by ingesting curated entries.
It is a memory/index baseline, not a general language model or autonomous
word learner. Unknown inputs are explicitly rejected.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


class LexiconError(ValueError):
    pass


class LexiconLearner:
    def __init__(self) -> None:
        self.entries: dict[tuple[str, str], dict[str, Any]] = {}
        self.zh_character_to_words: dict[str, list[str]] = defaultdict(list)
        self.learned = False

    def learn(self, path: str | Path) -> dict[str, int]:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1 or not isinstance(payload.get("entries"), list):
            raise LexiconError("unsupported lexicon schema")
        staged: dict[tuple[str, str], dict[str, Any]] = {}
        for row in payload["entries"]:
            if not isinstance(row, dict):
                raise LexiconError("each lexicon entry must be an object")
            language, term = row.get("language"), row.get("term")
            if language not in {"zh", "en"} or not isinstance(term, str) or not term.strip():
                raise LexiconError("entry requires language zh/en and a non-empty term")
            if not isinstance(row.get("translation"), str) or not row["translation"].strip():
                raise LexiconError(f"entry {term!r} requires a translation")
            if not isinstance(row.get("gloss_zh"), str) or not isinstance(row.get("gloss_en"), str):
                raise LexiconError(f"entry {term!r} requires bilingual glosses")
            components = row.get("components", [])
            if not isinstance(components, list) or any(not isinstance(x, str) or not x for x in components):
                raise LexiconError(f"entry {term!r} has invalid components")
            key = (language, term)
            if key in staged:
                raise LexiconError(f"duplicate lexical entry: {language}:{term}")
            staged[key] = dict(row)
        self.entries = staged
        self.zh_character_to_words = defaultdict(list)
        for (language, term), row in sorted(staged.items()):
            if language == "zh" and row.get("kind") == "word":
                for char in row.get("components", []):
                    self.zh_character_to_words[char].append(term)
        self.learned = True
        return {
            "entries": len(staged),
            "chinese_entries": sum(1 for lang, _ in staged if lang == "zh"),
            "english_entries": sum(1 for lang, _ in staged if lang == "en"),
        }

    def lookup(self, term: str, language: str) -> dict[str, Any]:
        self._require_learned()
        row = self.entries.get((language, term))
        if row is None:
            return {"status": "UNKNOWN", "term": term, "language": language}
        return {
            "status": "KNOWN", "term": term, "language": language,
            "translation": row["translation"], "gloss_zh": row["gloss_zh"],
            "gloss_en": row["gloss_en"], "kind": row.get("kind", "word"),
            "components": list(row.get("components", [])),
            "source": row.get("source", "unspecified"),
        }

    def words_using_character(self, character: str) -> dict[str, Any]:
        self._require_learned()
        if len(character) != 1:
            return {"status": "INVALID_INPUT", "message": "请输入一个汉字"}
        words = self.zh_character_to_words.get(character, [])
        return {"status": "KNOWN" if words else "UNKNOWN", "character": character, "words": words}

    def spell_english(self, word: str) -> dict[str, Any]:
        self._require_learned()
        row = self.entries.get(("en", word.lower()))
        if row is None:
            return {"status": "UNKNOWN", "word": word}
        return {"status": "KNOWN", "word": word.lower(),
                "letters": list(word.lower()), "spelling": "-".join(word.lower())}

    def _require_learned(self) -> None:
        if not self.learned:
            raise LexiconError("no lexicon learned; call learn(path) first")


def main() -> None:
    parser = argparse.ArgumentParser(description="NCA bilingual starter lexicon learner")
    parser.add_argument("--data", default="data/lexicon/starter_zh_en.json")
    args = parser.parse_args()
    learner = LexiconLearner()
    report = learner.learn(args.data)
    print(f"词表载入完成：{report['entries']} 条词条（中文 {report['chinese_entries']}，英文 {report['english_entries']}）")
    print("命令：zh <汉字或词语> | en <英文单词> | words <汉字> | spell <英文单词> | quit")
    while True:
        try:
            raw = input("NCA> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if raw.lower() in {"quit", "exit", "q"}:
            break
        command, _, value = raw.partition(" ")
        value = value.strip()
        if not value:
            print("请输入内容")
        elif command == "zh":
            print(json.dumps(learner.lookup(value, "zh"), ensure_ascii=False, indent=2))
        elif command == "en":
            print(json.dumps(learner.lookup(value, "en"), ensure_ascii=False, indent=2))
        elif command == "words":
            print(json.dumps(learner.words_using_character(value), ensure_ascii=False, indent=2))
        elif command == "spell":
            print(json.dumps(learner.spell_english(value), ensure_ascii=False, indent=2))
        else:
            print("未知命令，请使用 zh/en/words/spell/quit")


if __name__ == "__main__":
    main()
