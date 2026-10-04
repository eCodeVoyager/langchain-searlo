import json

import pytest
import respx
from langchain_core.messages import ToolMessage
from langchain_core.tools import ToolException
from langchain_tests.integration_tests import ToolsIntegrationTests
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_searlo import SearloSearchAPIWrapper, SearloSearchResults

from .fixtures import BASE_URL, MAPS, NEWS, WEB


class TestSearloSearchResultsUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[SearloSearchResults]:
        return SearloSearchResults

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "sk_test"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "best crm for startups"}

    @property
    def init_from_env_params(self) -> tuple[dict, dict, dict]:
        return {"SEARLO_API_KEY": "sk_env"}, {}, {"name": "searlo_search"}


class TestSearloSearchResultsMockedAPI(ToolsIntegrationTests):
    """LangChain's standard integration tests, run against a mocked API."""

    @pytest.fixture(autouse=True)
    def _mock_api(self):
        with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
            router.get("/search/web").respond(json=WEB)
            yield router

    @property
    def tool_constructor(self) -> type[SearloSearchResults]:
        return SearloSearchResults

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "sk_test"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "best crm for startups"}


@pytest.fixture
def api():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        yield router


def _call(tool: SearloSearchResults, query: str = "best crm for startups") -> dict:
    return {
        "args": {"query": query},
        "id": "call_1",
        "name": tool.name,
        "type": "tool_call",
    }


def test_tool_call_returns_content_and_artifact(api) -> None:
    api.get("/search/web").respond(json=WEB)
    tool = SearloSearchResults(api_key="sk_test")
    msg = tool.invoke(_call(tool))

    assert isinstance(msg, ToolMessage)
    assert msg.tool_call_id == "call_1"
    assert json.loads(msg.content)[0]["link"] == "https://example.com/best-crm"
    assert msg.artifact == WEB


def test_direct_invoke_returns_text(api) -> None:
    api.get("/search/web").respond(json=WEB)
    out = SearloSearchResults(api_key="sk_test").invoke({"query": "best crm"})
    assert isinstance(out, str)
    assert json.loads(out)[1]["title"] == "CRM for small teams"


@pytest.mark.parametrize(
    ("search_type", "name"),
    [
        ("web", "searlo_search"),
        ("news", "searlo_news_search"),
        ("images", "searlo_image_search"),
        ("maps", "searlo_maps_search"),
        ("shopping", "searlo_shopping_search"),
    ],
)
def test_name_and_description_follow_search_type(search_type, name) -> None:
    tool = SearloSearchResults(api_key="sk_test", search_type=search_type)
    assert tool.name == name
    assert "Searlo" in tool.description
    assert tool.args == {
        "query": {
            "description": "The search query, as you would type it into a search box.",
            "title": "Query",
            "type": "string",
        }
    }


def test_explicit_name_and_description_are_kept() -> None:
    tool = SearloSearchResults(
        api_key="sk_test", search_type="news", name="news", description="Recent news."
    )
    assert tool.name == "news"
    assert tool.description == "Recent news."


def test_accepts_a_prebuilt_wrapper(api) -> None:
    route = api.get("/search/maps").respond(json=MAPS)
    wrapper = SearloSearchAPIWrapper(api_key="sk_test", search_type="maps", k=5)
    tool = SearloSearchResults(api_wrapper=wrapper)
    out = tool.invoke({"query": "coffee shops in austin"})
    assert json.loads(out)[0]["rating"] == 4.7
    assert route.calls.last.request.url.params["limit"] == "5"
    assert tool.name == "searlo_maps_search"


def test_api_error_is_returned_to_the_model(api) -> None:
    api.get("/search/web").respond(
        402, json={"success": False, "message": "Insufficient credits"}
    )
    tool = SearloSearchResults(api_key="sk_test")
    msg = tool.invoke(_call(tool))
    assert msg.status == "error"
    assert "Not enough Searlo credits" in msg.content


def test_api_error_raises_when_handling_is_off(api) -> None:
    api.get("/search/web").respond(
        401, json={"success": False, "message": "Unauthorized"}
    )
    tool = SearloSearchResults(api_key="sk_bad", handle_tool_error=False)
    with pytest.raises(ToolException, match="Invalid or missing Searlo API key"):
        tool.invoke({"query": "q"})


async def test_async_tool_call(api) -> None:
    api.get("/search/news").respond(json=NEWS)
    tool = SearloSearchResults(api_key="sk_test", search_type="news")
    msg = await tool.ainvoke(_call(tool, "ecb rate decision"))
    assert json.loads(msg.content)[0]["source"] == "Example News"
    assert msg.artifact == NEWS


async def test_async_error_is_returned_to_the_model(api) -> None:
    api.get("/search/web").respond(
        429, json={"success": False, "message": "Too many requests"}
    )
    tool = SearloSearchResults(api_key="sk_test")
    msg = await tool.ainvoke(_call(tool))
    assert msg.status == "error"
    assert "429" in msg.content
