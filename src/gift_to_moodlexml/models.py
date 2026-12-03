"""Question object hierarchy produced by the parser and consumed by the writers."""

import re
from dataclasses import dataclass, field
from typing import ClassVar


@dataclass
class Category:
    name: str


@dataclass(kw_only=True)
class Question:
    """Base question; on its own it is an open (essay) question."""

    text: str
    format: str = "markdown"
    points: int | None = None  # explicit `points=` param, else `default_points`
    disabled: bool = False

    moodle_type: ClassVar[str] = "essay"
    default_points: ClassVar[int] = 3

    @property
    def score(self) -> int:
        return self.points if self.points is not None else self.default_points

    @property
    def title(self) -> str:
        return re.sub(r"[#<>]", "", self.text.split("\n")[0]).strip()[:50]


class EssayQuestion(Question):
    pass


@dataclass(kw_only=True)
class TrueFalseQuestion(Question):
    answer: bool
    moodle_type: ClassVar[str] = "multichoice"
    default_points: ClassVar[int] = 1


@dataclass
class Choice:
    text: str
    correct: bool
    fraction: str | None = None  # `%n%` override for wrong answers

    @property
    def moodle_fraction(self) -> str:
        if self.correct:
            return "100"
        return self.fraction if self.fraction is not None else "-50"


@dataclass(kw_only=True)
class MultipleChoiceQuestion(Question):
    choices: list[Choice] = field(default_factory=list)
    moodle_type: ClassVar[str] = "multichoice"
    default_points: ClassVar[int] = 2

    @property
    def single(self) -> bool:
        return any(c.correct for c in self.choices)


@dataclass(kw_only=True)
class ShortAnswerQuestion(Question):
    """Fill-the-blank: `text {=answer} after_text`."""

    answers: list[str] = field(default_factory=list)
    after_text: str = ""
    moodle_type: ClassVar[str] = "shortanswer"
    default_points: ClassVar[int] = 2


Item = Category | Question


_LIST_ITEM = re.compile(r"(?:[-*+]|\d+[.)])\s")


def separate_lists(text: str) -> str:
    """Put a blank line before each top-level markdown list (outside ``` blocks).

    Markdown (python-markdown and pandoc) ignores a list that directly follows a
    paragraph line, but GIFT questions join their lines with a single newline.
    """
    out: list[str] = []
    prev_kind, in_code = None, False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else _LIST_ITEM.match(line)
        kind = m and ("ol" if m[0][0].isdigit() else "ul")
        if kind and kind != prev_kind and out and out[-1].strip():
            out.append("")
        out.append(line)
        if kind or not line.startswith(" "):  # indented lines continue an item
            prev_kind = kind
    return "\n".join(out)
