"""Live tests against the real API. They need SEARLO_API_KEY and use credits."""

import os

import pytest
from langchain_tests.integration_tests import ToolsIntegrationTests

from langchain_searlo import SearloSearchResults

pytestmark = pytest.mark.skipif(
    not os.environ.get("SEARLO_API_KEY"), reason="SEARLO_API_KEY is not set"
)


class TestSearloSearchResultsIntegration(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> type[SearloSearchResults]:
        return SearloSearchResults

    @property
    def tool_constructor_params(self) -> dict:
        return {"k": 3}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "langchain"}
