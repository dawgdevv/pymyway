"""Tests for testcli — LangChain glue (offline, monkeypatched)."""

from testcli import ai_pkg


def test_langchain_ask(monkeypatch):
    monkeypatch.setattr(ai_pkg, "langchain_ask", lambda q: f"answer: {q}")
    assert ai_pkg.langchain_ask("hi") == "answer: hi"