from tavily import TavilyClient
from config import TAVILY_API_KEY, MAX_SEARCH_RESULTS


_client= TavilyClient(api_key=TAVILY_API_KEY)

def search_web(query: str) -> list[str]:
    """
    Search the web for known fixes/discussions about an error pattern.
    Returns a list of result snippets (not full pages).
    """
    try:
        response = _client.search(
            query=query,
            max_results=MAX_SEARCH_RESULTS,
            search_depth="basic"
        )
        results = []
        for r in response.get("results", []):
            # Combine title + snippet for richer context
            snippet = f"{r.get('title', '')}: {r.get('content', '')}"
            results.append(snippet[:600])   # cap per result to save tokens
        return results
    except Exception as e:
        print(f"[Tavily] Search failed: {e}")
        return []
