"""Unit tests for the decision logic — the part of the product that matters most."""

from pymyway.ai_packages import AIPackage
from pymyway.recommend import (
    AdminNeed,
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


def test_cli_hobby_single_command_recommends_argparse():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SINGLE,
        audience=Audience.JUST_ME,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.HAS_PYTHON,
    )
    rec = recommend(answers)
    assert rec.service == TypeofService.CLI
    assert rec.framework == "argparse"


def test_cli_type_hints_preference_recommends_typer():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SUBCOMMANDS,
        audience=Audience.MY_TEAM,
        dev_style=DevStyle.TYPE_HINTS,
        distribution=Distribution.HAS_PYTHON,
    )
    assert recommend(answers).framework == "typer"


def test_cli_public_nested_commands_recommends_click():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.NESTED,
        audience=Audience.PUBLIC,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.HAS_PYTHON,
    )
    assert recommend(answers).framework == "click"


def test_cli_standalone_binary_flag_propagates():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SINGLE,
        audience=Audience.JUST_ME,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.STANDALONE_BINARY,
    )
    assert recommend(answers).needs_pyinstaller is True


def test_cli_defaults_docker_off_ci_on():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SUBCOMMANDS,
        audience=Audience.PUBLIC,
        dev_style=DevStyle.TYPE_HINTS,
        distribution=Distribution.HAS_PYTHON,
    )
    rec = recommend(answers)
    assert rec.docker is False
    assert rec.ci is True


def test_cli_explicit_toggles():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SINGLE,
        audience=Audience.JUST_ME,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.HAS_PYTHON,
        docker=Toggle.YES,
        ci=Toggle.NO,
    )
    rec = recommend(answers)
    assert rec.docker is True
    assert rec.ci is False


def test_web_fullstack_admin_recommends_django():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.FULL_STACK,
        scale=Scale.SMALL_TEAM,
        async_need=AsyncNeed.NO,
        admin_need=AdminNeed.YES,
    )
    rec = recommend(answers)
    assert rec.service == TypeofService.WEB
    assert rec.framework == "django"
    assert rec.orm == "django"
    assert rec.migrations == "django"


def test_web_pure_api_async_recommends_fastapi():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.PURE_API,
        scale=Scale.PRODUCTION,
        async_need=AsyncNeed.YES,
        admin_need=AdminNeed.NO,
    )
    rec = recommend(answers)
    assert rec.framework == "fastapi"
    assert rec.db == "postgres"
    assert rec.orm == "sqlmodel"
    assert rec.docker is True
    assert rec.auth == "jwt"


def test_web_microservice_production_recommends_fastapi():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.MICROSERVICE,
        scale=Scale.PRODUCTION,
        async_need=AsyncNeed.NO,
        admin_need=AdminNeed.NO,
    )
    assert recommend(answers).framework == "fastapi"


def test_web_hobby_pure_api_recommends_flask():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.PURE_API,
        scale=Scale.HOBBY,
        async_need=AsyncNeed.NO,
        admin_need=AdminNeed.NO,
        docker=Toggle.NO,
    )
    rec = recommend(answers)
    assert rec.framework == "flask"
    assert rec.db == "sqlite"
    assert rec.orm == "sqlalchemy"
    assert rec.docker is False
    assert rec.ci is True  # default


def test_web_explicit_toggles():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.PURE_API,
        scale=Scale.PRODUCTION,
        async_need=AsyncNeed.YES,
        admin_need=AdminNeed.NO,
        docker=Toggle.NO,
        ci=Toggle.NO,
    )
    rec = recommend(answers)
    assert rec.docker is False
    assert rec.ci is False


def test_web_microservice_async_recommends_litestar():
    answers = WebAnswers(
        typeofservice=TypeofService.WEB,
        shape=ProjectShape.MICROSERVICE,
        scale=Scale.PRODUCTION,
        async_need=AsyncNeed.YES,
        admin_need=AdminNeed.NO,
    )
    rec = recommend(answers)
    assert rec.framework == "litestar"
    assert rec.db == "postgres"
    assert rec.orm == "sqlmodel"
    assert rec.auth == "jwt"


def test_ai_packages_propagate_to_recommendation():
    answers = CLIAnswers(
        typeofservice=TypeofService.CLI,
        complexity=Complexity.SUBCOMMANDS,
        audience=Audience.PUBLIC,
        dev_style=DevStyle.TYPE_HINTS,
        distribution=Distribution.HAS_PYTHON,
        ai_packages=(AIPackage.LANGCHAIN, AIPackage.LITELLM),
    )
    rec = recommend(answers)
    assert rec.ai_packages == (AIPackage.LANGCHAIN, AIPackage.LITELLM)