import aiohttp

from application.types import Params


async def duckduckgo_search(query: str, max_results: int = 5) -> str:
    url = "https://api.duckduckgo.com/"
    params: Params = {
        "q": query,
        "format": "json",
        "no_redirect": "1",
        "no_html": "1",
    }
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url, params=params) as resp:
            resp.raise_for_status()
            data = await resp.json()
    results = []
    if data.get("AbstractText"):
        results.append(f"Abstract: {data['AbstractText']}")
    for item in data.get("RelatedTopics", []):
        if isinstance(item, dict) and "Text" in item:
            results.append(item["Text"])
            if len(results) >= max_results:
                break
    if not results:
        return "No results found."
    return "\n\n".join(results)
