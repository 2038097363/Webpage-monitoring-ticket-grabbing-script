from __future__ import annotations

import logging

from playwright.async_api import BrowserContext, Page, Playwright, async_playwright

from config.settings import BrowserSection, ResilienceSection
from engine.session_manager import SessionManager
from utils.status import StatusPublisher


class BrowserClient:
    def __init__(
        self,
        browser_config: BrowserSection,
        resilience_config: ResilienceSection,
        session_manager: SessionManager,
        logger: logging.Logger,
        status_publisher: StatusPublisher,
    ) -> None:
        self.browser_config = browser_config
        self.resilience_config = resilience_config
        self.session_manager = session_manager
        self.logger = logger
        self.status_publisher = status_publisher
        self.playwright: Playwright | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    async def __aenter__(self) -> "BrowserClient":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.stop()

    async def start(self) -> None:
        if self.context is not None:
            return

        self.browser_config.user_data_dir.mkdir(parents=True, exist_ok=True)
        self.logger.info("Launching Chromium persistent context. headless=%s", self.browser_config.headless)
        self.status_publisher.publish(
            phase="browser",
            state="starting",
            message="正在启动浏览器上下文",
            headless=self.browser_config.headless,
            session_ready=self.browser_config.storage_state_path.exists(),
        )

        self.playwright = await async_playwright().start()
        self.context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir=self.browser_config.user_data_dir.as_posix(),
            headless=self.browser_config.headless,
            slow_mo=self.browser_config.slow_mo_ms,
            ignore_https_errors=self.browser_config.ignore_https_errors,
            viewport={
                "width": self.browser_config.viewport_width,
                "height": self.browser_config.viewport_height,
            },
        )
        self.context.set_default_timeout(self.browser_config.action_timeout_ms)
        self.context.set_default_navigation_timeout(self.browser_config.navigation_timeout_ms)
        self.page = await self._get_primary_page()
        self.status_publisher.publish(
            phase="browser",
            state="ready",
            message="浏览器已就绪",
            headless=self.browser_config.headless,
            session_ready=self.browser_config.storage_state_path.exists(),
            current_url=self.page.url or "",
        )

    async def stop(self) -> None:
        if self.context is not None:
            self.logger.info("Persisting session and closing browser context.")
            await self.persist_session()
            await self.context.close()
            self.context = None

        if self.playwright is not None:
            await self.playwright.stop()
            self.playwright = None

        self.page = None
        self.status_publisher.publish(
            phase="browser",
            state="stopped",
            message="浏览器已关闭",
            headless=self.browser_config.headless,
            session_ready=self.browser_config.storage_state_path.exists(),
        )

    async def restart(self) -> None:
        self.logger.warning("Restarting browser client.")
        await self.stop()
        await self.start()

    async def get_page(self) -> Page:
        if self.context is None:
            await self.start()
        self.page = await self._get_primary_page()
        return self.page

    async def persist_session(self) -> None:
        if self.context is not None:
            await self.session_manager.save(self.context)

    async def _get_primary_page(self) -> Page:
        if self.context is None:
            raise RuntimeError("Browser context is not available.")

        pages = [page for page in self.context.pages if not page.is_closed()]
        if not pages:
            return await self.context.new_page()

        primary_page = pages[0]
        for extra_page in pages[1:]:
            self.logger.warning("Closing unexpected extra page to preserve single-page operation.")
            await extra_page.close()
        return primary_page
