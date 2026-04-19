# 项目逐文件中文解读与使用说明

## 一、项目现在是什么版本

当前项目已经从最初的命令行示例版，升级成了两套运行方式并存的结构：

- CLI 模式：适合本地调试、容器运行、单次验证
- GUI 模式：适合用可视化面板观察状态变化、启动与停止监控

现在的核心能力包括：

- 基于 Python 3.13 + Playwright 的真实浏览器自动化
- 异步检测循环，避免 GUI 被阻塞
- 会话持久化与单实例锁
- 按钮从“不可操作”变成“可操作”时再触发动作
- 本地日志、错误截图、自动重试、页面刷新恢复
- Docker / Docker Compose 独立部署

## 二、最常用的运行方式

### 1. 本地命令行运行

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe -m pip install -r requirements.txt
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe -m playwright install chromium
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --config config/app.local.yaml --once
```

### 2. 本地 GUI 运行

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --gui --config config/app.local.yaml
```

GUI 可以看到：

- 当前阶段
- 当前状态
- 当前 URL
- 浏览器模式
- 会话状态
- 最近一次检测时间
- 最近一次触发时间
- 监控项快照
- 实时事件输出

### 3. Docker 运行

```powershell
docker compose up -d --build
```

这套 Compose 仍然是独立栈，不会去动你其他项目或 Dify 的现有配置。

## 三、逐文件解读

### 根目录文件

#### [.gitignore](/c:/Users/23258/Desktop/网页检测/.gitignore)

忽略日志、浏览器缓存、会话文件、锁文件和 Python 缓存。

#### [.dockerignore](/c:/Users/23258/Desktop/网页检测/.dockerignore)

避免构建镜像时把日志和运行缓存一起打进镜像。

#### [requirements.txt](/c:/Users/23258/Desktop/网页检测/requirements.txt)

当前依赖包括：

- `playwright`：浏览器自动化
- `PyYAML`：YAML 配置读取
- `filelock`：单实例锁
- `PySide6`：GUI 界面

#### [main.py](/c:/Users/23258/Desktop/网页检测/main.py)

项目统一入口。负责：

- 解析命令行参数
- 区分 CLI 模式和 GUI 模式
- 加载配置
- 初始化日志
- 加单实例锁
- 启动异步应用主流程

#### [Dockerfile](/c:/Users/23258/Desktop/网页检测/Dockerfile)

项目镜像构建文件。会安装 Python 依赖和 Playwright 所需浏览器环境。

#### [docker-compose.yml](/c:/Users/23258/Desktop/网页检测/docker-compose.yml)

容器编排文件，包含：

- `web_monitor`：自动化程序
- `demo_site`：本地演示页面

#### [README.md](/c:/Users/23258/Desktop/网页检测/README.md)

项目总入口文档，适合快速启动。

#### [project_guide_zh.md](/c:/Users/23258/Desktop/网页检测/project_guide_zh.md)

当前这份文档，用来帮助你快速理解“每个文件做什么”。

#### [real_page_migration_guide_zh.md](/c:/Users/23258/Desktop/网页检测/real_page_migration_guide_zh.md)

专门讲“如何把示例页配置迁移到真实网页”的文档。

#### [requestions.md](/c:/Users/23258/Desktop/网页检测/requestions.md)

第一版需求说明，定义了分层架构、容错、日志和容器化要求。

#### [requestions_2.md](/c:/Users/23258/Desktop/网页检测/requestions_2.md)

第二版需求说明，强调了 GUI、非 headless、登录态保持、按钮状态监听和异步技术栈。

### config 目录

#### [config/__init__.py](/c:/Users/23258/Desktop/网页检测/config/__init__.py)

配置模块导出入口。

#### [config/settings.py](/c:/Users/23258/Desktop/网页检测/config/settings.py)

项目配置中心。主要职责：

- 读取 YAML
- 展开环境变量
- 解析路径
- 把配置转换为结构化数据对象
- 自动创建日志、会话、锁文件目录

这次升级后，这里新增了几项关键配置能力：

- `runtime.fast_watch_interval_seconds`
- `automation.trigger_on_transition`

#### [config/app.local.yaml](/c:/Users/23258/Desktop/网页检测/config/app.local.yaml)

本地配置文件，适合调试。

当前默认更适合 GUI / 真实浏览器调试：

- `headless: false`
- 更短的轮询间隔
- 触发规则改成监听 `submit_button`
- 启用了 `trigger_on_transition: true`

#### [config/app.docker.yaml](/c:/Users/23258/Desktop/网页检测/config/app.docker.yaml)

容器配置文件，适合后台运行。

特点：

- `headless: true`
- 默认目标地址指向 Compose 里的 `demo_site`
- 和本地配置保持同样的监控规则与动作逻辑

### core 目录

#### [core/__init__.py](/c:/Users/23258/Desktop/网页检测/core/__init__.py)

核心模块导出入口。

#### [core/application.py](/c:/Users/23258/Desktop/网页检测/core/application.py)

应用装配器。

这次升级后，这里增加了：

- 异步运行入口
- `StatusPublisher`
- GUI / 后台线程都能使用的状态回调能力

#### [core/mode_manager.py](/c:/Users/23258/Desktop/网页检测/core/mode_manager.py)

运行模式管理器。

现在负责：

- `daemon`
- `scheduled`
- 根据当前按钮状态切换常规轮询和快速观察间隔
- 响应 GUI 发出的停止信号

#### [core/monitor_service.py](/c:/Users/23258/Desktop/网页检测/core/monitor_service.py)

整个项目最核心的业务文件。

主要职责：

- 打开页面并确保准备完成
- 捕获监控项状态
- 判断是否发生状态变化
- 判断是否从“不可操作”变为“可操作”
- 执行动作序列
- 推送 GUI 状态
- 处理失败重试、截图、刷新、浏览器重启

这是本次升级中变化最大的一层。

#### [core/scheduler.py](/c:/Users/23258/Desktop/网页检测/core/scheduler.py)

异步定时调度器，服务于 `scheduled` 模式。

### engine 目录

#### [engine/__init__.py](/c:/Users/23258/Desktop/网页检测/engine/__init__.py)

引擎层导出入口。

#### [engine/session_manager.py](/c:/Users/23258/Desktop/网页检测/engine/session_manager.py)

会话保存模块。

现在使用异步 Playwright 上下文保存 `storage_state`。

#### [engine/browser_client.py](/c:/Users/23258/Desktop/网页检测/engine/browser_client.py)

浏览器生命周期封装层。

当前职责：

- 启动异步 Playwright
- 维持单浏览器、单主页面
- 保存会话
- 自动重启浏览器
- 将浏览器状态推送到 GUI

#### [engine/page_operator.py](/c:/Users/23258/Desktop/网页检测/engine/page_operator.py)

页面操作层。

负责：

- 打开页面
- 等待 `page_ready_selector`
- 读取元素状态
- 判断元素是否可操作
- 执行 `click / fill / type / select / check / wait_for / screenshot`
- 错误截图与恢复刷新

现在已经切换到异步 Playwright API。

### gui 目录

#### [gui/__init__.py](/c:/Users/23258/Desktop/网页检测/gui/__init__.py)

GUI 模块导出入口。

#### [gui/worker.py](/c:/Users/23258/Desktop/网页检测/gui/worker.py)

后台监控线程。

职责：

- 在单独线程里运行 asyncio 事件循环
- 启动 `Application`
- 接收停止信号
- 把运行状态通过 Qt Signal 发给界面

#### [gui/window.py](/c:/Users/23258/Desktop/网页检测/gui/window.py)

PySide6 主窗口。

界面负责：

- 选择配置文件
- 启动/停止监控
- 查看当前状态
- 查看监控项快照
- 查看事件日志

### utils 目录

#### [utils/__init__.py](/c:/Users/23258/Desktop/网页检测/utils/__init__.py)

工具层统一导出。

#### [utils/helpers.py](/c:/Users/23258/Desktop/网页检测/utils/helpers.py)

生成状态签名和日志摘要，帮助判断状态是否变化。

#### [utils/logger.py](/c:/Users/23258/Desktop/网页检测/utils/logger.py)

滚动日志初始化模块。

#### [utils/retry.py](/c:/Users/23258/Desktop/网页检测/utils/retry.py)

异步重试工具。

#### [utils/singleton.py](/c:/Users/23258/Desktop/网页检测/utils/singleton.py)

单实例锁，避免重复启动多个实例抢同一份 profile。

#### [utils/status.py](/c:/Users/23258/Desktop/网页检测/utils/status.py)

这次新增的状态发布模块。

职责：

- 定义状态快照结构
- 统一向 GUI 发布运行状态

#### [utils/timing.py](/c:/Users/23258/Desktop/网页检测/utils/timing.py)

时间与节奏控制工具。

现在已经切到异步等待：

- `asyncio.sleep`
- 随机抖动
- 动作前后自然延时

### demo_site 目录

#### [demo_site/index.html](/c:/Users/23258/Desktop/网页检测/demo_site/index.html)

本地演示页面。

这个页面模拟了：

- 标题区
- 表单区
- 提交按钮的锁定/可用状态切换
- 提交后的结果面板

适合用来验证：

- `page_ready_selector`
- 元素状态监听
- 按钮由不可点变为可点
- 自动执行表单流程

### 运行时目录

#### [logs](/c:/Users/23258/Desktop/网页检测/logs)

保存日志和截图。

#### [data](/c:/Users/23258/Desktop/网页检测/data)

保存用户目录、会话文件、锁文件等运行时数据。

## 四、目前最推荐的使用方式

如果你是调试配置：

1. 先改 [config/app.local.yaml](/c:/Users/23258/Desktop/网页检测/config/app.local.yaml)
2. 用 `--once` 跑一次
3. 看 [logs/app.log](/c:/Users/23258/Desktop/网页检测/logs/app.log)

如果你是想盯着状态变化：

1. 运行 `main.py --gui`
2. 在 GUI 里加载本地配置
3. 点击“开始监测”
4. 观察状态面板和事件输出

## 五、这次升级后你需要记住的两个变化

### 1. 本地默认是可见浏览器

因为 GUI 和真实调试场景更适合 `headless: false`。

### 2. 触发逻辑默认是“状态变化后触发”

也就是：

- 不是按钮一直可点就一直触发
- 而是从不可操作变成可操作后，才触发动作

这对应配置里的：

```yaml
automation:
  trigger_on_transition: true
```

