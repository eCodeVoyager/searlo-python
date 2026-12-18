# searlo

Official Python client for the [Searlo](https://searlo.tech) API: live search
results as clean JSON. Web, news, maps, shopping, full results pages, AI
answers, web data and email verification, with one API key and one credit pool.

## Quick start

```bash
pip install searlo
```

```python
from searlo import Searlo
searlo = Searlo(api_key="sk_...")  # or set SEARLO_API_KEY
print(searlo.search("best crm for startups")["organic"])
```

Get a free API key with 3,000 credits (no card required) at
[dashboard.searlo.tech](https://dashboard.searlo.tech).

## Working with results

```python
from searlo import Searlo

searlo = Searlo()  # reads SEARLO_API_KEY

results = searlo.search("best crm for startups", gl="us", num=10)
for item in results["organic"]:
    print(item["position"], item["title"], item["link"])
```

## Methods

### Search

| Method | Endpoint | Notes |
|---|---|---|
| `search(query, **opts)` | `/search/web` | Organic results, knowledge panels, snippets |
| `images(query, **opts)` | `/search/images` | Image search |
| `news(query, **opts)` | `/search/news` | News search |
| `videos(query, **opts)` | `/search/videos` | Video search |
| `site_search(query, site, **opts)` | `/search/site` | `site:` operator |
| `advanced(query, **opts)` | `/search/advanced` | File type, exact/exclude terms |
| `suggestions(query, **opts)` | `/search/suggestions` | Autocomplete |
| `batch(queries)` | `/search/batch` | Up to 10 queries per call |
| `shopping(query, **opts)` | `/search/shopping` | Products, prices, merchants |
| `serp(query, **opts)` | `/search/serp` | Full results page: AI overview, ads, related questions, knowledge panel |
| `maps(query, **opts)` | `/search/maps` | Maps and local results |
| `scholar(query, **opts)` | `/search/scholar` | Scholarly articles and citations |
| `patents(query, **opts)` | `/search/patents` | Patents |

### Web data

| Method | Endpoint | Notes |
|---|---|---|
| `scrape(url, **opts)` | `/scrape` | One URL as markdown, html, links, tables, JSON-LD |
| `map(url, **opts)` | `/map` | Every URL a site publishes |
| `extract(urls, schema, **opts)` | `/extract` | URLs + field schema → structured data |
| `search_and_scrape(query, **opts)` | `/search-and-scrape` | Search, then fetch the top results |
| `batch_scrape(urls, **opts)` | `/scrape/batch` | Up to 1000 URLs as one job |
| `crawl(url, **opts)` | `/crawl` | Start a crawl job |
| `crawl_status(job_id)` | `/crawl/:id` | Job status and progress |
| `crawl_results(job_id, ...)` | `/crawl/:id/results` | Cursor-paginated results |
| `cancel_crawl(job_id)` | `/crawl/:id` | Cancel; fetched pages are kept |
| `crawls(...)` | `/crawl` | List your jobs |
| `screenshot(url, **opts)` | `/screenshot` | Rendered screenshot |
| `pdf(url, **opts)` | `/pdf` | Rendered PDF |

### AI answers and email

| Method | Endpoint | Notes |
|---|---|---|
| `ai(query, engine=...)` | `/search/ai` | An AI answer engine's answer, with the sources it cited |
| `verify_email(email)` | `/email-verifier/verify` | Real SMTP probe |

### Account

| Method | Endpoint | Notes |
|---|---|---|
| `capabilities()` | `/search/capabilities` | What this deployment serves, and its prices |
| `balance()` | `/credit/balance` | Current account credit balance |

Keyword arguments are written in Python and converted for you:
`only_main_content=True` is sent as `onlyMainContent`.

## Freshness and cost

Web-data calls take `max_age`: the oldest cached answer you will accept, in
seconds. `0` always fetches live.

```python
searlo.scrape("https://example.com/", max_age=300)  # <= 5 minutes old
searlo.scrape("https://example.com/", max_age=0)    # always live
```

A cache hit costs 1 credit. A fetch **your freshness request forces** costs 2.
A plain cache miss, where you asked for no particular freshness, stays at 1.

## Pages behind an interaction

`actions` runs an ordered sequence before the page is read. Every step is
best-effort and each one's outcome comes back with the content.

```python
page = searlo.scrape(
    "https://example.com/search",
    actions=[
        {"type": "click", "selector": "#accept-cookies"},
        {"type": "type", "selector": "#q", "text": "coffee"},
        {"type": "press", "selector": "#q", "key": "Enter"},
        {"type": "waitForSelector", "selector": ".results"},
    ],
)
print(page["actions"])  # [{"type": "click", "ok": True}, ...]
```

## AI answers

```python
answer = searlo.ai("which crm do startups use", engine="gemini")
print(answer["answer"])     # the answer text
print(answer["citations"])  # each source it cited
print(answer["sources"])    # the unique cited domains
```

Each engine has its own price per answer; `capabilities()` lists them.

## LangChain

```bash
pip install "searlo[langchain]"
```

```python
from langchain.agents import create_agent
from searlo import SearloSearchTool

search = SearloSearchTool(api_key="sk_...")  # or set SEARLO_API_KEY
print(search.invoke({"query": "best crm for startups"}))

agent = create_agent(model="anthropic:claude-sonnet-4-6", tools=[search])
agent.invoke({"messages": [{"role": "user", "content": "Which CRMs do startups use?"}]})
```

`create_agent` comes from the `langchain` package (1.0 or newer); the tool
itself only needs `langchain-core`.

## Errors

All errors subclass `searlo.SearloError`. Specific subclasses:
`SearloAuthError` (bad key), `SearloInsufficientCreditsError` (402),
`SearloRateLimitError` (429), `SearloAPIError` (everything else). Every API
error carries what the API said: `.status_code`, `.code` (a name, or
4201-4208 on rate limits), `.code_name` (the name of a numeric code),
`.error_code`, `.request_id` (quote it to support, or paste it into the
dashboard's Activity search), `.retryable`, `.retry_after` (seconds) and
`.body`.

Pass `max_retries` to retry retryable failures automatically (it waits the
API's `Retry-After`, at most 30 s; default 0):

```python
client = Searlo(max_retries=3)
```

## Requirements

Python 3.9+. The only runtime dependency is `requests`.

## Links

- Docs: [searlo.tech/docs](https://searlo.tech/docs)
- MCP server for AI agents: [searlo.tech/mcp](https://searlo.tech/mcp)
- Changelog: [CHANGELOG.md](https://github.com/eCodeVoyager/searlo-python/blob/main/CHANGELOG.md)

## License

MIT

Searlo is not affiliated with or endorsed by Google LLC or any other search
engine or AI provider. All trademarks belong to their owners.
