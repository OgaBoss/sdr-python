from functools import lru_cache

from pydantic import BaseModel
from tavily import TavilyClient
from agents import function_tool

from sdr.config import TAVILY_API_KEY

MIN_CONTENT_LEN = 100
DEFAULT_MAX_RESULTS = 5


@lru_cache(maxsize=1)
def _get_client() -> TavilyClient:
    return TavilyClient(api_key=TAVILY_API_KEY)


class SearchHit(BaseModel):
    title: str
    url: str
    content: str


@function_tool
def web_search(query: str) -> list[SearchHit]:
    """Search the web with Tavily and return a list of result snippets.

    Use this to find recent news, company background, role context, or
    anything that would help personalize outreach. Prefer specific queries
    (company name + topic) over broad ones.
    """
    response = _get_client().search(
        query=query,
        search_depth="basic",
        max_results=DEFAULT_MAX_RESULTS,
    )

    print(f"web_search('{query}')")

    hits: list[SearchHit] = []
    for r in response.get("results", []):
        content = r.get("content") or ""
        if len(content) < MIN_CONTENT_LEN:
            continue
        hits.append(
            SearchHit(
                title=r.get("title") or "",
                url=r.get("url") or "",
                content=content,
            )
        )
    return hits
