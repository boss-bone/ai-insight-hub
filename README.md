# AI Insight Hub · AI 洞察站

> 面向产品经理的一站式 AI 资讯聚合平台：**自动采集 → 去重整合 → AI 中文解读 → Agent 问答**

本仓库为**原版交付代码**（非重构版）：包含完整后端/前端/测试/文档/数据快照，`git clone` 后按 [HANDOVER.md](HANDOVER.md) 7 步即可在新机器完整复现。

![Python](https://img.shields.io/badge/Python-3.11%2B-2f6bff) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688) ![Tests](https://img.shields.io/badge/pytest-30%20passed-brightgreen) ![License](https://img.shields.io/badge/License-MIT-green)

## ✨ 功能

- **多源采集**：27 个信息源（官方博客 / 媒体 RSS / arXiv 论文 / 中文科技媒体 / 机器人具身智能 / PDF 研报），支持 `rss` / `pdf` 双类型，全部在 `config.json` 可配置
- **AI 中文整合**：DeepSeek 批量整合——英文材料自动翻译为中文，产出标题/摘要/四段式正文/概念解释/事件逻辑图/可信度评估
- **Agent 问答**：MiniMax M2.5 产品经理视角问答，基于站内资讯上下文回答
- **来源可跳转**：详情页与列表卡片的每个信息源均可点击直达原文（结构化 `source_links`，无 URL 自动降级纯文本）
- **定时更新**：APScheduler 双时段 **07:00 / 22:00**（Asia/Shanghai），刻意落在 DeepSeek 空闲计价时段（高峰 9-12 / 14-18 半价规避）
- **时间窗过滤**：`collection.since` 只采集指定日期之后的条目（当前 `2026-08-01`）
- **免登录浏览**：打开即用，无账号体系

## 🚀 快速开始

```bash
# 1. 创建虚拟环境并安装依赖（国内建议腾讯云镜像）
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -i https://mirrors.cloud.tencent.com/pypi/simple

# 2. 配置 API Key（.env 不入库，模板见 .env.example）
cp .env.example .env
#   DEEPSEEK_API_KEY=sk-xxx          # 批量整合
#   MINIMAX_API_KEY=sk-api-xxx       # Agent 问答（注意：中国平台 Key 需配 MINIMAX_BASE_URL=https://api.minimaxi.com/v1）

# 3. 启动
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4. 验证
pytest -q                    # 30 个用例应全部通过
curl http://127.0.0.1:8000/api/health
```

> 仓库自带 `data/insight.db` 迁移快照（357 条已整合资讯），clone 即有数据，无需等待首次采集。

## 🏗️ 架构

```
app/
├── main.py              # FastAPI 入口（启动时建表 + 调度器）
├── config.py            # config.json 加载 + 环境变量
├── models.py            # Source / RawItem / News / Concept / UpdateLog
├── database.py          # SQLAlchemy engine + 幂等轻量迁移
├── scheduler.py         # APScheduler 定时任务（cron 可配置）
├── api/                 # news（资讯）/ agent（问答）/ update（任务触发与状态）
├── services/            # collector（RSS+PDF 采集）/ deduper / summarizer / update_job
├── ai/
│   ├── providers/       # DeepSeek + MiniMax（OpenAI 兼容协议，导入即注册）
│   └── prompts/         # overview / title / concept / agent 四份中文 Prompt
└── static/index.html    # 原生 SPA 前端
```

数据流：`collector 抓取 → deduper 分组 → summarizer 调 DeepSeek 整合入库 → API → 前端`

## 📁 仓库内容

| 路径 | 说明 |
|---|---|
| `HANDOVER.md` / `HANDOVER.pdf` | **完整交接文档**（迁移清单、新机器 7 步、配置详解、运维手册、踩坑记录） |
| `docs/` | PRD + 技术设计文档 |
| `prototype/` | 高保真 HTML 原型 |
| `docs/screenshots/` | 界面截图 |
| `scripts/` | 演示数据种子 / DeepSeek 链路验证脚本 |
| `data/insight.db` | 迁移快照（357 条资讯） |

## ⚠️ 已知事项（详见 HANDOVER.md 待办清单）

1. **去重聚合率≈0**：跨源同事件未合并，AI 调用量约为理论值 2 倍（Step 5 调优项）
2. **published_at 存采集时刻**：非原文发布时间（Step 5 调优项）
3. **4 个源失败**：marktechpost / robot_report 403 反爬，huggingface / ms_research 连接失败
4. **`.env` 不入库**：API Key 需在新机器手动配置

## 📄 License

MIT
