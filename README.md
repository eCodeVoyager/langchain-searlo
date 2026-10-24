# langchain-searlo

Live search results as clean JSON, as a LangChain tool.

`langchain-searlo` connects LangChain agents to the [Searlo](https://searlo.tech) API. One tool covers web, news, image, maps and shopping search, with sync and async support.

## Installation

```bash
pip install -U langchain-searlo
```

Get an API key at [dashboard.searlo.tech](https://dashboard.searlo.tech/auth). New accounts get free credits and no card is needed. Then set it:

```bash
export SEARLO_API_KEY="sk_..."
```

You can also pass `api_key="sk_..."` to the tool or the wrapper.

## Tool: `SearloSearchResults`

```python
from langchain_searlo import SearloSearchResults

tool = SearloSearchResults(k=5)
print(tool.invoke({"query": "best crm for startups"}))
```

The tool returns the results as compact JSON text for the model. Called with a tool call, it also returns the full API response as the message artifact:

```python
msg = tool.invoke(
    {
        "args": {"query": "best crm for startups"},
        "id": "1",
        "name": tool.name,
        "type": "tool_call",
    }
)
msg.content  # '[{"position": 1, "title": "...", "link": "https://...", "snippet": "..."}, ...]'
msg.artifact  # the full response: {"searchParameters": {...}, "organic": [...], ...}
```

### Use it in an agent

```python
from langchain.agents import create_agent
from langchain_searlo import SearloSearchResults

agent = create_agent(
    "openai:gpt-5-mini",
    tools=[
        SearloSearchResults(k=5),
        SearloSearchResults(search_type="news"),
    ],
)
result = agent.invoke(
    {
        "messages": [
            {"role": "user", "content": "What did the ECB decide at its last meeting?"}
        ]
    }
)
print(result["messages"][-1].content)
```

### Search types

Pick one with `search_type`. The default tool name changes with it, so several tools can sit in one agent.

| `search_type` | Default tool name | Returns per result | Results per call |
|---|---|---|---|
| `web` (default) | `searlo_search` | position, title, link, snippet, date | up to 10 |
| `news` | `searlo_news_search` | title, link, snippet, publisher, date | up to 10 |
| `images` | `searlo_image_search` | title, image URL, source page, width, height | up to 10 |
| `maps` | `searlo_maps_search` | name, address, rating, review count, category, phone, website, opening state, coordinates | up to 20 |
| `shopping` | `searlo_shopping_search` | title, price, merchant, rating, rating count, link | up to 55 |

Other options: `k` (number of results), `gl` (two-letter country code, for example `de`), `hl` (language code), `timeout` (seconds, default 60). Location is by country only; for maps, put the city in the query (`"coffee shops in Austin"`).

### Async

```python
msg = await tool.ainvoke({"query": "best crm for startups"})
```

### Errors

By default the tool hands API errors back to the model as the tool result, with `status="error"` on the tool message: an invalid key (401), no credits left (402), a rate limit (429). Set `handle_tool_error=False` to raise `ToolException` instead.

## Wrapper: `SearloSearchAPIWrapper`

Use the wrapper when you want the data without a tool.

```python
from langchain_searlo import SearloSearchAPIWrapper

search = SearloSearchAPIWrapper(search_type="maps", k=10)

data = search.results("coffee shops in Austin")  # full response as a dict
for place in data["places"]:
    print(place["title"], place.get("rating"), place.get("address"))

text = search.run("coffee shops in Austin")  # compact JSON text
data = await search.aresults("coffee shops in Austin")  # async
```

Per-call options go in as keyword arguments, for example `search.results("query", page=2, gl="gb")`.

Errors raise `langchain_searlo.SearloAPIError`, with `status_code`, `code` and `retryable` set.

## Prices and speed

- Each search is one API call, billed in Searlo credits. Credits per call for each search type, and pack prices: [searlo.tech/pricing](https://searlo.tech/pricing). Failed calls are refunded.
- Web search answers in about 1 second at the median (p90 about 2.5 seconds, measured September 2026).

API reference: [searlo.tech/docs](https://searlo.tech/docs). The Searlo API also serves full results pages (ads, People Also Ask, AI overviews) and AI answers from ChatGPT, Gemini and others; this package covers the five search types above.

## Development

```bash
uv sync --all-groups
make test        # unit tests, HTTP mocked, no network
make lint
make integration_tests   # live API, needs SEARLO_API_KEY, uses credits
```

Without uv (pip 25.1 or later):

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e . --group test --group lint --group typing
pytest --disable-socket --allow-unix-socket tests/unit_tests/   # Windows: --allow-hosts=127.0.0.1,::1
```

## License

MIT. Searlo is independent and not affiliated with Google.
