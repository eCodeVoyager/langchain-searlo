import json

import httpx
import pytest
import respx
from pydantic import ValidationError

from langchain_searlo import SearloAPIError, SearloSearchAPIWrapper

from .fixtures import BASE_URL, IMAGES, MAPS, NEWS, SHOPPING, WEB


@pytest.fixture
def api():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        yield router


def test_requires_an_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SEARLO_API_KEY", raising=False)
    with pytest.raises(ValidationError, match="SEARLO_API_KEY"):
        SearloSearchAPIWrapper()


def test_reads_the_key_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, api
) -> None:
    monkeypatch.setenv("SEARLO_API_KEY", "sk_env")
    route = api.get("/search/web").respond(json=WEB)
    SearloSearchAPIWrapper().results("q")
    assert route.calls.last.request.headers["x-api-key"] == "sk_env"


def test_key_is_not_in_repr() -> None:
    wrapper = SearloSearchAPIWrapper(api_key="sk_secret_value")
    assert "sk_secret_value" not in repr(wrapper)
    assert "sk_secret_value" not in str(wrapper.model_dump())


def test_web_search_request(api) -> None:
    route = api.get("/search/web").respond(json=WEB)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", k=3, gl="us", hl="en")
    data = wrapper.results("best crm for startups")

    assert data["organic"][0]["link"] == "https://example.com/best-crm"
    request = route.calls.last.request
    assert request.headers["x-api-key"] == "sk_test"
    assert request.headers["accept"] == "application/json"
    assert dict(request.url.params) == {
        "q": "best crm for startups",
        "limit": "3",
        "gl": "us",
        "hl": "en",
    }


def test_per_call_options_override_defaults(api) -> None:
    route = api.get("/search/web").respond(json=WEB)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", gl="us")
    wrapper.results("q", page=2, gl="de", k=4)
    params = dict(route.calls.last.request.url.params)
    assert params == {"q": "q", "limit": "4", "gl": "de", "page": "2"}


@pytest.mark.parametrize(
    ("search_type", "path", "k", "sent_limit"),
    [
        ("web", "/search/web", 25, "10"),
        ("news", "/search/news", 25, "10"),
        ("images", "/search/images", 25, "10"),
        ("maps", "/search/maps", 50, "20"),
        ("shopping", "/search/shopping", 100, "55"),
    ],
)
def test_limit_is_capped_at_the_api_maximum(
    api, search_type, path, k, sent_limit
) -> None:
    route = api.get(path).respond(json={})
    SearloSearchAPIWrapper(api_key="sk_test", search_type=search_type, k=k).results("q")
    assert route.calls.last.request.url.params["limit"] == sent_limit


@pytest.mark.parametrize(
    ("search_type", "path", "body", "expected_first"),
    [
        (
            "web",
            "/search/web",
            WEB,
            {
                "position": 1,
                "title": "The 10 best CRMs for startups in 2026",
                "link": "https://example.com/best-crm",
                "snippet": "We compared pricing, setup time and integrations.",
                "date": "2026-09-12",
            },
        ),
        (
            "news",
            "/search/news",
            NEWS,
            {
                "position": 1,
                "title": "ECB holds rates",
                "link": "https://news.example.com/ecb",
                "snippet": "The bank kept its deposit rate unchanged.",
                "source": "Example News",
                "date": "2026-10-02",
            },
        ),
        (
            "images",
            "/search/images",
            IMAGES,
            {
                "position": 1,
                "title": "Red panda",
                "imageUrl": "https://img.example.com/panda.jpg",
                "sourceUrl": "https://example.com/pandas",
                "width": 1200,
                "height": 800,
            },
        ),
        (
            "maps",
            "/search/maps",
            MAPS,
            {
                "position": 1,
                "title": "Example Coffee",
                "address": "100 Congress Ave, Austin, TX",
                "rating": 4.7,
                "reviews": 1290,
                "category": "Coffee shop",
                "phone": "+1 512-555-0100",
                "website": "https://examplecoffee.com",
                "openState": "Open until 6 PM",
                "latitude": 30.2649,
                "longitude": -97.7444,
            },
        ),
        (
            "shopping",
            "/search/shopping",
            SHOPPING,
            {
                "position": 1,
                "title": "Trail Runner 5",
                "price": "$129.99",
                "merchant": "Example Outdoor",
                "rating": 4.6,
                "ratingCount": 812,
                "link": "https://shop.example.com/trail-runner-5",
            },
        ),
    ],
)
def test_run_returns_compact_json(api, search_type, path, body, expected_first) -> None:
    api.get(path).respond(json=body)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", search_type=search_type)
    text = wrapper.run("q")
    assert json.loads(text)[0] == expected_first


def test_run_with_no_results(api) -> None:
    api.get("/search/web").respond(json={"organic": [], "credits": 1})
    assert SearloSearchAPIWrapper(api_key="sk_test").run("zzzz") == "No results found."


def test_empty_query_is_refused_before_any_request(api) -> None:
    route = api.get("/search/web").respond(json=WEB)
    with pytest.raises(ValueError, match="non-empty"):
        SearloSearchAPIWrapper(api_key="sk_test").results("   ")
    assert not route.called


@pytest.mark.parametrize(
    ("status", "body", "message", "retryable", "code"),
    [
        (
            401,
            {"success": False, "message": "Unauthorized"},
            "Invalid or missing Searlo API key",
            False,
            None,
        ),
        (
            402,
            {"success": False, "message": "Insufficient credits"},
            "Not enough Searlo credits",
            False,
            None,
        ),
        (
            429,
            {"success": False, "message": "Too many requests"},
            "Too many requests",
            True,
            None,
        ),
        (
            400,
            {
                "success": False,
                "code": "VALIDATION_ERROR",
                "message": "Query validation failed: Limit cannot exceed 10",
            },
            "Limit cannot exceed 10",
            False,
            "VALIDATION_ERROR",
        ),
        (
            503,
            {
                "success": False,
                "code": "UPSTREAM_UNAVAILABLE",
                "message": "Try again shortly.",
                "retryable": True,
            },
            "Try again shortly.",
            True,
            "UPSTREAM_UNAVAILABLE",
        ),
    ],
)
def test_api_errors(api, status, body, message, retryable, code) -> None:
    api.get("/search/web").respond(status, json=body)
    with pytest.raises(SearloAPIError, match=message) as info:
        SearloSearchAPIWrapper(api_key="sk_test").results("q")
    assert info.value.status_code == status
    assert info.value.retryable is retryable
    assert info.value.code == code


def test_non_json_error_body(api) -> None:
    api.get("/search/web").respond(502, text="<html>Bad gateway</html>")
    with pytest.raises(SearloAPIError, match="502") as info:
        SearloSearchAPIWrapper(api_key="sk_test").results("q")
    assert info.value.status_code == 502


def test_network_error_is_retryable(api) -> None:
    api.get("/search/web").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(SearloAPIError, match="Network error") as info:
        SearloSearchAPIWrapper(api_key="sk_test").results("q")
    assert info.value.retryable is True
    assert info.value.status_code is None


async def test_async_results(api) -> None:
    route = api.get("/search/news").respond(json=NEWS)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", search_type="news", k=1)
    data = await wrapper.aresults("ecb rate decision")
    assert data["news"][0]["source"] == "Example News"
    assert route.calls.last.request.url.params["limit"] == "1"


async def test_async_run(api) -> None:
    api.get("/search/maps").respond(json=MAPS)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", search_type="maps")
    text = await wrapper.arun("coffee shops in austin")
    assert json.loads(text)[0]["title"] == "Example Coffee"


async def test_async_error(api) -> None:
    api.get("/search/web").respond(
        402, json={"success": False, "message": "Insufficient credits"}
    )
    with pytest.raises(SearloAPIError) as info:
        await SearloSearchAPIWrapper(api_key="sk_test").aresults("q")
    assert info.value.status_code == 402


def test_custom_base_url() -> None:
    with respx.mock(base_url="http://localhost:3000/api/v1") as router:
        route = router.get("/search/web").respond(json=WEB)
        SearloSearchAPIWrapper(
            api_key="sk_test", base_url="http://localhost:3000/api/v1/"
        ).results("q")
        assert route.called
