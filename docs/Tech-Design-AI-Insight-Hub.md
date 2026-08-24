# AI 洞察站 — 技术架构文档 (Technical Design Document)

| 字段 | 内容 |
|------|------|
| 文档版本 | v1.0 |
| 创建日期 | 2026-08-14 |
| 关联 PRD | PRD-AI-Insight-Hub.md v1.1 |
| 技术栈 | Python FastAPI + SQLite + APScheduler + DeepSeek API |
| 部署目标 | CI/CD 自动化部署（GitHub Actions → 云平台）|

---

## 1. 技术选型

### 1.1 选型决策

| 组件 | 选择 | 理由 |
|------|------|------|
| 后端框架 | **FastAPI** (Python 3.11) | 异步高性能、自动 OpenAPI 文档、生态成熟 |
| 任务调度 | **APScheduler** | 支持 cron 表达式，频率可配置，进程内调度（V1 够用） |
| 数据库 | **SQLite** (V1) → PostgreSQL (生产) | SQLite 零部署成本；SQLAlchemy ORM 保证可迁移 |
| RSS 解析 | **feedparser** | 标准库级解析 RSS/Atom |
| HTTP 客户端 | **httpx** | 异步请求，支持超时/重试 |
| AI 调用 | **openai SDK**（DeepSeek 兼容端点）| DeepSeek API 与 OpenAI 协议兼容，SDK 成熟 |
| 前端 | **原生 HTML/CSS/JS**（单页，FastAPI 静态托管）| 零构建依赖，部署简单；原型可直接演进 |
| 去重 | **句子嵌入 + 余弦相似度**（模型：bge-small-zh，本地）| 免 API 成本；或用 DeepSeek 向量接口（可选） |

### 1.2 为什么这样选？

- **单体部署**：后端 + 静态前端 + 数据库打成一个包，一个进程跑起来，部署到任意 Python 平台
- **调度进程内**：V1 单实例部署，APScheduler 足够；若未来多实例需引入 Celery/Redis（V2）
- **前端原生 JS**：避免 Node 构建链，CI/CD 更简单，页面加载快

---

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         前端 (单页应用)                           │
│           列表页 / 详情页 / 概念面板 / Agent问答 / 更新弹窗        │
└──────────────────────────────┬──────────────────────────────────┘
                               │ REST API (JSON)
┌──────────────────────────────▼──────────────────────────────────┐
│                     FastAPI 应用层 (app/)                        │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌──────────────┐  │
│  │ 资讯API    │  │ 更新任务API │  │ 概念API    │  │ Agent问答API │  │
│  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └──────┬───────┘  │
└────────┼───────────────┼──────────────┼────────────────┼─────────┘
         │               │              │                │
┌────────▼───────────────▼──────────────▼────────────────▼─────────┐
│                    业务服务层 (services/)                         │
│  collector(采集)  deduper(去重)  summarizer(AI整合)              │
│  term_extractor(概念)  agent(问答)  notifier(通知,预留)          │
└───────┬──────────────────────────────────────────────┬───────────┘
        │                                              │
┌───────▼──────────┐                     ┌─────────────▼───────────┐
│ 数据层 (models/)  │                     │ 调度层 (scheduler/)      │
│  SQLite:          │                     │ APScheduler 定时任务     │
│  news / sources   │                     │ 手动触发任务 (Job Queue) │
│  update_log /     │                     │ 任务状态管理              │
│  concepts         │                     │                         │
└───────────────────┘                     └─────────────────────────┘
        ▲                                              ▲
        │ 读取配置                                    │ 调用
┌───────┴──────────────────┐            ┌─────────────┴───────────┐
│ 配置层 (config.json)      │            │ 外部依赖                 │
│  - sources (20个)         │            │  - 20 信息源 RSS/API    │
│  - schedule (频率)        │            │  - DeepSeek API (Flash) │
│  - model (模型配置)       │            │  - (V2) 微信服务号       │
└──────────────────────────┘            └─────────────────────────┘
```

---

## 3. 模块设计

### 3.1 数据采集模块 (collector)

**职责**：从 20 个信息源定时/手动拉取原始数据

```python
# 数据源配置示例 (config.json)
{
  "sources": [
    {"id": "openai", "name": "OpenAI News", "type": "rss",
     "url": "https://openai.com/news/rss.xml", "category": "official", "enabled": true},
    {"id": "jiqizhixin", "name": "机器之心", "type": "rss",
     "url": "https://www.jiqizhixin.com/rss", "category": "chinese", "enabled": true},
    {"id": "arxiv_ro", "name": "arXiv cs.RO", "type": "rss",
     "url": "https://rss.arxiv.org/rss/cs.RO", "category": "paper", "enabled": true},
    {"id": "robot_report", "name": "The Robot Report", "type": "rss",
     "url": "https://www.therobotreport.com/feed/", "category": "robotics", "enabled": true}
  ],
  "schedule": {"cron": "0 8,20 * * *"},   # 每 12h，可配置
  "fetch_timeout": 20,
  "max_items_per_source": 30
}
```

**采集流程**：

```
fetch_all(sources)
  └─ for each source (并发, 限流):
       ├─ RSS 源: feedparser.parse(url) → entries
       └─ 失败: 重试 2 次 (退避 1s/4s) → 标记 degraded
  └─ 归一化为 Candidate:
       {title, url, source_id, source_name, published_at, raw_content, summary}
  └─ 关键词预过滤 (AI/LLM/Agent/Robot/模型/大模型/机器人...)
  └─ 保存 raw 到 news 表 (status=raw)
```

### 3.2 数据处理模块 (deduper + summarizer)

**去重 (deduper)**：

```
输入: raw candidates
1. URL 去重: 相同 url 直接合并
2. 标题相似度: Jaccard/编辑距离 > 0.85 → 候选重复组
3. 语义去重 (可选): 本地 bge-small-zh 嵌入, 余弦相似度 > 0.88 → 合并
4. 多源合并: 同一事件多源 → 生成 super_group (标记 multi_source)
输出: 去重后的 groups, 每组含 1..N 个原始来源
```

**AI 整合 (summarizer)** —— 调用 DeepSeek Flash：

```
for each group:
  1. 拼接多源内容 (截断至模型上下文预算)
  2. 调用【详情页概述 Prompt v2.0】→ 生成结构化正文 (JSON)
  3. 调用【标题生成 Prompt】→ 生成整合标题 (≤ 40字, 吸引但真实)
  4. 调用【概念提取 Prompt】→ 提取术语列表
  5. 质量校验: 长度/结构/关键词命中 → 低于阈值标记 needs_review
  6. 入库 (status=published)
```

### 3.3 更新任务模块 (job queue)

**手动触发 + 定时触发的统一任务管理**：

```
┌─────────────────────────────────────────────┐
│ UpdateJob                                   │
│  job_id: str (TASK-xxxxxxxx)                │
│  trigger: scheduled | manual                │
│  status: pending → running → done | failed  │
│  progress: 0-100                            │
│  stage: 连接源 → 采集 → AI整合 → 入库        │
│  stats: {sources_ok, sources_fail,          │
│          raw_count, dedup_count,            │
│          published_count, new_count}        │
│  started_at, finished_at, duration          │
└─────────────────────────────────────────────┘
        │ 存在内存 + update_log 表
        ▼
API: POST /api/update/trigger   → 创建任务
     GET  /api/update/{job_id}  → 轮询状态 (前端每 1s)
     GET  /api/update/latest    → 最近一次任务
```

**关键接口设计**：

| 接口 | 方法 | 说明 | 响应 |
|------|------|------|------|
| `POST /api/update/trigger` | 手动触发更新 | 若已有 running 任务则拒绝 | `{job_id}` |
| `GET /api/update/{job_id}` | 轮询任务状态 | 前端进度条轮询 | `{status, progress, stage, stats}` |
| `GET /api/update/latest` | 最近任务 | 页面加载时恢复状态 | `{job}` |
| `GET /api/update/logs` | 历史更新记录 | 展示最近 N 次更新 | `[jobs]` |

### 3.4 前端模块

单页应用（SPA），页面结构：

```
/ (GET)          → index.html (列表页)
/api/news        → 资讯列表 (分页/筛选/搜索)
/api/news/{id}   → 资讯详情 (正文+来源+概念)
/api/news/{id}/concepts → 概念列表
/api/concepts/{id}      → 概念详情
/api/agent/chat  → Agent 问答 (POST)
/api/update/trigger  → 手动更新
/api/update/{job_id}  → 任务状态
/api/config           → 信息源/更新时间 (只读)
```

**前端状态管理**：
- 列表页：筛选条件 + 分页游标
- 更新弹窗：每 1s 轮询 `/api/update/{job_id}`
- Agent 问答：会话上下文存前端内存（V1）

---

## 4. 数据库设计

### 4.1 表结构 (SQLite, SQLAlchemy ORM)

```sql
-- 资讯主表
CREATE TABLE news (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  title         TEXT NOT NULL,                -- AI 整合标题
  category      TEXT,                         -- 模型发布/论文/产品/开源/行业/机器人
  summary       TEXT,                         -- 2-3 行摘要
  body          TEXT,                         -- AI 整合正文 (Markdown/HTML)
  source_ids    TEXT,                         -- JSON: [source_id,...] 多源
  multi_source  BOOLEAN DEFAULT 0,            -- 是否多源整合
  hot           BOOLEAN DEFAULT 0,            -- 热度标记
  published_at  DATETIME,                     -- 入库时间
  updated_at    DATETIME,
  status        TEXT DEFAULT 'published',     -- raw/published/needs_review
  quality_score REAL DEFAULT 0,               -- AI 质量分
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_news_published ON news(published_at DESC);
CREATE INDEX idx_news_category ON news(category);

-- 数据源表
CREATE TABLE sources (
  id         TEXT PRIMARY KEY,                -- 'openai', 'arxiv_ro'...
  name       TEXT NOT NULL,
  type       TEXT DEFAULT 'rss',              -- rss/api/scrape
  url        TEXT,
  category   TEXT,                            -- official/media/paper/chinese/robotics
  enabled    BOOLEAN DEFAULT 1,
  last_fetch DATETIME,                        -- 最近采集时间
  fetch_ok   BOOLEAN DEFAULT 1,               -- 采集健康状态
  fail_count INTEGER DEFAULT 0
);

-- 概念解释表
CREATE TABLE concepts (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  news_id   INTEGER NOT NULL,                 -- 关联资讯
  term      TEXT NOT NULL,                    -- 术语名
  en        TEXT,                             -- 英文缩写
  explanation TEXT,                           -- 通俗解释
  analogy   TEXT,                             -- 类比说明
  difficulty TEXT DEFAULT 'medium',           -- easy/medium/hard
  FOREIGN KEY (news_id) REFERENCES news(id)
);

-- 更新日志表
CREATE TABLE update_log (
  job_id       TEXT PRIMARY KEY,              -- TASK-xxxxxxxx
  trigger      TEXT DEFAULT 'scheduled',      -- scheduled/manual
  status       TEXT,                          -- pending/running/done/failed
  progress     INTEGER DEFAULT 0,
  stage        TEXT,
  stats        TEXT,                          -- JSON 统计
  started_at   DATETIME,
  finished_at  DATETIME,
  duration_sec INTEGER
);

-- 原始抓取记录 (可选, 供调试)
CREATE TABLE raw_items (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id    TEXT,
  source_id TEXT,
  title     TEXT,
  url       TEXT UNIQUE,
  content   TEXT,
  fetched_at DATETIME
);
```

### 4.2 数据流时序

```
[定时 08:00/20:00] ──┐
[用户点 立即更新]  ──┼──▶ 创建 UpdateJob (running, stage=connect)
                     │
                     ├─▶ stage=collect: 并发抓 20 源 (进度 15%→50%)
                     ├─▶ stage=dedup: 去重整合 (进度 50%→88%)
                     ├─▶ stage=ai: DeepSeek 生成 (进度 88%→98%)
                     └─▶ stage=done: 入库完成 (100%)
                          ├─▶ 更新 news 表 + concepts 表
                          ├─▶ 更新 sources.last_fetch
                          └─▶ (V2) 触发微信通知
```

---

## 5. AI 模型接入设计

### 5.1 模型分工（V1 确认版：DeepSeek Flash + MiniMax M2.5）

| 任务 | V1 模型 | 理由 |
|------|---------|------|
| 批量整合/摘要/概念提取 | **DeepSeek Flash** | 量大按 token 计费划算，中文理解强 |
| **Agent 问答（交互）** | **MiniMax M2.5** 🆕 | 对话/推理质量高，Coding Plan Starter 配额够交互用 |
| 标题生成 | DeepSeek Flash | 量大 |
| (V2) 深度分析 | Kimi K3 | 128K 长上下文，预留 |

### 5.2 MiniMax 接入（TokenPlan Starter / Coding Plan）

**调研结论（2026-08-14）**：
- MiniMax Coding Plan **Starter 套餐**（首月 ¥9.9 / $10 月）提供 MiniMax M2 / M2.5 模型
- API **OpenAI 协议兼容**：`https://api.minimax.io/v1`，复用 openai SDK
- 模型名 `MiniMax-M2.5`（**不支持 /models 查询，需配置硬编码**）
- **专用 API Key**（订阅后自动生成，与标准 API Key 分开）
- ⚠️ 配额：Starter 每 5 小时 100 prompts（≈1500 请求）→ **不适合批量处理，适合 Agent 交互**

```python
# ai/providers/minimax.py
from openai import AsyncOpenAI
import os

client = AsyncOpenAI(
    api_key=os.environ["MINIMAX_API_KEY"],   # Coding Plan 专用 Key
    base_url="https://api.minimax.io/v1"     # OpenAI 兼容端点
)

MODEL = os.environ.get("MINIMAX_MODEL", "MiniMax-M2.5")  # 硬编码, 无 /models 接口

async def chat(messages, temperature=0.6, max_tokens=2000):
    resp = await client.chat.completions.create(
        model=MODEL, messages=messages,
        temperature=temperature, max_tokens=max_tokens)
    return resp.choices[0].message.content
```

### 5.3 DeepSeek 适配器 (V1)

```python
# ai/providers/deepseek.py — OpenAI 协议兼容
import os
from openai import AsyncOpenAI

client = AsyncOpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com/v1"
)

MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")  # Flash 档

async def chat(messages, temperature=0.6, max_tokens=2000, json_mode=False):
    resp = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"} if json_mode else None
    )
    return resp.choices[0].message.content
```

### 5.4 模型抽象层 (V2 预留)

```python
# ai/base.py — 模型 Provider 抽象接口
class ModelProvider(ABC):
    @abstractmethod
    async def chat(self, messages, **kwargs) -> str: ...
    @abstractmethod
    async def complete_with_retry(self, messages, **kwargs) -> str: ...

# 路由策略 (V2): 按任务类型路由
TASK_ROUTES = {
    "summarize":  {"primary": "deepseek-flash", "fallback": "minimax-m2.5"},
    "dedup":      {"primary": "deepseek-flash", "fallback": "deepseek-pro"},
    "concept":    {"primary": "deepseek-flash", "fallback": "deepseek-pro"},
    "agent_chat": {"primary": "minimax-m2.5",   "fallback": "deepseek-flash"},
}
```

> V1 注册 `deepseek-flash` + `minimax-m2.5` 两个 provider。Kimi K3 / DeepSeek Pro 通过新增 provider 文件即可接入（无需改业务代码）。

### 5.5 错误处理与降级

```
chat() 调用失败 → 重试 2 次 (1s/4s 退避)
  ├─ 仍失败 → 按 TASK_ROUTES 降级到 fallback provider
  ├─ 全部失败 → 记入 ai_call_log (模型/耗时/token/错误)
  └─ 该条 news 标记 status=needs_review (保留 raw 内容, 不丢数据)
全流程失败 → UpdateJob.status=failed + 通知管理员(日志)
```

### 5.6 成本控制

```
config.json:
  "model": {
    "daily_token_budget": 500000,   # 每日 token 上限
    "per_task_token_limit": 150000, # 单任务上限
    "minimax_quota_hint": "Starter 每5h 100 prompts, 仅 Agent 交互用"
  }
超预算 → 自动降级: 摘要截断 / 跳过概念提取 / 延后到下一轮
```

---

## 6. Prompt 工程方案

### 6.1 详情页概述 Prompt v2.0（核心）

> 已随原型展示，此处记录正式版本。设计要点：
> - **6 段结构**：背景概述 → 核心要点 → 展开讲解 → 逻辑图步骤 → 影响分析 → 风险与局限
> - **展开讲解**：选 1-2 个核心概念做"大白话 → 技术原理 → 类比"三层递进，这是 v2 的深化点
> - **逻辑图输出**：要求模型输出结构化步骤（JSON），前端渲染流程图
> - **可信度标注**：多源确认 vs 单源报道 明确区分，防止 AI 幻觉
> - **JSON 输出**：正文 + 图步骤分离，前端分别渲染

```json
{
  "title": "整合标题(≤40字)",
  "body_sections": [
    {"type": "overview", "content": "背景概述..."},
    {"type": "key_points", "points": ["要点1", "要点2"]},
    {"type": "deep_dive", "concept": "核心概念", "content": "展开讲解..."},
    {"type": "impact", "audience": "...", "pm": "...", "industry": "..."},
    {"type": "risks", "items": ["风险1"]}
  ],
  "diagram": {
    "title": "逻辑图标题",
    "steps": [["节点名", "节点说明"], ["节点名", "节点说明"]]
  },
  "terms": [
    {"term": "SOTA", "en": "State-of-the-Art", "explanation": "...", "analogy": "...", "difficulty": "easy"}
  ],
  "confidence": {"multi_source": true, "notes": "..."}
}
```

### 6.2 概念解释 Prompt

```
你是 AI 科普专家。阅读资讯正文，识别 3-8 个专业术语（模型名/架构/算法），
按重要度排序生成通俗解释。要求：
- 每个解释 ≤ 100 字，产品经理能看懂
- 必带类比（用生活场景比喻）
- 难度分级 easy/medium/hard
- 输出 JSON 数组
```

### 6.3 Agent 问答 Prompt

```
你是一位 AI 领域产品顾问，正在帮产品经理解读一篇资讯。
角色要求：
- 通俗易懂，术语附带解释
- 结合产品视角分析影响
- 超出文章范围时诚实告知
- 回答末尾推荐 1-2 个追问方向
上下文: {title} + {body}
```

### 6.4 Prompt 管理

- 所有 Prompt 集中存放在 `app/prompts/*.md`，支持热更新（V2 可在管理后台编辑）
- 每次调用记录输入输出（prompt_log 表），便于评测与迭代

---

## 7. API 详细设计

### 7.1 资讯列表 `GET /api/news`

```
Query: page=1&page_size=20&category=&source=&q=&sort=latest|hot
Response:
{
  "items": [{
    "id": 1, "title": "...", "category": "模型发布",
    "summary": "...", "multi_source": true,
    "sources": [{"name": "机器之心", "flag": "#059669"}],
    "hot": true, "published_at": "2026-08-14 07:45"
  }],
  "total": 52, "page": 1, "page_size": 20
}
```

### 7.2 资讯详情 `GET /api/news/{id}`

```
Response: {
  "id": 1, "title": "...", "body": "HTML 正文",
  "diagram": {"title": "...", "steps": [...]},
  "sources": [...], "multi_source": true, "category": "...",
  "concepts": [{"id": 1, "term": "SOTA", "explanation": "...", "analogy": "..."}]
}
```

### 7.3 Agent 问答 `POST /api/agent/chat`

```
Request:  {"news_id": 1, "messages": [{"role": "user", "content": "..."}]}
Response: {"reply": "...", "suggestions": ["追问1", "追问2"]}
```

### 7.4 手动更新 `POST /api/update/trigger`

```
Request:  {}  (或 {"force": true})
Response: {"job_id": "TASK-xxxxxxxx"}
Error:    409 Conflict — 已有任务运行中
```

---

## 8. 前端页面清单（对应原型）

| 页面/组件 | 路由 | 对应原型 |
|-----------|------|----------|
| 列表页 | `/` | 卡片流+筛选+搜索+信息源状态 |
| 详情页 | `/news/{id}` | 正文+逻辑图+来源 |
| 概念面板 | 详情页侧栏 | 术语解释卡片 |
| Agent 问答 | 详情页侧栏 | 对话窗口 |
| 更新弹窗 | 全局组件 | 4 阶段进度任务 |
| 更新横幅 | 全局组件 | 顶部进度条 |

---

## 9. 目录结构

```
ai-insight-hub/
├── config.json              # 数据源/调度/模型配置
├── .env.example             # DEEPSEEK_API_KEY 等
├── requirements.txt
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置加载
│   ├── models.py            # SQLAlchemy 模型
│   ├── database.py          # DB 连接
│   ├── api/
│   │   ├── news.py          # 资讯 API
│   │   ├── agent.py         # 问答 API
│   │   └── update.py        # 更新任务 API
│   ├── services/
│   │   ├── collector.py     # 采集
│   │   ├── deduper.py       # 去重
│   │   ├── summarizer.py    # AI 整合
│   │   ├── concepts.py      # 概念提取
│   │   └── notifier.py      # 通知 (V2 预留)
│   ├── ai/
│   │   ├── base.py          # Provider 抽象
│   │   ├── providers/
│   │   │   ├── deepseek.py  # V1 批量
│   │   │   ├── minimax.py   # V1 Agent 问答 (Coding Plan)
│   │   │   ├── kimi.py      # V2
│   │   │   └── router.py    # 路由 (V2)
│   │   └── prompts/
│   │       ├── overview.md      # 详情概述 Prompt v2.0
│   │       ├── title.md
│   │       ├── concept.md
│   │       └── agent.md
│   ├── scheduler.py         # APScheduler
│   └── static/              # 前端 (index.html + js/css)
├── tests/                   # 测试用例
├── scripts/
│   ├── seed_demo_data.py    # 演示数据
│   └── manual_crawl.py      # CLI 手动采集
├── .github/workflows/
│   └── deploy.yml           # CI/CD
└── README.md
```

---

## 10. 测试策略

| 层级 | 工具 | 覆盖 |
|------|------|------|
| 单元测试 | pytest | 去重算法、Prompt 解析、API 参数校验 |
| 接口测试 | pytest + httpx | 全部 REST API |
| 集成测试 | pytest | 采集→去重→AI→入库 全链路 (mock AI) |
| 前端测试 | 手工 + Playwright (可选) | 列表/详情/更新弹窗交互 |
| E2E | Playwright | 手动更新全流程 |

---

## 11. 部署方案

### 11.1 CI/CD 流水线 (GitHub Actions)

```
push to main
  └─ 1. Test: pytest + lint (flake8)
  └─ 2. Build: 打包依赖 (pip install -r requirements.txt)
  └─ 3. Deploy: 部署到云平台 (CloudStudio / 免费 PaaS)
       ├─ 设置环境变量 DEEPSEEK_API_KEY
       ├─ 启动 uvicorn app.main:app
       └─ 健康检查 /api/health
```

### 11.2 运行命令

```bash
# 本地开发
pip install -r requirements.txt
cp .env.example .env        # 填入 DEEPSEEK_API_KEY
python scripts/seed_demo_data.py   # 可选: 灌入演示数据
uvicorn app.main:app --reload --port 8000

# 生产
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 11.3 环境变量

| 变量 | 说明 |
|------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key（必填，批量处理） |
| `DEEPSEEK_MODEL` | 默认 `deepseek-chat`（Flash 档） |
| `MINIMAX_API_KEY` | MiniMax Coding Plan 专用 Key（Agent 问答用） |
| `MINIMAX_MODEL` | 默认 `MiniMax-M2.5`（不支持 /models 查询） |
| `DATABASE_URL` | 默认 `sqlite:///data/insight.db` |
| `SCHEDULE_ENABLED` | 默认 `true`，调试时可关 |
| `WECHAT_*` | V2 微信通知预留 |

---

## 12. 安全与合规

- API Key 仅存 `.env`，**禁止**写入代码/提交 git（.gitignore 排除）
- 数据库仅存摘要与链接，不全文转载，规避版权风险
- 所有接口只读为主，无用户数据（免登录），攻击面小
- 更新任务接口加简单防滥用（同 IP 限频）
- 日志脱敏：不记录 API Key、不记录用户输入全文（Agent 问答除外，V2 加开关）

---

## 13. 里程碑对应（技术侧）

| PRD 里程碑 | 技术交付物 | 时间 |
|------------|-----------|------|
| M2: 技术方案 + Demo | 本文档 + 本地可运行 Demo | 第 2-3 周 |
| M3: 测试 + 调优 | pytest 测试 + 演示数据调优 | 第 4 周 |
| M4: 部署上线 | GitHub Actions + 在线链接 | 第 5 周 |
| M5: V2 | 多模型路由 + 微信通知 + 管理后台 | 第 6+ 周 |
