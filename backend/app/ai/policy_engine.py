import re
from dataclasses import dataclass
from enum import StrEnum


class Category(StrEnum):
    PUBLIC = "public"
    CONFIDENTIAL = "confidential"
    SENSITIVE = "sensitive"


@dataclass(frozen=True, slots=True)
class Decision:
    category: Category
    reason: str | None = None

    @property
    def allows_external(self) -> bool:
        return self.category is Category.PUBLIC


REDACTED = "[conteúdo sensível omitido]"

BLOCKED_REPLIES = {
    Category.CONFIDENTIAL: (
        "Mensagem marcada como confidencial, senhor. Sem modelo local disponível, "
        "não posso processá-la sem enviá-la a um serviço externo, e isso não é permitido."
    ),
    Category.SENSITIVE: (
        "Detectei credenciais ou dados pessoais na mensagem, senhor. Esse tipo de conteúdo "
        "nunca é enviado a um modelo e o trecho não foi guardado no histórico."
    ),
}

_PATTERNS = {
    "chave_api": re.compile(r"\b(?:gsk_|sk-|ghp_|github_pat_|xox[baprs]-|AIza)[A-Za-z0-9_\-]{16,}"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    "chave_privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "bearer": re.compile(r"\bbearer\s+[A-Za-z0-9._\-]{20,}", re.I),
    "senha": re.compile(r"\b(?:senha|password|passwd|pwd)\b\s*(?:[:=]|\bé\b|\bis\b)\s*\S+", re.I),
    "segredo": re.compile(r"\b(?:api[_ -]?key|token|secret|segredo)\b\s*[:=]\s*\S+", re.I),
}
_CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _valid_cpf(digits: str) -> bool:
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    for n in (9, 10):
        total = sum(int(d) * w for d, w in zip(digits[:n], range(n + 1, 1, -1)))
        if int(digits[n]) != (total * 10 % 11) % 10:
            return False
    return True


def _luhn(digits: str) -> bool:
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def _detect(text: str) -> str | None:
    for name, pattern in _PATTERNS.items():
        if pattern.search(text):
            return name
    for m in _CPF.finditer(text):
        if _valid_cpf(re.sub(r"\D", "", m.group())):
            return "cpf"
    for m in _CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and _luhn(digits):
            return "cartao"
    return None


def classify(text: str, confidential: bool = False) -> Decision:
    reason = _detect(text)
    if reason:
        return Decision(Category.SENSITIVE, reason)
    if confidential:
        return Decision(Category.CONFIDENTIAL, "marcacao_do_usuario")
    return Decision(Category.PUBLIC)