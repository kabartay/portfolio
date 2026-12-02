"""Reversible pseudonymisation of PII before an LLM call: detect, tokenise, seal the mapping, restore."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Callable, Iterable

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    kind: str
    text: str


# ---------- detectors ----------

def luhn_ok(digits: str) -> bool:
    """Luhn (mod 10) check used by payment card numbers."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def iban_ok(raw: str) -> bool:
    """ISO 13616 check: move the first four characters to the end, letters to numbers, mod 97 == 1."""
    s = re.sub(r"\s", "", raw).upper()
    if not 15 <= len(s) <= 34:
        return False
    rearranged = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in rearranged)) % 97 == 1


EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b")
PHONE = re.compile(r"(?<![\w+])\+\d{1,3}(?:[ .-]?\d){8,12}\b")


def detect_patterns(text: str) -> list[Span]:
    spans = [Span(m.start(), m.end(), "EMAIL", m.group()) for m in EMAIL.finditer(text)]
    spans += [Span(m.start(), m.end(), "IBAN", m.group()) for m in IBAN.finditer(text) if iban_ok(m.group())]
    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if luhn_ok(digits):  # a checksum turns "any 16 digits" into "a plausible card number"
            spans.append(Span(m.start(), m.end(), "CARD", m.group()))
    spans += [Span(m.start(), m.end(), "PHONE", m.group()) for m in PHONE.finditer(text)]
    return spans


def detect_names(text: str, known: dict[str, str]) -> list[Span]:
    """Names have no pattern: they come from a model or from a list of names the application already knows."""
    spans = []
    for name, kind in known.items():
        for m in re.finditer(rf"\b{re.escape(name)}\b", text, flags=re.IGNORECASE):
            spans.append(Span(m.start(), m.end(), kind, m.group()))
    return spans


def merge(spans: Iterable[Span]) -> list[Span]:
    """Overlapping finds collapse into one span; the longest decides the type."""
    out: list[Span] = []
    for s in sorted(spans, key=lambda s: (s.start, -(s.end - s.start))):
        if out and s.start < out[-1].end:
            if s.end > out[-1].end:
                prev = out.pop()
                out.append(Span(prev.start, s.end, prev.kind, prev.text + s.text[prev.end - s.start:]))
            continue
        out.append(s)
    return out


# ---------- tokens and the sealed mapping ----------

NAME_KINDS = {"PERSON", "COMPANY"}


@dataclass
class Session:
    key: bytes = field(default_factory=lambda: AESGCM.generate_key(bit_length=256))
    table: dict[str, str] = field(default_factory=dict)  # token -> value
    index: dict[tuple[str, str], str] = field(default_factory=dict)  # (kind, normalised value) -> token

    def token_for(self, kind: str, value: str) -> str:
        norm = re.sub(r"[\s-]", "", value).lower()
        if kind in NAME_KINDS and (kind, norm) not in self.index:
            # "Keller" after "Maria Keller": reuse the full name's token, so the model sees one person
            for (k, _), token in list(self.index.items()):
                if k == kind and value.lower() in self.table[token].lower().split():
                    self.index[(kind, norm)] = token
                    break
        if (kind, norm) not in self.index:
            n = 1 + sum(1 for t in self.table if t.startswith(f"[{kind}_"))  # aliases add no table entry
            token = f"[{kind}_{n}]"
            self.index[(kind, norm)] = token
            self.table[token] = value
        return self.index[(kind, norm)]

    def seal(self) -> bytes:
        nonce = os.urandom(12)
        return nonce + AESGCM(self.key).encrypt(nonce, json.dumps(self.table).encode(), None)

    @staticmethod
    def unseal(blob: bytes, key: bytes) -> dict[str, str]:
        return json.loads(AESGCM(key).decrypt(blob[:12], blob[12:], None))


def pseudonymise(text: str, session: Session, detectors: list[Callable[[str], list[Span]]]) -> str:
    spans = merge(s for detect in detectors for s in detect(text))
    out, last = [], 0
    for s in spans:
        out += [text[last:s.start], session.token_for(s.kind, s.text)]
        last = s.end
    return "".join(out + [text[last:]])


# ---------- restoring the answer ----------

BENT = re.compile(r"[\[(]?\b([A-Za-z]+)[ _-]?(\d+)\b[\])]?")


def show_card(pan: str) -> str:
    """Display form for a card number: last four digits only."""
    return "**** " + re.sub(r"\D", "", pan)[-4:]


def restore(answer: str, table: dict[str, str], display: dict[str, Callable[[str], str]] | None = None) -> tuple[str, list[str]]:
    """Exact tokens first; then tokens the model bent ([person_1], (CARD-1), EMAIL 1). Unknown ones are reported."""
    report: list[str] = []
    display = display or {}
    table = {t: display.get(t[1:].rsplit("_", 1)[0], lambda v: v)(v) for t, v in table.items()}
    for token, value in table.items():
        answer = answer.replace(token, value)

    kinds = {t[1:].rsplit("_", 1)[0] for t in table}

    def fix(m: re.Match) -> str:
        kind, n = m.group(1).upper(), m.group(2)
        if kind not in kinds:
            return m.group()
        token = f"[{kind}_{n}]"
        if token in table:
            report.append(f"altered {m.group()!r} -> restored")
            return table[token]
        report.append(f"unknown {m.group()!r} -> left as written")
        return m.group()

    return BENT.sub(fix, answer), report
