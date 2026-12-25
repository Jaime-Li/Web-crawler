# 爬虫框架

一个通用的 Python 爬虫框架，包含 HTTP 请求、数据库持久化、任务日志、变更审计、通知告警等基础设施。豆瓣抓取仅作为业务示例，演示如何基于框架快速接入一个新站点。

## 目录结构

```
src/
├── core/                     # 配置与常量
│   ├── settings.py           # 环境配置（从 .env 读取）
│   └── constants.py          # 常量（MovieType、CrawlTaskStatus 等）
├── sdk/
│   ├── common/               # 通用基础设施（可跨项目复用）
│   │   ├── http.py           # HttpClient + RequestsHttpClient（线程安全）
│   │   ├── http_curl.py      # CurlCffiHttpClient（TLS 指纹伪装）
│   │   ├── config.py         # HttpClientConfig + build_proxies
│   │   ├── exceptions.py     # 异常体系
│   │   ├── circuit_breaker.py# 熔断器
│   │   ├── user_agents.py    # User-Agent 轮换池
│   │   └── notification.py   # 企业微信通知 + notify_on_error
│   └── crawlers/             # 业务 SDK（豆瓣示例，其他站点照此实现）
├── db/                       # 数据库层（通用）
│   ├── base.py               # SQLAlchemy 声明式基类
│   ├── session.py            # BaseDb：session、smart_update、变更日志、死锁重试
│   ├── models/               # ORM 模型
│   └── repositories/         # 数据访问封装
├── services/                 # 业务处理（抓取流程编排）
└── utils/
    └── logger.py             # 日志
```

## 核心模块

### 1. HTTP 客户端（`sdk/common`）

统一的请求入口，两种实现：

- `RequestsHttpClient`：基于 requests，线程安全（`threading.local` 每线程一个 session）
- `CurlCffiHttpClient`：基于 curl_cffi，`impersonate` 伪装浏览器 TLS 指纹，用于绕过反爬

内置能力：

- **重试 + 指数退避**，读取 `Retry-After` 响应头
- **熔断器**（`CircuitBreaker`）：连续失败达到阈值自动暂停
- **代理**（`build_proxies`）：`IS_PROXY=true` 时走代理隧道，支持用户名密码 / 白名单两种方式
- **UA 轮换**：每次建 session 从池中随机选 User-Agent
- **换 IP**（`no_keep_alive=True`）：每次请求新建连接，配合代理隧道切换出口 IP

### 2. 数据库层（`db`）

`BaseDb` 单例（每进程一个 engine + 连接池），提供：

- `session_scope()`：事务性 session 上下文
- `smart_update()` / `smart_update_batch()`：智能 upsert —— 存在则对比字段变更（有变更才更新），不存在则插入，无变更跳过
- `record_change_log()`：变更审计，写入 `data_change_log` 表（记录表名、主键、变更前后 JSON、时间）
- `retry_on_deadlock()`：MySQL 死锁（1213）/ 锁等待（1205）/ 唯一键冲突（1062）自动重试

内置两张通用表（迁移 `0001`、`0002`，其他项目可直接复用）：

- `data_change_log`：数据变更日志
- `crawl_task_log`：任务执行日志（开始/结束时间、耗时、状态、成功/失败条数）

### 3. 通知（`sdk/common/notification`）

企业微信机器人通知 + `notify_on_error` 装饰器（异常捕获后告警）。

### 4. 配置（`core/settings`）

环境变量分字段配置，`session.py` 中拼接连接串。支持：运行环境（ENV）、企业微信、数据库、代理。

## 核心设计

### 智能更新（upsert）

```python
with db.session_scope() as session:
    # 按 douban_id 去重：不存在插入，存在对比字段，有变更更新，无变更跳过
    db.smart_update(session, Movie, data, pk_field="douban_id", ignore_fields={"views"})
```

### 变更审计

字段变更自动写入 `data_change_log`（与业务 update 同一事务），`old_data`/`new_data` 以 JSON 保存变更前后的字段值。数据通过 MySQL EVENT 每天清理 15 天前的记录。

### 任务日志

`@log_task("任务名")` 装饰器自动记录每次运行的起止时间、耗时、状态、条数，写入 `crawl_task_log`。

### 依赖注入

业务 SDK 不反向依赖 client，而是由 client（门面）把 config / http / logger 注入各 SDK，避免循环导入。

## 快速开始

### 1. 配置

复制 `.env.example` 为 `.env`，填写：

```ini
ENV=DEV                      # DEV（开发，手动迁移）/ PRO（生产，启动自动迁移）
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=douban
DB_CHARSET=utf8mb4
# 代理（可选）
IS_PROXY=false
PROXY_HOST=
```

### 2. 安装依赖

```bash
uv sync          # 生产依赖
uv sync --dev    # 含 pytest
```

### 3. 数据库迁移

```bash
uv run alembic upgrade head                        # 建表
uv run alembic revision --autogenerate -m "xxx"    # 模型变更后生成新迁移
```

### 4. 运行

```bash
uv run python -m scripts.run_recent_hot_movies
```

生产环境用 Docker + pm2：

```bash
docker compose build
docker compose up -d
```

### 5. 测试

```bash
uv run pytest
```

## 迁移到其他项目

框架通用部分与豆瓣业务解耦，可整体复用：

- **通用**：`sdk/common/`、`db/`（base、session、data_change_log、crawl_task_log）、`utils/`、`core/`
- **业务示例**：`sdk/crawlers/`、`services/`、`db/models/movies.py`、`scripts/`

数据库迁移中，`0001`（data_change_log）、`0002`（crawl_task_log）是通用表的**必须迁移**，`0003`（movies）是业务示例。其他项目只需拷贝 `0001`、`0002`，即可自动建出两张通用表。
