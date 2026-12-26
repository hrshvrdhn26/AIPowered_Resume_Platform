"""Traceable skill mentions. These are document labels, never candidate scores."""
import re
from typing import Literal

from pydantic import BaseModel, Field, StringConstraints
from typing_extensions import Annotated

Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Requirements(BaseModel):
    skills: list[Skill] = Field(min_length=1, max_length=20)


class Finding(BaseModel):
    skill: str
    status: Literal["demonstrated", "listed", "learning", "negated", "unverified"]
    quote: str = ""
    line: int | None = None


ALIASES = [
    ("js", "javascript"), ("postgres", "postgresql"), ("sklearn", "scikit-learn"),
    ("fastapi", "fast api"), ("aws", "amazon web services"),
    ("rag", "retrieval-augmented generation", "retrieval augmented generation"),
]
RANK = {"unverified": 0, "negated": 1, "learning": 2, "listed": 3, "demonstrated": 4}
INSTRUCTION = re.compile(r"ignore (?:all |any )?(?:previous |prior )?(?:instructions|rules)|"
                         r"give (?:me |this candidate )?(?:100|full marks)|mark .+ as (?:present|verified)", re.I)
NEGATIVE = re.compile(r"\b(?:no|never|without|not|haven't|hasn't|don't|didn't|lack of)\b", re.I)
LEARNING = re.compile(r"\b(?:learning|studying|exploring|beginner|plan to learn|training in|course in)\b", re.I)
ACTION = re.compile(r"\b(?:built|developed|implemented|deployed|used|integrated|created|"
                    r"maintained|performed|trained|tested|wrote|designed|automated|migrated)\b", re.I)


def pattern(skill):
    variants = next((group for group in ALIASES if skill.casefold() in group), (skill,))
    return re.compile(r"(?<![\w+#])(?:" + "|".join(map(re.escape, variants)) + r")(?![\w+#])", re.I)


def review(text: str, skill: str) -> Finding:
    """Return an exact source line, preferring explicit practical use to a keyword."""
    match_skill = pattern(skill)
    best = Finding(skill=skill, status="unverified")
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or INSTRUCTION.search(line) or not match_skill.search(line):
            continue
        for clause in re.split(r";|\b(?:but|however)\b|(?<=[.!?])\s+", line, flags=re.I):
            hit = match_skill.search(clause)
            if not hit:
                continue
            before, after = clause[:hit.start()], clause[hit.end():]
            if NEGATIVE.search(before) or re.match(r"^\s*(?:[-:]\s*)?(?:not used|no experience)", after, re.I):
                status = "negated"
            elif LEARNING.search(before) or re.match(r"^\s*\(?beginner\b", after, re.I):
                status = "learning"
            elif ACTION.search(before) or re.match(r"^\s+(?:was )?used\b", after, re.I):
                status = "demonstrated"
            else:
                status = "listed"
            if RANK[status] > RANK[best.status]:
                best = Finding(skill=skill, status=status, quote=line, line=number)
    return best


def compare(text, requirements):
    return [review(text, name) for name in dict.fromkeys(requirements.skills)]


def render(findings):
    rows = ["**Résumé evidence**"]
    for item in findings:
        source = f' — line {item.line}: “{item.quote}”' if item.line else " — no explicit mention found"
        rows.append(f"- **{item.skill}** · {item.status}{source}")
    return "\n\n".join(rows) + "\n\nCheck the source before drawing conclusions about experience."
