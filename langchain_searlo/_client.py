"""Minimal HTTP client for the Searlo API (sync and async).

Vendored on purpose: this package needs an async client, and keeping it here
means `langchain-searlo` depends only on `langchain-core` and `httpx`.
"""

from __future__ import annotations

from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.searlo.tech/api/v1"
USER_AGENT = "langchain-searlo"


class SearloAPIError(Exception):
    """An error answer from the Searlo API, or a network failure.

    Attributes:
        status_code: HTTP status, or ``None`` when the request never got an answer.
        code: The API's machine-readable error code, when it sent one.
        retryable: ``True`` when the same request may succeed later
            (rate limit, temporary capacity, network failure).
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: str | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.retryable = retryable


def _clean(params: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        out[key] = str(value).lower() if isinstance(value, bool) else value
    return out


def _headers(api_key: str) -> dict[str, str]:
    return {
        "x-api-key": api_key,
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }


def _parse(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        body = {"message": response.text[:500]}
    if not isinstance(body, dict):
        body = {"data": body}

    if response.status_code < 400 and body.get("success") is not False:
        return body

    status = response.status_code
    message = str(body.get("message") or body.get("error") or f"HTTP {status}")
    if status == 401:
        message = "Invalid or missing Searlo API key."
    elif status == 402:
        message = f"Not enough Searlo credits: {message}"
    retryable = status == 429 or bool(body.get("retryable"))
    raise SearloAPIError(
        f"Searlo API error {status}: {message}",
        status_code=status,
        code=body.get("code") or body.get("errorCode"),
        retryable=retryable,
    )


def get(
    path: str,
    params: dict[str, Any],
    *,
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Send a GET request to the Searlo API and return the JSON body."""
    url = base_url.rstrip("/") + path
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.get(url, params=_clean(params), headers=_headers(api_key))
    except httpx.HTTPError as exc:
        raise SearloAPIError(
            f"Network error calling the Searlo API: {exc}", retryable=True
        ) from exc
    return _parse(response)


async def aget(
    path: str,
    params: dict[str, Any],
    *,
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Async version of :func:`get`."""
    url = base_url.rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(
                url, params=_clean(params), headers=_headers(api_key)
            )
    except httpx.HTTPError as exc:
        raise SearloAPIError(
            f"Network error calling the Searlo API: {exc}", retryable=True
        ) from exc
    return _parse(response)
