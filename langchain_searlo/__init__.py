"""LangChain integration for Searlo: live search results as clean JSON."""

from importlib import metadata

from langchain_searlo._client import SearloAPIError
from langchain_searlo.tools import SearloSearchInput, SearloSearchResults
from langchain_searlo.utilities import SearloSearchAPIWrapper

try:
    __version__ = metadata.version(__package__ or __name__)
except metadata.PackageNotFoundError:
    __version__ = ""
del metadata

__all__ = [
    "SearloAPIError",
    "SearloSearchAPIWrapper",
    "SearloSearchInput",
    "SearloSearchResults",
    "__version__",
]
