"""Checks that guard what a user sees first: the README quick start, the
version they install, and the integrations the README promises."""

import json
import re
from pathlib import Path

import pytest
import responses

import searlo
from searlo import Searlo

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.searlo.tech/api/v1"


def _read(name):
    return (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")


@responses.activate
def test_readme_quick_start_is_three_lines_and_runs(capsys):
    quick_start = _read("README.md").split("## Quick start", 1)[1]
    snippet = re.search(r"```python\n(.*?)```", quick_start, re.S).group(1)
    assert len(snippet.strip().splitlines()) == 3

    organic = [{"position": 1, "title": "Result", "link": "https://example.com/"}]
    responses.add(responses.GET, f"{API}/search/web", json={"organic": organic}, status=200)

    exec(compile(snippet, "README.md quick start", "exec"), {})

    request = responses.calls[0].request
    assert request.headers["x-api-key"] == "sk_..."
    assert "q=best+crm+for+startups" in request.url
    assert capsys.readouterr().out.strip() == str(organic)


def test_changelog_has_an_entry_for_the_version():
    version = re.escape(searlo.__version__)
    assert re.search(rf"^## {version}\b", _read("CHANGELOG.md"), re.M)


@responses.activate
def test_snake_case_options_are_sent_in_camel_case():
    responses.add(responses.POST, f"{API}/scrape", json={"markdown": "# Hi"}, status=200)

    Searlo(api_key="sk_test").scrape(
        "https://example.com/", only_main_content=False, max_age=0, render=None
    )

    body = json.loads(responses.calls[0].request.body)
    assert body == {"url": "https://example.com/", "onlyMainContent": False, "maxAge": 0}


@responses.activate
def test_ai_sends_the_engine_it_was_given():
    responses.add(
        responses.GET,
        f"{API}/search/ai",
        json={"answer": "A", "citations": [], "sources": []},
        status=200,
    )

    result = Searlo(api_key="sk_test").ai("which crm do startups use", engine="gemini")

    assert result["answer"] == "A"
    assert "engine=gemini" in responses.calls[0].request.url


@responses.activate
def test_langchain_tool_returns_the_top_results():
    pytest.importorskip("langchain_core")
    from searlo import SearloSearchTool

    responses.add(
        responses.GET,
        f"{API}/search/web",
        json={"organic": [{"title": "T", "link": "https://example.com/", "snippet": "S"}]},
        status=200,
    )

    tool = SearloSearchTool(api_key="sk_test")

    assert tool.name == "searlo_search"
    assert tool.invoke({"query": "best crm"}) == "T\nhttps://example.com/\nS"
