# 从示例页面改到真实网页说明

这份文档专门讲一件事：

怎么把当前项目从“演示页面配置”改成“适配你自己的真实网页配置”。

现在项目已经有两种调试方式：

- CLI 调试
- GUI 调试

如果你是第一次改真实网页，强烈建议优先用 GUI，因为更容易看清当前到底处于“检测中 / 可操作 / 已触发 / 错误”哪种状态。

## 一、先记住一句话

接真实网页时，大多数情况下优先改配置，不是先改 Python 代码。

你最常改的是：

- [config/app.local.yaml](/c:/Users/23258/Desktop/网页检测/config/app.local.yaml)
- [config/app.docker.yaml](/c:/Users/23258/Desktop/网页检测/config/app.docker.yaml)

## 二、接入真实网页时，先改哪几项

### 1. 目标地址

```yaml
app:
  target_url: https://你的真实网页地址
```

### 2. 页面加载完成标志

```yaml
app:
  page_ready_selector: body
```

它的意思不是“会不会打开网页”，而是：

网页已经弹出来之后，程序拿哪个稳定元素判断“这页已经加载到可以继续检测了”。

常见可选值：

- `body`
- `#app`
- `#root`
- `h1`
- `.detail-page`

### 3. 监听规则

```yaml
monitor_elements:
  - name: action_button
    selector: "#action-btn"
    expect_visible: true
    expect_enabled: true
```

### 4. 动作步骤

```yaml
automation:
  enabled: true
  trigger_on_transition: true
  trigger_monitor_names:
    - action_button
  steps:
    - name: click action
      action: click
      selector: "#action-btn"
```

## 三、现在新增的几个关键配置是什么意思

### `runtime.fast_watch_interval_seconds`

这是“快速观察间隔”。

现在项目会在目标按钮已经接近可操作状态时，用更短的周期观察页面，让响应更自然一些。

### `automation.trigger_on_transition`

这是这次新增的重点配置。

它的含义是：

- `true`：只有当目标元素从不可操作变成可操作时才触发
- `false`：只要当前是可操作状态就可能触发

大多数真实页面接入时，更建议保持：

```yaml
trigger_on_transition: true
```

这样可以减少重复点击和误触发。

## 四、如何理解 `page_ready_selector`

你可以把它理解成：

- 浏览器窗口打开了，不代表页面真的能操作
- 页面里总得有一个稳定元素出来，才能说明“页面主体已经准备好”

例如：

```yaml
app:
  page_ready_selector: h1
```

表示：

- 页面打开后
- 只要标题出来了
- 程序就开始进入元素监听

如果是商品详情页，通常可以选：

- 主标题
- 主内容容器
- 详情页外层容器

而不建议直接拿购买按钮当 `page_ready_selector`。

## 五、最推荐的接入步骤

### 第一步：先用本地配置

优先改：

- [config/app.local.yaml](/c:/Users/23258/Desktop/网页检测/config/app.local.yaml)

因为本地默认是：

- `headless: false`
- 更方便看页面
- 更适合 GUI 配合调试

### 第二步：先关掉自动动作

把：

```yaml
automation:
  enabled: false
```

先关掉。

这样你先只验证“页面能不能打开、元素能不能被识别”。

### 第三步：先只保留 1 个监听项

例如：

```yaml
monitor_elements:
  - name: page_title
    selector: "h1"
    expect_visible: true
```

### 第四步：跑 GUI

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --gui --config config/app.local.yaml
```

然后看 GUI 里的：

- 当前状态
- 当前 URL
- 最近消息
- 监控项快照

如果 GUI 能稳定显示你配置的元素状态，说明这一步已经通了。

### 第五步：再逐步打开动作

当监听稳定后，再把：

```yaml
automation:
  enabled: true
```

打开，并一点点加 `steps`。

## 六、真实网页常见的配置思路

### 1. 商品详情页

```yaml
app:
  target_url: https://example.com/product/123
  page_ready_selector: h1

monitor_elements:
  - name: product_title
    selector: h1
    expect_visible: true

  - name: buy_button
    selector: "#buy-btn"
    expect_visible: true
    expect_enabled: true
```

### 2. 表单提交页

```yaml
app:
  target_url: https://example.com/form
  page_ready_selector: "#form-container"

monitor_elements:
  - name: submit_button
    selector: "#submit-btn"
    expect_visible: true
    expect_enabled: true

automation:
  enabled: true
  trigger_on_transition: true
  trigger_monitor_names:
    - submit_button
  steps:
    - name: fill phone
      action: fill
      selector: "input[name='phone']"
      value: "13800138000"

    - name: click submit
      action: click
      selector: "#submit-btn"
```

## 七、登录态怎么处理

项目现在仍然使用持久化用户目录与会话状态文件：

- [data/browser_profile](/c:/Users/23258/Desktop/网页检测/data/browser_profile)
- [data/storage/session.json](/c:/Users/23258/Desktop/网页检测/data/storage/session.json)

推荐做法：

1. 保持本地配置里的 `headless: false`
2. 先运行 GUI 或本地 CLI
3. 手动完成登录
4. 关闭程序
5. 后续继续复用这份 profile

## 八、CLI 和 GUI 什么时候用

### 用 CLI 的时候

- 做一次性验证
- 在容器里跑
- 看日志就够了

### 用 GUI 的时候

- 你还在找 selector
- 你想观察按钮状态变化
- 你想确认是“检测中”还是“已触发”
- 你不想只盯着日志文件

## 九、什么时候需要改代码

大多数场景，只改配置就够。

通常只有这些情况才需要动 Python：

- 页面有 iframe
- 需要更复杂的状态判定
- 需要新动作类型
- 需要更强的恢复逻辑
- 需要把 GUI 做得更复杂

## 十、如果你接下来想让我直接帮你配

你只要给我这 4 个信息：

1. 网址
2. 页面里最关键的元素
3. 你要监听它的什么变化
4. 条件满足后你要做什么动作

例如：

```text
网址：https://example.com/demo
元素：提交按钮
变化：从不可点击变成可点击
动作：自动填入手机号，然后点击提交
```

我就可以直接帮你写一版对应配置。

