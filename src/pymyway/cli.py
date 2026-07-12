"""pymyway CLI entry point."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from pymyway.ai_packages import AIPackage
from pymyway.generator import generate_project
from pymyway.pystats import fetch_package_info, human_downloads
from pymyway.questions import ask_questions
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
    recommend,
)

app = typer.Typer(
    help="Decision-guided scaffolding for Python backends and CLI tools.",
    no_args_is_help=False,
    add_completion=False,
)
console = Console()

Banner = r'''
██████╗ ██╗   ██╗███╗   ███╗██╗   ██╗██╗    ██╗ █████╗ ██╗   ██╗
██╔══██╗╚██╗ ██╔╝████╗ ████║╚██╗ ██╔╝██║    ██║██╔══██╗╚██╗ ██╔╝
██████╔╝ ╚████╔╝ ██╔████╔██║ ╚████╔╝ ██║ █╗ ██║███████║ ╚████╔╝
██╔═══╝   ╚██╔╝  ██║╚██╔╝██║  ╚██╔╝  ██║███╗██║██╔══██║  ╚██╔╝
██║        ██║   ██║ ╚═╝ ██║   ██║   ╚███╔███╔╝██║  ██║   ██║
╚═╝        ╚═╝   ╚═╝     ╚═╝   ╚═╝    ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝

'''


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    description: str = typer.Option("A CLI tool.", help="Short description for the generated project."),
    non_interactive: bool = typer.Option(
        False, "--ci", help="Skip all prompts; the project name and answers must come via flags."
    ),
    project_name: Optional[str] = typer.Option(
        None, "--project-name", help="Project name (required with --ci)."
    ),
    service: Optional[str] = typer.Option(
        None, "--service", help="cli|web (required with --ci)."
    ),
    complexity: Optional[str] = typer.Option(
        None, "--complexity", help="single|subcommands|nested (CLI pipeline, --ci)."
    ),
    audience: Optional[str] = typer.Option(
        None, "--audience", help="just_me|my_team|public (CLI pipeline, --ci)."
    ),
    dev_style: Optional[str] = typer.Option(
        None, "--dev-style", help="type_hints|manual_control (CLI pipeline, --ci)."
    ),
    distribution: Optional[str] = typer.Option(
        None, "--distribution", help="has_python|standalone_binary (CLI pipeline, --ci)."
    ),
    shape: Optional[str] = typer.Option(
        None, "--shape", help="pure_api|full_stack|microservice (WEB pipeline, --ci)."
    ),
    scale: Optional[str] = typer.Option(
        None, "--scale", help="hobby|small_team|production (WEB pipeline, --ci)."
    ),
    async_need: Optional[str] = typer.Option(
        None, "--async-need", help="yes|no (WEB pipeline, --ci)."
    ),
    admin_need: Optional[str] = typer.Option(
        None, "--admin-need", help="yes|no (WEB pipeline, --ci)."
    ),
    docker: Optional[str] = typer.Option(
        None, "--docker", help="yes|no — scaffold a Dockerfile (default: web=yes, cli=no)."
    ),
    ci: Optional[str] = typer.Option(
        None, "--ci-toggle", help="yes|no — add GitHub Actions CI (default: yes)."
    ),
    ai_packages: Optional[str] = typer.Option(
        None, "--ai-packages",
        help="Comma-separated AI packages to wire in: langchain,langgraph,litellm (optional). "
             "Stats are fetched live from PyPI for each.",
    ),
) -> None:
    """Scaffold a new Python project via a guided decision flow.

    Run with no flags to start the interactive questions. Use --ci to drive
    everything from flags instead.
    """
    console.print(f"[bold cyan]{Banner}[/bold cyan]")

    if ctx.invoked_subcommand is not None:
        return

    if non_interactive:
        answers = _build_from_flags(
            project_name, service, complexity, audience, dev_style, distribution,
            shape, scale, async_need, admin_need, docker, ci, ai_packages,
        )
        pname = project_name
    else:
        pname, answers = ask_questions()

    rec = recommend(answers)

    if rec.ai_packages:
        console.print("\n[bold]AI packages — live PyPI stats:[/bold]")
        from pymyway.ai_packages import spec_for
        for pkg in rec.ai_packages:
            info = fetch_package_info(spec_for(pkg).pypi_name)
            console.print(
                f"  [cyan]{pkg.value}[/cyan] v{info.version} — "
                f"{human_downloads(info.downloads_month)} — {info.summary}"
            )

    console.print(
        Panel(
            f"[bold green]{rec.framework}[/bold green]\n\n{rec.reason}",
            title="Recommendation",
        )
    )

    target_dir = Path.cwd() / pname
    if target_dir.exists():
        console.print(f"[red]{target_dir} already exists.[/red]")
        raise typer.Exit(1)

    generate_project(target_dir, pname, description, rec)

    console.print(f"\n[bold]Done.[/bold] Created [cyan]{pname}/[/cyan]\n")
    console.print(f"  cd {pname}")
    console.print("  uv sync")
    if rec.service == TypeofService.CLI:
        console.print(f"  uv run {pname} hello World")
    elif rec.framework == "django":
        console.print("  uv run python manage.py migrate")
        console.print("  uv run python manage.py runserver")
    elif rec.framework in ("fastapi", "litestar"):
        console.print(f"  uv run uvicorn {pname.replace('-', '_')}.main:app --reload")
    else:
        console.print(f"  uv run flask --app {pname.replace('-', '_')}.app:app run --reload")
    console.print("  uv run pytest\n")


def _toggle(val: Optional[str], default: Toggle) -> Toggle:
    if val is None:
        return default
    return Toggle(val)


def _parse_ai_packages(val: Optional[str]) -> tuple[AIPackage, ...]:
    if not val:
        return ()
    valid = {p.value for p in AIPackage}
    parts = [s.strip().lower() for s in val.split(",") if s.strip()]
    bad = [p for p in parts if p not in valid]
    if bad:
        console.print(f"[red]Unknown AI package(s): {', '.join(bad)}. "
                       f"Valid: {', '.join(sorted(valid))}[/red]")
        raise typer.Exit(1)
    return tuple(AIPackage(p) for p in parts if p)


def _build_from_flags(
    project_name: Optional[str],
    service: Optional[str],
    complexity: Optional[str],
    audience: Optional[str],
    dev_style: Optional[str],
    distribution: Optional[str],
    shape: Optional[str],
    scale: Optional[str],
    async_need: Optional[str],
    admin_need: Optional[str],
    docker: Optional[str],
    ci: Optional[str],
    ai_packages: Optional[str],
) -> Answers:
    common_required = {
        "--project-name": project_name,
        "--service": service,
    }
    missing = [name for name, val in common_required.items() if val is None]
    if missing:
        console.print(f"[red]--ci requires: {', '.join(missing)}[/red]")
        raise typer.Exit(1)

    if service not in (TypeofService.CLI.value, TypeofService.WEB.value):
        console.print(f"[red]--service must be 'cli' or 'web' (got '{service}')[/red]")
        raise typer.Exit(1)

    ai = _parse_ai_packages(ai_packages)

    if service == TypeofService.CLI.value:
        cli_required = {
            "--complexity": complexity,
            "--audience": audience,
            "--dev-style": dev_style,
            "--distribution": distribution,
        }
        missing = [name for name, val in cli_required.items() if val is None]
        if missing:
            console.print(f"[red]--ci (cli) requires: {', '.join(missing)}[/red]")
            raise typer.Exit(1)
        return CLIAnswers(
            typeofservice=TypeofService.CLI,
            complexity=Complexity(complexity),
            audience=Audience(audience),
            dev_style=DevStyle(dev_style),
            distribution=Distribution(distribution),
            docker=_toggle(docker, Toggle.NO),
            ci=_toggle(ci, Toggle.YES),
            ai_packages=ai,
        )

    web_required = {
        "--shape": shape,
        "--scale": scale,
        "--async-need": async_need,
        "--admin-need": admin_need,
    }
    missing = [name for name, val in web_required.items() if val is None]
    if missing:
        console.print(f"[red]--ci (web) requires: {', '.join(missing)}[/red]")
        raise typer.Exit(1)
    return WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape(shape),
        scale=Scale(scale),
        async_need=AsyncNeed(async_need),
        admin_need=AdminNeed(admin_need),
        docker=_toggle(docker, Toggle.YES),
        ci=_toggle(ci, Toggle.YES),
        ai_packages=ai,
    )


if __name__ == "__main__":
    app()