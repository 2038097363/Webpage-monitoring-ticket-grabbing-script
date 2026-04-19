from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from config.settings import AppConfig, load_app_config
from core.application import Application
from utils.logger import setup_logging
from utils.singleton import SingleInstanceGuard


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Single-instance web monitor runner.")
    parser.add_argument(
        "--config",
        default=None,
        help="Configuration file path. Falls back to APP_CONFIG_PATH or config/app.local.yaml.",
    )
    parser.add_argument(
        "--mode",
        choices=("daemon", "scheduled"),
        default=None,
        help="Override the mode defined in the configuration file.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run only one monitoring cycle and exit.",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch the PySide6 GUI monitor panel.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.gui:
        from gui.window import launch_gui

        return launch_gui(config_path=args.config)

    config: AppConfig = load_app_config(args.config)
    setup_logging(config.logging, config.app.app_name)
    logger = logging.getLogger(config.app.app_name)

    logger.info("Configuration loaded from %s", config.source_path)
    logger.info("Project root resolved to %s", config.project_root)

    try:
        with SingleInstanceGuard(config.app.lock_file, timeout_seconds=0.0):
            application = Application(config, logger)
            asyncio.run(application.run(mode_override=args.mode, run_once=args.once))
    except RuntimeError as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down gracefully.")
        return 0
    except Exception:
        logger.exception("Application terminated due to an unexpected error.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
