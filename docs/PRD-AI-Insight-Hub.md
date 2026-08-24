# AI 洞察站 (AI Insight Hub) — 产品需求文档 (PRD)

| 字段 | 内容 |
|------|------|
| 文档版本 | v1.1 |
| 创建日期 | 2026-08-14 |
| 更新日期 | 2026-08-14 |
| 产品名称 | AI 洞察站 (AI Insight Hub) |
| 产品负责人 | 用户本人 |
| 评审状态 | ✅ 需求已确认（5 项待确认问题已全部解决） |

---

## 0. 需求确认记录（2026-08-14）

| # | 原问题 | 确认结论 | 影响 |
|---|--------|----------|------|
| 1 | 是否需要用户注册体系？ | **免登录浏览**，打开即用，不设账号体系 | 无注册/登录/收藏功能；降低开发量 |
| 2 | 微信公众号情况？ | **V1 暂不做微信通知**，改为站内提醒（页面顶部通知条）；微信服务号通知列为 V2 | 通知模块范围缩小，架构保留扩展点 |
| 3 | 采集频率如何设置？ | **可配置频率**：通过配置文件（config.json）调整，支持 6h/12h/24h 等 | 采集调度器读取配置，改配置重启生效 |
| 4 | 模型 API Key 和预算？ | **V1 先接入 DeepSeek Flash 单模型**（API 接入，用户自充值与提供 Key）；多模型路由架构保留为 V2 | 模型层抽象接口，V1 仅实现 DeepSeek 适配器 |
| 5 | 是否需要管理后台？ | **V1 用配置文件管理**（数据源/频率/模型配置），不做管理后台 | 管理后台列为 V2 |

> **架构影响说明**：V1 采用"**单一模型 + 配置管理 + 站内通知**"最小可行方案，但所有模块均保留抽象接口（模型适配器、通知通道抽象、采集配置化），确保 V2 平滑升级到多模型路由 + 微信服务号通知。

## 1. 背景与目标

### 1.1 背景

当前 AI 领域信息爆炸，每天都有大量新产品发布、论文发表、技术突破和行业动态。产品经理（PM）和产品团队面临以下痛点：

- **信息分散**：AI 相关信息散布在 20+ 网站（Hacker News、Product Hunt、TechCrunch、机器之心、量子位、arXiv 等），逐个浏览耗时巨大
- **质量参差**：同一事件多源报道，内容重复且质量不一，难以快速辨别价值
- **理解门槛高**：大量专业术语（如 RAG、MoE、Chain-of-Thought、Function Calling）对非技术背景的 PM 不友好
- **缺乏整合**：没有工具将这些信息去重、整合、提炼成"产品人能看懂"的洞察

### 1.2 目标

| 目标类型 | 描述 | 衡量指标 |
|----------|------|----------|
| **用户目标** | PM 每天花 10 分钟即可掌握 AI 领域关键进展 | 单次浏览时长 < 15min；信息覆盖率 > 90% |
| **业务目标** | 成为产品团队首选的 AI 资讯工具 | 月活用户 > 5000；次日留存 > 40% |
| **效率目标** | 自动化采集+AI整合，减少人工筛选成本 | 人工干预率 < 5%；信息去重率 > 85% |

### 1.3 非目标 (Non-Goals)

- **不做** AI 模型训练或微调平台
- **不做** AI 工具导航/目录站（不替代 toolify.ai 等）
- **不做** 用户原创内容社区（非 UGC 平台）
- **不做** 实时推送（半天维度更新即可，不做分钟级监控）
- **V1 不做** 个性化推荐算法（V2 再考虑）
- **V1 不做** 用户账号/注册体系（免登录浏览）
- **V1 不做** 微信服务号通知（以站内提醒替代，V2 接入）
- **V1 不做** 多模型路由（仅接入 DeepSeek Flash，多模型架构保留为 V2）

---

## 2. 用户画像

### 2.1 核心用户：产品经理 (PM)

```
姓名：小林
角色：互联网公司产品经理
痛点：每天花 1+ 小时浏览各种 AI 资讯网站，信息过载，难以快速抓重点
需求：一个地方看懂所有 AI 进展，遇到专业术语能快速理解
设备：工作日主要用电脑，通勤/碎片时间用手机
```

### 2.2 次要用户：创业者 / 独立开发者

```
姓名：阿明
角色：独立开发者 / 连续创业者
痛点：需要快速判断哪些 AI 技术可以用于新产品，哪些是泡沫
需求：不仅看资讯，还需要理解技术原理和商业潜力
```

### 2.3 次要用户：技术管理者

```
姓名：老王
角色：技术总监
痛点：团队需要跟进 AI 技术趋势，但没时间逐个看论文
需求：技术进展的简明摘要，方便做技术选型参考
```

---

## 3. 用户故事

| ID | 角色 | 行为 | 价值 | 优先级 |
|----|------|------|------|--------|
| US-01 | PM | 我希望打开网站就能看到最新的 AI 资讯列表 | 快速了解行业动态 | P0 |
| US-02 | PM | 我希望每条资讯标注更新时间和信息来源 | 判断信息时效性和可信度 | P0 |
| US-03 | PM | 我希望点击资讯看 AI 整合后的详情 | 节省阅读多个原始来源的时间 | P0 |
| US-04 | PM | 我希望详情页侧边有专业术语的通俗解释 | 降低理解门槛 | P0 |
| US-05 | PM | 我希望可以就某条资讯向 AI Agent 提问 | 深入理解感兴趣的内容 | P1 |
| US-06 | PM | 我希望打开网站能看到本次更新条数的提醒 | 不用每次刷新对比就能知道有新内容 | P1 |
| US-07 | PM | 我希望可以按来源/时间/关键词筛选资讯 | 快速找到我关心的内容 | P1 |
| US-08 | PM | 我希望看到同一事件的多来源整合标记 | 知道哪些是交叉验证的可靠信息 | P1 |
| US-09 | 创业者 | 我希望看到技术的商业应用场景解读 | 判断商业机会 | P2 |
| US-10 | 技术管理者 | 我希望有关键论文/技术的简要技术解读 | 辅助技术选型 | P2 |

---

## 4. 功能清单

### 4.1 功能总览

| 模块 | 功能 | 优先级 | 版本 |
|------|------|--------|------|
| 资讯列表 | AI 资讯卡片流展示 | P0 | V1.0 |
| 资讯列表 | 更新时间标注 | P0 | V1.0 |
| 资讯列表 | 多来源整合标签 | P0 | V1.0 |
| 资讯列表 | 关键词搜索 | P1 | V1.0 |
| 资讯列表 | 来源/分类筛选 | P1 | V1.0 |
| 资讯详情 | AI 整合内容展示 | P0 | V1.0 |
| 资讯详情 | 原始来源链接 | P0 | V1.0 |
| 概念解释 | 侧边专业术语解释面板 | P0 | V1.0 |
| Agent 问答 | 对话式追问 | P1 | V1.0 |
| 站内提醒 | 更新条数顶部提示条 | P1 | V1.0 |
| 配置管理 | 配置文件（数据源/频率/模型） | P1 | V1.0 |
| 数据采集 | 多源数据抓取 | P0 | V1.0 |
| 数据处理 | 去重+AI整合 | P0 | V1.0 |
| 模型接入 | DeepSeek Flash 适配器 | P0 | V1.0 |
| ~~微信通知~~ | ~~服务号更新提醒~~ | ~~P1~~ | **V2** |
| ~~多模型路由~~ | ~~Kimi K3 / DeepSeek Pro / Flash 路由~~ | ~~P0~~ | **V2** |
| ~~管理后台~~ | ~~网页管理界面~~ | ~~P1~~ | **V2** |

### 4.2 功能详细描述

#### 4.2.1 数据采集模块 (P0)

**需求描述 (EARS)**：

> **Ubiquitous**: The system shall collect AI-related data from configured sources every 12 hours (at 08:00 and 20:00 CST).

> **Event-driven**: When a new data source is added to the configuration, the system shall perform an immediate full crawl of that source within 10 minutes.

> **State-driven**: While the system is in "maintenance mode", the system shall pause all scheduled collection tasks and display a banner notification on the website.

> **Unwanted**: If a data source becomes unavailable (HTTP timeout/error for 3 consecutive attempts), the system shall mark that source as "degraded" and notify the admin via email.

**数据源列表**：

| 来源 | 类型 | URL | 采集方式 |
|------|------|-----|----------|
| Hacker News | 综合 | news.ycombinator.com | API |
| Product Hunt | 产品 | producthunt.com | API/Scrape |
| TechCrunch AI | 媒体 | techcrunch.com/category/artificial-intelligence | RSS |
| 机器之心 | 中文媒体 | jiqizhixin.com | RSS/Scrape |
| 量子位 | 中文媒体 | qbitai.com | RSS/Scrape |
| arXiv (cs.AI) | 论文 | arxiv.org/list/cs.AI/recent | RSS |
| The Verge AI | 媒体 | theverge.com/ai-artificial-intelligence | RSS |
| VentureBeat AI | 媒体 | venturebeat.com/category/ai | RSS |

#### 4.2.2 数据处理模块 (P0)

**处理流程**：

```
原始数据 → 清洗（去广告/去噪） → 去重（语义相似度 > 0.85 合并）
    → AI整合（多源信息融合+摘要提取） → 标题生成 → 概念标注 → 入库
```

> **Ubiquitous**: The system shall use a semantic similarity threshold of 0.85 to identify and merge duplicate news items from different sources.

> **Event-driven**: When duplicate items are detected from 2+ sources, the system shall merge them into a single entry and tag all original sources.

> **Optional**: Where the AI model determines a news item has low relevance to AI/ML (confidence < 0.6), the system shall exclude it from the final list.

#### 4.2.3 资讯列表页 (P0)

**页面布局**：

```
┌─────────────────────────────────────────────────┐
│  Header: Logo + 搜索框 + 筛选器 + 更新状态      │
├─────────────────────────────────────────────────┤
│  更新提示栏: "最近更新: 2026-08-14 08:00        │
│              本次更新 12 条，来自 8 个来源"      │
├─────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────┐    │
│  │ [分类标签]                              │    │
│  │ 资讯标题（AI 生成的整合标题）            │    │
│  │ 摘要预览（2-3 行）                       │    │
│  │ 🕐 2小时前  📡 机器之心+量子位+TechCrunch│    │
│  └─────────────────────────────────────────┘    │
│  ┌─────────────────────────────────────────┐    │
│  │ [分类标签]                              │    │
│  │ 资讯标题                                 │    │
│  │ ...                                      │    │
│  └─────────────────────────────────────────┘    │
│                   ...                           │
│            [加载更多]                            │
└─────────────────────────────────────────────────┘
```

**交互规则**：

- 默认按时间倒序排列（最新在前）
- 卡片点击 → 跳转详情页
- 多来源整合的资讯显示 "多源整合" 徽章 + 来源数量
- 列表无限滚动加载，每页 20 条
- 搜索支持标题和摘要全文检索
- 筛选器支持：来源、分类（模型发布/论文/产品/行业动态/开源项目）

#### 4.2.4 资讯详情页 (P0)

**页面布局**：

```
┌──────────────────────────────────┬──────────────────┐
│  ← 返回列表                      │  📖 概念解释      │
├──────────────────────────────────┤                  │
│  资讯标题                         │  ┌────────────┐  │
│  🕐 2026-08-14 08:15 更新        │  │ RAG        │  │
│  📡 来源: A, B, C                │  │ 检索增强生  │  │
├──────────────────────────────────┤  │ 成，是一种  │  │
│                                  │  │ 结合检索和  │  │
│  📝 AI 整合内容                   │  │ 生成的技术  │  │
│  （结构化正文：背景、核心要点、    │  │ ...        │  │
│   技术细节、影响分析）             │  └────────────┘  │
│                                  │                  │
│  ## 背景概述                      │  ┌────────────┐  │
│  ...                             │  │ MoE        │  │
│                                  │  │ 混合专家模  │  │
│  ## 核心要点                      │  │ 型，...     │  │
│  1. ...                           │  └────────────┘  │
│  2. ...                           │                  │
│                                  │  ┌────────────┐  │
│  ## 技术细节                      │  │ 💬 向 AI    │  │
│  ...                             │  │ Agent 提问  │  │
│                                  │  │             │  │
│  ## 影响分析                      │  │ [输入框]    │  │
│  ...                             │  │             │  │
│                                  │  │ [发送]      │  │
│  ---                             │  └────────────┘  │
│  📎 原始来源:                    │                  │
│  • [来源A标题](url)              │                  │
│  • [来源B标题](url)              │                  │
└──────────────────────────────────┴──────────────────┘
```

**交互规则**：

- 正文为 AI 整合生成，结构化展示（Markdown 渲染）
- 侧边概念面板：AI 自动识别正文中的专业术语并生成通俗解释
- 概念卡片可展开查看详细解释
- Agent 问答：基于当前资讯内容进行对话式追问
- 原始来源链接新窗口打开
- 移动端：侧边面板折叠为底部抽屉

#### 4.2.5 概念解释面板 (P0)

> **Ubiquitous**: The system shall automatically identify professional terms in each article and generate plain-language explanations displayed in the sidebar.

> **Event-driven**: When a user clicks on a highlighted term in the article body, the system shall scroll the sidebar to the corresponding explanation card and highlight it.

**术语识别与解释 Prompt**：

```
你是一位资深 AI 技术科普专家，擅长用通俗易懂的语言解释技术概念。

任务：阅读以下文章内容，识别其中的专业术语和技术概念（如模型名称、技术架构、
算法名称等），为每个术语生成简洁的通俗解释。

要求：
1. 识别 3-8 个关键术语（按重要程度排序）
2. 每个解释不超过 100 字，用"大白话"让产品经理能看懂
3. 解释格式：术语名（英文缩写）→ 一句话定义 → 类比说明
4. 按理解难度从易到难排列

文章内容：
{article_content}

输出格式（JSON）：
{
  "terms": [
    {
      "term": "术语名",
      "abbreviation": "英文缩写（如有）",
      "explanation": "通俗解释",
      "analogy": "类比说明",
      "difficulty": "easy|medium|hard"
    }
  ]
}
```

#### 4.2.6 Agent 问答 (P1)

> **Event-driven**: When a user submits a question in the Agent panel, the system shall provide an answer contextualized by the current article within 5 seconds.

**Agent 问答 Prompt**：

```
你是一位 AI 领域的产品顾问，正在帮助一位产品经理解读以下 AI 资讯。

你的角色：
- 用通俗易懂的语言回答问题，避免过多技术术语
- 如果必须使用术语，附带简要解释
- 结合产品视角分析：这个技术/事件对产品有什么影响
- 如果用户的问题超出了文章范围，诚实告知并给出你知道的相关信息

当前文章标题：{title}
当前文章内容：{content}

用户问题：{user_question}

请回答：
```

**对话规则**：
- 支持多轮对话（保持上下文）
- 每次回答末尾推荐 1-2 个追问方向
- 回答中引用文章中的相关段落
- 如果问题超出文章范围，提示用户可以搜索相关资讯

#### 4.2.7 站内更新提醒 (P1, V1)

> **Event-driven**: When a scheduled data update completes, the system shall display a notification banner on the website showing the number of new items within 1 minute.

**提醒流程**：

```
数据更新完成 → 统计新增条数 → 生成更新摘要 → 首页顶部展示通知条
    （站内提醒；微信服务号通知为 V2 扩展，预留通知通道抽象接口）
```

**站内通知条内容**：

```
📢 刚刚完成一次更新：本次新增 12 条资讯，来自 8 个信息源
   (点击查看最新资讯 →)
```

> **Unwanted**: If the update pipeline fails partway, the system shall not display a "new items" banner (to avoid misleading users) and shall log the failure for admin review.

---

## 5. 模型接入方案

### 5.1 V1 模型方案（已确认：单模型起步）

| 任务 | V1 模型 | 说明 |
|------|---------|------|
| 标题生成 + 摘要提取 | DeepSeek Flash | 用户自充值 API Key 接入 |
| 多源内容整合 | DeepSeek Flash | V1 统一走 Flash |
| 概念术语解释 | DeepSeek Flash | V1 统一走 Flash |
| Agent 对话问答 | DeepSeek Flash | V1 统一走 Flash |

### 5.2 多模型路由（V2 预留）

> **Ubiquitous**: The system shall define a model provider interface (abstract adapter) so that additional models can be plugged in without changing business logic.

**V2 目标模型分工**：

| 任务 | 首选模型 | 备选模型 | 选择理由 |
|------|----------|----------|----------|
| 标题生成+摘要提取 | DeepSeek Pro | Kimi K3 | 中文理解力强，性价比高 |
| 多源内容整合 | Kimi K3 | DeepSeek Pro | 长上下文窗口（128K），适合多源合并 |
| 概念术语解释 | DeepSeek Flash | DeepSeek Pro | 快速响应，简单任务够用 |
| Agent 对话问答 | Kimi K3 | DeepSeek Pro | 对话能力强，支持多轮 |

**模型路由策略（V2）**：

```
请求进入 → 判断任务类型 → 路由到对应模型
                         → 如果首选模型超时/报错 → 自动降级到备选模型
                         → 记录调用日志（模型、耗时、token数、成功率）
```

> **Unwanted**: If the primary model returns an error or times out (> 30s), the system shall automatically fall back to the secondary model and log the incident.

### 5.3 API 接入信息

| 模型 | API 端点 | 认证方式 | V1 状态 |
|------|----------|----------|---------|
| DeepSeek Flash | `https://api.deepseek.com/v1/chat/completions` (model: deepseek-chat) | Bearer Token | ✅ V1 接入 |
| DeepSeek Pro | `https://api.deepseek.com/v1/chat/completions` | Bearer Token | V2 |
| Kimi K3 | `https://api.moonshot.cn/v1/chat/completions` | Bearer Token | V2 |

> 注：DeepSeek API 的 model 参数以官方文档为准（deepseek-chat / deepseek-reasoner），V1 以用户实际充值可用的模型为准。

---

## 6. 数据指标体系

### 6.1 北极星指标

| 指标 | 定义 | 基线 | 目标 |
|------|------|------|------|
| 周活跃阅读用户数 (WARU) | 每周至少打开 1 次资讯详情的用户 | - | 3000 (Q1) |

### 6.2 驱动指标

| 指标 | 定义 | 目标 |
|------|------|------|
| 列表页→详情页转化率 | 点击资讯 / 列表页 PV | > 35% |
| 平均阅读时长 | 详情页停留时间 | 3-5 min |
| Agent 问答使用率 | 使用问答的用户 / 详情页 UV | > 15% |
| 概念面板展开率 | 展开概念卡 / 详情页 UV | > 30% |
| 微信通知点击率 | 点击通知 / 发送数 | > 20% |

### 6.3 健康指标

| 指标 | 定义 | 目标 |
|------|------|------|
| 采集成功率 | 成功采集的源 / 总源数 | > 95% |
| 去重准确率 | 正确合并 / 实际重复 | > 85% |
| AI 处理延迟 | 从采集到入库平均耗时 | < 30 min |
| 模型 API 成功率 | 成功调用 / 总调用 | > 99% |
| 页面加载时间 | FCP (First Contentful Paint) | < 1.5s |

---

## 7. 页面流转图

```
                    ┌─────────────┐
                    │  微信通知     │
                    │  (推送引流)   │
                    └──────┬──────┘
                           │ 点击
                           ▼
┌─────────┐  点击   ┌─────────────┐  点击    ┌──────────────┐
│ 搜索引擎 │───────▶│  资讯列表页   │────────▶│  资讯详情页    │
│  /直接   │        │  (首页)      │          │              │
└─────────┘        └──────┬──────┘          └──────┬───────┘
                          │ 搜索/筛选                │
                          │                         │
                          ▼                         ▼
                   ┌─────────────┐          ┌──────────────┐
                   │  筛选结果    │          │ Agent 问答    │
                   │  (同列表页)  │          │ (弹窗/侧边)   │
                   └─────────────┘          └──────────────┘
```

---

## 8. 权限与安全

| 角色 | 权限 |
|------|------|
| 访客（免登录） | 浏览列表页、详情页、概念解释、Agent 问答 |
| 管理员（仅配置文件） | 通过 config.json 管理数据源、采集频率、模型配置 |

> V1 无账号体系；后续如需微信通知（V2），关注公众号用户自动获得通知订阅权限。

**数据安全要求**：
- 模型 API Key 存储在环境变量/`.env` 文件中，不硬编码、不入库、不提交到 git
- 采集的数据仅存储摘要和链接，不全文转载（版权合规）
- 用户 IP 等访问日志匿名化处理，符合个人信息保护法

---

## 9. 风险与应对

| 风险 | 影响 | 概率 | 应对措施 |
|------|------|------|----------|
| 数据源反爬升级 | 采集中断 | 高 | 多策略采集（API→RSS→Scrape），失败告警 |
| 模型 API 费用超支 | 成本风险 | 中 | 设置每日 token 上限，超额降级到低成本模型 |
| 微信公众号审核未通过 | 通知功能不可用 | 中 | V1 先做站内通知，微信作为增量 |
| AI 生成内容质量不稳定 | 用户体验差 | 中 | 增加 quality check 环节，低质量内容人工审核 |
| 版权纠纷 | 法律风险 | 低 | 仅摘要+链接，不全文转载，标注来源 |

---

## 10. 里程碑计划（V1 确认版）

| 阶段 | 交付物 | 时间 |
|------|--------|------|
| M1: PRD + 原型评审 | PRD 文档 + HTML 原型 | 第 1 周 |
| M2: 技术方案 + Demo | 技术文档 + 本地 Demo（DeepSeek Flash 接入） | 第 2-3 周 |
| M3: 测试 + 调优 | 测试报告 + 优化版 Demo | 第 4 周 |
| M4: 部署上线 | 线上可访问网站（配置管理） | 第 5 周 |
| M5: V2 规划 | 多模型路由 + 微信通知 + 管理后台（视 V1 数据决定） | 第 6+ 周 |

---

## 11. 待确认问题清单（已全部确认）

| # | 问题 | 确认结论 | 状态 |
|---|------|----------|------|
| 1 | 是否需要用户注册体系？ | 免登录浏览 | ✅ 已确认 |
| 2 | 微信公众号情况？ | V1 不做，站内提醒替代，V2 接入 | ✅ 已确认 |
| 3 | 采集频率？ | 配置文件可配置 | ✅ 已确认 |
| 4 | 模型 API Key 和预算？ | 用户自充值，V1 仅 DeepSeek Flash | ✅ 已确认 |
| 5 | 是否需要管理后台？ | V1 配置文件，V2 管理后台 | ✅ 已确认 |

---

*本文档基于 EARS 原则编写，所有需求条目均明确触发条件和系统响应。*
