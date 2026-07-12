"""Interactive question flow, built on Questionary (the same library Copier uses).

Flow:
  1. What type of service?  -> CLI | WEB   (Library/SDK removed)
  2. Project name?          (asked predictably, second)
  3. Branch into the CLI pipeline or the WEB pipeline.
"""

import re
from typing import List, Tuple, Union

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pymyway.ai_packages import AIPackage, spec_for
from pymyway.pystats import fetch_package_info, human_downloads
from pymyway.recommend import (
    AdminNeed,
    Answers,
    AsyncNeed,
    Audience,
    CLIAnswers,
    Complexity,
    DevStyle,
    Distribution,
    ProjectShape,
    Scale,
    Toggle,
    TypeofService,
    WebAnswers,
)

console = Console()

_NAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")


def _validate_name(name: str) -> bool:
    return bool(_NAME_RE.match(name or ""))


def _abort() -> None:
    console.print("\n[yellow]Cancelled.[/yellow]")
    raise SystemExit(1)


def _ask(prompt: questionary.Question) -> str:
    try:
        result = prompt.ask()
    except (KeyboardInterrupt, EOFError):
        _abort()
    if result is None:
        _abort()
    return result


def ask_project_name() -> str:
    name = _ask(
        questionary.text(
            "Project name:",
            validate=lambda x: _validate_name(x)
            or "Letters, digits, '-' or '_'; must start with a letter.",
        )
    )
    return name


def ask_service_type() -> TypeofService:
    return _ask(
        questionary.select(
            "What type of service is this?",
            choices=[
                questionary.Choice("Command-line tool (CLI)", value=TypeofService.CLI),
                questionary.Choice("Web service / API", value=TypeofService.WEB),
            ],
        )
    )


def _show_ai_pkg_info(pkg: AIPackage) -> None:
    """Fetch live PyPI stats and display them in a Rich panel before the user selects."""
    spec = spec_for(pkg)
    info = fetch_package_info(spec.pypi_name)
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("[bold]Package[/bold]", spec.pypi_name)
    table.add_row("[bold]Version[/bold]", info.version)
    table.add_row("[bold]Last upload[/bold]", info.last_upload[:10] if info.last_upload != "unknown" else "unknown")
    table.add_row("[bold]Downloads[/bold]", human_downloads(info.downloads_month))
    table.add_row("[bold]Summary[/bold]", info.summary or "—")
    if info.homepage:
        table.add_row("[bold]Homepage[/bold]", info.homepage)
    console.print(Panel(table, title=f"[bold cyan]{spec.option.value}[/bold cyan]",
                        subtitle=f"[dim]{spec.why}[/dim]"))


def ask_ai_packages() -> List[AIPackage]:
    """Ask which AI packages to include. Shows live PyPI stats for each on selection."""
    console.print("\n[bold cyan]AI packages[/bold cyan] — select any you want wired in.")
    console.print("[dim]Live stats are fetched from PyPI for each package as you select it.[/dim]\n")

    selected: List[AIPackage] = []
    remaining = list(AIPackage)
    while remaining:
        choices = [
            questionary.Choice(spec_for(p).label, value=p)
            for p in remaining
        ]
        choices.append(questionary.Choice("— Done / skip AI packages —", value=None))
        pick = _ask(questionary.select("Add an AI package:", choices=choices))
        if pick is None:
            break
        _show_ai_pkg_info(pick)
        selected.append(pick)
        remaining.remove(pick)
        console.print(f"  [green]Added: {pick.value}[/green]\n")

    return selected


def _ask_toggle(question: str, default: Toggle = Toggle.YES) -> Toggle:
    choices = [
        questionary.Choice("Yes", value=Toggle.YES),
        questionary.Choice("No", value=Toggle.NO),
    ]
    sel = questionary.select(question, choices=choices, default=default)
    return _ask(sel)


def ask_cli_questions() -> CLIAnswers:
    complexity = _ask(
        questionary.select(
            "How complex is the command surface?",
            choices=[
                questionary.Choice("Single command, a few flags", value=Complexity.SINGLE),
                questionary.Choice(
                    "Multiple subcommands (like git commit / git push)",
                    value=Complexity.SUBCOMMANDS,
                ),
                questionary.Choice("Deeply nested command tree", value=Complexity.NESTED),
            ],
        )
    )
    audience = _ask(
        questionary.select(
            "Who is this for?",
            choices=[
                questionary.Choice("Just me (local script)", value=Audience.JUST_ME),
                questionary.Choice("My team (internal tool)", value=Audience.MY_TEAM),
                questionary.Choice(
                    "Public distribution (others will install it)", value=Audience.PUBLIC
                ),
            ],
        )
    )
    dev_style = _ask(
        questionary.select(
            "Type hints and minimal boilerplate, or full manual control?",
            choices=[
                questionary.Choice("Type hints / minimal boilerplate", value=DevStyle.TYPE_HINTS),
                questionary.Choice(
                    "Full manual control, zero dependencies", value=DevStyle.MANUAL_CONTROL
                ),
            ],
        )
    )
    distribution = _ask(
        questionary.select(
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
        )
    )
    docker = _ask_toggle("Scaffold a Dockerfile for this CLI?", default=Toggle.NO)
    ci = _ask_toggle("Add a GitHub Actions CI workflow (uv + ruff + pytest)?", default=Toggle.YES)
    ai_packages = tuple(ask_ai_packages())
    return CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=complexity,
        audience=audience,
        dev_style=dev_style,
        distribution=distribution,
        docker=docker,
        ci=ci,
        ai_packages=ai_packages,
    )


def ask_web_questions() -> WebAnswers:
    shape = _ask(
        questionary.select(
            "What's the shape of this project?",
            choices=[
                questionary.Choice("Pure API (no server-rendered pages)", value=ProjectShape.PURE_API),
                questionary.Choice("Full-stack app (templates, admin, forms)", value=ProjectShape.FULL_STACK),
                questionary.Choice("Microservice / internal service", value=ProjectShape.MICROSERVICE),
            ],
        )
    )
    scale = _ask(
        questionary.select(
            "Expected scale / context?",
            choices=[
                questionary.Choice("Hobby / learning project", value=Scale.HOBBY),
                questionary.Choice("Small team, real users", value=Scale.SMALL_TEAM),
                questionary.Choice("Production, expects real load", value=Scale.PRODUCTION),
            ],
        )
    )
    async_need = _ask(
        questionary.select(
            "Need real-time or async-heavy workloads? (WebSockets, streaming, high-concurrency I/O)",
            choices=[
                questionary.Choice("Yes", value=AsyncNeed.YES),
                questionary.Choice("No", value=AsyncNeed.NO),
            ],
        )
    )
    admin_need = _ask(
        questionary.select(
            "Need an admin panel or content-management out of the box?",
            choices=[
                questionary.Choice("Yes", value=AdminNeed.YES),
                questionary.Choice("No", value=AdminNeed.NO),
            ],
        )
    )
    docker = _ask_toggle("Scaffold a Dockerfile (+ docker-compose for Postgres)?", default=Toggle.YES)
    ci = _ask_toggle("Add a GitHub Actions CI workflow (uv + ruff + pytest)?", default=Toggle.YES)
    ai_packages = tuple(ask_ai_packages())
    return WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=shape,
        scale=scale,
        async_need=async_need,
        admin_need=admin_need,
        docker=docker,
        ci=ci,
        ai_packages=ai_packages,
    )


def ask_questions() -> Tuple[str, Answers]:
    console.print("\n[bold cyan]pymyway[/bold cyan] — let's figure out what fits.\n")

    service = ask_service_type()
    project_name = ask_project_name()
    answers: Union[CLIAnswers, WebAnswers] = (
        ask_cli_questions() if service == TypeofService.CLI else ask_web_questions()
    )

    return project_name, answers