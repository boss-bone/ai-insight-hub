# AI 洞察站 · AI Insight Hub

> 面向产品经理的一站式 AI 资讯聚合平台：**自动采集 → 去重整合 → AI 解读 → Agent 问答**

AI Insight Hub 以"半天"为维度自动收集 27 个行业来源（Hacker News、TechCrunch、arXiv、量子位、机器人具身智能、PDF 研报等）的 AI 资讯，
由大模型去重整合为结构化解读（背景概述 → 核心要点 → 技术细节 → 影响分析），
自动标注专业术语的通俗解释，并支持基于站内资讯的 Agent 问答 —— 让非技术背景的 PM 也能快速看懂 AI 动态。

![Python](https://img.shields.io/badge/Python-3.10%2B-2f6bff) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688) ![License](https://img.shields.io/badge/License-MIT-green)

## ✨ 功能特性

- **多源采集**：内置 27 个数据源（官方博客、媒体 RSS、论文 arXiv、中文科技媒体、机器人具身智能、PDF 研报），支持 RSS / PDF 双模式，可配置启用
- **智能去重整合**：URL 精确去重 + 标题归一化 `difflib.SequenceMatcher` 相似度聚类，阈值 > 0.85 的事件自动合并，标注所有原始来源（多源整合徽章）
- **AI 深度解读**：整合正文固定四段式结构（背景/要点/技术细节/影响分析），每个概念自动生成大白话解释 + 生活类比 + 难度标签（简单/中等/困难）
- **双模型分工**：DeepSeek 负责批量整合/翻译/概念提取；MiniMax 负责 Agent 问答（产品经理视角），未配置 Key 自动回退 Mock 引擎
- **Agent 问答**：基于站内最新 5 条资讯上下文，支持预设问题 + 自由提问，回答带产品视角分析
- **定时更新**：APScheduler 双时段（7:00 / 22:00，Asia/Shanghai），刻意避开 DeepSeek 高峰，更新进度实时横幅
- **免登录浏览**：打开即用，无账号体系
- **离线模拟模式**：未配置模型 API Key 也能完整跑通演示（Mock 引擎生成中文标题、摘要、四段式正文、概念解释）

## 🏗 技术架构

```
┌─────────────────────────────────────────────────────┐
│                   前端 原生 HTML/JS SPA              │
│  列表页(搜索/筛选/无限滚动) · 详情页 · 概念面板 · 问答 │
└────────────────────────┬────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────┐
│                FastAPI 后端 (Python)                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐ │
│  │ 采集器    │→│ 清洗/去重 │→│ AI 整合   │→│ SQLite  │ │
│  │ 27 数据源 │ │ >0.85 合并│ │ 双模型    │ │ 5 张表  │ │
│  └──────────┘ └──────────┘ └──────────┘ └─────────┘ │
│  ┌──────────────────────────────────────────────┐   │
│  │ 定时调度器 (APScheduler, cron 可配置)       │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
         │ DeepSeek (批量整合) / MiniMax (Agent 问答)
         ▼
    ProviderRegistry 自动路由 + Mock 降级
```

**目录结构**

```
ai-insight-hub/
├── app/
│   ├── main.py               # FastAPI 入口 + lifespan（init_db + 调度器）
│   ├── config.py             # Settings 单例（config.json + .env）
│   ├── database.py           # SQLAlchemy 2.0 + SQLite WAL + 轻量迁移
│   ├── models.py             # 5 张 ORM 表（News/Concept/Source/UpdateLog/RawItem）
│   ├── scheduler.py          # APScheduler 定时任务
│   ├── api/
│   │   ├── news.py           # /api/news /api/news/{id} /api/news/categories
│   │   ├── agent.py          # /api/agent/ask
│   │   └── update.py         # /api/update/trigger /api/update/{job_id} /api/update/latest
│   ├── ai/
│   │   ├── base.py           # ModelProvider 抽象 + ProviderRegistry
│   │   ├── prompts/          # 4 份系统 Prompt（overview/title/concept/agent）
│   │   └── providers/        # DeepSeek / MiniMax / Mock 三实现
│   ├── services/
│   │   ├── collector.py      # RSS + PDF 采集，线程池并发
│   │   ├── deduper.py        # URL + 标题相似度聚类
│   │   ├── summarizer.py     # LLM 整合（线程安全 offline）+ 主线程入库
│   │   └── update_job.py     # 完整流水线 + UpdateLog 进度追踪
│   └── static/
│       └── index.html        # 原生 HTML/JS 单页（列表/详情/Agent 模态框）
├── scripts/
│   ├── seed_demo_data.py     # 灌入 5 条中文演示数据
│   └── verify_deepseek.py    # 4 源快速验证 DeepSeek 整合效果
├── tests/                    # 39 个 pytest 用例（API/采集/去重/整合/流水线）
├── config.json               # 主配置（27 源 / 采集参数 / 去重阈值 / 模型路由）
├── .env.example              # 环境变量模板（API Key / 数据库 URL / 调度开关）
├── requirements.txt          # 固定版本依赖
└── data/                     # SQLite 数据库（gitignore）
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# Python 3.10+
pip install -r requirements.txt
```

### 2. 配置环境变量（可选，不配置则进入离线模拟模式）

```bash
# 复制模板
cp .env.example .env

# 编辑 .env
DEEPSEEK_API_KEY=sk-xxxx          # 批量整合（必填，真实模式）
MINIMAX_API_KEY=sk-api-xxxx       # Agent 问答（必填，真实模式）
# MINIMAX_BASE_URL=https://api.minimaxi.com/v1  # 中国端点（默认已配）
# DATABASE_URL=sqlite:///...       # 留空默认 data/insight.db
# SCHEDULE_ENABLED=true            # 启动时启用定时器
```

### 3. 启动服务

```bash
# 方式一：uvicorn（推荐）
uvicorn app.main:app --port 8000

# 方式二：Python 模块
python -m uvicorn app.main:app --port 8000
```

服务启动后：
- 前端：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

### 4. 灌入演示数据（可选）

```bash
python scripts/seed_demo_data.py
```

### 5. 手动触发采集

```bash
curl -X POST http://localhost:8000/api/update/trigger
```

## ⚙️ 配置说明

所有配置集中在 `config.json`：

| 配置项 | 说明 | 默认 |
|---|---|---|
| `schedule.cron` | 定时采集 cron 表达式 | `0 7,22 * * *` |
| `sources[]` | 27 个数据源（`enabled` 开关、`type` rss/pdf） | - |
| `collection.since` | 只采集该日期之后的内容 | `2026-08-01` |
| `collection.max_items` | 每源最大采集条数 | 30 |
| `collection.concurrency` | 采集线程池并发数 | 5 |
| `dedup.threshold` | 去重相似度阈值 | 0.85 |
| `model.batch_provider` | 批量整合模型 | `deepseek` |
| `model.agent_provider` | Agent 问答模型 | `minimax` |

## 🔌 API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查（含模型配置状态） |
| GET | `/api/news/categories` | 分类计数 chips |
| GET | `/api/news?page=&page_size=&category=&keyword=` | 资讯列表（分页/筛选/搜索） |
| GET | `/api/news/{news_id}` | 资讯详情（含正文/概念/来源） |
| POST | `/api/agent/ask` | Agent 问答 `{question}` |
| POST | `/api/update/trigger` | 手动触发采集更新 |
| GET | `/api/update/latest` | 最新更新任务状态 |
| GET | `/api/update/{job_id}` | 指定更新任务详情 |

交互式文档：启动后访问 `http://localhost:8000/docs`。

## 🧪 测试

```bash
python -m pytest tests/ -v
```

覆盖：采集（RSS/PDF/关键词过滤）、去重算法、AI 整合（归一化/降级）、流水线（进度/异常/恢复）、API（列表/筛选/详情/404/Agent 问答/触发更新）。

## 🗺 V2 路线图

- [ ] 微信公众号服务号通知（模板消息 + 指数退避重试）
- [ ] 用户注册 / 收藏体系
- [ ] 管理后台（数据源 / 模型 / 用户管理）
- [ ] 采集数据源可视化监控
- [ ] 语义去重（向量相似度替代 difflib）

## ⚖️ 版权合规

- 采集数据**仅存储摘要与链接**，不全文转载，均标注原始来源
- 所有内容版权归原发布方所有，本平台仅做聚合与解读

## 📄 License

[MIT](./LICENSE)

---

**Made with ❤️ for product managers who care about AI**
