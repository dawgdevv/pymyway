"""Renders the recommended project scaffold onto disk, loading Jinja2 templates
from the packaged `pymyway/templates/` subpackage.

Layout per service:

CLI (argparse|click|typer):
    <target>/src/<package>/__init__.py
    <target>/src/<package>/cli.py
    <target>/tests/test_cli.py
    <target>/pyproject.toml, README.md, .gitignore
    [optional] Dockerfile, .github/workflows/ci.yml
    [optional] src/<package>/ai_pkg/__init__.py + per-package modules + tests

WEB fastapi|litestar:
    <target>/src/<package>/__init__.py
    <target>/src/<package>/main.py
    <target>/tests/test_main.py
    <target>/pyproject.toml, README.md, .gitignore
    [optional] Dockerfile, docker-compose.yml, .github/workflows/ci.yml
    [optional] src/<package>/ai_pkg/...

WEB flask:
    <target>/src/<package>/__init__.py
    <target>/src/<package>/app.py
    <target>/tests/test_app.py
    <target>/pyproject.toml, README.md, .gitignore
    [optional] ...

WEB django:
    <target>/manage.py
    <target>/src/<package>/__init__.py, settings.py, urls.py, asgi.py, wsgi.py, views.py
    <target>/tests/test_views.py
    <target>/pyproject.toml, README.md, .gitignore
    [optional] ...
"""

from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from pymyway.ai_packages import AIPackage, spec_for
from pymyway.recommend import Recommendation, TypeofService

_ENV = Environment(
    loader=PackageLoader("pymyway", "templates"),
    autoescape=select_autoescape(disabled_extensions=("j2",), default=False),
    keep_trailing_newline=True,
)

_ENTRY_POINT_BY_CLI_FRAMEWORK = {
    "argparse": "main",
    "click": "cli",
    "typer": "app",
}


def _render(rel: str, ctx: dict) -> str:
    return _ENV.get_template(rel).render(**ctx)


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _start_command(service: TypeofService, framework: str, project_name: str, package_name: str) -> str:
    if service == TypeofService.CLI:
        return f"uv run {project_name} hello World"
    if framework in ("fastapi", "litestar"):
        return f"uv run uvicorn {package_name}.main:app --reload"
    if framework == "flask":
        return f"uv run flask --app {package_name}.app:app run --reload"
    if framework == "django":
        return "uv run python manage.py runserver"
    return ""


def _ai_deps(ai_packages: tuple[AIPackage, ...]) -> list[str]:
    """Collect all pyproject deps from selected AI packages (deduped, order-preserving)."""
    seen: set[str] = set()
    deps: list[str] = []
    for pkg in ai_packages:
        for dep in spec_for(pkg).pyproject_deps:
            key = dep.split(">")[0].split("=")[0].split("[")[0].strip().lower()
            if key not in seen:
                seen.add(key)
                deps.append(dep)
    return deps


def _ai_labels(ai_packages: tuple[AIPackage, ...]) -> list[dict]:
    return [
        {"label": spec_for(p).label, "why": spec_for(p).why}
        for p in ai_packages
    ]


def _common_ctx(
    project_name: str, description: str, rec: Recommendation, package_name: str
) -> dict:
    return {
        "project_name": project_name,
        "package_name": package_name,
        "description": description,
        "framework": rec.framework,
        "reason": rec.reason,
        "service": rec.service,
        "start_command": _start_command(rec.service, rec.framework, project_name, package_name),
        "ai_packages": rec.ai_packages,
        "ai_deps": _ai_deps(rec.ai_packages),
        "ai_labels": _ai_labels(rec.ai_packages),
    }


def _gen_ai_pkg(src_pkg: Path, tests: Path, ctx: dict) -> None:
    """Write the shared ai_pkg/__init__.py + per-package modules + tests."""
    if not ctx.get("ai_packages"):
        return
    ai_dir = src_pkg / "ai_pkg"
    _write(ai_dir / "__init__.py", _render("ai_pkg/__init__.py.j2", ctx))
    for pkg in ctx["ai_packages"]:
        spec = spec_for(pkg)
        _write(ai_dir / f"{pkg.value}.py", _render(spec.template, ctx))
        _write(tests / f"test_{pkg.value}.py", _render(spec.test_template, ctx))


def _gen_cli(target: Path, project_name: str, description: str, rec: Recommendation) -> None:
    package_name = project_name.replace("-", "_")
    ctx = _common_ctx(project_name, description, rec, package_name)
    ctx["entry_point"] = _ENTRY_POINT_BY_CLI_FRAMEWORK[rec.framework]
    ctx["supports_rich"] = rec.supports_rich
    ctx["needs_pyinstaller"] = rec.needs_pyinstaller
    ctx["docker"] = rec.docker
    ctx["ci"] = rec.ci

    src_pkg = target / "src" / package_name
    tests = target / "tests"
    _write(src_pkg / "__init__.py", "")
    _write(src_pkg / "cli.py", _render(f"cli/{rec.framework}/cli.py.j2", ctx))
    _write(tests / "test_cli.py", _render(f"cli/{rec.framework}/test_cli.py.j2", ctx))
    _write(target / "pyproject.toml", _render("cli/pyproject.toml.j2", ctx))

    # README: base + AI snippet
    readme = _render("cli/README.md.j2", ctx)
    if rec.ai_packages:
        readme += "\n" + _render("ai_pkg/README_snippet.md.j2", ctx)
    _write(target / "README.md", readme)

    _write(target / ".gitignore", _render("common/.gitignore.j2", ctx))

    _gen_ai_pkg(src_pkg, tests, ctx)

    if rec.docker:
        _write(target / "Dockerfile", _render("common/Dockerfile.j2", ctx))
    if rec.ci:
        _write(target / ".github" / "workflows" / "ci.yml", _render("common/ci.yml.j2", ctx))


def _gen_web(target: Path, project_name: str, description: str, rec: Recommendation) -> None:
    package_name = project_name.replace("-", "_")
    ctx = _common_ctx(project_name, description, rec, package_name)
    ctx["db"] = rec.db
    ctx["orm"] = rec.orm
    ctx["migrations"] = rec.migrations
    ctx["auth"] = rec.auth
    ctx["docker"] = rec.docker
    ctx["ci"] = rec.ci

    src_pkg = target / "src" / package_name
    tests = target / "tests"
    _write(src_pkg / "__init__.py", "")

    if rec.framework == "fastapi":
        _write(src_pkg / "main.py", _render("web/fastapi/main.py.j2", ctx))
        _write(tests / "test_main.py", _render("web/fastapi/test_main.py.j2", ctx))
    elif rec.framework == "litestar":
        _write(src_pkg / "main.py", _render("web/litestar/main.py.j2", ctx))
        _write(tests / "test_main.py", _render("web/litestar/test_main.py.j2", ctx))
    elif rec.framework == "flask":
        _write(src_pkg / "app.py", _render("web/flask/app.py.j2", ctx))
        _write(tests / "test_app.py", _render("web/flask/test_app.py.j2", ctx))
    elif rec.framework == "django":
        _write(target / "manage.py", _render("web/django/manage.py.j2", ctx))
        _write(src_pkg / "settings.py", _render("web/django/settings.py.j2", ctx))
        _write(src_pkg / "urls.py", _render("web/django/urls.py.j2", ctx))
        _write(src_pkg / "asgi.py", _render("web/django/asgi.py.j2", ctx))
        _write(src_pkg / "wsgi.py", _render("web/django/wsgi.py.j2", ctx))
        _write(src_pkg / "views.py", _render("web/django/views.py.j2", ctx))
        _write(tests / "test_views.py", _render("web/django/test_views.py.j2", ctx))
    else:
        raise ValueError(f"Unknown web framework: {rec.framework}")

    _write(target / "pyproject.toml", _render("web/pyproject.toml.j2", ctx))

    # README: base + AI snippet
    readme = _render("web/README.md.j2", ctx)
    if rec.ai_packages:
        readme += "\n" + _render("ai_pkg/README_snippet.md.j2", ctx)
    _write(target / "README.md", readme)

    _write(target / ".gitignore", _render("common/.gitignore.j2", ctx))

    _gen_ai_pkg(src_pkg, tests, ctx)

    if rec.docker:
        _write(target / "Dockerfile", _render("common/Dockerfile.j2", ctx))
        if rec.db == "postgres":
            _write(target / "docker-compose.yml", _render("web/docker-compose.yml.j2", ctx))
    if rec.ci:
        _write(target / ".github" / "workflows" / "ci.yml", _render("common/ci.yml.j2", ctx))


def generate_project(
    target_dir: Path,
    project_name: str,
    description: str,
    rec: Recommendation,
) -> None:
    """Write a complete, runnable project to target_dir based on the recommendation."""
    target_dir.mkdir(parents=True, exist_ok=True)
    if rec.service == TypeofService.CLI:
        _gen_cli(target_dir, project_name, description, rec)
    elif rec.service == TypeofService.WEB:
        _gen_web(target_dir, project_name, description, rec)
    else:
        raise ValueError(f"Unknown service: {rec.service}")