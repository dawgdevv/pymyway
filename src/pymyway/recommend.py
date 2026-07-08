"""Decision logic: turns answers into a framework recommendation with a visible reason.

This is the part of the product that actually matters. Keep it pure and readable —
no I/O, no prompts, just Answers in, Recommendation out.
"""

from dataclasses import dataclass
from enum import Enum


class Complexity(str, Enum):
    SINGLE = "single"
    SUBCOMMANDS = "subcommands"
    NESTED = "nested"


class Audience(str, Enum):
    JUST_ME = "just_me"
    MY_TEAM = "my_team"
    PUBLIC = "public"


class DevStyle(str, Enum):
    TYPE_HINTS = "type_hints"
    MANUAL_CONTROL = "manual_control"


class Distribution(str, Enum):
    HAS_PYTHON = "has_python"
    STANDALONE_BINARY = "standalone_binary"


@dataclass
class Answers:
    complexity: Complexity
    audience: Audience
    dev_style: DevStyle
    distribution: Distribution


@dataclass
class Recommendation:
    framework: str  # "argparse" | "click" | "typer"
    reason: str
    needs_pyinstaller: bool
    supports_rich: bool


def recommend(answers: Answers) -> Recommendation:
    """Pure function: same answers always produce the same recommendation."""
    needs_binary = answers.distribution == Distribution.STANDALONE_BINARY

    if answers.complexity == Complexity.SINGLE and answers.audience == Audience.JUST_ME:
        return Recommendation(
            framework="argparse",
            reason="Standard library, zero install — right-sized for a single-command "
                   "local script nobody else needs to run.",
            needs_pyinstaller=needs_binary,
            supports_rich=False,
        )

    if answers.dev_style == DevStyle.TYPE_HINTS:
        return Recommendation(
            framework="typer",
            reason="Type-hint-driven with minimal boilerplate — best editor support and "
                   "fastest to extend as the tool grows.",
            needs_pyinstaller=needs_binary,
            supports_rich=True,
        )

    if answers.complexity in (Complexity.SUBCOMMANDS, Complexity.NESTED) or (
        answers.audience == Audience.PUBLIC
    ):
        return Recommendation(
            framework="click",
            reason="Mature nested-command support and polished auto-generated help pages — "
                   "the right choice once other people are going to run this.",
            needs_pyinstaller=needs_binary,
            supports_rich=True,
        )

    return Recommendation(
        framework="argparse",
        reason="No complexity signal pushed this toward Click or Typer — stdlib keeps it "
               "dependency-free.",
        needs_pyinstaller=needs_binary,
        supports_rich=False,
    )