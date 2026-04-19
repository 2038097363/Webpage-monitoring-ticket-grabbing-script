# iPhone App 监测项目

这个目录是独立于当前网页版项目的新项目空间，专门预留给后续的 iPhone / iPad App 自动化、状态监测和 GUI 工具开发。

## 当前目标

- 不和现有网页监测项目混用
- 单独放 iOS 方向的配置、代码、文档和日志
- 后续可以按 `Appium + XCUITest + WebDriverAgent` 路线继续实现

## 当前已建立的目录

```text
mobile_monitor_ios/
├─ config/
├─ core/
├─ data/
├─ docs/
├─ engine/
├─ gui/
├─ logs/
├─ main.py
├─ requestions.md
└─ requirements.txt
```

## 目录用途

- `config/`：放本地配置、设备连接配置、示例配置
- `core/`：放调度、监测主循环、状态管理
- `engine/`：放 iOS 设备连接、App 控件查询、动作执行
- `gui/`：放桌面控制面板
- `docs/`：放使用说明、接入说明、排错文档
- `data/`：放运行时数据、缓存、截图、导出信息
- `logs/`：放运行日志
- `requestions.md`：你后续补充需求的入口文件

## 计划中的技术方向

- 设备连接：`Appium`
- iOS 自动化：`XCUITest`
- 设备桥接：`WebDriverAgent`
- 本地 GUI：`PySide6`

## 下一步怎么继续

你接下来把需求写进 [requestions.md](/c:/Users/23258/Desktop/网页检测/mobile_monitor_ios/requestions.md)，我会按那份需求继续把这个目录补成可运行项目。
