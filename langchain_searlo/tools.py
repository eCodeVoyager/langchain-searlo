"""Searlo search tool for LangChain."""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.callbacks import (
    AsyncCallbackManagerForToolRun,
    CallbackManagerForToolRun,
)
from langchain_core.tools import BaseTool, ToolException
from pydantic import BaseModel, Field, model_validator

from langchain_searlo._client import SearloAPIError
from langchain_searlo.utilities import SearloSearchAPIWrapper

_WRAPPER_FIELDS = frozenset(
    {"api_key", "searlo_api_key", "base_url", "search_type", "k", "gl", "hl", "timeout"}
)

_NAMES = {
    "web": "searlo_search",
    "news": "searlo_news_search",
    "images": "searlo_image_search",
    "maps": "searlo_maps_search",
    "shopping": "searlo_shopping_search",
}

_DESCRIPTIONS = {
    "web": (
        "Live web search results from Searlo as JSON: title, link and snippet. "
        "Use it for current events and for facts you need to check. "
        "Input: a search query."
    ),
    "news": (
        "Live news search results from Searlo as JSON: headline, link, snippet, "
        "publisher and date. Use it for recent news on a topic. Input: a search query."
    ),
    "images": (
        "Live image search results from Searlo as JSON: title, image URL, source "
        "page, width and height. Input: a search query."
    ),
    "maps": (
        "Live maps results from Searlo as JSON: business name, address, rating, "
        "review count, category, phone, website, opening state and coordinates. "
        "Use it for local businesses and places. Input: what and where, for "
        "example 'coffee shops in Austin'."
    ),
    "shopping": (
        "Live shopping results from Searlo as JSON: product title, price, "
        "merchant, rating and link. Use it to compare products and prices. "
        "Input: a product search query."
    ),
}


class SearloSearchInput(BaseModel):
    """Input for the Searlo search tool."""

    query: str = Field(
        description="The search query, as you would type it into a search box."
    )


class SearloSearchResults(BaseTool):
    """Tool that runs a live search with the Searlo API.

    Setup:
        Install ``langchain-searlo`` and set ``SEARLO_API_KEY``.

        .. code-block:: bash

            pip install -U langchain-searlo
            export SEARLO_API_KEY="sk_..."

    Instantiate:
        .. code-block:: python

            from langchain_searlo import SearloSearchResults

            tool = SearloSearchResults(k=5)  # web search
            news = SearloSearchResults(search_type="news", gl="gb")

    Invoke directly with args:
        .. code-block:: python

            tool.invoke({"query": "best crm for startups"})

        The content is a JSON list of the results with the useful fields.

    Invoke with a tool call:
        .. code-block:: python

            msg = tool.invoke(
                {
                    "args": {"query": "best crm for startups"},
                    "id": "1",
                    "name": tool.name,
                    "type": "tool_call",
                }
            )
            msg.content  # compact JSON text for the model
            msg.artifact  # the full API response as a dict
    """

    name: str = "searlo_search"
    description: str = _DESCRIPTIONS["web"]
    args_schema: type[BaseModel] = SearloSearchInput
    response_format: Literal["content", "content_and_artifact"] = "content_and_artifact"
    handle_tool_error: bool = True
    """Return API errors (bad key, no credits, rate limit) to the model as the
    tool result instead of raising. Set to ``False`` to raise ``ToolException``."""

    api_wrapper: SearloSearchAPIWrapper = Field(default_factory=SearloSearchAPIWrapper)
    """The API wrapper. Built from ``api_key``, ``search_type``, ``k``, ``gl``,
    ``hl``, ``base_url`` and ``timeout`` when those are passed to the tool."""

    @model_validator(mode="before")
    @classmethod
    def _build_wrapper(cls, data: Any) -> Any:
        if not isinstance(data, dict) or data.get("api_wrapper") is not None:
            return data
        wrapper_args = {k: v for k, v in data.items() if k in _WRAPPER_FIELDS}
        if not wrapper_args:
            return data
        rest = {k: v for k, v in data.items() if k not in _WRAPPER_FIELDS}
        rest["api_wrapper"] = SearloSearchAPIWrapper(**wrapper_args)
        return rest

    @model_validator(mode="after")
    def _name_for_type(self) -> SearloSearchResults:
        search_type = self.api_wrapper.search_type
        if "name" not in self.model_fields_set:
            self.name = _NAMES[search_type]
        if "description" not in self.model_fields_set:
            self.description = _DESCRIPTIONS[search_type]
        return self

    def _run(
        self,
        query: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> tuple[str, dict[str, Any]]:
        try:
            response = self.api_wrapper.results(query)
        except (SearloAPIError, ValueError) as exc:
            raise ToolException(str(exc)) from exc
        return self.api_wrapper.format_results(response), response

    async def _arun(
        self,
        query: str,
        run_manager: AsyncCallbackManagerForToolRun | None = None,
    ) -> tuple[str, dict[str, Any]]:
        try:
            response = await self.api_wrapper.aresults(query)
        except (SearloAPIError, ValueError) as exc:
            raise ToolException(str(exc)) from exc
        return self.api_wrapper.format_results(response), response
