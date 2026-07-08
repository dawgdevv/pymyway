"""Interactive question flow, built on Questionary (the same library Copier uses)."""

import questionary
from rich.console import Console

from pymyway.recommend import Answers, Audience, Complexity, DevStyle, Distribution

console = Console()


def ask_questions() -> Answers:
    console.print("\n[bold cyan]pymyway[/bold cyan] — let's figure out what fits.\n")

    complexity = questionary.select(
        "How complex is the command surface?",
        choices=[
            questionary.Choice("Single command, a few flags", value=Complexity.SINGLE),
            questionary.Choice(
                "Multiple subcommands (like git commit / git push)",
                value=Complexity.SUBCOMMANDS,
            ),
            questionary.Choice("Deeply nested command tree", value=Complexity.NESTED),
        ],
    ).ask()

    audience = questionary.select(
        "Who is this for?",
        choices=[
            questionary.Choice("Just me (local script)", value=Audience.JUST_ME),
            questionary.Choice("My team (internal tool)", value=Audience.MY_TEAM),
            questionary.Choice(
                "Public distribution (others will install it)", value=Audience.PUBLIC
            ),
        ],
    ).ask()

    dev_style = questionary.select(
        "Type hints and minimal boilerplate, or full manual control?",
        choices=[
            questionary.Choice("Type hints / minimal boilerplate", value=DevStyle.TYPE_HINTS),
            questionary.Choice(
                "Full manual control, zero dependencies", value=DevStyle.MANUAL_CONTROL
            ),
        ],
    ).ask()

    distribution = questionary.select(
        "How will people run it?",
        choices=[
            questionary.Choice(
                "They already have Python + pip/uv", value=Distribution.HAS_PYTHON
            ),
            questionary.Choice(
                "They should NOT need Python installed (standalone binary)",
                value=Distribution.STANDALONE_BINARY,
            ),
        ],
    ).ask()

    if any(v is None for v in (complexity, audience, dev_style, distribution)):
        console.print("[yellow]Cancelled.[/yellow]")
        raise SystemExit(1)

    return Answers(complexity, audience, dev_style, distribution)