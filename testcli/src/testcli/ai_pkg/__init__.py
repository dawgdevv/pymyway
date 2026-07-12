"""testcli — AI package glue.

Each chosen AI package is initialised here so the rest of the codebase calls
one small, replaceable surface. Tests monkeypatch these functions so they run
without network access or API keys.
"""

from __future__ import annotations



def langchain_ask(question: str) -> str:
    """Answer a question using LangChain + the installed provider.

    Requires an API key in the environment (e.g. OPENAI_API_KEY) and a
    provider package such as langchain-openai.
    """
    from langchain_core.messages import HumanMessage
    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI()
    response = llm.invoke([HumanMessage(content=question)])
    return response.content





def litellm_complete(prompt: str, model: str = "gpt-4o-mini") -> str:
    """Call any LiteLLM-supported provider with a unified API."""
    import litellm

    response = litellm.completion(model=model, messages=[{"content": prompt, "role": "user"}])
    return response.choices[0].message.content
