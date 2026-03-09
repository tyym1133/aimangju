import httpx

from manju.crawlers.base import BaseCrawler, RawHotspot


class ZhihuCrawler(BaseCrawler):
    source = "zhihu"

    async def crawl(self) -> list[RawHotspot]:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            resp = await client.get(
                "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total",
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Referer": "https://www.zhihu.com/hot",
                    "Accept": "application/json",
                },
                params={"limit": 50},
                timeout=15,
            )
            # 知乎API可能需要cookie，失败时尝试备用方案
            if resp.status_code in (401, 403):
                return await self._crawl_fallback(client)
            resp.raise_for_status()
            data = resp.json()

        return self._parse_response(data)

    async def _crawl_fallback(self, client: httpx.AsyncClient) -> list[RawHotspot]:
        """备用方案：从知乎热榜页面提取。"""
        resp = await client.get(
            "https://www.zhihu.com/billboard",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return []

        # 从页面中提取热榜数据
        from bs4 import BeautifulSoup
        import json

        soup = BeautifulSoup(resp.text, "html.parser")
        script = soup.find("script", {"id": "js-initialData"})
        if not script:
            return []

        try:
            init_data = json.loads(script.string)
            hot_list = init_data.get("initialState", {}).get("topstory", {}).get("hotList", [])
        except (json.JSONDecodeError, AttributeError):
            return []

        results = []
        for i, item in enumerate(hot_list):
            target = item.get("target", {})
            title = target.get("titleArea", {}).get("text", "")
            if not title:
                continue
            results.append(
                RawHotspot(
                    title=title,
                    source=self.source,
                    source_url=target.get("link", {}).get("url", ""),
                    heat_index=float(len(hot_list) - i),
                    raw_data=item,
                )
            )
        return results

    def _parse_response(self, data: dict) -> list[RawHotspot]:
        results = []
        for item in data.get("data", []):
            target = item.get("target", {})
            title = target.get("title", "")
            if not title:
                continue
            heat_str = item.get("detail_text", "0")
            heat = 0.0
            try:
                heat = float(heat_str.replace("万热度", "0000").replace("热度", "").strip())
            except ValueError:
                pass
            results.append(
                RawHotspot(
                    title=title,
                    source=self.source,
                    source_url=f"https://www.zhihu.com/question/{target.get('id', '')}",
                    heat_index=heat,
                    raw_data=item,
                )
            )
        return results
