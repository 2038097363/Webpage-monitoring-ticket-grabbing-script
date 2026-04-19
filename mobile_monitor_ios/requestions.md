
---

# 安全表述模板（iPhone App 自动化学习版）

---

## 1️⃣ 项目目标

```text
- 学习 iOS App 自动化监控技术
- 监控某个 App 页面是否出现特定按钮
- 当按钮可点时进行测试性点击
- 完全用于个人学习、测试 App 自动化，不涉及真实交易
```

---

## 2️⃣ 运行环境

```text
- 设备：iPhone 真机或模拟器
- macOS
- Xcode 已安装
- Appium / WebDriverAgent 已配置
- Python 3.13
```

---

## 3️⃣ 目标 App 信息

```text
- App 名称：无
- Bundle ID：示例练习包
- 页面名称：详情页 / 选择页
- 登录：手动完成（测试 session 保存）
```

---

## 4️⃣ 监控元素（学习目的）

```yaml
monitor_elements_home:
  - name: test_button
    selector: "text=测试按钮"
    expect_visible: true
    expect_enabled: true

monitor_elements_next:
  - name: option_item
    selector: "text=选项A"
    expect_visible: true
  - name: confirm_button
    selector: "text=确认"
    expect_visible: true
    expect_enabled: true
```


---

## 5️⃣ 自动化动作（测试练习）

```yaml
automation_home:
  enabled: true
  trigger_on_transition: true
  trigger_monitor_names:
    - test_button
  steps:
    - name: click_test
      action: click
      selector: "text=测试按钮"
      timeout_ms: 8000

automation_next:
  enabled: true
  trigger_on_transition: true
  trigger_monitor_names:
    - option_item
  steps:
    - name: select_option
      action: click
      selector: "text=选项A"
      timeout_ms: 8000
    - name: click_confirm
      action: click
      selector: "text=确认"
      timeout_ms: 8000
```

---

## 6️⃣ 页面加载标志

```yaml
# 首页
page_ready_selector_home: body
# 下一个页面
page_ready_selector_next: ".content-container"
```

---

## 7️⃣ GUI 与日志

```text
- 显示设备连接状态
- 当前 App 名称
- 当前页面状态
- 最近一次操作记录
- 支持截图和日志保存
```

