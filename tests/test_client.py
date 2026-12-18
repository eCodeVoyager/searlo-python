import pytest
import responses

from searlo import Searlo, SearloAuthError, SearloInsufficientCreditsError, SearloError


def test_requires_api_key(monkeypatch):
    monkeypatch.delenv("SEARLO_API_KEY", raising=False)
    with pytest.raises(SearloError):
        Searlo()


def test_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("SEARLO_API_KEY", "sk_env_test")
    client = Searlo()
    assert client.api_key == "sk_env_test"


@responses.activate
def test_search_success():
    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/search/web",
        json={"organic": [{"title": "Result", "link": "https://example.com"}]},
        status=200,
    )
    client = Searlo(api_key="sk_test")
    result = client.search("test query")
    assert result["organic"][0]["title"] == "Result"

    sent_headers = responses.calls[0].request.headers
    assert sent_headers["x-api-key"] == "sk_test"


@responses.activate
def test_auth_error():
    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/search/web",
        json={"message": "Invalid API key"},
        status=401,
    )
    client = Searlo(api_key="sk_bad")
    with pytest.raises(SearloAuthError):
        client.search("test query")


@responses.activate
def test_insufficient_credits():
    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/search/web",
        json={"message": "Insufficient credits"},
        status=402,
    )
    client = Searlo(api_key="sk_test")
    with pytest.raises(SearloInsufficientCreditsError):
        client.search("test query")


def test_batch_rejects_over_limit():
    client = Searlo(api_key="sk_test")
    with pytest.raises(SearloError):
        client.batch([f"q{i}" for i in range(11)])


@responses.activate
def test_balance():
    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/credit/balance",
        json={"balance": 2500},
        status=200,
    )
    client = Searlo(api_key="sk_test")
    result = client.balance()
    assert result["balance"] == 2500


# ── 0.3.0: structured errors, retries, trending() removed (product study 18 Dec 2026) ──


@responses.activate
def test_error_carries_code_code_name_request_id_and_retry_after():
    from searlo import SearloRateLimitError

    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/search/web",
        json={"success": False, "code": 4203, "codeName": "CONCURRENCY_LIMIT", "message": "Too many in flight", "requestId": "rid-body"},
        status=429,
        headers={"Retry-After": "2", "X-Request-ID": "rid-hdr"},
    )
    client = Searlo(api_key="sk_test")
    with pytest.raises(SearloRateLimitError) as info:
        client.search("x")
    err = info.value
    assert (err.status_code, err.code, err.code_name, err.request_id, err.retry_after, err.retryable) == (429, 4203, "CONCURRENCY_LIMIT", "rid-body", 2.0, True)
    assert str(err) == "Too many in flight"


@responses.activate
def test_error_code_falls_back_to_error_code_and_header_request_id():
    responses.add(
        responses.GET,
        "https://api.searlo.tech/api/v1/search/web",
        json={"success": False, "errorCode": "INSUFFICIENT_CREDITS", "message": "Top up"},
        status=402,
        headers={"X-Request-ID": "rid-h"},
    )
    client = Searlo(api_key="sk_test")
    with pytest.raises(SearloInsufficientCreditsError) as info:
        client.search("x")
    assert info.value.code == "INSUFFICIENT_CREDITS"
    assert info.value.request_id == "rid-h"


@responses.activate
def test_max_retries_retries_a_retryable_failure():
    url = "https://api.searlo.tech/api/v1/search/web"
    responses.add(responses.GET, url, json={"success": False, "code": "AT_CAPACITY", "retryable": True}, status=503, headers={"Retry-After": "0"})
    responses.add(responses.GET, url, json={"organic": [{"title": "ok"}]}, status=200)
    client = Searlo(api_key="sk_test", max_retries=2)
    assert client.search("x")["organic"][0]["title"] == "ok"
    assert len(responses.calls) == 2


@responses.activate
def test_no_retry_for_a_non_retryable_error():
    responses.add(responses.GET, "https://api.searlo.tech/api/v1/search/web", json={"success": False, "code": "VALIDATION_ERROR", "retryable": False}, status=400)
    client = Searlo(api_key="sk_test", max_retries=3)
    with pytest.raises(SearloError):
        client.search("x")
    assert len(responses.calls) == 1


@responses.activate
def test_search_no_longer_sends_format_and_passes_date_restrict():
    responses.add(responses.GET, "https://api.searlo.tech/api/v1/search/web", json={"organic": []}, status=200)
    Searlo(api_key="sk_test").search("x", date_restrict="d7", cache=False)
    sent = responses.calls[0].request.url
    assert "format=" not in sent
    assert "dateRestrict=d7" in sent and "cache=false" in sent


def test_trending_is_gone():
    assert not hasattr(Searlo(api_key="sk_test"), "trending")
