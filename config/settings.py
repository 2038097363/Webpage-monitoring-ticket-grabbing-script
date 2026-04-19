from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "app.local.yaml"
ENV_PATTERN = re.compile(r"\$\{(?P<name>[A-Z0-9_]+)(?::(?P<default>.*?))?\}")


@dataclass(frozen=True)
class DelayRange:
    minimum: float
    maximum: float

    @classmethod
    def from_mapping(cls, data: dict[str, Any], default_minimum: float, default_maximum: float) -> "DelayRange":
        minimum = float(data.get("min", default_minimum))
        maximum = float(data.get("max", default_maximum))
        if maximum < minimum:
            minimum, maximum = maximum, minimum
        return cls(minimum=minimum, maximum=maximum)


@dataclass(frozen=True)
class AppSection:
    app_name: str
    mode: str
    target_url: str
    page_ready_selector: str
    lock_file: Path
    screenshots_dir: Path


@dataclass(frozen=True)
class BrowserSection:
    headless: bool
    slow_mo_ms: int
    navigation_timeout_ms: int
    action_timeout_ms: int
    user_data_dir: Path
    storage_state_path: Path
    ignore_https_errors: bool
    viewport_width: int
    viewport_height: int


@dataclass(frozen=True)
class RuntimeSection:
    poll_interval_seconds: float
    poll_jitter_seconds: float
    reload_interval_seconds: float
    keepalive_interval_seconds: float
    action_cooldown_seconds: float
    fast_watch_interval_seconds: float


@dataclass(frozen=True)
class ScheduleSection:
    interval_seconds: float
    run_on_startup: bool
    max_cycles: int


@dataclass(frozen=True)
class ResilienceSection:
    max_retries: int
    retry_base_seconds: float
    retry_max_seconds: float
    refresh_on_failure: bool
    restart_browser_after_failures: int
    screenshot_on_error: bool


@dataclass(frozen=True)
class LoggingSection:
    directory: Path
    level: str
    file_name: str
    max_bytes: int
    backup_count: int
    console_enabled: bool


@dataclass(frozen=True)
class BehaviorSection:
    pre_action_delay_range: DelayRange
    post_action_delay_range: DelayRange
    loop_delay_range: DelayRange


@dataclass(frozen=True)
class MonitorElement:
    name: str
    selector: str
    expect_visible: bool | None
    expect_enabled: bool | None
    text_contains: str | None
    attribute_name: str | None
    attribute_value: str | None


@dataclass(frozen=True)
class AutomationStep:
    name: str
    action: str
    selector: str | None
    value: str | None
    timeout_ms: int | None
    delay_before_seconds: float | None
    delay_after_seconds: float | None
    enabled: bool


@dataclass(frozen=True)
class AutomationSection:
    enabled: bool
    execute_once_per_state: bool
    trigger_on_transition: bool
    trigger_monitor_names: list[str]
    steps: list[AutomationStep]


@dataclass(frozen=True)
class AppConfig:
    source_path: Path
    project_root: Path
    app: AppSection
    browser: BrowserSection
    runtime: RuntimeSection
    schedule: ScheduleSection
    resilience: ResilienceSection
    logging: LoggingSection
    behavior: BehaviorSection
    monitor_elements: list[MonitorElement]
    automation: AutomationSection

    def ensure_directories(self) -> None:
        directories = {
            self.logging.directory,
            self.app.lock_file.parent,
            self.app.screenshots_dir,
            self.browser.user_data_dir,
            self.browser.storage_state_path.parent,
        }
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


def _replace_env_tokens(value: Any) -> Any:
    if isinstance(value, str):
        def replacer(match: re.Match[str]) -> str:
            env_name = match.group("name")
            default = match.group("default") or ""
            return os.getenv(env_name, default)

        return ENV_PATTERN.sub(replacer, value)

    if isinstance(value, list):
        return [_replace_env_tokens(item) for item in value]

    if isinstance(value, dict):
        return {key: _replace_env_tokens(item) for key, item in value.items()}

    return value


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()


def _bool(value: Any, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _section(data: dict[str, Any], key: str) -> dict[str, Any]:
    raw = data.get(key, {})
    return raw if isinstance(raw, dict) else {}


def load_app_config(config_path: str | None = None) -> AppConfig:
    source_path = _resolve_path(config_path or os.getenv("APP_CONFIG_PATH", str(DEFAULT_CONFIG_PATH)))
    raw_text = source_path.read_text(encoding="utf-8")
    raw_data = _replace_env_tokens(yaml.safe_load(raw_text) or {})

    app_data = _section(raw_data, "app")
    browser_data = _section(raw_data, "browser")
    runtime_data = _section(raw_data, "runtime")
    schedule_data = _section(raw_data, "schedule")
    resilience_data = _section(raw_data, "resilience")
    logging_data = _section(raw_data, "logging")
    behavior_data = _section(raw_data, "behavior")
    automation_data = _section(raw_data, "automation")

    app = AppSection(
        app_name=str(app_data.get("app_name", "web_monitor")),
        mode=str(app_data.get("mode", "daemon")).strip().lower(),
        target_url=str(app_data.get("target_url", "https://example.com")).strip(),
        page_ready_selector=str(app_data.get("page_ready_selector", "body")).strip(),
        lock_file=_resolve_path(str(app_data.get("lock_file", "data/runtime/app.lock"))),
        screenshots_dir=_resolve_path(str(app_data.get("screenshots_dir", "logs/screenshots"))),
    )

    browser = BrowserSection(
        headless=_bool(browser_data.get("headless"), True),
        slow_mo_ms=int(browser_data.get("slow_mo_ms", 0)),
        navigation_timeout_ms=int(browser_data.get("navigation_timeout_ms", 30000)),
        action_timeout_ms=int(browser_data.get("action_timeout_ms", 15000)),
        user_data_dir=_resolve_path(str(browser_data.get("user_data_dir", "data/browser_profile"))),
        storage_state_path=_resolve_path(str(browser_data.get("storage_state_path", "data/storage/session.json"))),
        ignore_https_errors=_bool(browser_data.get("ignore_https_errors"), True),
        viewport_width=int(_section(browser_data, "viewport").get("width", 1440)),
        viewport_height=int(_section(browser_data, "viewport").get("height", 900)),
    )

    runtime = RuntimeSection(
        poll_interval_seconds=float(runtime_data.get("poll_interval_seconds", 12.0)),
        poll_jitter_seconds=float(runtime_data.get("poll_jitter_seconds", 2.0)),
        reload_interval_seconds=float(runtime_data.get("reload_interval_seconds", 300.0)),
        keepalive_interval_seconds=float(runtime_data.get("keepalive_interval_seconds", 120.0)),
        action_cooldown_seconds=float(runtime_data.get("action_cooldown_seconds", 90.0)),
        fast_watch_interval_seconds=float(runtime_data.get("fast_watch_interval_seconds", 1.5)),
    )

    schedule = ScheduleSection(
        interval_seconds=float(schedule_data.get("interval_seconds", 300.0)),
        run_on_startup=_bool(schedule_data.get("run_on_startup"), True),
        max_cycles=int(schedule_data.get("max_cycles", 0)),
    )

    resilience = ResilienceSection(
        max_retries=int(resilience_data.get("max_retries", 3)),
        retry_base_seconds=float(resilience_data.get("retry_base_seconds", 2.0)),
        retry_max_seconds=float(resilience_data.get("retry_max_seconds", 20.0)),
        refresh_on_failure=_bool(resilience_data.get("refresh_on_failure"), True),
        restart_browser_after_failures=int(resilience_data.get("restart_browser_after_failures", 3)),
        screenshot_on_error=_bool(resilience_data.get("screenshot_on_error"), True),
    )

    logging_section = LoggingSection(
        directory=_resolve_path(str(logging_data.get("directory", "logs"))),
        level=str(logging_data.get("level", "INFO")).upper(),
        file_name=str(logging_data.get("file_name", "app.log")),
        max_bytes=int(logging_data.get("max_bytes", 5 * 1024 * 1024)),
        backup_count=int(logging_data.get("backup_count", 5)),
        console_enabled=_bool(logging_data.get("console_enabled"), True),
    )

    behavior = BehaviorSection(
        pre_action_delay_range=DelayRange.from_mapping(
            _section(behavior_data, "pre_action_delay_range"), 0.6, 1.5
        ),
        post_action_delay_range=DelayRange.from_mapping(
            _section(behavior_data, "post_action_delay_range"), 0.8, 1.8
        ),
        loop_delay_range=DelayRange.from_mapping(
            _section(behavior_data, "loop_delay_range"), 1.0, 2.5
        ),
    )

    monitor_elements = [
        MonitorElement(
            name=str(item["name"]),
            selector=str(item["selector"]),
            expect_visible=item.get("expect_visible"),
            expect_enabled=item.get("expect_enabled"),
            text_contains=item.get("text_contains"),
            attribute_name=item.get("attribute_name"),
            attribute_value=item.get("attribute_value"),
        )
        for item in raw_data.get("monitor_elements", [])
    ]

    steps = [
        AutomationStep(
            name=str(item.get("name", f"step_{index}")),
            action=str(item.get("action", "click")).strip().lower(),
            selector=item.get("selector"),
            value=item.get("value"),
            timeout_ms=int(item["timeout_ms"]) if item.get("timeout_ms") is not None else None,
            delay_before_seconds=(
                float(item["delay_before_seconds"]) if item.get("delay_before_seconds") is not None else None
            ),
            delay_after_seconds=(
                float(item["delay_after_seconds"]) if item.get("delay_after_seconds") is not None else None
            ),
            enabled=_bool(item.get("enabled"), True),
        )
        for index, item in enumerate(automation_data.get("steps", []), start=1)
    ]

    automation = AutomationSection(
        enabled=_bool(automation_data.get("enabled"), True),
        execute_once_per_state=_bool(automation_data.get("execute_once_per_state"), True),
        trigger_on_transition=_bool(automation_data.get("trigger_on_transition"), True),
        trigger_monitor_names=[str(item) for item in automation_data.get("trigger_monitor_names", [])],
        steps=steps,
    )

    config = AppConfig(
        source_path=source_path,
        project_root=PROJECT_ROOT,
        app=app,
        browser=browser,
        runtime=runtime,
        schedule=schedule,
        resilience=resilience,
        logging=logging_section,
        behavior=behavior,
        monitor_elements=monitor_elements,
        automation=automation,
    )

    if config.app.mode not in {"daemon", "scheduled"}:
        raise ValueError(f"Unsupported mode: {config.app.mode}")

    config.ensure_directories()
    return config
