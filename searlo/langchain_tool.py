"""Optional LangChain tool wrapper. Requires `pip install searlo[langchain]`."""

from typing import Optional, Type

from .client import Searlo


def _get_base_classes():
    try:
        from langchain_core.tools import BaseTool
        from pydantic import BaseModel, Field
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "SearloSearchTool requires langchain-core. Install with: "
            "pip install searlo[langchain]"
        ) from exc
    return BaseTool, BaseModel, Field


class SearloSearchInput:
    """Lazily built to avoid a hard pydantic/langchain import at module load."""


def _build_tool_class() -> Type:
    BaseTool, BaseModel, Field = _get_base_classes()

    class _SearloSearchInput(BaseModel):
        query: str = Field(description="The search query to run against Google.")

    class SearloSearchTool(BaseTool):
        """LangChain Tool that runs a live Google search via Searlo."""

        name: str = "searlo_search"
        description: str = (
            "Search Google for current, real-world information. Input should be "
            "a search query. Returns organic results, titles, links, and snippets."
        )
        args_schema: Type[BaseModel] = _SearloSearchInput
        client: Optional[Searlo] = None

        def __init__(self, api_key: Optional[str] = None, **kwargs):
            super().__init__(**kwargs)
            self.client = Searlo(api_key=api_key)

        def _run(self, query: str) -> str:
            results = self.client.search(query, num=5)
            organic = results.get("organic", [])
            if not organic:
                return "No results found."
            lines = []
            for item in organic[:5]:
                lines.append(
                    f"{item.get('title', '')}\n{item.get('link', '')}\n"
                    f"{item.get('snippet', '')}"
                )
            return "\n\n".join(lines)

        async def _arun(self, query: str) -> str:
            return self._run(query)

    return SearloSearchTool


def SearloSearchTool(api_key: Optional[str] = None, **kwargs):  # noqa: N802
    """Factory returning a LangChain-compatible Searlo search tool instance."""
    cls = _build_tool_class()
    return cls(api_key=api_key, **kwargs)
