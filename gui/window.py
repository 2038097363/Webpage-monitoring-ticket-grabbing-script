from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from gui.worker import MonitorWorker


class MonitorWindow(QMainWindow):
    def __init__(self, config_path: str | None = None) -> None:
        super().__init__()
        self.worker: MonitorWorker | None = None
        self.default_config_path = config_path or str(Path("config/app.local.yaml").resolve())

        self.setWindowTitle("Web Monitor GUI")
        self.resize(960, 720)
        self._build_ui()
        self._set_idle_state()

    def _build_ui(self) -> None:
        central = QWidget()
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        config_group = QGroupBox("启动配置")
        config_layout = QHBoxLayout(config_group)
        self.config_input = QLineEdit(self.default_config_path)
        browse_button = QPushButton("选择配置")
        browse_button.clicked.connect(self._choose_config)
        self.scheduled_checkbox = QCheckBox("使用 scheduled 模式")
        config_layout.addWidget(self.config_input, 1)
        config_layout.addWidget(browse_button)
        config_layout.addWidget(self.scheduled_checkbox)

        controls_group = QGroupBox("控制")
        controls_layout = QHBoxLayout(controls_group)
        self.start_button = QPushButton("开始监测")
        self.stop_button = QPushButton("停止监测")
        self.stop_button.setEnabled(False)
        self.start_button.clicked.connect(self._start_monitoring)
        self.stop_button.clicked.connect(self._stop_monitoring)
        controls_layout.addWidget(self.start_button)
        controls_layout.addWidget(self.stop_button)
        controls_layout.addStretch(1)

        status_group = QGroupBox("运行状态")
        status_layout = QFormLayout(status_group)
        self.state_value = QLabel("-")
        self.phase_value = QLabel("-")
        self.current_url_value = QLabel("-")
        self.browser_mode_value = QLabel("-")
        self.session_value = QLabel("-")
        self.last_cycle_value = QLabel("-")
        self.last_action_value = QLabel("-")
        self.message_value = QLabel("-")
        self.message_value.setWordWrap(True)
        status_layout.addRow("当前状态", self.state_value)
        status_layout.addRow("当前阶段", self.phase_value)
        status_layout.addRow("当前 URL", self.current_url_value)
        status_layout.addRow("浏览器模式", self.browser_mode_value)
        status_layout.addRow("会话状态", self.session_value)
        status_layout.addRow("最近检测", self.last_cycle_value)
        status_layout.addRow("最近触发", self.last_action_value)
        status_layout.addRow("最近消息", self.message_value)

        states_group = QGroupBox("监控项快照")
        states_layout = QVBoxLayout(states_group)
        self.states_output = QTextEdit()
        self.states_output.setReadOnly(True)
        states_layout.addWidget(self.states_output)

        event_group = QGroupBox("事件输出")
        event_layout = QVBoxLayout(event_group)
        self.event_log = QTextEdit()
        self.event_log.setReadOnly(True)
        event_layout.addWidget(self.event_log)

        root_layout.addWidget(config_group)
        root_layout.addWidget(controls_group)
        root_layout.addWidget(status_group)
        root_layout.addWidget(states_group, 1)
        root_layout.addWidget(event_group, 1)
        self.setCentralWidget(central)

    def _choose_config(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 YAML 配置文件",
            self.config_input.text(),
            "YAML Files (*.yaml *.yml)",
        )
        if file_path:
            self.config_input.setText(file_path)

    def _start_monitoring(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return

        config_path = self.config_input.text().strip() or None
        mode_override = "scheduled" if self.scheduled_checkbox.isChecked() else None

        self.event_log.clear()
        self.states_output.clear()
        self.worker = MonitorWorker(config_path=config_path, mode_override=mode_override, parent=self)
        self.worker.status_changed.connect(self._on_status_changed)
        self.worker.runner_error.connect(self._on_runner_error)
        self.worker.runner_finished.connect(self._on_runner_finished)
        self.worker.start()

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self._append_event("监控线程已启动。")

    def _stop_monitoring(self) -> None:
        if self.worker is None:
            return
        self._append_event("正在请求停止监控线程。")
        self.worker.stop()
        self.stop_button.setEnabled(False)

    def _on_status_changed(self, payload: dict) -> None:
        self.phase_value.setText(payload.get("phase", "-"))
        self.state_value.setText(payload.get("state", "-"))
        self.current_url_value.setText(payload.get("current_url") or "-")
        self.browser_mode_value.setText("headless" if payload.get("headless") else "headful")
        self.session_value.setText("已保存" if payload.get("session_ready") else "未保存")
        self.last_cycle_value.setText(payload.get("last_cycle_at") or "-")
        self.last_action_value.setText(payload.get("last_action_at") or "-")
        self.message_value.setText(payload.get("message") or "-")

        monitor_states = payload.get("monitor_states") or {}
        if monitor_states:
            text = "\n".join(f"{name}: {summary}" for name, summary in monitor_states.items())
            self.states_output.setPlainText(text)

        self._append_event(f"[{payload.get('phase', '-')}/{payload.get('state', '-')}] {payload.get('message', '')}")

    def _on_runner_error(self, message: str) -> None:
        self._append_event(f"监控线程异常退出：{message}")
        QMessageBox.critical(self, "监控异常", message)

    def _on_runner_finished(self) -> None:
        self._append_event("监控线程已结束。")
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.worker = None

    def _append_event(self, message: str) -> None:
        self.event_log.append(message)
        self.event_log.moveCursor(QTextCursor.MoveOperation.End)

    def _set_idle_state(self) -> None:
        self.phase_value.setText("idle")
        self.state_value.setText("idle")
        self.current_url_value.setText("-")
        self.browser_mode_value.setText("-")
        self.session_value.setText("-")
        self.last_cycle_value.setText("-")
        self.last_action_value.setText("-")
        self.message_value.setText("等待启动")


def launch_gui(config_path: str | None = None) -> int:
    app = QApplication.instance() or QApplication([])
    window = MonitorWindow(config_path=config_path)
    window.show()
    return app.exec()
