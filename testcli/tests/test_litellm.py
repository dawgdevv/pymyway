"""Tests for testcli — LiteLLM glue (offline, monkeypatched)."""

from testcli import ai_pkg


def test_litellm_complete(monkeypatch):
    monkeypatch.setattr(ai_pkg, "litellm_complete", lambda p, model="gpt-4o-mini": f"[{model}] {p}")
    assert ai_pkg.litellm_complete("hi") == "[gpt-4o-mini] hi"