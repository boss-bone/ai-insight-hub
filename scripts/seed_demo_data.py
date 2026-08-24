"""重建演示数据：清空 news/concepts，灌入 5 条精选资讯（含概念/来源链接/逻辑图）。

用法：python scripts/seed_demo_data.py
注意：会清空现有 news / concepts 表（raw_items 与 update_log 保留）。
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, init_db
from app.models import Concept, News


def _days_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(days=n)


DEMO = [
    {
        "title": "OpenAI 发布新一代推理模型，推理成本下降 40%",
        "category": "模型发布",
        "summary": "OpenAI 发布新一代推理模型，在数学与代码任务上达到新 SOTA，同时通过稀疏激活将推理成本降低约 40%，对依赖大模型的 To B 产品是重大利好。",
        "body": "## 背景\n大模型推理成本一直是产品落地的核心瓶颈。\n\n## 核心要点\n1. 新模型在 MATH 与 HumanEval 上刷新纪录；\n2. 采用稀疏激活架构，推理成本下降约 40%；\n3. 同步开放 API，支持函数调用与流式输出。\n\n## 技术细节\n模型采用 MoE（混合专家）架构，激活参数仅为总参数的 1/3，配合新的投机解码策略显著降低了单 token 成本。\n\n## 对产品经理的影响\n对做 AI 应用的产品经理，这意味着单位成本下可以服务更多用户，或把省下的成本投入到体验优化上；API 定价下调窗口是产品定价调整的好时机。",
        "diagram": "模型发布\n   │\n   ▼\n成本↓ 40% → API 降价 → 应用层毛利↑",
        "confidence": 0.9,
        "quality_score": 0.9,
        "multi_source": True,
        "source_links": [
            {"name": "OpenAI Blog", "url": "https://openai.com/news/"},
            {"name": "TechCrunch AI", "url": "https://techcrunch.com/category/artificial-intelligence/"},
        ],
        "published": _days_ago(0),
        "concepts": [
            {"term": "推理模型", "en": "Reasoning Model", "explanation": "在回答前会进行多步思考、再给出答案的模型，擅长数学和逻辑题。",
             "analogy": "像学霸答题前先在草稿纸上推演一遍。", "difficulty": "easy"},
            {"term": "混合专家", "en": "Mixture of Experts (MoE)", "explanation": "把一个大模型拆成多个专家子网络，每次只激活其中一部分，省算力。",
             "analogy": "像一家医院，看什么科挂什么号，不用所有科室都上班。", "difficulty": "medium"},
        ],
    },
    {
        "title": "具身智能机器人迎来量产元年：头部厂商出货量翻倍",
        "category": "机器人具身智能",
        "summary": "多家头部机器人厂商 2026 年上半年出货量同比翻倍，人形机器人成本下探至 20 万元以内，具身智能从实验室走向真实商用场景。",
        "body": "## 背景\n具身智能被认为是 AI 的下一个主战场。\n\n## 核心要点\n1. 头部厂商出货量同比翻倍，集中在仓储物流与巡检场景；\n2. 整机成本下探至 20 万元以内，接近可商用临界点；\n3. 大模型（VLA，视觉-语言-动作）成为机器人'大脑'标配。\n\n## 技术细节\nVLA 模型统一了视觉理解与动作输出，配合仿真训练（sim-to-real），机器人泛化能力大幅提升，量产良率已超 95%。\n\n## 对产品经理的影响\n如果您的产品线涉及硬件或工业场景，应开始评估具身智能的替代/增强机会；软件订阅制（机器人即服务）是值得关注的商业模式。",
        "diagram": "大模型(VLA) + 硬件降本\n   │\n   ▼\n量产元年 → 仓储/巡检商用 → 机器人即服务",
        "confidence": 0.85,
        "quality_score": 0.85,
        "multi_source": True,
        "source_links": [
            {"name": "The Robot Report", "url": "https://www.therobotreport.com/"},
            {"name": "The Decoder", "url": "https://the-decoder.com/"},
        ],
        "published": _days_ago(1),
        "concepts": [
            {"term": "具身智能", "en": "Embodied AI", "explanation": "让 AI 拥有身体（机器人），能在真实世界里感知、决策和行动。",
             "analogy": "从'纸上谈兵的军师'升级为'能亲自上阵的士兵'。", "difficulty": "easy"},
            {"term": "视觉-语言-动作模型", "en": "VLA Model", "explanation": "同时理解图像、文字并直接输出动作指令的模型，是机器人的大脑。",
             "analogy": "看一眼菜谱（视觉+语言），就知道怎么动手做菜（动作）。", "difficulty": "hard"},
        ],
    },
    {
        "title": "开源社区发布新一代本地大模型，手机端可跑 70 亿参数",
        "category": "开源项目",
        "summary": "一个开源社区项目通过 4-bit 量化与端侧推理框架优化，让 70 亿参数模型首次在主流手机上流畅运行，推理速度达每秒 25 token。",
        "body": "## 背景\n端侧 AI 是隐私与成本敏感型产品的关键路径。\n\n## 核心要点\n1. 70 亿参数模型经 4-bit 量化后在手机端达到 25 token/s；\n2. 完全离线运行，数据不出设备；\n3. 已支持主流安卓旗舰芯片（高通/联发科）。\n\n## 技术细节\n采用 GPTQ 4-bit 量化 + KV Cache 分页调度 + NPU 异构卸载，峰值内存占用控制在 4GB 以内。\n\n## 对产品经理的影响\n端侧模型意味着更低的边际成本和更强的隐私卖点，适合做离线助手、纪要、翻译类产品；但能力上限仍低于云端大模型，建议采用'端云混合'策略。",
        "diagram": "开源模型 → 4bit量化 → NPU 优化\n   │\n   ▼\n手机端 25 token/s → 隐私/离线场景可用",
        "confidence": 0.8,
        "quality_score": 0.8,
        "multi_source": False,
        "source_links": [
            {"name": "Hugging Face Blog", "url": "https://huggingface.co/blog"},
        ],
        "published": _days_ago(2),
        "concepts": [
            {"term": "量化", "en": "Quantization", "explanation": "把模型参数从高精度压缩到低精度（如 4-bit），大幅减小体积和内存占用，牺牲少量精度。",
             "analogy": "把高清照片压缩成小图，肉眼看差别不大，但文件小很多。", "difficulty": "medium"},
        ],
    },
    {
        "title": "多模态大模型竞赛升级：视频理解成新战场",
        "category": "行业动态",
        "summary": "多家大模型厂商在本周密集发布视频理解新能力，长视频（1 小时以上）理解、跨模态检索成为竞争焦点，AI 视频编辑工具随之受益。",
        "body": "## 背景\n文本与图像之后，视频成为多模态竞赛的下一个战场。\n\n## 核心要点\n1. 多家厂商发布 1 小时以上长视频理解能力；\n2. 跨模态检索（用文字搜视频片段）精度显著提升；\n3. AI 视频编辑、内容审核类工具链快速跟进。\n\n## 技术细节\n长视频理解主要依赖时序压缩 + 帧采样策略，将 1 小时视频压缩为约 2K token 后交给大模型；检索侧使用视频-文本对齐的对比学习模型。\n\n## 对产品经理的影响\n视频理解能力将重塑内容平台（自动摘要/章节/审核）、在线教育（知识点定位）与短视频工具（智能剪辑）的产品形态，建议提前布局数据管线。",
        "diagram": "长视频 → 时序压缩 → 2K token\n   │\n   ▼\n理解/检索/剪辑 → 内容平台 × 教育 × 工具",
        "confidence": 0.75,
        "quality_score": 0.75,
        "multi_source": True,
        "source_links": [
            {"name": "The Verge AI", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"},
            {"name": "VentureBeat AI", "url": "https://venturebeat.com/category/ai/"},
        ],
        "published": _days_ago(3),
        "concepts": [
            {"term": "多模态", "en": "Multimodal", "explanation": "模型能同时处理文字、图片、音频、视频等多种信息形态。",
             "analogy": "一个同时会看、会听、会读、会写的全能助理。", "difficulty": "easy"},
            {"term": "对比学习", "en": "Contrastive Learning", "explanation": "通过'拉近匹配样本、推开不匹配样本'的方式训练模型学会对齐不同模态的语义。",
             "analogy": "教孩子认猫：多看猫的照片（匹配），少把狗认成猫（不匹配）。", "difficulty": "hard"},
        ],
    },
    {
        "title": "arXiv 新论文：检索增强生成在金融场景的幻觉抑制研究",
        "category": "论文前沿",
        "summary": "最新论文提出一种混合检索 + 事实校验的 RAG 框架，在金融问答数据集上将幻觉率从 18% 降至 4%，并开源了评测基准。",
        "body": "## 背景\nRAG 是缓解大模型幻觉的主流方案，但在金融等高风险场景仍不够可靠。\n\n## 核心要点\n1. 提出'混合检索 + 两阶段事实校验'框架；\n2. 金融问答数据集幻觉率 18% → 4%；\n3. 同步开源评测基准与基线代码。\n\n## 技术细节\n框架先做关键词 + 向量混合检索召回候选，再对模型输出逐句做蕴含校验，不通过则回退到'拒答'策略，从源头杜绝编造。\n\n## 对产品经理的影响\n金融、医疗、法律等'错不起'的行业里，'拒答优于编造'的设计哲学值得借鉴；评测基准开源意味着可以量化对比各家方案的幻觉率。",
        "diagram": "查询 → 混合检索 → 生成\n              │\n              ▼\n     逐句事实校验 → 不通过→拒答\n              ▼\n          可信答案（幻觉率 4%）",
        "confidence": 0.85,
        "quality_score": 0.8,
        "multi_source": False,
        "source_links": [
            {"name": "arXiv cs.CL", "url": "https://export.arxiv.org/rss/cs.CL"},
        ],
        "published": _days_ago(4),
        "concepts": [
            {"term": "检索增强生成", "en": "RAG", "explanation": "先检索相关资料，再让模型基于资料作答，减少瞎编。",
             "analogy": "开卷考试：先翻书（检索），再答题（生成）。", "difficulty": "easy"},
            {"term": "幻觉", "en": "Hallucination", "explanation": "模型一本正经地编造不存在的事实或数据。",
             "analogy": "记性不好还爱讲故事的人，讲得流畅但不一定真。", "difficulty": "easy"},
        ],
    },
]


def main():
    init_db()
    session = SessionLocal()
    try:
        session.query(Concept).delete()
        session.query(News).delete()
        for d in DEMO:
            news = News(
                title=d["title"],
                category=d["category"],
                summary=d["summary"],
                body=d["body"],
                diagram=d["diagram"],
                confidence=d["confidence"],
                quality_score=d["quality_score"],
                multi_source=d["multi_source"],
                source_ids=json.dumps([l["name"] for l in d["source_links"]], ensure_ascii=False),
                source_names=json.dumps([l["name"] for l in d["source_links"]], ensure_ascii=False),
                source_urls=json.dumps([l["url"] for l in d["source_links"]], ensure_ascii=False),
                published_at=d["published"],
            )
            session.add(news)
            session.flush()
            for c in d["concepts"]:
                session.add(Concept(news_id=news.id, **c))
        session.commit()
        print(f"✅ 已重建 {len(DEMO)} 条演示资讯（news + concepts）")
    finally:
        session.close()


if __name__ == "__main__":
    main()
