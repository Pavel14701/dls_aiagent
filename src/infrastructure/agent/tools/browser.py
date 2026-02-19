import aiohttp


async def browser_get(url: str) -> str:
    """
    Выполняет HTTP GET запрос и возвращает текст страницы.
    """
    async with aiohttp.ClientSession() as session:
        timeout = aiohttp.ClientTimeout(total=10)
        async with session.get(url, timeout=timeout) as resp:
            resp.raise_for_status()
            return await resp.text()
