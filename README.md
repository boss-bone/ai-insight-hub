# AI 洞察站 · AI Insight Hub

> 面向产品经理的一站式 AI 资讯聚合平台：**自动采集 → 去重整合 → AI 解读 → Agent 问答**

AI Insight Hub 以"半天"为维度自动收集 Hacker News、TechCrunch、arXiv、量子位等行业来源的 AI 资讯，
由大模型去重整合为结构化解读（背景概述 → 核心要点 → 技术细节 → 影响分析），
自动标注专业术语的通俗解释，并支持基于单条资讯的多轮 Agent 问答 —— 让非技术背景的 PM 也能快速看懂 AI 动态。

![Python](https://img.shields.io/badge/Python-3.10%2B-2f6bff) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688) ![Vue3](https://img.shields.io/badge/Vue-3.4-42b883) ![License](https://img.shields.io/badge/License-MIT-green)

## ✨ 功能特性

- **多源采集**：内置 8 个数据源（Hacker News、TechCrunch AI、量子位、arXiv cs.AI、The Verge AI、VentureBeat AI、Product Hunt、机器之心），支持 API / RSS / 可扩展 Scrape 三种方式，可配置启用
- **智能去重整合**：标题 n-gram 相似度 + 语义判断，相似度 > 0.85 的事件自动合并为单条，标注所有原始来源（多源整合徽章）
- **AI 深度解读**：整合正文固定四段式结构（背景/要点/技术细节/影响分析），每个概念自动生成 ≤100 字"大白话"解释 + 类比
- **Agent 问答**：基于单条资讯的多轮对话，回答带产品视角分析 + 追问建议
- **站内通知**：每次更新后顶部通知条显示更新条数与来源数
- **免登录浏览**：打开即用，无账号体系
- **可配置驱动**：数据源 / 采集频率（6h/12h/24h）/ 模型全部走 `config.json`，无需管理后台
- **离线模拟模式**：未配置模型 API Key 也能完整跑通演示（Mock 引擎）

## 🏗 技术架构

```
┌─────────────────────────────────────────────────────┐
│                   前端 Vue 3 SPA                     │
│  列表页(搜索/筛选/无限滚动) · 详情页 · 概念面板 · 问答 │
└────────────────────────┬────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────┐
│                FastAPI 后端 (Python)                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────┐ │
│  │ 采集器    │→│ 清洗/去重 │→│ AI 整合   │→│ SQLite  │ │
│  │ 8 数据源  │ │ >0.85 合并│ │ 模型适配  │ │ 存储    │ │
│  └──────────┘ └──────────┘ └──────────┘ └─────────┘ │
│  ┌──────────────────────────────────────────────┐   │
│  │ 定时调度器 (asyncio, 频率可配置)              │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
         │ DeepSeek (OpenAI 兼容 API, V1)
         ▼
    多模型路由 (V2: Kimi K3 / DeepSeek Pro / Flash)
```

**目录结构**

```
ai-insight-hub/
├── run.py                    # 启动入口
├── config.json               # 主配置（数据源/频率/模型）
├── requirements.txt          # Python 依赖
├── backend/
│   ├── main.py               # FastAPI 应用
│   ├── config.py             # 配置加载
│   ├── database.py           # SQLite 数据层
│   ├── prompts.py            # 核心 Prompt（可调优）
│   ├── scheduler.py          # 定时采集调度器
│   ├── collectors/           # 采集器（HN/RSS/ProductHunt）
│   ├── processor/            # 清洗/去重/AI 整合流水线
│   ├── llm/                  # 模型适配器（DeepSeek/Mock）
│   └── api/routes.py         # REST API
├── frontend/                 # Vue 3 + Vite 前端
├── tests/                    # 单元 + 集成测试
└── data/                     # SQLite 数据库（gitignore）
```

## 🚀 快速开始

### 1. 后端

```bash
# Python 3.10+
pip install -r requirements.txt

# 可选：配置模型 API Key（不配置则进入离线模拟模式）
# Linux/macOS
export DEEPSEEK_API_KEY=sk-xxxx
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "sk-xxxx"

python run.py
# 🚀 启动于 http://localhost:8000  (API 文档: /docs)
```

### 2. 前端（可选，若需二次开发）

```bash
cd frontend
npm install
npm run dev        # 开发模式 http://localhost:5173（代理到 8000）
npm run build      # 构建到 dist/，由后端直接托管
```

> 仓库已包含预构建产物，`python run.py` 后直接访问 `http://localhost:8000` 即可。

### 3. 手动触发采集

```bash
curl -X POST http://localhost:8000/api/admin/collect
```

## ⚙️ 配置说明

所有配置集中在 `config.json`：

| 配置项 | 说明 | 默认 |
|---|---|---|
| `collector.frequency_hours` | 采集频率（小时） | 12 |
| `collector.collect_on_start` | 启动且库为空时立即采集 | true |
| `collector.sources[]` | 数据源列表（`enabled` 开关、`endpoint` 地址） | - |
| `processor.dedup_threshold` | 去重相似度阈值 | 0.85 |
| `processor.relevance_threshold` | AI 相关性过滤阈值 | 0.6 |
| `llm.model` | 模型名称 | deepseek-chat |
| `llm.api_key_env` | API Key 所在环境变量名 | DEEPSEEK_API_KEY |
| `server.port` | 服务端口 | 8000 |

**数据源可用性提示**

- Product Hunt：需要设置 `PRODUCTHUNT_TOKEN` 环境变量（或 `sources[].token`），未配置自动跳过
- 机器之心：已关闭免费 RSS（转为商业数据服务），默认禁用；如需接入请自建 RSSHub 并将 endpoint 指向你的实例
- 单个源连续 3 次失败自动标记为"降级"（`GET /api/meta` 可见，页面顶部状态灯变红）

## 🔌 API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查（含 LLM 模式） |
| GET | `/api/meta` | 站内通知 / 数据源状态 / 分类 |
| GET | `/api/items?page=&page_size=&q=&category=&source=` | 资讯列表（无限滚动） |
| GET | `/api/items/{id}` | 资讯详情（含概念术语） |
| POST | `/api/items/{id}/ask` | Agent 问答 `{question, history}` |
| POST | `/api/admin/collect` | 手动触发采集 |
| POST | `/api/notifications/read` | 标记通知已读 |

交互式文档：启动后访问 `http://localhost:8000/docs`。

## 🧪 测试

```bash
python -m pytest tests/ -v
```

覆盖：清洗规则、去重算法、列表/搜索/筛选/详情/问答 API、404 边界。

## 🗺 V2 路线图

- [ ] 多模型路由（Kimi K3 / DeepSeek Pro / Flash 按任务分流 + 故障降级）
- [ ] 微信公众号服务号通知（模板消息 + 失败指数退避重试）
- [ ] 用户注册 / 收藏体系
- [ ] 管理后台（数据源 / 模型 / 用户管理）
- [ ] 采集数据源可视化监控

## ⚖️ 版权合规

- 采集数据**仅存储摘要与链接**，不全文转载，均标注原始来源
- 所有内容版权归原发布方所有，本平台仅做聚合与解读

## 📄 License

[MIT](./LICENSE)

---

**Made with ❤️ for product managers who care about AI**
