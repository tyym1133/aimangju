import httpx

from manju.crawlers.base import BaseCrawler, RawHotspot


class BaiduCrawler(BaseCrawler):
    source = "baidu"

    async def crawl(self) -> list[RawHotspot]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://top.baidu.com/api/board?platform=wise&tab=realtime",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()

        results = []
        cards = data.get("data", {}).get("cards", [])
        for card in cards:
            for group in card.get("content", []):
                items = group.get("content", [])
                if not isinstance(items, list):
                    continue
                for i, item in enumerate(items):
                    title = item.get("word", "")
                    if not title:
                        continue
                    results.append(
                        RawHotspot(
                            title=title,
                            source=self.source,
                            source_url=item.get("url", f"https://www.baidu.com/s?wd={title}"),
                            heat_index=float(len(items) - i),  # 排名越靠前分越高
                            raw_data=item,
                        )
                    )
        return results
