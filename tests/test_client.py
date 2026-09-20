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
