"""Finite Chinese utterance-intent gate for the NCA fact parser."""
from dataclasses import dataclass
import re
@dataclass(frozen=True)
class IntentResult:
    status: str
    reason: str
_QUESTION=("为什么","怎么","如何","谁","哪里","何时","什么","哪些","哪种","哪类","哪一个","多少","几个","是否","吗","呢")
_REPORTED=("有人说","据说","据报道","据媒体报道","媒体报道","报道称","听说","据邻居说")
_CONDITIONAL=("如果","假如","倘若","若是","只要")
_UNCERTAIN=("可能","也许","或许","不确定","大概","似乎","据传")
def classify_intent(sentence: str) -> IntentResult:
    text=sentence.strip()
    if not text: return IntentResult("UNSUPPORTED","empty input")
    if text.endswith(("？","?","吗","呢")) or any(x in text for x in _QUESTION):
        return IntentResult("QUESTION","interrogative marker or punctuation")
    if any(text.startswith(x) for x in _REPORTED):
        return IntentResult("REPORTED","reported-speech framing")
    if any(text.startswith(x) for x in _CONDITIONAL):
        return IntentResult("CONDITIONAL","conditional framing")
    if any(x in text for x in _UNCERTAIN):
        return IntentResult("UNCERTAIN","uncertainty marker")
    core=re.sub(r"[。！!；;]+$","",text)
    if "不是" not in core and "首都是" not in core and re.fullmatch(r".+?是[^，,。！？!?；;的]+",core):
        return IntentResult("AMBIGUOUS","bare copula has unresolved relation type")
    return IntentResult("DECLARATIVE","no guarded framing detected")
