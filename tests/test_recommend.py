"""Unit tests for the decision logic — the part of the product that matters most."""

from pymyway.recommend import Answers, Audience, Complexity, DevStyle, Distribution, recommend


def test_hobby_single_command_recommends_argparse():
    answers = Answers(
        complexity=Complexity.SINGLE,
        audience=Audience.JUST_ME,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.HAS_PYTHON,
    )
    assert recommend(answers).framework == "argparse"


def test_type_hints_preference_recommends_typer():
    answers = Answers(
        complexity=Complexity.SUBCOMMANDS,
        audience=Audience.MY_TEAM,
        dev_style=DevStyle.TYPE_HINTS,
        distribution=Distribution.HAS_PYTHON,
    )
    assert recommend(answers).framework == "typer"


def test_public_nested_commands_recommends_click():
    answers = Answers(
        complexity=Complexity.NESTED,
        audience=Audience.PUBLIC,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.HAS_PYTHON,
    )
    assert recommend(answers).framework == "click"


def test_standalone_binary_flag_propagates():
    answers = Answers(
        complexity=Complexity.SINGLE,
        audience=Audience.JUST_ME,
        dev_style=DevStyle.MANUAL_CONTROL,
        distribution=Distribution.STANDALONE_BINARY,
    )
    assert recommend(answers).needs_pyinstaller is True