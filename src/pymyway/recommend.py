"""Decision logic: turns answers into a framework recommendation with a visible reason.

Two independent pipelines share this module:
  * CLI pipeline     -> argparse | click | typer
  * Web pipeline     -> fastapi  | django | flask

Each recommend_* function is pure: same answers in, same Recommendation out.
No I/O, no prompts.
"""

from dataclasses import dataclass
from enum import Enum

from pymyway.ai_packages import AIPackage


class TypeofService(str, Enum):
    CLI = "cli"
    WEB = "web"


# --- CLI pipeline enums -----------------------------------------------------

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


# --- Web pipeline enums -----------------------------------------------------

class ProjectShape(str, Enum):
    PURE_API = "pure_api"
    FULL_STACK = "full_stack"
    MICROSERVICE = "microservice"


class WebFramework(str, Enum):
    """The four web frameworks pymyway can scaffold."""

    FASTAPI = "fastapi"
    DJANGO = "django"
    FLASK = "flask"
    LITESTAR = "litestar"


class Scale(str, Enum):
    HOBBY = "hobby"
    SMALL_TEAM = "small_team"
    PRODUCTION = "production"


class AsyncNeed(str, Enum):
    YES = "yes"
    NO = "no"


class AdminNeed(str, Enum):
    YES = "yes"
    NO = "no"


class Toggle(str, Enum):
    """Yes/No toggle for optional features (Docker, CI)."""

    YES = "yes"
    NO = "no"


# --- Answers (one per pipeline) --------------------------------------------

@dataclass
class CLIAnswers:
    typeofservice: TypeofService
    complexity: Complexity
    audience: Audience
    dev_style: DevStyle
    distribution: Distribution
    docker: Toggle = Toggle.NO
    ci: Toggle = Toggle.YES
    ai_packages: tuple[AIPackage, ...] = ()

    def __post_init__(self) -> None:
        self.typeofservice = TypeofService.CLI


@dataclass
class WebAnswers:
    typeofservice: TypeofService
    shape: ProjectShape
    scale: Scale
    async_need: AsyncNeed
    admin_need: AdminNeed
    docker: Toggle = Toggle.YES
    ci: Toggle = Toggle.YES
    ai_packages: tuple[AIPackage, ...] = ()

    def __post_init__(self) -> None:
        self.typeofservice = TypeofService.WEB


Answers = CLIAnswers | WebAnswers


# --- Recommendation (shared, tagged by service) -----------------------------

@dataclass
class Recommendation:
    service: TypeofService
    framework: str  # cli: argparse|click|typer ; web: fastapi|django|flask
    reason: str

    # CLI-only
    needs_pyinstaller: bool = False
    supports_rich: bool = False

    # Web-only
    db: str = ""            # "postgres" | "sqlite" | ""
    orm: str = ""           # "sqlmodel" | "sqlalchemy" | "django" | "none"
    migrations: str = ""   # "alembic" | "django" | "none"
    auth: str = ""          # "jwt" | "django" | "none"

    # Toggles (both pipelines)
    docker: bool = False
    ci: bool = False
    ai_packages: tuple["AIPackage", ...] = ()
    start_command: str = ""


# --- CLI recommendation logic ----------------------------------------------

def recommend_cli(answers: CLIAnswers) -> Recommendation:
    needs_binary = answers.distribution == Distribution.STANDALONE_BINARY
    docker = answers.docker == Toggle.YES
    ci = answers.ci == Toggle.YES
    ai = answers.ai_packages

    if answers.complexity == Complexity.SINGLE and answers.audience == Audience.JUST_ME:
        return Recommendation(
            service=TypeofService.CLI,
            framework="argparse",
            reason="Standard library, zero install — right-sized for a single-command "
                   "local script nobody else needs to run.",
            needs_pyinstaller=needs_binary,
            supports_rich=False,
            docker=docker,
            ci=ci,
            ai_packages=ai,
        )

    if answers.dev_style == DevStyle.TYPE_HINTS:
        return Recommendation(
            service=TypeofService.CLI,
            framework="typer",
            reason="Type-hint-driven with minimal boilerplate — best editor support and "
                   "fastest to extend as the tool grows.",
            needs_pyinstaller=needs_binary,
            supports_rich=True,
            docker=docker,
            ci=ci,
            ai_packages=ai,
        )

    if answers.complexity in (Complexity.SUBCOMMANDS, Complexity.NESTED) or (
        answers.audience == Audience.PUBLIC
    ):
        return Recommendation(
            service=TypeofService.CLI,
            framework="click",
            reason="Mature nested-command support and polished auto-generated help pages — "
                   "the right choice once other people are going to run this.",
            needs_pyinstaller=needs_binary,
            supports_rich=True,
            docker=docker,
            ci=ci,
            ai_packages=ai,
        )

    return Recommendation(
        service=TypeofService.CLI,
        framework="argparse",
        reason="No complexity signal pushed this toward Click or Typer — stdlib keeps it "
               "dependency-free.",
        needs_pyinstaller=needs_binary,
        supports_rich=False,
        docker=docker,
        ci=ci,
        ai_packages=ai,
    )


# --- Web recommendation logic ----------------------------------------------

def recommend_web(answers: WebAnswers) -> Recommendation:
    # 1. Pick the framework from the PRD decision table.
    if answers.shape == ProjectShape.FULL_STACK and answers.admin_need == AdminNeed.YES:
        framework = "django"
        reason = ("Batteries-included: ORM, admin panel, migrations and auth all ship "
                  "out of the box — fastest path to a working full-stack app.")
    elif answers.shape == ProjectShape.MICROSERVICE and answers.async_need == AsyncNeed.YES:
        framework = "litestar"
        reason = ("Async-first with a powerful dependency-injection system and strict "
                  "typing — excellent for structured microservices that need validated "
                  "I/O and clean service boundaries.")
    elif answers.shape == ProjectShape.PURE_API and answers.async_need == AsyncNeed.YES:
        framework = "fastapi"
        reason = ("Async-first with automatic OpenAPI docs — best fit for "
                  "high-concurrency APIs and ML/service endpoints.")
    elif answers.shape == ProjectShape.MICROSERVICE and answers.scale in (
        Scale.SMALL_TEAM,
        Scale.PRODUCTION,
    ):
        framework = "fastapi"
        reason = ("Async, lightweight and container-friendly — integrates cleanly "
                  "with other services at production scale.")
    elif answers.shape in (ProjectShape.PURE_API, ProjectShape.MICROSERVICE) and answers.scale == Scale.HOBBY:
        framework = "flask"
        reason = ("Minimal and flexible — low ceremony for a small service that "
                  "doesn't need async or an admin.")
    else:
        framework = "fastapi"
        reason = ("Modern, async-capable with great ergonomics and docs — a safe "
                  "default across most web workloads.")

    prod_scale = answers.scale == Scale.PRODUCTION

    # 2. Derive supporting choices (not asked — PRD keeps web to 4 questions).
    if answers.admin_need == AdminNeed.YES or framework == "django":
        db = "postgres" if prod_scale else "sqlite"
        orm = "django"
        migrations = "django"
        auth = "django"
    elif framework in ("fastapi", "litestar"):
        db = "postgres" if prod_scale else "sqlite"
        orm = "sqlmodel"
        migrations = "alembic"
        auth = "jwt"
    else:  # flask
        db = "postgres" if prod_scale else "sqlite"
        orm = "sqlalchemy"
        migrations = "none"
        auth = "none"

    docker = answers.docker == Toggle.YES
    ci = answers.ci == Toggle.YES
    ai = answers.ai_packages

    return Recommendation(
        service=TypeofService.WEB,
        framework=framework,
        reason=reason,
        db=db,
        orm=orm,
        migrations=migrations,
        auth=auth,
        docker=docker,
        ci=ci,
        ai_packages=ai,
    )


def recommend(answers: Answers) -> Recommendation:
    """Dispatch to the right pipeline based on the answers' service type."""
    if type(answers) is CLIAnswers:
        return recommend_cli(answers)
    if type(answers) is WebAnswers:
        return recommend_web(answers)
    raise TypeError(f"Unknown answers type: {type(answers).__name__}")