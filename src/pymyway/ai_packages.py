"""AI package catalog: the options offered in the `ai_pkg` step.

The catalog maps a logical option (LangChain / LangGraph / LiteLLM) to:
  * the PyPI package name(s) to add to pyproject.toml
  * the template module name (under templates/ai_pkg/<name>.py.j2)
  * a one-line "why" shown next to the live stats panel

Live stats (version, last upload, downloads/mo) are fetched from PyPI at
selection time — see pymyway.pystats — so this catalog intentionally stores
NO hardcoded popularity numbers (PRD §7: keep recommendation currency
data-driven, revisited on a cadence, not baked in).
"""

from dataclasses import dataclass
from enum import Enum


class AIPackage(str, Enum):
    LANGCHAIN = "langchain"
    LANGGRAPH = "langgraph"
    LITELLM = "litellm"


@dataclass(frozen=True)
class AIPackageSpec:
    option: AIPackage
    pypi_name: str            # the package to query on PyPI for stats
    pyproject_deps: tuple[str, ...]  # deps to inject into the generated pyproject.toml
    template: str             # template path under templates/ai_pkg/
    test_template: str        # template path for the corresponding test
    label: str                # display label for the questionary choice
    why: str                  # one-line rationale shown next to live stats


AI_PACKAGES: dict[AIPackage, AIPackageSpec] = {
    AIPackage.LANGCHAIN: AIPackageSpec(
        option=AIPackage.LANGCHAIN,
        pypi_name="langchain",
        pyproject_deps=(
            "langchain>=1.0",
            "langchain-core>=1.0",
            "langchain-openai",
        ),
        template="ai_pkg/langchain.py.j2",
        test_template="ai_pkg/test_langchain.py.j2",
        label="LangChain — agents, chains, retrieval, LLM app composition",
        why="The composable building blocks for LLM apps. Pair with a provider "
            "package like langchain-openai. Use this for chains / RAG / tools.",
    ),
    AIPackage.LANGGRAPH: AIPackageSpec(
        option=AIPackage.LANGGRAPH,
        pypi_name="langgraph",
        pyproject_deps=(
            "langgraph>=1.0",
            "langchain-core>=1.0",
        ),
        template="ai_pkg/langgraph.py.j2",
        test_template="ai_pkg/test_langgraph.py.j2",
        label="LangGraph — stateful, multi-actor agent graphs (loops, branches, HITL)",
        why="When you need fine-grained control over agent orchestration: cycles, "
            "branching, human-in-the-loop, persistence. Sits on langchain-core.",
    ),
    AIPackage.LITELLM: AIPackageSpec(
        option=AIPackage.LITELLM,
        pypi_name="litellm",
        pyproject_deps=("litellm>=1.0",),
        template="ai_pkg/litellm.py.j2",
        test_template="ai_pkg/test_litellm.py.j2",
        label="LiteLLM — one interface for 100+ LLM providers (OpenAI, Anthropic, …)",
        why="Call any provider with a unified completion() API. Good when you want "
            "provider switching without committing to the LangChain abstractions.",
    ),
}


def spec_for(option: AIPackage) -> AIPackageSpec:
    return AI_PACKAGES[option]
