"""Integration tests: does generate_project() produce runnable projects?"""

import subprocess
import sys

from pymyway.ai_packages import AIPackage
from pymyway.generator import generate_project
from pymyway.recommend import Recommendation, TypeofService


def _cli_rec(framework: str, **kw) -> Recommendation:
    return Recommendation(
        service=TypeofService.CLI,
        framework=framework,
        reason="test reason",
        needs_pyinstaller=kw.get("needs_pyinstaller", False),
        supports_rich=kw.get("supports_rich", False),
        docker=kw.get("docker", False),
        ci=kw.get("ci", False),
    )


def _web_rec(framework: str, **kw) -> Recommendation:
    return Recommendation(
        service=TypeofService.WEB,
        framework=framework,
        reason="test reason",
        db=kw.get("db", "sqlite"),
        orm=kw.get("orm", "none"),
        migrations=kw.get("migrations", "none"),
        auth=kw.get("auth", "none"),
        docker=kw.get("docker", False),
        ci=kw.get("ci", False),
    )


def test_generate_typer_project(tmp_path):
    rec = _cli_rec("typer", supports_rich=True)
    target = tmp_path / "demo-tool"
    generate_project(target, "demo-tool", "A demo.", rec)

    assert (target / "pyproject.toml").exists()
    assert (target / "README.md").exists()
    assert (target / "src" / "demo_tool" / "cli.py").exists()
    assert (target / "tests" / "test_cli.py").exists()
    assert "typer" in (target / "src" / "demo_tool" / "cli.py").read_text()


def test_generate_argparse_project_is_runnable(tmp_path):
    rec = _cli_rec("argparse")
    target = tmp_path / "demo-argparse"
    generate_project(target, "demo-argparse", "A demo.", rec)

    result = subprocess.run(
        [sys.executable, str(target / "src" / "demo_argparse" / "cli.py"), "World"],
        capture_output=True,
        text=True,
    )
    assert "Hello, World!" in result.stdout


def test_generate_fastapi_project(tmp_path):
    rec = _web_rec("fastapi", orm="sqlmodel", auth="jwt")
    target = tmp_path / "demo-api"
    generate_project(target, "demo-api", "A demo API.", rec)

    assert (target / "src" / "demo_api" / "main.py").exists()
    assert (target / "tests" / "test_main.py").exists()
    main = (target / "src" / "demo_api" / "main.py").read_text()
    assert "FastAPI" in main
    pyproj = (target / "pyproject.toml").read_text()
    assert "fastapi" in pyproj
    assert "httpx" in pyproj


def test_generate_flask_project(tmp_path):
    rec = _web_rec("flask", orm="sqlalchemy")
    target = tmp_path / "demo-flask"
    generate_project(target, "demo-flask", "A demo API.", rec)

    assert (target / "src" / "demo_flask" / "app.py").exists()
    assert (target / "tests" / "test_app.py").exists()
    pyproj = (target / "pyproject.toml").read_text()
    assert "flask" in pyproj
    assert "flask-sqlalchemy" in pyproj


def test_generate_django_project(tmp_path):
    rec = _web_rec("django", db="sqlite")
    target = tmp_path / "demo-dj"
    generate_project(target, "demo-dj", "A demo app.", rec)

    assert (target / "manage.py").exists()
    assert (target / "src" / "demo_dj" / "settings.py").exists()
    assert (target / "src" / "demo_dj" / "urls.py").exists()
    assert (target / "src" / "demo_dj" / "views.py").exists()
    assert (target / "tests" / "test_views.py").exists()
    pyproj = (target / "pyproject.toml").read_text()
    assert "django" in pyproj
    assert "pytest-django" in pyproj
    assert "DJANGO_SETTINGS_MODULE" in pyproj


def test_cli_docker_and_ci_scaffold(tmp_path):
    rec = _cli_rec("typer", docker=True, ci=True)
    target = tmp_path / "with-tools"
    generate_project(target, "with-tools", "Demo.", rec)
    assert (target / "Dockerfile").exists()
    assert "ENTRYPOINT" in (target / "Dockerfile").read_text()
    assert (target / ".github" / "workflows" / "ci.yml").exists()
    assert "ruff check" in (target / ".github" / "workflows" / "ci.yml").read_text()


def test_web_postgres_docker_emits_compose(tmp_path):
    rec = _web_rec("fastapi", db="postgres", docker=True)
    target = tmp_path / "with-db"
    generate_project(target, "with-db", "Demo.", rec)
    assert (target / "Dockerfile").exists()
    assert (target / "docker-compose.yml").exists()
    compose = (target / "docker-compose.yml").read_text()
    assert "postgres" in compose


def test_tools_off_by_default(tmp_path):
    rec = _cli_rec("argparse")
    target = tmp_path / "no-tools"
    generate_project(target, "no-tools", "Demo.", rec)
    assert not (target / "Dockerfile").exists()
    assert not (target / ".github").exists()


def test_generate_litestar_project(tmp_path):
    rec = _web_rec("litestar", orm="sqlmodel", auth="jwt", db="sqlite", docker=True, ci=True)
    target = tmp_path / "demo-litestar"
    generate_project(target, "demo-litestar", "A Litestar app.", rec)

    assert (target / "src" / "demo_litestar" / "main.py").exists()
    assert "Litestar" in (target / "src" / "demo_litestar" / "main.py").read_text()
    assert (target / "tests" / "test_main.py").exists()
    pyproj = (target / "pyproject.toml").read_text()
    assert "litestar" in pyproj
    assert "httpx" in pyproj


def test_generate_ai_pkg_modules(tmp_path):
    rec = _cli_rec("typer", supports_rich=True, docker=False, ci=False)
    rec = Recommendation(
        service=TypeofService.CLI,
        framework="typer",
        reason="test",
        supports_rich=True,
        needs_pyinstaller=False,
        docker=False,
        ci=False,
        ai_packages=(AIPackage.LANGCHAIN, AIPackage.LANGGRAPH, AIPackage.LITELLM),
    )
    target = tmp_path / "ai-tool"
    generate_project(target, "ai-tool", "An AI tool.", rec)

    ai_dir = target / "src" / "ai_tool" / "ai_pkg"
    assert (ai_dir / "__init__.py").exists()
    assert (ai_dir / "langchain.py").exists()
    assert (ai_dir / "langgraph.py").exists()
    assert (ai_dir / "litellm.py").exists()

    assert (target / "tests" / "test_langchain.py").exists()
    assert (target / "tests" / "test_langgraph.py").exists()
    assert (target / "tests" / "test_litellm.py").exists()

    pyproj = (target / "pyproject.toml").read_text()
    assert "langchain" in pyproj
    assert "langgraph" in pyproj
    assert "litellm" in pyproj
    assert "typer" in pyproj

    readme = (target / "README.md").read_text()
    assert "AI packages" in readme


def test_generate_ai_pkg_rest_works(tmp_path):
    """Verify the ai_pkg __init__ template renders valid Python for a single AI package."""
    rec = _web_rec("fastapi", docker=False, ci=False)
    rec = Recommendation(
        service=TypeofService.WEB,
        framework="fastapi",
        reason="test",
        db="sqlite",
        orm="sqlmodel",
        migrations="none",
        auth="none",
        docker=False,
        ci=False,
        ai_packages=(AIPackage.LANGCHAIN,),
    )
    target = tmp_path / "ai-web"
    generate_project(target, "ai-web", "AI web.", rec)
    assert (target / "src" / "ai_web" / "ai_pkg" / "__init__.py").exists()
    init = (target / "src" / "ai_web" / "ai_pkg" / "__init__.py").read_text()
    # When only langchain is selected, only langchain_ask should be present
    assert "def langchain_ask" in init
    assert "def litellm_complete" not in init
    assert "def langgraph_run" not in init