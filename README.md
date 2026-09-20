# searlo

Official Python client for the [Searlo](https://searlo.tech) Google SERP API.

```bash
pip install searlo
```

## Quickstart

```python
from searlo import Searlo

client = Searlo(api_key="sk_...")  # or set SEARLO_API_KEY env var

results = client.search("best serp api")
for item in results["organic"]:
    print(item["title"], item["link"])
```

Get a free API key with 3,000 credits (no card required) at
[dashboard.searlo.tech](https://dashboard.searlo.tech).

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
| `trending(region)` | `/search/trending` | Free — no credits charged |
| `batch(queries)` | `/search/batch` | Up to 10 queries per call |
| `shopping(query, **opts)` | `/search/shopping` | Google Shopping results |
| `serp(query, **opts)` | `/search/serp` | Full SERP — AI Overview, ads, PAA, knowledge graph |
| `maps(query, **opts)` | `/search/maps` | Maps and local results |
| `scholar(query, **opts)` | `/search/scholar` | Google Scholar |
| `patents(query, **opts)` | `/search/patents` | Google Patents |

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
| `ai(query, engine=..., schema=...)` | `/search/ai` | Ask an answer engine; `schema` adds structured JSON |
| `verify_email(email)` | `/email-verifier/verify` | Real SMTP probe |

### Account

| Method | Endpoint | Notes |
|---|---|---|
| `capabilities()` | `/search/capabilities` | What this deployment serves, and its prices |
| `balance()` | `/credit/balance` | Current account credit balance |

Keyword arguments are written in Python and converted for you:
`only_main_content=True` is sent as `onlyMainContent`.

## Freshness and cost

Web-data calls take `max_age` — the oldest cached answer you will accept, in
seconds. `0` always fetches live.

```python
client.scrape("https://example.com/", max_age=300)  # <= 5 minutes old
client.scrape("https://example.com/", max_age=0)    # always live
```

A cache hit costs 1 credit. A fetch **your freshness request forces** costs 2,
because it spends proxy egress and an exit identity that a cache hit does not.
A plain cache miss — where you asked for no particular freshness — stays at 1.

## Pages behind an interaction

`actions` runs an ordered sequence before the page is read. Every step is
best-effort and each one's outcome comes back with the content.

```python
page = client.scrape(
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

## Structured answers

```python
answer = client.ai(
    "what does the iPhone 17 Pro cost",
    engine="perplexity",
    schema={"price_usd": "number", "currency": "string"},
)
print(answer["answer"])      # the prose, always present
print(answer["structured"])  # {"price_usd": 1199, ...}
```

Structuring is additive: if it fails you get the prose plus
`structuredError`, never an error instead of the answer.

## LangChain

```bash
pip install "searlo[langchain]"
```

```python
from searlo import SearloSearchTool

tool = SearloSearchTool(api_key="sk_...")
agent = initialize_agent([tool], llm, ...)
```

## Errors

All errors subclass `searlo.SearloError`. Specific subclasses:
`SearloAuthError` (bad key), `SearloInsufficientCreditsError` (402),
`SearloRateLimitError` (429), `SearloAPIError` (everything else, has
`.status_code` / `.retryable` / `.error_code`).

## License

MIT
