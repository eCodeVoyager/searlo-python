# Changelog

All notable changes to `searlo` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the package uses
[Semantic Versioning](https://semver.org/).

## 0.3.0: errors you can act on

- Errors carry `code`, `code_name`, `request_id`, `retry_after` and `body`;
  `code` falls back to the API's `errorCode`, the request id to the
  `X-Request-ID` header.
- `max_retries`: retry retryable failures after `Retry-After` (capped at 30 s)
  or an exponential backoff. Off by default.
- `search()` takes `date_restrict`, `lr` and `cache`, and no longer sends the
  `format` parameter the API ignores (the argument stays, unused).
- Removed `trending()`: the endpoint has no data source.

## 0.2.0: first public release

### Search

- `search`, `images`, `news`, `videos`, `site_search`, `advanced`,
  `suggestions`, `trending` and `batch` (up to 10 queries per call).
- The full results page and verticals: `serp`, `maps`, `shopping`, `scholar`
  and `patents`.

### Web data

- `scrape`, `map`, `extract`, `search_and_scrape`, `screenshot` and `pdf`.
- Jobs: `batch_scrape`, `crawl`, `crawl_status`, `crawl_results`,
  `cancel_crawl` and `crawls`.
- `max_age` freshness control and in-page `actions` on `scrape`.
- snake_case keyword arguments are sent as the API's camelCase names
  (`only_main_content=True` becomes `onlyMainContent`).
- Each web-data call has its own timeout (60 to 120 s), so a slow render is
  not cut off at the 15 s search default.

### AI answers, email and account

- `ai()` asks an AI answer engine and returns the answer with its citations.
- `verify_email()`, `capabilities()` and `balance()`.

### Integrations

- `SearloSearchTool` for LangChain (`pip install "searlo[langchain]"`).

### Package

- Typed errors: `SearloError`, `SearloAPIError`, `SearloAuthError`,
  `SearloInsufficientCreditsError` and `SearloRateLimitError`.
- Ships `py.typed`. Python 3.9 or newer; the only runtime dependency is
  `requests`.

### Not included yet

- Structured AI answers (a `schema` field map on `ai()`). The API cannot accept
  it on `GET /search/ai` yet. It will come back in a minor release once it can.

## 0.1.0

Internal version. It was never published.
