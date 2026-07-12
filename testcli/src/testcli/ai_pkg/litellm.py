"""testcli — LiteLLM integration.

One unified `complete(...)` that hits whichever provider you set the API key
for. See https://docs.litellm.ai for the model name format.
"""

from testcli import ai_pkg


def complete(prompt: str, model: str = "gpt-4o-mini") -> str:
    """Return a completion from the configured provider via LiteLLM."""
    return ai_pkg.litellm_complete(prompt, model=model)