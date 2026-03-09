import httpx

from manju.crawlers.base import BaseCrawler, RawHotspot


class DouyinCrawler(BaseCrawler):
    source = "douyin"

    async def crawl(self) -> list[RawHotspot]:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(
                "https://www.douyin.com/aweme/v1/web/hot/search/list/",
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Referer": "https://www.douyin.com/",
                    "Accept": "application/json",
                },
                timeout=15,
            )
            if resp.status_code in (401, 403, 404):
                return []  # 抖音反爬严格，静默失败
            resp.raise_for_status()
            data = resp.json()

        items = data.get("data", {}).get("word_list", [])
        results = []
        for item in items:
            title = item.get("word", "")
            if not title:
                continue
            results.append(
                RawHotspot(
                    title=title,
                    source=self.source,
                    source_url=f"https://www.douyin.com/search/{title}",
                    heat_index=float(item.get("hot_value", 0)),
                    raw_data=item,
                )
            )
        return results
