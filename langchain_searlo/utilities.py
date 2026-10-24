"""Wrapper around the Searlo search API."""

from __future__ import annotations

import json
from typing import Any, Literal

from langchain_core.utils import secret_from_env
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from langchain_searlo._client import DEFAULT_BASE_URL, aget, get

SearchType = Literal["web", "news", "images", "maps", "shopping"]

# Endpoint, the key that holds the result list, and the most results one call
# returns. These match the API's validation: a larger `limit` is refused.
_ENDPOINTS: dict[str, tuple[str, str, int]] = {
    "web": ("/search/web", "organic", 10),
    "news": ("/search/news", "news", 10),
    "images": ("/search/images", "images", 10),
    "maps": ("/search/maps", "places", 20),
    "shopping": ("/search/shopping", "shopping", 55),
}

# Fields kept per result when results are turned into text for a model.
_FIELDS: dict[str, tuple[str, ...]] = {
    "web": ("position", "title", "link", "snippet", "date"),
    "news": ("position", "title", "link", "snippet", "source", "date"),
    "images": ("position", "title", "imageUrl", "sourceUrl", "width", "height"),
    "maps": (
        "position",
        "title",
        "address",
        "rating",
        "reviews",
        "category",
        "phone",
        "website",
        "openState",
        "latitude",
        "longitude",
    ),
    "shopping": (
        "position",
        "title",
        "price",
        "merchant",
        "rating",
        "ratingCount",
        "link",
    ),
}


class SearloSearchAPIWrapper(BaseModel):
    """Wrapper for the Searlo search API: web, news, images, maps and shopping.

    Setup:
        Install ``langchain-searlo`` and set the ``SEARLO_API_KEY`` environment
        variable, or pass ``api_key``. Get a key at
        https://dashboard.searlo.tech/auth (new accounts get free credits).

        .. code-block:: bash

            pip install -U langchain-searlo
            export SEARLO_API_KEY="sk_..."

    Instantiate:
        .. code-block:: python

            from langchain_searlo import SearloSearchAPIWrapper

            search = SearloSearchAPIWrapper(search_type="web", k=5)

    Use:
        .. code-block:: python

            search.run("best crm for startups")  # compact JSON text for a model
            search.results("best crm for startups")  # the full API response
            await search.arun("best crm for startups")
            await search.aresults("best crm for startups")
    """

    searlo_api_key: SecretStr | None = Field(
        default_factory=secret_from_env("SEARLO_API_KEY", default=None),
        alias="api_key",
    )
    """Searlo API key. Read from ``SEARLO_API_KEY`` when not passed."""

    base_url: str = DEFAULT_BASE_URL
    """API base URL."""

    search_type: SearchType = "web"
    """Which search to run: ``web``, ``news``, ``images``, ``maps`` or ``shopping``."""

    k: int = Field(default=10, ge=1)
    """Number of results. Capped at the API maximum for the search type
    (10 for web, news and images, 20 for maps, 55 for shopping)."""

    gl: str | None = None
    """Two-letter country code for the results, for example ``us`` or ``de``.
    Country only: for maps, put the city in the query."""

    hl: str | None = None
    """Language code for the results, for example ``en`` or ``de``."""

    timeout: float = 60.0
    """Request timeout in seconds."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    @model_validator(mode="after")
    def _require_api_key(self) -> SearloSearchAPIWrapper:
        if self.searlo_api_key is None or not self.searlo_api_key.get_secret_value():
            raise ValueError(
                "No Searlo API key found. Pass api_key=... or set the "
                "SEARLO_API_KEY environment variable. Get a key at "
                "https://dashboard.searlo.tech/auth"
            )
        return self

    def _request(
        self, query: str, kwargs: dict[str, Any]
    ) -> tuple[str, dict[str, Any]]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        path, _, max_limit = _ENDPOINTS[self.search_type]
        params: dict[str, Any] = {
            "q": query,
            "limit": max(1, min(int(kwargs.pop("k", self.k)), max_limit)),
            "gl": kwargs.pop("gl", self.gl),
            "hl": kwargs.pop("hl", self.hl),
        }
        params.update(kwargs)
        return path, params

    def _api_key(self) -> str:
        if self.searlo_api_key is None:  # pragma: no cover - the validator prevents it
            raise ValueError("No Searlo API key found.")
        return self.searlo_api_key.get_secret_value()

    def results(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Run a search and return the full API response.

        Args:
            query: The search query.
            **kwargs: Extra API parameters for this call, for example
                ``page=2``, ``k=5``, ``gl="de"``.

        Returns:
            The response body as a dict. The results are under ``organic``
            (web), ``news``, ``images``, ``places`` (maps) or ``shopping``.
        """
        path, params = self._request(query, dict(kwargs))
        return get(
            path,
            params,
            api_key=self._api_key(),
            base_url=self.base_url,
            timeout=self.timeout,
        )

    async def aresults(self, query: str, **kwargs: Any) -> dict[str, Any]:
        """Async version of :meth:`results`."""
        path, params = self._request(query, dict(kwargs))
        return await aget(
            path,
            params,
            api_key=self._api_key(),
            base_url=self.base_url,
            timeout=self.timeout,
        )

    def run(self, query: str, **kwargs: Any) -> str:
        """Run a search and return the results as compact JSON text for a model."""
        return self.format_results(self.results(query, **kwargs))

    async def arun(self, query: str, **kwargs: Any) -> str:
        """Async version of :meth:`run`."""
        return self.format_results(await self.aresults(query, **kwargs))

    def result_list(self, response: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the list of results from an API response for this search type."""
        key = _ENDPOINTS[self.search_type][1]
        items = response.get(key) or []
        return [item for item in items if isinstance(item, dict)]

    def format_results(self, response: dict[str, Any]) -> str:
        """Turn an API response into compact JSON text with the useful fields."""
        fields = _FIELDS[self.search_type]
        trimmed = [
            {f: item[f] for f in fields if item.get(f) not in (None, "", [])}
            for item in self.result_list(response)
        ]
        if not trimmed:
            return "No results found."
        return json.dumps(trimmed, ensure_ascii=False)
