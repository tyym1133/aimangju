import asyncio
import logging
import tempfile

from manju.publishers.base import BasePublisher, PublishContent, PublishResult

logger = logging.getLogger(__name__)


class XiaohongshuPublisher(BasePublisher):
    """小红书发布（无官方API，使用Playwright RPA）。"""

    platform = "xiaohongshu"

    async def publish(self, content: PublishContent) -> PublishResult:
        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                ctx = await browser.new_context(storage_state="xhs_auth.json")
                page = await ctx.new_page()

                # 进入创作者中心
                await page.goto("https://creator.xiaohongshu.com/publish/publish")
                await page.wait_for_load_state("networkidle")

                # 上传视频
                file_input = page.locator('input[type="file"]')
                await file_input.set_input_files(content.video_path)

                # 等待上传完成
                await page.wait_for_selector("text=上传成功", timeout=120000)

                # 填写标题
                title_input = page.locator('[placeholder*="标题"]')
                await title_input.fill(content.title)

                # 填写描述
                desc_input = page.locator('[placeholder*="描述"]').or_(
                    page.locator('[contenteditable="true"]')
                )
                await desc_input.fill(content.description)

                # 添加标签
                for tag in (content.tags or [])[:5]:
                    await desc_input.type(f" #{tag}")

                # 发布
                publish_btn = page.locator('button:has-text("发布")')
                await publish_btn.click()

                # 等待发布成功
                await page.wait_for_url("**/publish/success**", timeout=30000)

                await browser.close()

                return PublishResult(
                    success=True,
                    publish_url="https://www.xiaohongshu.com",
                )

        except Exception as e:
            logger.exception("小红书发布失败")
            return PublishResult(success=False, error=str(e))
