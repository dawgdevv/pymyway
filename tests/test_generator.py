"""Integration test: does generate_project() actually produce a runnable project?"""

import subprocess
import sys

from pymyway.generator import generate_project
from pymyway.recommend import Recommendation


def test_generate_typer_project(tmp_path):
    rec = Recommendation(
        framework="typer",
        reason="test reason",
        needs_pyinstaller=False,
        supports_rich=True,
    )
    target = tmp_path / "demo-tool"
    generate_project(target, "demo-tool", "A demo.", rec)

    assert (target / "pyproject.toml").exists()
    assert (target / "README.md").exists()
    assert (target / "src" / "demo_tool" / "cli.py").exists()
    assert (target / "tests" / "test_cli.py").exists()

    content = (target / "src" / "demo_tool" / "cli.py").read_text()
    assert "typer" in content


def test_generate_argparse_project_is_importable(tmp_path):
    rec = Recommendation(
        framework="argparse",
        reason="test reason",
        needs_pyinstaller=False,
        supports_rich=False,
    )
    target = tmp_path / "demo-argparse"
    generate_project(target, "demo-argparse", "A demo.", rec)

    result = subprocess.run(
        [sys.executable, str(target / "src" / "demo_argparse" / "cli.py"), "World"],
        capture_output=True,
        text=True,
    )
    assert "Hello, World!" in result.stdout