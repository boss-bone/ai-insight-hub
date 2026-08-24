# AI 洞察站（AI Insight Hub）— 完整交接文档

> **交接日期**：2026-08-24
> **交接目标**：让另一台电脑完整继承本项目当前状态，并能继续执行（Step 5 测试调优 / Step 6 CI/CD 部署）
> **一句话交接**：把 `ai-insight-hub/` 整个目录拷到新机器 → 装依赖 → 配 `.env` → 启动 uvicorn 即可。数据库 `data/insight.db`（含 357 条已入库资讯）可选迁移；不迁移则从空库开始，定时任务自动重建。

---

## 1. 项目是什么

**AI 资讯聚合平台**，面向产品经理（PM）：每 12 小时自动采集全球 AI 资讯 → 关键词过滤 → 去重聚合 → DeepSeek 生成**中文深度解读**（标题/摘要/正文/概念解释/逻辑图/可信度标注）→ 列表/详情展示 → MiniMax 驱动 Agent 通俗问答。

| 项 | 值 |
|---|---|
| 定位 | AI 资讯聚合 + 深度解读 + Agent 问答（免登录浏览） |
| 技术栈 | Python 3.13 + FastAPI + SQLite(SQLAlchemy) + APScheduler + feedparser + httpx + openai SDK + pypdf + 原生 HTML/JS |
| 部署形态 | 单体单进程：后端 + 静态前端 + 数据库 |
| 模型分工 | **DeepSeek**（`deepseek-chat`）= 批量整合/翻译/概念；**MiniMax**（`MiniMax-M2.5`，中国平台端点）= Agent 问答 |
| 当前进度 | Step 1 PRD ✅ → Step 2 原型 ✅ → Step 3 技术设计 ✅ → Step 4 本地 Demo ✅（已跑真实数据）→ **Step 5 测试调优 ⏳ → Step 6 CI/CD 部署 ⏳** |

---

## 2. 迁移清单（要拷哪些东西）

源目录：`/Users/didi/WorkBuddy/2026-08-14-15-58-11/`（其中 `ai-insight-hub/` 是代码主目录）

### 2.1 必须拷贝（代码 + 配置）

```
ai-insight-hub/
├── app/                      # 全部后端源码（models/services/api/ai/scheduler/main）
├── scripts/                  # seed_demo_data.py（演示数据）、verify_deepseek.py（链路验证）
├── tests/                    # 30 个测试用例
├── config.json               # ★ 核心配置：信息源/调度/采集/去重/模型
├── requirements.txt          # 依赖清单（固定版本）
├── .env.example              # 环境变量模板
├── .gitignore
└── HANDOVER.md               # 本文档
```

另：项目根目录的文档（可一并拷走供参考）：
```
docs/PRD-AI-Insight-Hub.md          # 需求文档 v1.1
docs/Tech-Design-AI-Insight-Hub.md  # 技术设计文档
prototype/prototype.html            # 高保真原型 v2
```

### 2.2 可选拷贝（按需）

| 文件 | 说明 | 建议 |
|---|---|---|
| `ai-insight-hub/.env` | 含 **DeepSeek / MiniMax API Key**（机密！） | **建议拷贝**（省去重填 Key）；若走安全通道请用明文传输，勿提交 git |
| `ai-insight-hub/data/insight.db` | 已入库的 357 条资讯 + 任务日志 | 建议拷贝（保留数据资产）；不拷则从空库开始，22:00 定时任务自动重建 |
| `.workbuddy/memory/*.md` | 项目历史工作记忆（踩坑记录） | 建议拷贝（延续上下文），已浓缩进本文档第 11 节 |

### 2.3 不要拷贝（可随时重建）

```
.venv/          # 虚拟环境（新机器重建）
__pycache__/    # 缓存
.pytest_cache/  # 缓存
```

---

## 3. 新机器环境搭建（分步）

### Step A：安装 Python
需要 **Python 3.11+**（当前开发机为 3.13.12）。macOS 推荐 `brew install python@3.13`，Linux 用 apt/yum。

### Step B：拷贝项目
将 `ai-insight-hub/` 目录拷到目标路径（如 `~/ai-insight-hub/`）。

### Step C：创建虚拟环境并安装依赖

```bash
cd ai-insight-hub
python3 -m venv .venv
# ★ 必须用腾讯云镜像（默认 PyPI 源在本环境超时，已验证必坑）
./.venv/bin/pip install -r requirements.txt -i https://mirrors.cloud.tencent.com/pypi/simple
```

### Step D：配置 .env

```bash
cp .env.example .env
# 编辑 .env，填入真实 Key
```

`.env` 字段说明（Key 可从旧 `.env` 直接复制，或到平台重新申请）：

| 变量 | 值 | 说明 |
|---|---|---|
| `DEEPSEEK_API_KEY` | `sk-...` | **必填**。批量整合/翻译/概念用。DeepSeek 开放平台申请 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | V4-Flash 兼容映射（默认即可） |
| `MINIMAX_API_KEY` | `sk-api-...` | Agent 问答用。**中国平台** platform.minimaxi.com 申请 |
| `MINIMAX_MODEL` | `MiniMax-M2.5` | 默认即可 |
| `MINIMAX_BASE_URL` | `https://api.minimaxi.com/v1` | **中国平台端点**（默认）；国际版 Key 才改为 `https://api.minimax.io/v1` |
| `DATABASE_URL` | 留空 | 留空用默认 `sqlite:///<项目>/data/insight.db`（推荐） |
| `SCHEDULE_ENABLED` | `true` | 定时采集开关 |
| `APP_ENV` | `development` | 生产部署时改 `production` |

> ⚠️ **Key 格式注意**：MiniMax 中国平台 Key 前缀 `sk-api` 必须配 `api.minimaxi.com` 端点；用错端点报 401。MiniMax M2.5 返回含 `<think>` 推理块，代码已自动去除，无需处理。

### Step E：（可选）迁移数据库

```bash
# 方式一：直接拷贝旧库（保留 357 条数据 + 任务日志）
cp <旧机>/ai-insight-hub/data/insight.db data/

# 方式二：不迁库，从空库开始（下次定时采集自动重建）
# 或灌演示数据（仅 5 条精选，方便快速看效果）：
./.venv/bin/python scripts/seed_demo_data.py
```

### Step F：启动服务

```bash
./.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
# 浏览器打开 http://127.0.0.1:8000
```

> ⚠️ **服务保活**：本地开发环境用 nohup/后台方式启动会在会话结束后被回收（本项目已多次踩坑）。**正式运行建议直接进入 Step 6 部署到云平台**（如 GitHub Actions + 云主机/容器），用 systemd / supervisor 保活。

### Step G：验证清单（全部通过即交接成功）

```bash
# 1. 健康检查
curl http://127.0.0.1:8000/api/health          # → {"status":"ok",...}

# 2. 测试全绿
./.venv/bin/python -m pytest tests/ -q          # → 30 passed

# 3. 列表接口返回资讯 + 来源链接
curl "http://127.0.0.1:8000/api/news?page_size=5"

# 4. 手动触发一次更新（验证 AI 链路 + 真实 Key 生效；避开高峰时段）
curl -X POST http://127.0.0.1:8000/api/update/trigger
# 轮询任务状态：curl http://127.0.0.1:8000/api/update/latest

# 5. Agent 问答（验证 MiniMax）
curl -X POST http://127.0.0.1:8000/api/agent/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"什么是具身智能？"}'
```

---

## 4. 配置详解（config.json）

> V1 设计为**配置文件管理**（无管理后台）。改配置后重启服务生效。

### 4.1 schedule（定时调度）

```json
"schedule": { "enabled": true, "cron": "0 7,22 * * *" }
```
- 每天 **07:00 / 22:00**（北京时间）自动采集
- 这个时段是刻意选的：**避开 DeepSeek 高峰（北京 9-12 / 14-18 点，高峰价 = 空闲价 ×2），且不贴边界**（07:00 距早高峰 2h、22:00 距晚高峰 4h）
- 调度器时区为系统本地时区（开发机 Asia/Shanghai），与 DeepSeek 高峰时段严格对齐

### 4.2 sources（信息源，当前 27 个）

| 分类 | 源 | 说明 |
|---|---|---|
| official（6） | openai / google_ai / deepmind / huggingface / meta_ai / ms_research | 官方博客 RSS |
| media（9） | hn_ai / techcrunch / theverge / arstechnica / mitreview / venturebeat / marktechpost / simonwillison / tldr | 媒体 RSS，tldr 为每日 digest |
| paper（5） | arxiv_ai / arxiv_cl / arxiv_lg / arxiv_ro / arxiv_cv | arXiv 论文 RSS |
| chinese（3） | jiqizhixin / infoq_cn / 36kr | 中文源 |
| robotics（3） | robot_report / robotics_news / the_decoder | 机器人/具身智能 |
| report（1） | aie_report（**type: pdf**） | AIE 2026 Q1 报告，一次性 PDF |

**新增源流程**：在 `sources` 数组加一条 `{"id","name","type","url","category","enabled"}` → 重启 → 采集即生效。支持 `type: rss` 和 `type: pdf` 两种。

### 4.3 collection（采集）

```json
"since": "2026-08-01"        // 只保留该日期之后发布的条目（省 token）
"max_items_per_source": 30
"concurrency": 5
"ai_keywords": [...]          // AI 关键词过滤（标题/内容命中才入库）
```

### 4.4 dedup（去重）

```json
"title_similarity_threshold": 0.85,  // 标题相似度阈值
"use_semantic": false                // V1 纯文本相似度；V2 可开语义嵌入
```
> ⚠️ **已知问题**：当前阈值下跨源同事件聚合率≈0（329 条→326 组），导致 AI 调用量翻倍。**Step 5 调优重点**：调低阈值（如 0.75-0.8）或开语义去重。

### 4.5 model（模型）

```json
"batch_provider": "deepseek",   // 批量整合
"agent_provider": "minimax",    // Agent 问答
"daily_token_budget": 500000,   // 每日 token 预算
"per_task_token_limit": 150000  // 单任务上限
```

---

## 5. 架构与代码地图

### 5.1 目录结构

```
ai-insight-hub/
├── app/
│   ├── main.py                  # FastAPI 入口：init_db + 恢复僵尸任务 + 启动调度器
│   ├── config.py                # 配置加载（config.json + .env，Settings 单例）
│   ├── database.py              # SQLAlchemy engine/session/Base + init_db + 轻量迁移
│   ├── models.py                # ORM：News / Source / Concept / UpdateLog / RawItem
│   ├── scheduler.py             # APScheduler：解析 cron，07:00/22:00 触发
│   ├── api/
│   │   ├── news.py              # GET /api/news（列表/详情，含 source_links）
│   │   ├── agent.py             # POST /api/agent/ask（MiniMax 问答）
│   │   └── update.py            # POST /trigger、GET /latest、GET /{job_id}
│   ├── services/
│   │   ├── collector.py         # 采集：rss/pdf 分流、关键词过滤、时间窗过滤、写 RawItem
│   │   ├── deduper.py           # 去重：URL 精确 + 标题相似度分组
│   │   ├── summarizer.py        # AI 整合：调 DeepSeek 生成 overview JSON → 建 News+Concepts
│   │   └── update_job.py        # 更新流水线编排：采集→去重→整合→入库，进度/统计/日志
│   ├── ai/
│   │   ├── base.py              # ModelProvider 抽象 + ProviderRegistry + TASK_ROUTES
│   │   ├── providers/
│   │   │   ├── deepseek.py      # DeepSeek 批量（openai SDK，deepseek-chat）
│   │   │   ├── minimax.py       # MiniMax 问答（中国端点 + <think> 去除）
│   │   │   └── router.py        # 显式导入两个 Provider 触发注册
│   │   └── prompts/             # overview.md / title.md / concept.md / agent.md
│   │                            # （全部含"外文翻译为中文"指令）
│   └── static/index.html        # 单页前端（列表/详情/Agent 问答，原生 JS）
├── scripts/
│   ├── seed_demo_data.py        # 重建 5 条精选演示数据
│   └── verify_deepseek.py       # 小规模链路验证（4 源 → AI 整合 → 打印 → 清理）
├── tests/                       # 30 用例：conftest / api / collector / deduper / pipeline / summarizer
├── config.json / .env / .env.example / requirements.txt
```

### 5.2 数据流

```
定时触发(07:00/22:00) 或 手动 POST /api/update/trigger
  └→ collector.collect()          27 源并发抓取（rss 用 feedparser / pdf 用 pypdf）
       └→ AI 关键词过滤 + since 时间窗过滤 → 写 RawItem
  └→ deduper.group_items()        URL 精确去重 + 标题相似度(≥0.85) 聚类
  └→ summarizer.summarize_group() 每组调 1 次 DeepSeek → overview JSON
       ├→ create_news_from_overview()  建 News（标题/摘要/正文/概念/逻辑图/可信度/来源链接）
       └→ 失败降级 create_news_fallback()（本地规则，英文原文不翻译）
  └→ 入库 SQLite → API（/api/news + source_links）→ 前端列表/详情
  └→ Agent 问答走 MiniMax（/api/agent/ask，TASK_ROUTES 路由）
```

### 5.3 数据库表（SQLite: `data/insight.db`）

| 表 | 关键字段 | 说明 |
|---|---|---|
| `news` | title / category / summary / body / diagram / confidence / **source_ids / source_names / source_urls**（JSON 对齐）/ multi_source / quality_score / published_at | 资讯主表。`source_urls` 为 8-17 新增（幂等迁移自动加列） |
| `concepts` | news_id / term / en / explanation / analogy / difficulty | 概念解释（详情页展示） |
| `update_log` | job_id / trigger / status / progress / stage / stats / duration | 更新任务日志 |
| `raw_items` | job_id / source_id / title / url(UNIQUE) / content | 原始抓取（调试用） |
| `sources` | id / name / type / url / category / enabled / last_fetch | 数据源状态 |

> `database.py` 的 `init_db()` 含**幂等轻量迁移**（PRAGMA 检查 + `ALTER TABLE ADD COLUMN`），旧库平滑升级不删数据。

---

## 6. API 清单

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/` | 前端首页（静态） |
| GET | `/api/news?page_size=&page=&category=&keyword=` | 资讯列表（含 `source_links:[{name,url}]`） |
| GET | `/api/news/{id}` | 资讯详情（标题/摘要/正文/概念/逻辑图/可信度/来源链接） |
| POST | `/api/agent/ask` `{"question":"..."}` | Agent 问答（MiniMax） |
| POST | `/api/update/trigger` | 手动触发一次采集+整合 |
| GET | `/api/update/latest` | 最近一次任务状态（★定义在 `/{job_id}` 之前，勿调换顺序） |
| GET | `/api/update/{job_id}` | 指定任务状态（status/progress/stage/stats） |

---

## 7. 运维手册

### 7.1 手动触发一次更新
```bash
curl -X POST http://127.0.0.1:8000/api/update/trigger
# 返回 job_id → 轮询进度：
curl http://127.0.0.1:8000/api/update/<job_id>
```
- 全程约 **14-16 分钟**（采集 ~1min + 整合 ~15min，4 并发）
- **务必避开高峰时段**（北京 9-12 / 14-18），否则 DeepSeek 按高峰价（2 倍）

### 7.2 常用脚本
```bash
# 重建演示数据（5 条精选，清空现有库）
./.venv/bin/python scripts/seed_demo_data.py

# DeepSeek 链路小规模验证（4 源 → 前 4 组整合 → 自动清理）
./.venv/bin/python scripts/verify_deepseek.py
```

### 7.3 服务生命周期注意（重要）
- 本地 `nohup ... &` 启动会在会话结束后被环境回收 → 用工具的后台任务机制，或直接部署云平台用 systemd/supervisor 保活
- 进程被杀后遗留的 running/pending 任务会在下次启动时被 `_recover_stale_jobs()` 自动标记 failed，无需手动清理

### 7.4 pip 镜像（必坑）
```bash
./.venv/bin/pip install <pkg> -i https://mirrors.cloud.tencent.com/pypi/simple
# 默认 PyPI 源超时，必须走腾讯云镜像
```

---

## 8. 成本控制

### 8.1 DeepSeek 峰谷定价（2026-08-17 起生效，元/百万 tokens）
| 模型 | 时段 | 输入 | 输出 |
|---|---|---|---|
| V4-Flash（`deepseek-chat`） | 高峰 9-12 / 14-18 | 3.0 | 9.0 |
| V4-Flash | **空闲（其余时间）** | 1.5 | **4.5** |
| V4-Pro（`deepseek-reasoner`） | 高峰 / 空闲 | 9.0 / 4.5 | 27.0 / 13.5 |

### 8.2 当前消耗实况（首次全量采集实测）
- 326 组 × ~1.1K in / ~2K out ≈ **~3.5 元/次**（空闲价，因去重未合并略高于预估）
- 月度估算：每天 2 次增量 + Agent 问答 ≈ **~26 元/月**（修好去重可降一半）

### 8.3 省钱要点
1. 定时任务 **07:00 / 22:00**（空闲价），不要改回高峰附近
2. 手动触发避开 9-12 / 14-18 点
3. **Step 5 优先修去重**（成本 ×2 → ×1）

---

## 9. 当前状态快照（2026-08-24）

| 项 | 状态 |
|---|---|
| 数据库 | `data/insight.db`，**357 条资讯**（分类：论文前沿 156 / 行业动态 101 / 产品动态 59 / 机器人具身智能 17 / 模型发布 17 / 开源项目 7） |
| 信息源 | 27 个（25 RSS + 1 PDF 报告），8.1 时间窗过滤生效 |
| 测试 | **30 passed**（含新增 PDF 标题提取单测） |
| 更新任务 | 首次全量 8-18 19:55 手动（14min 完成）；其后 8-19 07:00 / 8-19 22:00 定时任务完成；**8-19 之后因本地会话回收暂停**（这正是 Step 6 要解决的） |
| 已确认功能 | 详情页/列表来源可点击跳转原文（source_links 全链路贯通）、外文自动翻译中文、PDF 报告源、Agent 问答 |

---

## 10. 已知问题 & 待办（Step 5 / Step 6 输入）

### 🔴 高优先级（Step 5 测试调优）
1. **去重聚合率≈0**：329 条 → 326 组，跨源同事件没合并，AI 调用量翻倍。→ 调低 `title_similarity_threshold`（0.85→0.75~0.8）或开启语义去重（V2）
2. **published_at 存的是采集时刻**，非原文发布时间（RSS 日期解析失败 fallback now()）。→ 影响按日期排序/展示，需修复日期解析

### 🟡 中优先级
3. **4 个源失败**：`marktechpost`、`robot_report` 403 反爬（需 UA 伪装或换源）；`huggingface`、`ms_research` 连接失败
4. **部分源过滤后 0 条**：`venturebeat`、`jiqizhixin`、`36kr` 等命中率低，需观察关键词覆盖

### 🟢 Step 6（CI/CD 部署上线）
5. GitHub Actions 自动化测试 + 部署到云平台（解决本地服务被回收问题）
6. 生产环境：`APP_ENV=production`、数据库备份策略、日志持久化

---

## 11. 项目历史与关键决策（记忆浓缩）

### 关键决策
- V1 模型：DeepSeek（批量）+ MiniMax M2.5（问答，中国平台端点 `api.minimaxi.com/v1`）
- 免登录浏览；V1 用 config.json 配置文件管理（不做管理后台）；V1 不做微信通知
- 信息源从 25 → 27（新增 tldr RSS + aie_report PDF）
- 4 份 Prompt（overview/title/concept/agent）全部加入"外文必须翻译为中文输出"

### 踩坑记录（可复用）
| 坑 | 修复 |
|---|---|
| pip 默认源超时 | 腾讯云镜像 `-i https://mirrors.cloud.tencent.com/pypi/simple` |
| Provider 未注册（缺 `__init__.py`） | `app/ai/providers/__init__.py` + router.py 显式导入触发注册 |
| MiniMax 401（端点用错） | 中国平台 Key 必须配 `api.minimaxi.com/v1` |
| MiniMax 返回 `<think>` 推理块 | `chat()` 正则去除 |
| httpx connect 超时不覆盖 DNS | `asyncio.wait_for` 总超时兜底 |
| raw_items.url UNIQUE 冲突 | 会话内维护 `seen_urls` 集合去重 |
| 僵尸任务（进程被杀残留 running） | lifespan 启动时 `_recover_stale_jobs()` 标记 failed |
| summarize_group 后 detached 对象 | 验证脚本从 DB 重新 `db.get()` 加载 |
| `/api/update/latest` 被 `/{job_id}` 吞掉 | 路由顺序：`/latest` 必须定义在 `/`{job_id}`` 之前 |
| nohup 后台进程被回收 | 用后台任务机制启动 / 部署云平台 systemd 保活 |
| `expire_on_commit` 导致 DetachedInstanceError | 跨 session 访问对象先重新查询 |

### 费用实测
- DeepSeek 首采（326 组）：~3.5 元（空闲价 19:55 触发）；月度估算 ~26 元
- MiniMax Agent 问答：Starter 套餐限频，轻量使用月均 ~4 元

---

## 12. 新机器验收检查单（交接完成标准）

- [ ] `pytest tests/ -q` → **30 passed**
- [ ] `GET /api/health` → 200 ok
- [ ] `GET /api/news?page_size=5` → 返回资讯且每条 `source_links` 带 URL（若迁库）
- [ ] 首页 `http://127.0.0.1:8000` 打开，列表/详情正常，来源可点击跳转
- [ ] 手动 `POST /api/update/trigger` 一次 → 任务 done（验证 DeepSeek Key + 全链路）
- [ ] `POST /api/agent/ask` → MiniMax 正常回答中文（验证 MiniMax Key）
- [ ] 日志显示调度器 `cron=0 7,22 * * *` 加载成功（下次触发 22:00）
- [ ] （若迁库）首页能看到旧数据 357 条

---

*交接完成。后续推进建议：先修 Step 5 的两个高优先级问题（去重 + published_at），再进入 Step 6 部署上线。有任何问题参照本文档 + `docs/Tech-Design-AI-Insight-Hub.md` + `.workbuddy/memory/` 历史记录。*
