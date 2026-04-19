# Android 手机软件监测项目

这个目录是独立于当前网页版项目的新项目空间，用于后续开发 Android 手机软件监测工具。

## 目录目的

- 不和当前网页监测项目混用
- 单独放手机软件监测相关代码、配置和文档
- 后续可基于 `adb + uiautomator2` 或 `Appium` 方案继续扩展

## 当前状态

目前这个目录已经创建完成，后续我们可以在这里继续补：

- 配置文件
- Android 设备连接逻辑
- App 启动与页面检测逻辑
- GUI 或命令行入口
- 中文使用文档

## 建议后续结构

```text
mobile_monitor_android/
├── config/
├── core/
├── engine/
├── gui/
├── logs/
├── docs/
├── main.py
└── requirements.txt
```

## 下一步可以做什么

如果你确认走 Android 路线，我下一步可以直接在这个目录里继续帮你：

1. 搭完整项目结构
2. 设计手机软件版配置格式
3. 接入 `adb` / `uiautomator2`
4. 做一个最小可运行版本

