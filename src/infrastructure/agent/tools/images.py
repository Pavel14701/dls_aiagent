import base64

import aiohttp


async def download_image(url: str) -> str:
    """
    Скачивает изображение и возвращает base64 строку.
    """
    async with aiohttp.ClientSession() as session:
        t = aiohttp.ClientTimeout(total=10)
        async with session.get(url, timeout=t) as resp:
            resp.raise_for_status()
            data = await resp.read()
            return base64.b64encode(data).decode("utf-8")
