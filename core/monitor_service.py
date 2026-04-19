from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from config.settings import AppConfig
from engine.browser_client import BrowserClient
from engine.page_operator import ElementSnapshot, PageOperator
from utils.helpers import build_state_signature, format_snapshot_map
from utils.retry import RetryPolicy, run_with_retry
from utils.status import StatusPublisher


@dataclass
class CycleResult:
    success: bool
    states: dict[str, ElementSnapshot]
    actions_executed: bool
    error: str | None = None


class MonitorService:
    def __init__(
        self,
        config: AppConfig,
        browser_client: BrowserClient,
        page_operator: PageOperator,
        logger: logging.Logger,
        status_publisher: StatusPublisher,
    ) -> None:
        self.config = config
        self.browser_client = browser_client
        self.page_operator = page_operator
        self.logger = logger
        self.status_publisher = status_publisher
        self.last_states: dict[str, ElementSnapshot] = {}
        self.last_action_signature: str | None = None
        self.last_action_at: datetime | None = None
        self.last_reload_at: datetime | None = None
        self.consecutive_failures = 0
        self.last_trigger_actionable = False

    async def run_cycle(self) -> CycleResult:
        policy = RetryPolicy(
            attempts=self.config.resilience.max_retries,
            base_seconds=self.config.resilience.retry_base_seconds,
            max_seconds=self.config.resilience.retry_max_seconds,
        )

        try:
            self.status_publisher.publish(
                phase="monitor",
                state="checking",
                message="正在检测页面状态",
                last_action_at=self._format_datetime(self.last_action_at),
            )
            result = await run_with_retry(
                operation=self._execute_cycle,
                policy=policy,
                exceptions=(PlaywrightTimeoutError, PlaywrightError, RuntimeError),
                logger=self.logger,
                operation_name="monitor_cycle",
            )
            self.consecutive_failures = 0
            return result
        except Exception as exc:
            self.consecutive_failures += 1
            await self._handle_failure(exc)
            return CycleResult(success=False, states={}, actions_executed=False, error=str(exc))

    async def _execute_cycle(self) -> CycleResult:
        page = await self.browser_client.get_page()
        await self.page_operator.ensure_target_page(
            page=page,
            force_reload=self._should_reload_page(),
        )

        states = await self.page_operator.capture_monitor_states(page, self.config.monitor_elements)
        self._log_state_changes(states, stage="before_actions")
        self._publish_state_snapshot(page.url or "", states, state="monitoring", message="页面状态已更新")

        actions_executed = False
        if self._should_execute_actions(states):
            state_signature = build_state_signature(states)
            if self._is_action_allowed(state_signature):
                self.logger.info("Automation trigger matched. Executing configured steps.")
                self.status_publisher.publish(
                    phase="monitor",
                    state="ready",
                    message="目标按钮已变为可操作状态",
                    current_url=page.url or "",
                    monitor_states=self._format_states(states),
                    last_action_at=self._format_datetime(self.last_action_at),
                    headless=self.config.browser.headless,
                    session_ready=self.config.browser.storage_state_path.exists(),
                )
                await self.page_operator.perform_steps(page, self.config.automation.steps)
                await self.browser_client.persist_session()
                self.last_action_signature = state_signature
                self.last_action_at = datetime.now()
                actions_executed = True
                states = await self.page_operator.capture_monitor_states(page, self.config.monitor_elements)
                self._log_state_changes(states, stage="after_actions")
                self._publish_state_snapshot(
                    page.url or "",
                    states,
                    state="triggered",
                    message="动作执行完成",
                    actions_executed=True,
                )
            else:
                self.logger.info("Automation trigger matched but execution was skipped by cooldown/state rules.")
                self._publish_state_snapshot(
                    page.url or "",
                    states,
                    state="ready",
                    message="目标已可操作，但因冷却或重复状态暂未执行",
                )
        else:
            self._publish_state_snapshot(page.url or "", states, state="monitoring", message="页面正在监测中")

        self.last_states = states
        await self.browser_client.persist_session()
        return CycleResult(success=True, states=states, actions_executed=actions_executed)

    def _should_reload_page(self) -> bool:
        if self.last_reload_at is None:
            self.last_reload_at = datetime.now()
            return False

        elapsed = (datetime.now() - self.last_reload_at).total_seconds()
        if elapsed >= self.config.runtime.reload_interval_seconds:
            self.logger.info("Reload interval reached after %.2fs. A page refresh will be performed.", elapsed)
            self.last_reload_at = datetime.now()
            return True
        return False

    def _should_execute_actions(self, states: dict[str, ElementSnapshot]) -> bool:
        if not self.config.automation.enabled or not self.config.automation.steps:
            self.last_trigger_actionable = False
            return False

        trigger_names = self.config.automation.trigger_monitor_names
        if not trigger_names:
            self.last_trigger_actionable = any(snapshot.actionable for snapshot in states.values())
            return self.last_trigger_actionable

        transitioned = False
        for name in trigger_names:
            snapshot = states.get(name)
            if snapshot is None or not snapshot.actionable:
                self.last_trigger_actionable = False
                return False
            previous = self.last_states.get(name)
            if previous is None or not previous.actionable:
                transitioned = True

        self.last_trigger_actionable = True
        if self.config.automation.trigger_on_transition:
            return transitioned
        return True

    def _is_action_allowed(self, current_signature: str) -> bool:
        if self.last_action_at is None:
            return True

        cooldown_seconds = (datetime.now() - self.last_action_at).total_seconds()
        if cooldown_seconds < self.config.runtime.action_cooldown_seconds:
            self.logger.info(
                "Action cooldown is active for another %.2fs.",
                self.config.runtime.action_cooldown_seconds - cooldown_seconds,
            )
            return False

        if self.config.automation.execute_once_per_state and current_signature == self.last_action_signature:
            self.logger.info("Skipping automation because the monitored state signature has not changed.")
            return False

        return True

    async def _handle_failure(self, exc: Exception) -> None:
        self.logger.exception("Cycle failed with consecutive_failures=%s", self.consecutive_failures, exc_info=exc)
        page = await self.browser_client.get_page()
        self.status_publisher.publish(
            phase="monitor",
            state="error",
            message=f"检测失败：{exc}",
            current_url=page.url or "",
            last_action_at=self._format_datetime(self.last_action_at),
            headless=self.config.browser.headless,
            session_ready=self.config.browser.storage_state_path.exists(),
        )

        if self.config.resilience.screenshot_on_error:
            await self.page_operator.capture_error_screenshot(page)

        if self.config.resilience.refresh_on_failure:
            self.logger.warning("Attempting page reload as part of recovery.")
            await self.page_operator.safe_reload(page)

        if self.consecutive_failures >= self.config.resilience.restart_browser_after_failures:
            self.logger.warning("Failure threshold reached. Restarting browser context for self-healing.")
            await self.browser_client.restart()
            self.consecutive_failures = 0
            self.last_reload_at = None

    def _log_state_changes(self, current_states: dict[str, ElementSnapshot], stage: str) -> None:
        if not self.last_states:
            self.logger.info("Initial state snapshot (%s): %s", stage, format_snapshot_map(current_states))
            return

        changes: list[str] = []
        for name, current in current_states.items():
            previous = self.last_states.get(name)
            if previous is None or previous.differs_from(current):
                changes.append(f"{name}: {current.compact()}")

        if changes:
            self.logger.info("Detected state changes (%s): %s", stage, "; ".join(changes))
        else:
            self.logger.info("No monitored state changes detected (%s).", stage)

    def _publish_state_snapshot(
        self,
        current_url: str,
        states: dict[str, ElementSnapshot],
        state: str,
        message: str,
        actions_executed: bool = False,
    ) -> None:
        self.status_publisher.publish(
            phase="monitor",
            state=state,
            message=message,
            current_url=current_url,
            monitor_states=self._format_states(states),
            actions_executed=actions_executed,
            session_ready=self.config.browser.storage_state_path.exists(),
            headless=self.config.browser.headless,
            last_action_at=self._format_datetime(self.last_action_at),
        )

    def _format_states(self, states: dict[str, ElementSnapshot]) -> dict[str, str]:
        return {name: snapshot.compact() for name, snapshot in sorted(states.items())}

    def _format_datetime(self, value: datetime | None) -> str:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""
