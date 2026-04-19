# Web Monitor Automation Demo

这是一个遵循分层架构的 Python 浏览器自动化练习项目，目标是演示以下能力：

- 长驻网页监听页面元素状态变化
- 保持浏览器会话持久化
- 提供 `daemon` 和 `scheduled` 两种运行模式
- 使用随机延时、重试、周期刷新提升稳定性
- 支持 Docker 与 Docker Compose 独立部署

项目默认附带一个完全隔离的演示站点 `demo_site`，不会改动你现有的 Dify 配置、容器、网络或数据卷。

## 目录结构

```text
.
├── config
├── core
├── data
├── demo_site
├── engine
├── logs
├── utils
├── Dockerfile
├── docker-compose.yml
├── main.py
├── project_guide_zh.md
└── requirements.txt
```

## 运行模式

- `daemon`：长期后台轮询，适合长驻监听页面状态。
- `scheduled`：按固定间隔触发一次完整流程，适合定时任务。

## 本地运行

1. 启动演示站点：

```powershell
docker compose up -d demo_site
```

2. 安装依赖：

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe -m pip install -r requirements.txt
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe -m playwright install chromium
```

3. 启动程序：

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --config config/app.local.yaml
```

4. 单次执行：

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --config config/app.local.yaml --once
```

5. 切换定时模式：

```powershell
C:\Users\23258\AppData\Local\Programs\Python\Python313\python.exe main.py --config config/app.local.yaml --mode scheduled
```

## Docker 运行

完整启动：

```powershell
docker compose up -d --build
```

只查看日志：

```powershell
docker compose logs -f web_monitor
```

停止容器：

```powershell
docker compose down
```

## 配置说明

默认本地配置文件是 [config/app.local.yaml](/c:/Users/23258/Desktop/网页检测/config/app.local.yaml)，容器配置文件是 [config/app.docker.yaml](/c:/Users/23258/Desktop/网页检测/config/app.docker.yaml)。

重点配置项：

- `app.mode`：运行模式，支持 `daemon` / `scheduled`
- `app.target_url`：目标页面地址
- `runtime.poll_interval_seconds`：轮询间隔
- `runtime.action_cooldown_seconds`：动作冷却时间
- `monitor_elements`：监控元素规则
- `automation.steps`：自动化动作序列

容器内如果要访问宿主机服务，建议把 `target_url` 改成 `http://host.docker.internal:端口`。

## 日志与会话

- 日志目录：`logs/`
- 错误截图目录：`logs/screenshots/`
- 浏览器用户目录：`data/browser_profile/`
- 会话状态文件：`data/storage/session.json`
- 单实例锁：`data/runtime/app.lock`

## 扩展建议

- 把 `demo_site` 替换成你自己的目标页面
- 按业务页面调整 `monitor_elements`
- 按实际流程扩展 `automation.steps`
- 如需接入宿主机服务，可直接修改 `config/*.yaml`

更完整的逐文件中文说明见 [project_guide_zh.md](/c:/Users/23258/Desktop/网页检测/project_guide_zh.md)。

