import random
import aiohttp
from config import REQUEST_TIMEOUT

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

_session: aiohttp.ClientSession | None = None


async def session() -> aiohttp.ClientSession:
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            headers={"User-Agent": random.choice(UAS)},
        )
    return _session


async def close_session():
    global _session
    if _session and not _session.closed:
        await _session.close()


async def fetch_text(url, headers=None, cookies=None):
    s = await session()
    try:
        async with s.get(url, headers=headers, cookies=cookies) as r:
            return await r.text(errors="ignore") if r.status == 200 else None
    except Exception:
        return None


async def fetch_json(url, headers=None, cookies=None):
    s = await session()
    try:
        async with s.get(url, headers=headers, cookies=cookies) as r:
            return await r.json(content_type=None) if r.status == 200 else None
    except Exception:
        return None
