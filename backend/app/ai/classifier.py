import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

MIN_CHARS = 600
MIN_LINES = 5
KEYWORDS = (
    "analise", "analisar", "compare", "comparar", "explique em detalhe",
    "passo a passo", "refatore", "depure", "revise o codigo",
    "resuma o documento", "pros e contras",
)
_KEYWORDS = re.compile(
    r"\b(?:" + "|".join(r"\s+".join(k.split()) for k in KEYWORDS) + r")\b"
)


class Complexity(StrEnum):
    SIMPLE = "simple"
    COMPLEX = "complex"


@dataclass(frozen=True, slots=True)
class Classification:
    complexity: Complexity
    signals: tuple[str, ...] = ()


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def classify_task(text: str) -> Classification:
    signals = []
    if len(text) >= MIN_CHARS:
        signals.append("tamanho")
    if "```" in text:
        signals.append("codigo")
    if len(text.splitlines()) >= MIN_LINES:
        signals.append("linhas")
    if _KEYWORDS.search(_normalize(text)):
        signals.append("palavra_chave")
    return Classification(Complexity.COMPLEX if signals else Complexity.SIMPLE, tuple(signals))