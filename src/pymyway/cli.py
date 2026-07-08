"""pymyway CLI entry point."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from pymyway.generator import generate_project
from pymyway.questions import ask_questions
from pymyway.recommend import Answers, Audience, Complexity, DevStyle, Distribution, recommend

app = typer.Typer(help="Decision-guided scaffolding for Python CLI tools.")
console = Console()


@app.command()
def init(
    project_name: str = typer.Argument(..., help="Name of the project/directory to create"),
    description: str = typer.Option("A CLI tool.", help="Short description"),
    non_interactive: bool = typer.Option(
        False, "--ci", help="Skip prompts, use flags below instead"
    ),
    complexity: Optional[str] = typer.Option(
        None, help="single|subcommands|nested (required with --ci)"
    ),
    audience: Optional[str] = typer.Option(
        None, help="just_me|my_team|public (required with --ci)"
    ),
    dev_style: Optional[str] = typer.Option(
        None, help="type_hints|manual_control (required with --ci)"
    ),
    distribution: Optional[str] = typer.Option(
        None, help="has_python|standalone_binary (required with --ci)"
    ),
) -> None:
    """Scaffold a new Python CLI tool project."""
    if non_interactive:
        missing = [
            name
            for name, val in [
                ("--complexity", complexity),
                ("--audience", audience),
                ("--dev-style", dev_style),
                ("--distribution", distribution),
            ]
            if val is None
        ]
        if missing:
            console.print(f"[red]--ci requires: {', '.join(missing)}[/red]")
            raise typer.Exit(1)
        answers = Answers(
            complexity=Complexity(complexity),
            audience=Audience(audience),
            dev_style=DevStyle(dev_style),
            distribution=Distribution(distribution),
        )
    else:
        answers = ask_questions()

    rec = recommend(answers)

    console.print(
        Panel(
            f"[bold green]{rec.framework}[/bold green]\n\n{rec.reason}",
            title="Recommendation",
        )
    )

    target_dir = Path.cwd() / project_name
    if target_dir.exists():
        console.print(f"[red]{target_dir} already exists.[/red]")
        raise typer.Exit(1)

    generate_project(target_dir, project_name, description, rec)

    console.print(f"\n[bold]Done.[/bold] Created [cyan]{project_name}/[/cyan]\n")
    console.print(f"  cd {project_name}")
    console.print("  uv sync")
    console.print(f"  uv run {project_name} hello World\n")


if __name__ == "__main__":
    app()