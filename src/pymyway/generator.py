"""Renders the recommended CLI project scaffold onto disk using Jinja2."""

from pathlib import Path

from jinja2 import Environment

from pymyway.recommend import Recommendation

_ARGPARSE_MAIN = '''"""{{ project_name }} — CLI entry point (argparse)."""

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="{{ project_name }}", description="{{ description }}")
    parser.add_argument("name", help="Who to greet")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    print(f"Hello, {args.name}!")


if __name__ == "__main__":
    main()
'''

_CLICK_MAIN = '''"""{{ project_name }} — CLI entry point (Click)."""

import click


@click.group()
def cli() -> None:
    """{{ description }}"""


@cli.command()
@click.argument("name")
def hello(name: str) -> None:
    """Greet NAME."""
    click.echo(f"Hello, {name}!")


if __name__ == "__main__":
    cli()
'''

_TYPER_MAIN = '''"""{{ project_name }} — CLI entry point (Typer)."""

import typer

app = typer.Typer(help="{{ description }}")


@app.command()
def hello(name: str) -> None:
    """Greet NAME."""
    typer.echo(f"Hello, {name}!")


if __name__ == "__main__":
    app()
'''

_TEST_MAIN = {
    "argparse": '''"""Tests for {{ project_name }} (argparse)."""

import subprocess
import sys


def test_hello():
    result = subprocess.run(
        [sys.executable, "-m", "{{ package_name }}.cli", "World"],
        capture_output=True,
        text=True,
    )
    assert "Hello, World!" in result.stdout
''',
    "click": '''"""Tests for {{ project_name }} (Click)."""

from click.testing import CliRunner

from {{ package_name }}.cli import cli


def test_hello():
    runner = CliRunner()
    result = runner.invoke(cli, ["hello", "World"])
    assert result.exit_code == 0
    assert "Hello, World!" in result.output
''',
    "typer": '''"""Tests for {{ project_name }} (Typer)."""

from typer.testing import CliRunner

from {{ package_name }}.cli import app

runner = CliRunner()


def test_hello():
    result = runner.invoke(app, ["hello", "World"])
    assert result.exit_code == 0
    assert "Hello, World!" in result.output
''',
}

_PYPROJECT = '''[project]
name = "{{ project_name }}"
version = "0.1.0"
description = "{{ description }}"
requires-python = ">=3.10"
dependencies = [
{%- if framework == "click" %}
    "click>=8.1",
{%- elif framework == "typer" %}
    "typer>=0.26",
{%- endif %}
{%- if supports_rich %}
    "rich>=13.0",
{%- endif %}
]

[project.scripts]
{{ project_name }} = "{{ package_name }}.cli:{{ entry_point }}"

[build-system]
requires = ["uv_build>=0.11.7,<0.12.0"]
build-backend = "uv_build"

[dependency-groups]
dev = ["pytest>=8.0", "ruff>=0.15"]

[tool.ruff]
line-length = 100
'''

_README = '''# {{ project_name }}

{{ description }}

**Framework:** {{ framework }}
**Why:** {{ reason }}

## Setup

```bash
uv sync
uv run {{ project_name }} hello World
```

## Test

```bash
uv run pytest
```
{% if needs_pyinstaller %}
## Building a standalone binary

You said people running this shouldn't need Python installed. Use PyInstaller:

```bash
uv add --dev pyinstaller
uv run pyinstaller --onefile src/{{ package_name }}/cli.py --name {{ project_name }}
```

The binary lands in `dist/{{ project_name }}`.
{% endif %}
'''

_GITIGNORE = """__pycache__/
*.pyc
.venv/
.pytest_cache/
dist/
build/
*.egg-info/
uv.lock
"""

_MAIN_BY_FRAMEWORK = {
    "argparse": _ARGPARSE_MAIN,
    "click": _CLICK_MAIN,
    "typer": _TYPER_MAIN,
}

_ENTRY_POINT_BY_FRAMEWORK = {
    "argparse": "main",
    "click": "cli",
    "typer": "app",
}


def generate_project(
    target_dir: Path,
    project_name: str,
    description: str,
    rec: Recommendation,
) -> None:
    """Write a complete, runnable project to target_dir based on the recommendation."""
    env = Environment()
    package_name = project_name.replace("-", "_")

    ctx = {
        "project_name": project_name,
        "package_name": package_name,
        "description": description,
        "framework": rec.framework,
        "reason": rec.reason,
        "supports_rich": rec.supports_rich,
        "needs_pyinstaller": rec.needs_pyinstaller,
        "entry_point": _ENTRY_POINT_BY_FRAMEWORK[rec.framework],
    }

    src_pkg = target_dir / "src" / package_name
    tests_dir = target_dir / "tests"
    src_pkg.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)

    (src_pkg / "__init__.py").write_text("")
    (src_pkg / "cli.py").write_text(
        env.from_string(_MAIN_BY_FRAMEWORK[rec.framework]).render(**ctx)
    )
    (tests_dir / "test_cli.py").write_text(
        env.from_string(_TEST_MAIN[rec.framework]).render(**ctx)
    )
    (target_dir / "pyproject.toml").write_text(env.from_string(_PYPROJECT).render(**ctx))
    (target_dir / "README.md").write_text(env.from_string(_README).render(**ctx))
    (target_dir / ".gitignore").write_text(_GITIGNORE)