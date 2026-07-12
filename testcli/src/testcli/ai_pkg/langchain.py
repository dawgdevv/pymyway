"""testcli — LangChain integration.

A minimal, runnable entry point using LangChain 1.x. Set your provider's
API key in the environment (e.g. OPENAI_API_KEY) and call `ask("...")`.
"""

from testcli import ai_pkg


def ask(question: str) -> str:
    """Ask the configured LLM a question and return the answer as text.

    Uses whichever model provider is installed (langchain-openai etc.).
    """
    return ai_pkg.langchain_ask(question)