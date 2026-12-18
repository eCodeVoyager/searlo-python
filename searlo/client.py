import os
import time
from typing import Any, Dict, List, Optional

import requests

from .exceptions import (
    SearloAPIError,
    SearloAuthError,
    SearloError,
    SearloInsufficientCreditsError,
    SearloRateLimitError,
)

DEFAULT_BASE_URL = "https://api.searlo.tech/api/v1"


class Searlo:
    """Client for the Searlo API.

    Example:
        >>> client = Searlo(api_key="sk_...")
        >>> results = client.search("best serp api")
        >>> for item in results["organic"]:
        ...     print(item["title"], item["link"])
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
        session: Optional[requests.Session] = None,
        max_retries: int = 0,
    ):
        self.api_key = api_key or os.environ.get("SEARLO_API_KEY")
        if not self.api_key:
            raise SearloError(
                "No API key provided. Pass api_key= or set the SEARLO_API_KEY "
                "environment variable. Get a free key with 3,000 credits at "
                "https://dashboard.searlo.tech"
            )
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        # Retries for a retryable failure (a 429, or a 5xx the API marks
        # retryable), waiting the API's Retry-After (max 30 s) or a backoff.
        self.max_retries = max(0, int(max_retries or 0))

    # ── Internal request helper ──────────────────────────────────

    def _request(
        self, method: str, path: str, timeout: Optional[float] = None, **kwargs
    ) -> Dict[str, Any]:
        attempt = 0
        while True:
            try:
                return self._request_once(method, path, timeout=timeout, **kwargs)
            except SearloAPIError as err:
                if not err.retryable or attempt >= self.max_retries:
                    raise
                wait = err.retry_after if err.retry_after is not None else 0.5 * (2 ** attempt)
                time.sleep(min(30.0, max(0.0, float(wait))))
                attempt += 1

    def _request_once(
        self, method: str, path: str, timeout: Optional[float] = None, **kwargs
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {"x-api-key": self.api_key, "Accept": "application/json"}
        try:
            resp = self._session.request(
                method,
                url,
                headers=headers,
                # Per-call override. The default suits a search; a scrape with
                # JS rendering or a crawl start legitimately takes far longer,
                # and inheriting the search timeout would abort work the caller
                # has already been charged for.
                timeout=timeout or self.timeout,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise SearloError(f"Network error calling Searlo API: {exc}") from exc

        if resp.status_code < 400:
            return self._safe_json(resp)

        # Everything the API said: code (a name, or 4201-4208 on rate limits)
        # with codeName beside a number, errorCode, the request id (body or
        # X-Request-ID header) and Retry-After.
        body = self._safe_json(resp)
        if not isinstance(body, dict):
            body = {}
        retry_raw = resp.headers.get("Retry-After") if resp.headers is not None else None
        if retry_raw is None:
            retry_raw = body.get("retryAfterSec", body.get("retryAfter"))
        try:
            retry_after = float(retry_raw) if retry_raw is not None else None
        except (TypeError, ValueError):
            retry_after = None
        retryable = body.get("retryable")
        fields = dict(
            status_code=resp.status_code,
            retryable=bool(retryable) if isinstance(retryable, bool) else resp.status_code == 429,
            error_code=body.get("errorCode"),
            code=body.get("code", body.get("errorCode")),
            code_name=body.get("codeName"),
            request_id=body.get("requestId") or (resp.headers.get("X-Request-ID") if resp.headers is not None else None),
            retry_after=retry_after,
            body=body,
        )
        message = body.get("message") or f"Searlo API error ({resp.status_code})"
        if resp.status_code == 401:
            raise SearloAuthError(message, **fields)
        if resp.status_code == 402:
            raise SearloInsufficientCreditsError(message, **fields)
        if resp.status_code == 429:
            raise SearloRateLimitError(message, **fields)
        raise SearloAPIError(message, **fields)

    @staticmethod
    def _safe_json(resp: requests.Response) -> Dict[str, Any]:
        try:
            return resp.json()
        except ValueError:
            return {"message": resp.text}

    @staticmethod
    def _camel(opts: Dict[str, Any]) -> Dict[str, Any]:
        """snake_case kwargs -> the camelCase keys the API documents.

        Python callers should write ``only_main_content=True``, not
        ``onlyMainContent``. Without this the option is silently dropped by the
        API's validation and the caller never learns why their setting did
        nothing.
        """
        out: Dict[str, Any] = {}
        for key, value in opts.items():
            if value is None:
                continue
            head, *rest = key.split("_")
            out[head + "".join(part.title() for part in rest)] = value
        return out

    @staticmethod
    def _clean(params: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in params.items() if v is not None}

    # ── Search endpoints ──────────────────────────────────────────

    def search(
        self,
        query: str,
        num: int = 10,
        page: int = 1,
        safe: Optional[str] = None,
        gl: Optional[str] = None,
        hl: Optional[str] = None,
        engine: Optional[str] = None,
        format: Optional[str] = None,
        date_restrict: Optional[str] = None,
        lr: Optional[str] = None,
        cache: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Web search — organic results, knowledge panels, featured snippets.

        ``date_restrict`` limits results to the last n days/weeks/months/years
        ("d7", "w2", "m6", "y1"); ``cache=False`` searches now (same credits).
        ``format`` is ignored (answers are always JSON) and kept only so
        existing calls keep working.
        """
        return self._request(
            "GET",
            "/search/web",
            params=self._clean(
                {
                    "q": query,
                    "limit": num,
                    "page": page,
                    "safe": safe,
                    "gl": gl,
                    "hl": hl,
                    "engine": engine,
                    "dateRestrict": date_restrict,
                    "lr": lr,
                    "cache": None if cache is None else ("true" if cache else "false"),
                }
            ),
        )

    def images(
        self,
        query: str,
        num: int = 10,
        page: int = 1,
        size: Optional[str] = None,
        img_type: Optional[str] = None,
        img_color_type: Optional[str] = None,
        gl: Optional[str] = None,
        hl: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Image search results."""
        return self._request(
            "GET",
            "/search/images",
            params=self._clean(
                {
                    "q": query,
                    "limit": num,
                    "page": page,
                    "size": size,
                    "imgType": img_type,
                    "imgColorType": img_color_type,
                    "gl": gl,
                    "hl": hl,
                }
            ),
        )

    def news(
        self,
        query: str,
        num: int = 10,
        page: int = 1,
        date_restrict: Optional[str] = None,
        gl: Optional[str] = None,
        hl: Optional[str] = None,
    ) -> Dict[str, Any]:
        """News search results."""
        return self._request(
            "GET",
            "/search/news",
            params=self._clean(
                {
                    "q": query,
                    "limit": num,
                    "page": page,
                    "dateRestrict": date_restrict,
                    "gl": gl,
                    "hl": hl,
                }
            ),
        )

    def videos(
        self,
        query: str,
        num: int = 10,
        page: int = 1,
        safe: Optional[str] = None,
        gl: Optional[str] = None,
        hl: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Video search results."""
        return self._request(
            "GET",
            "/search/videos",
            params=self._clean(
                {"q": query, "limit": num, "page": page, "safe": safe, "gl": gl, "hl": hl}
            ),
        )

    def site_search(
        self, query: str, site: str, num: int = 10, page: int = 1
    ) -> Dict[str, Any]:
        """Search results restricted to a single site (site: operator)."""
        return self._request(
            "GET",
            "/search/site",
            params=self._clean({"q": query, "site": site, "limit": num, "page": page}),
        )

    def advanced(
        self,
        query: str,
        num: int = 10,
        date_range: Optional[str] = None,
        file_type: Optional[str] = None,
        exact_terms: Optional[str] = None,
        exclude_terms: Optional[str] = None,
        site: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Advanced search with dork-style operators (file type, exact terms, etc)."""
        return self._request(
            "GET",
            "/search/advanced",
            params=self._clean(
                {
                    "q": query,
                    "limit": num,
                    "dateRange": date_range,
                    "fileType": file_type,
                    "exactTerms": exact_terms,
                    "excludeTerms": exclude_terms,
                    "site": site,
                }
            ),
        )

    def suggestions(self, query: str, limit: int = 10, hl: str = "en") -> Dict[str, Any]:
        """Autocomplete suggestions for a partial query."""
        return self._request(
            "GET",
            "/search/suggestions",
            params={"q": query, "limit": limit, "hl": hl},
        )


    def batch(self, queries: List[str]) -> Dict[str, Any]:
        """Run up to 10 plain-text queries in a single request. 1 credit per query."""
        if not queries or len(queries) > 10:
            raise SearloError("batch() accepts 1-10 queries per call.")
        return self._request("POST", "/search/batch", json={"queries": queries})

    def shopping(
        self, query: str, num: int = 20, gl: Optional[str] = None, hl: Optional[str] = None
    ) -> Dict[str, Any]:
        """Shopping results: product, price, merchant, rating and a link to buy."""
        return self._request(
            "GET",
            "/search/shopping",
            params=self._clean({"q": query, "limit": num, "gl": gl, "hl": hl}),
        )

    # ── Web data ──────────────────────────────────────────────────
    # These run a real fetch against the open web, so they carry their own
    # timeouts rather than the search default.

    def scrape(self, url: str, **opts) -> Dict[str, Any]:
        """Scrape one URL into the formats you ask for.

        ``max_age`` is the freshness dial: 0 always fetches live, N serves a
        cached answer only if it is younger than N seconds. A fetch your
        freshness request forces costs double - a cache hit costs us nothing,
        an origin fetch costs proxy egress and an exit identity.
        """
        return self._request("POST", "/scrape", timeout=90.0, json={"url": url, **self._camel(opts)})

    def map(self, url: str, **opts) -> Dict[str, Any]:
        """Discover a site's URLs without fetching their content."""
        return self._request("POST", "/map", timeout=90.0, json={"url": url, **self._camel(opts)})

    def extract(self, urls: List[str], schema: Dict[str, str], **opts) -> Dict[str, Any]:
        """URLs plus a field schema, out comes structured data. Billed per URL."""
        return self._request(
            "POST", "/extract", timeout=120.0,
            json={"urls": urls, "schema": schema, **self._camel(opts)},
        )

    def search_and_scrape(self, query: str, **opts) -> Dict[str, Any]:
        """Search, then scrape the top results, in one call."""
        return self._request(
            "POST", "/search-and-scrape", timeout=120.0,
            json={"q": query, **self._camel(opts)},
        )

    def screenshot(self, url: str, **opts) -> Dict[str, Any]:
        """Rendered screenshot of a page."""
        return self._request("POST", "/screenshot", timeout=90.0, json={"url": url, **self._camel(opts)})

    def pdf(self, url: str, **opts) -> Dict[str, Any]:
        """Rendered PDF of a page."""
        return self._request("POST", "/pdf", timeout=90.0, json={"url": url, **self._camel(opts)})

    def batch_scrape(self, urls: List[str], **opts) -> Dict[str, Any]:
        """Scrape many URLs as one job. Returns immediately with a job id.

        URLs are de-duplicated before queueing, so the same page written two
        ways is one fetch and one credit - compare ``submitted`` with
        ``urlCount`` in the response.
        """
        return self._request(
            "POST", "/scrape/batch", timeout=60.0, json={"urls": urls, **self._camel(opts)}
        )

    def crawl(self, url: str, **opts) -> Dict[str, Any]:
        """Start a crawl. Returns a job id; poll ``crawl_status`` or use a webhook."""
        return self._request("POST", "/crawl", timeout=60.0, json={"url": url, **self._camel(opts)})

    def crawl_status(self, job_id: str) -> Dict[str, Any]:
        """Status and progress of a crawl or batch job."""
        return self._request("GET", f"/crawl/{job_id}")

    def crawl_results(
        self, job_id: str, limit: int = 50, cursor: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cursor-paginated results of a crawl or batch job."""
        return self._request(
            "GET", f"/crawl/{job_id}/results",
            params=self._clean({"limit": limit, "cursor": cursor, "status": status}),
        )

    def cancel_crawl(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job. Pages already fetched are kept and stay billed."""
        return self._request("DELETE", f"/crawl/{job_id}")

    def crawls(self, limit: int = 20, status: Optional[str] = None) -> Dict[str, Any]:
        """List this account's crawl and batch jobs."""
        return self._request("GET", "/crawl", params=self._clean({"limit": limit, "status": status}))

    # ── AI answers ────────────────────────────────────────────────

    def ai(self, query: str, engine: Optional[str] = None, **opts) -> Dict[str, Any]:
        """Ask an AI answer engine.

        The answer comes back with the sources it cited (``citations``) and the
        unique cited domains (``sources``). The price depends on the engine;
        ``capabilities()`` lists them. Omit ``engine`` to use the API default.
        """
        params = self._clean({"q": query, "engine": engine, **opts})
        return self._request("GET", "/search/ai", timeout=120.0, params=params)

    # ── SERP and verticals ────────────────────────────────────────

    def serp(self, query: str, **opts) -> Dict[str, Any]:
        """The full results page: organic results plus the AI overview, ads,
        related questions and knowledge panel."""
        return self._request("GET", "/search/serp", timeout=60.0, params=self._clean({"q": query, **opts}))

    def maps(self, query: str, **opts) -> Dict[str, Any]:
        """Maps and local results: places with rating, address, phone and hours."""
        return self._request("GET", "/search/maps", timeout=60.0, params=self._clean({"q": query, **opts}))

    def scholar(self, query: str, **opts) -> Dict[str, Any]:
        """Scholarly articles: authors, venue, year and citation counts."""
        return self._request("GET", "/search/scholar", timeout=60.0, params=self._clean({"q": query, **opts}))

    def patents(self, query: str, **opts) -> Dict[str, Any]:
        """Patent search."""
        return self._request("GET", "/search/patents", timeout=60.0, params=self._clean({"q": query, **opts}))

    # ── Email ─────────────────────────────────────────────────────

    def verify_email(self, email: str) -> Dict[str, Any]:
        """Verify one mailbox by real SMTP probe.

        ``accept_all`` means the server answers for every address, so the
        mailbox itself is unconfirmed. That is distinct from ``unknown`` with
        ``details.rcptUnreliable``, which means the RCPT stage proved nothing.
        """
        return self._request("POST", "/email-verifier/verify", timeout=60.0, json={"email": email})

    def capabilities(self) -> Dict[str, Any]:
        """What this deployment can currently serve, and at what price."""
        return self._request("GET", "/search/capabilities")

    # ── Account ───────────────────────────────────────────────────

    def balance(self) -> Dict[str, Any]:
        """Current credit balance for this API key's account."""
        return self._request("GET", "/credit/balance")
