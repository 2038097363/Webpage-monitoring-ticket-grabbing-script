from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from playwright.async_api import Locator, Page

from config.settings import AppConfig, AutomationStep, MonitorElement
from utils.timing import natural_delay, sleep_with_log


@dataclass(frozen=True)
class ElementSnapshot:
    name: str
    selector: str
    exists: bool
    visible: bool
    enabled: bool
    text: str
    attribute_name: str | None
    attribute_value: str | None
    actionable: bool

    def compact(self) -> str:
        return (
            f"exists={self.exists}, visible={self.visible}, enabled={self.enabled}, "
            f"actionable={self.actionable}, text={self.text!r}, "
            f"{self.attribute_name or 'attribute'}={self.attribute_value!r}"
        )

    def differs_from(self, other: "ElementSnapshot") -> bool:
        return (
            self.exists != other.exists
            or self.visible != other.visible
            or self.enabled != other.enabled
            or self.text != other.text
            or self.attribute_value != other.attribute_value
            or self.actionable != other.actionable
        )


class PageOperator:
    def __init__(self, config: AppConfig, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger

    async def ensure_target_page(self, page: Page, force_reload: bool = False) -> None:
        current_url = page.url or ""
        target_url = self.config.app.target_url

        if not current_url.startswith(target_url):
            self.logger.info("Navigating to target page: %s", target_url)
            await page.goto(target_url, wait_until="domcontentloaded")
        elif force_reload:
            self.logger.info("Refreshing current page due to periodic reload policy.")
            await page.reload(wait_until="domcontentloaded")
        else:
            await page.evaluate("() => document.readyState")

        await page.locator(self.config.app.page_ready_selector).first.wait_for(state="visible")
        await sleep_with_log(0.2, self.logger, reason="page stabilization")

    async def capture_monitor_states(self, page: Page, elements: list[MonitorElement]) -> dict[str, ElementSnapshot]:
        snapshots: dict[str, ElementSnapshot] = {}
        for element in elements:
            snapshots[element.name] = await self._inspect_element(page, element)
        return snapshots

    async def perform_steps(self, page: Page, steps: list[AutomationStep]) -> None:
        for step in steps:
            if not step.enabled:
                self.logger.info("Skipping disabled automation step: %s", step.name)
                continue

            before_delay = (
                step.delay_before_seconds
                if step.delay_before_seconds is not None
                else await natural_delay(self.config.behavior.pre_action_delay_range, self.logger, step.name)
            )
            if step.delay_before_seconds is not None:
                await sleep_with_log(before_delay, self.logger, reason=f"{step.name} pre-action delay")

            self.logger.info("Running automation step: %s (%s)", step.name, step.action)
            await self._execute_step(page, step)

            after_delay = (
                step.delay_after_seconds
                if step.delay_after_seconds is not None
                else await natural_delay(self.config.behavior.post_action_delay_range, self.logger, step.name)
            )
            if step.delay_after_seconds is not None:
                await sleep_with_log(after_delay, self.logger, reason=f"{step.name} post-action delay")

    async def safe_reload(self, page: Page) -> None:
        try:
            await page.reload(wait_until="domcontentloaded")
            await page.locator(self.config.app.page_ready_selector).first.wait_for(state="visible")
        except Exception:
            self.logger.exception("Recovery reload failed.")

    async def capture_error_screenshot(self, page: Page) -> None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = self.config.app.screenshots_dir / f"error_{timestamp}.png"
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            await page.screenshot(path=screenshot_path.as_posix(), full_page=True)
            self.logger.error("Error screenshot saved to %s", screenshot_path)
        except Exception:
            self.logger.exception("Failed to capture error screenshot.")

    async def _inspect_element(self, page: Page, element: MonitorElement) -> ElementSnapshot:
        locator = page.locator(element.selector).first
        exists = await locator.count() > 0
        visible = False
        enabled = False
        text = ""
        attribute_value: str | None = None

        if exists:
            visible = await locator.is_visible()
            enabled = await self._is_enabled(locator, visible)
            text = await self._safe_inner_text(locator)
            if element.attribute_name:
                attribute_value = await locator.get_attribute(element.attribute_name)

        actionable = self._is_actionable(
            exists=exists,
            visible=visible,
            enabled=enabled,
            text=text,
            attribute_value=attribute_value,
            rule=element,
        )

        return ElementSnapshot(
            name=element.name,
            selector=element.selector,
            exists=exists,
            visible=visible,
            enabled=enabled,
            text=text,
            attribute_name=element.attribute_name,
            attribute_value=attribute_value,
            actionable=actionable,
        )

    def _is_actionable(
        self,
        exists: bool,
        visible: bool,
        enabled: bool,
        text: str,
        attribute_value: str | None,
        rule: MonitorElement,
    ) -> bool:
        if not exists:
            return False

        checks: list[bool] = []
        if rule.expect_visible is not None:
            checks.append(visible == bool(rule.expect_visible))
        if rule.expect_enabled is not None:
            checks.append(enabled == bool(rule.expect_enabled))
        if rule.text_contains:
            checks.append(rule.text_contains in text)
        if rule.attribute_name and rule.attribute_value is not None:
            checks.append(attribute_value == rule.attribute_value)

        if not checks:
            return visible

        return all(checks)

    async def _is_enabled(self, locator: Locator, visible: bool) -> bool:
        if not visible:
            return False

        try:
            return await locator.is_enabled()
        except Exception:
            disabled = await locator.get_attribute("disabled")
            aria_disabled = await locator.get_attribute("aria-disabled")
            return disabled is None and aria_disabled not in {"true", "1"}

    async def _safe_inner_text(self, locator: Locator) -> str:
        try:
            return " ".join((await locator.inner_text()).split())
        except Exception:
            return ""

    async def _execute_step(self, page: Page, step: AutomationStep) -> None:
        action = step.action
        timeout = step.timeout_ms or self.config.browser.action_timeout_ms

        if action == "wait_for":
            if not step.selector:
                raise ValueError(f"wait_for step requires selector: {step.name}")
            await page.locator(step.selector).first.wait_for(state="visible", timeout=timeout)
            return

        if action == "screenshot":
            output_path = step.value or (self.config.app.screenshots_dir / f"{step.name}.png").as_posix()
            await page.screenshot(path=output_path, full_page=True)
            return

        if not step.selector:
            raise ValueError(f"Step requires selector: {step.name}")

        locator = page.locator(step.selector).first
        await locator.wait_for(state="visible", timeout=timeout)

        if action == "click":
            await locator.click(timeout=timeout)
            return
        if action == "fill":
            await locator.fill(step.value or "", timeout=timeout)
            return
        if action == "type":
            await locator.fill("", timeout=timeout)
            await locator.type(step.value or "", delay=50, timeout=timeout)
            return
        if action == "select":
            await locator.select_option(value=step.value, timeout=timeout)
            return
        if action == "check":
            await locator.check(timeout=timeout)
            return
        if action == "uncheck":
            await locator.uncheck(timeout=timeout)
            return
        if action == "hover":
            await locator.hover(timeout=timeout)
            return
        if action == "press":
            await locator.press(step.value or "Enter", timeout=timeout)
            return

        raise ValueError(f"Unsupported automation action: {action}")
