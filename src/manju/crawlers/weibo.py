import httpx

from manju.crawlers.base import BaseCrawler, RawHotspot

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://weibo.com/",
}


class WeiboCrawler(BaseCrawler):
    source = "weibo"

    async def crawl(self) -> list[RawHotspot]:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(
                "https://weibo.com/ajax/side/hotSearch",
                headers=HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()

        items = data.get("data", {}).get("realtime", [])
        results = []
        for item in items:
            title = item.get("word", "")
            if not title:
                continue
            results.append(
                RawHotspot(
                    title=title,
                    source=self.source,
                    source_url=f"https://s.weibo.com/weibo?q=%23{title}%23",
                    heat_index=float(item.get("num", 0)),
                    raw_data=item,
                )
            )
        return results
