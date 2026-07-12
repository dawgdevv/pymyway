"""testcli — CLI entry point (Typer)."""

import typer

app = typer.Typer(help="A CLI tool.")


@app.callback()
def _main() -> None:
    """A CLI tool."""


@app.command()
def hello(name: str) -> None:
    """Greet NAME."""
    typer.echo(f"Hello, {name}!")


if __name__ == "__main__":
    app()