"""演示数据灌入脚本 — 便于本地 Demo 立即体验列表/详情/概念/Agent
用法：cd ai-insight-hub && python scripts/seed_demo_data.py
"""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config import load_config  # noqa: E402
from app.database import SessionLocal, init_db  # noqa: E402
from app.models import Source  # noqa: E402
from app.services.summarizer import create_news_from_overview  # noqa: E402

H = lambda hours: datetime.utcnow() - timedelta(hours=hours)  # noqa: E731

DEMO_NEWS = [
    # ============ 1. 宇树 G2 人形机器人（机器人/具身智能） ============
    {
        "group": [
            {"source_id": "robot_report", "title": "Unitree unveils G2 humanoid robot with VLA-powered dexterous manipulation",
             "url": "https://www.therobotreport.com/unitree-g2-vla/", "published": H(4),
             "content": "Unitree has unveiled its G2 humanoid robot featuring a Vision-Language-Action (VLA) model for dexterous manipulation. The robot can grasp unknown objects, follow natural language commands, and adapt to new environments without retraining. Unitree claims a 30% cost reduction compared with previous generation."},
            {"source_id": "the_decoder", "title": "Unitree G2: humanoid robot learns from language and vision",
             "url": "https://the-decoder.com/unitree-g2/", "published": H(3),
             "content": "The new Unitree G2 combines a large vision-language model with a low-level action policy. It supports teleoperation data collection and reinforcement learning in simulation, aiming for household and industrial deployment."},
        ],
        "data": {
            "title": "宇树发布 G2 人形机器人：VLA 大模型加持，能用自然语言指挥抓取",
            "category": "机器人/具身智能",
            "summary": "宇树发布新一代 G2 人形机器人，搭载视觉-语言-动作（VLA）大模型，可用自然语言指令完成未知物体的灵巧抓取，成本较上代下降约 30%，面向家庭与工业场景。",
            "sections": {
                "overview": "人形机器人正从「预设动作」走向「语言指挥」时代。宇树 G2 的核心变化是把视觉理解、语言理解与动作执行揉进同一个 VLA 大模型，让机器人不再依赖工程师逐条编写动作脚本，而是像人一样「听懂指令、看懂物体、自己动手」。这标志着具身智能从实验室演示向可量产产品过渡的关键一步。",
                "key_points": [
                    "G2 搭载 VLA（视觉-语言-动作）大模型，自然语言指令直接驱动抓取动作",
                    "可抓取未预先建模的未知物体，无需重新训练",
                    "支持遥操作采集数据 + 仿真强化学习，降低数据获取成本",
                    "成本较上代下降约 30%，价格下探是量产信号",
                    "目标场景：家庭服务与工业分拣双线并进",
                ],
                "deep_dive": {
                    "concept": "VLA（Vision-Language-Action，视觉-语言-动作）模型",
                    "content": "大白话：以前的机器人是「编好的程序」，遇到没见过的物体就卡壳；VLA 让机器人像人一样——先看（视觉）、再听懂（语言）、然后自己决定怎么做（动作），三个能力合在一张大模型里。技术原理：VLA 通常把视觉编码器、语言模型和动作解码器统一训练，输入是「图片+文字指令」，输出直接是机械臂/关节的轨迹或力控指令，中间不再需要人写规则。类比：就像新员工入职，老方法是给一本厚手册（规则编程）；VLA 是让老员工带教（大模型），新员工看一遍、听一句就能上手（泛化）。",
                },
                "impact": {
                    "users": "企业客户可大幅降低机器人部署的定制成本，非工程师也能用自然语言指挥机器人；消费者未来可期待价格更低的家用机器人。",
                    "pm": "做 B 端自动化产品时，「语言即接口」正在成为新的交互范式——产品设计要提前规划好提示词与指令体系；同时具身智能进入商业化验证期，需要跟踪真实场景的落地数据而非演示视频。",
                    "industry": "VLA 路线正在统一机器人厂商的技术栈，数据采集（遥操作）与仿真训练成为新的基础设施生意。",
                },
                "risks": [
                    "VLA 在极端光照、透明/镜面物体上的稳定性尚待验证（单源报道）",
                    "灵巧手与整机成本虽下降，但家庭场景的安全标准尚未成熟",
                    "「降价 30%」为厂商口径，需待第三方拆解验证",
                ],
            },
            "diagram": {
                "title": "VLA 机器人工作链路",
                "steps": [
                    ["摄像头采集", "视觉输入"],
                    ["视觉编码器", "图像转特征"],
                    ["语言模型", "理解自然语言指令"],
                    ["动作解码器", "生成关节轨迹"],
                    ["灵巧手执行", "抓取/操作物体"],
                ],
            },
            "terms": [
                {"term": "VLA 模型", "en": "Vision-Language-Action", "explanation": "把「看、听、动」合一的 AI 模型，输入图片和文字，直接输出机器人动作。", "analogy": "新员工看一遍、听一句就会干活，不用背手册。", "difficulty": "medium"},
                {"term": "具身智能", "en": "Embodied AI", "explanation": "让 AI 拥有身体、能感知并改造物理世界的智能形态。", "analogy": "从「只会聊天的诸葛亮」变成「能动手干活的工匠」。", "difficulty": "easy"},
                {"term": "遥操作", "en": "Teleoperation", "explanation": "人远程操控机器人采集示范数据，用于训练 AI。", "analogy": "师傅手把手教徒弟，徒弟靠大量示范学会动作。", "difficulty": "medium"},
                {"term": "端到端学习", "en": "End-to-End Learning", "explanation": "从感知输入直接学到动作输出，中间不经过人工拆解模块。", "analogy": "不再分「眼睛→大脑→手脚」各写程序，而是整体一次学成。", "difficulty": "hard"},
            ],
            "confidence": {"multi_source": True, "notes": "G2 发布与 VLA 架构为多源确认；「成本下降 30%」为厂商口径，属单源报道。"},
        },
    },
    # ============ 2. DeepSeek 新模型（模型发布） ============
    {
        "group": [
            {"source_id": "techcrunch", "title": "DeepSeek releases next-generation reasoning model with lower API pricing",
             "url": "https://techcrunch.com/2026/08/deepseek-r2/", "published": H(8),
             "content": "DeepSeek has released its next-generation reasoning model, claiming competitive performance on math and coding benchmarks at significantly lower API prices. The model uses a mixture-of-experts architecture and is available via API and open weights."},
            {"source_id": "hn_ai", "title": "DeepSeek R2: open-weight reasoning model, API price cut 40%",
             "url": "https://news.ycombinator.com/item?id=deepseek-r2", "published": H(7),
             "content": "Hacker News discussion on DeepSeek R2. Community highlights: open weights, 40% price cut, strong coding benchmark results, and comparisons with leading Western models."},
            {"source_id": "jiqizhixin", "title": "DeepSeek 发布新一代推理模型 R2，API 价格下调 40%",
             "url": "https://www.jiqizhixin.com/articles/deepseek-r2", "published": H(6),
             "content": "DeepSeek 发布新一代推理模型 R2，采用 MoE 架构，数学与代码能力对标国际头部模型，API 价格下调约 40%，并同步开源权重，引发国内开发者社区热议。"},
        ],
        "data": {
            "title": "DeepSeek 发布推理模型 R2：开源权重 + API 降价 40%，推理成本再探底",
            "category": "模型发布",
            "summary": "DeepSeek 新一代推理模型 R2 发布：MoE 架构、数学与代码能力对标头部模型，API 价格下调约 40% 且开源权重，推理成本继续下探，对应用侧成本结构影响显著。",
            "sections": {
                "overview": "推理模型（reasoning model）的竞争正从「能力比拼」转向「成本比拼」。DeepSeek R2 延续开源 + 低价路线，在保持数学/代码竞争力的同时把 API 价格再砍 40%，进一步压低企业接入大模型推理能力的门槛。对产品团队而言，这意味着「能不能用得起」的天平再次向国内模型倾斜。",
                "key_points": [
                    "R2 采用混合专家（MoE）架构，激活参数远小于总参数量",
                    "数学与代码 benchmark 对标国际头部推理模型",
                    "API 价格较上代下调约 40%，推理成本再探底",
                    "同步开源权重，支持私有化部署",
                    "社区反馈集中在长推理链稳定性与生态工具链",
                ],
                "deep_dive": {
                    "concept": "MoE（Mixture of Experts，混合专家）架构",
                    "content": "大白话：一个超大的模型拆成很多「专家小组」，每次提问只唤醒最相关的几个小组，而不是全员出动，省电又省时间。技术原理：MoE 在 Transformer 中把 FFN 层替换为多个并行的 expert 网络，由路由网络（router）按 token 动态选择 top-k 个 expert 计算，从而在总参数量巨大的情况下保持单次推理成本可控。类比：一家大医院有很多科室，你挂哪个科就看哪个科，而不是让全院医生都来会诊。",
                },
                "impact": {
                    "users": "开发者和企业可以用更低的成本接入强推理能力，批量/长链路 agent 任务的经济性显著改善。",
                    "pm": "推理成本下降会直接改变产品的计费模型与功能取舍——原本「不舍得用」的深度分析功能现在可以默认开启；做多模型路由时应把价格纳入路由权重。",
                    "industry": "开源 + 低价组合持续压缩闭源模型的溢价空间，模型层竞争进入成本绞杀阶段。",
                },
                "risks": [
                    "benchmark 成绩与实际业务效果存在差距（多源确认能力，但体验待验证）",
                    "MoE 架构在部分长上下文任务上的稳定性仍需观察",
                    "「降价 40%」为官方定价，实际折扣与区域差异需以账单为准",
                ],
            },
            "diagram": {
                "title": "MoE 推理一次请求的路径",
                "steps": [
                    ["输入 Token", "用户提问"],
                    ["路由网络", "选择 top-k 专家"],
                    ["专家小组计算", "并行处理该 Token"],
                    ["结果融合", "拼接输出"],
                    ["生成回答", "低激活成本"],
                ],
            },
            "terms": [
                {"term": "推理模型", "en": "Reasoning Model", "explanation": "先「想清楚再回答」的模型，擅长数学、代码、逻辑链问题，代价是更慢、更贵。", "analogy": "做题时先打草稿再写答案的学霸。", "difficulty": "easy"},
                {"term": "MoE", "en": "Mixture of Experts", "explanation": "混合专家架构：多个专家子网络 + 路由选择，降低单次推理成本。", "analogy": "大医院分科室，看哪个科挂哪个科。", "difficulty": "medium"},
                {"term": "开源权重", "en": "Open Weights", "explanation": "模型参数公开可下载，可私有化部署，但训练数据与代码通常不公开。", "analogy": "给你一份菜谱（权重），但后厨（训练过程）不开放参观。", "difficulty": "medium"},
                {"term": "API 定价", "en": "Token Pricing", "explanation": "按输入/输出 token 数量计费的模型调用价格，是模型选型的核心成本指标。", "analogy": "按字数收费的翻译服务，字数越多越贵。", "difficulty": "easy"},
            ],
            "confidence": {"multi_source": True, "notes": "R2 发布、MoE 架构、API 降价为多源确认；benchmark 具体数值为厂商公布，属单源口径。"},
        },
    },
    # ============ 3. 开源多模态框架（开源项目） ============
    {
        "group": [
            {"source_id": "huggingface", "title": "Announcing OpenVLM 2.0: a fully open multimodal framework with LoRA fine-tuning",
             "url": "https://huggingface.co/blog/openvlm-2", "published": H(12),
             "content": "Hugging Face announces OpenVLM 2.0, a fully open multimodal framework. It supports image, video and audio input, LoRA fine-tuning, and 4-bit quantization, enabling deployment on consumer GPUs."},
            {"source_id": "marktechpost", "title": "OpenVLM 2.0: Open-source multimodal LLM framework with 4-bit quantization support",
             "url": "https://www.marktechpost.com/2026/08/openvlm-2/", "published": H(10),
             "content": "MarkTechPost covers OpenVLM 2.0: unified multimodal encoder, LoRA support, 4-bit quantization, runs on a single 24GB GPU. The framework is positioned as an accessible alternative to closed multimodal APIs."},
        ],
        "data": {
            "title": "开源多模态框架 OpenVLM 2.0 发布：支持图/视频/音频，单卡可跑",
            "category": "开源项目",
            "summary": "Hugging Face 发布开源多模态框架 OpenVLM 2.0：统一编码图像/视频/音频输入，支持 LoRA 微调与 4-bit 量化，24GB 单卡即可部署，降低多模态应用落地门槛。",
            "sections": {
                "overview": "多模态能力正在从「调用 API」走向「本地自建」。OpenVLM 2.0 的价值在于把图像、视频、音频统一进一个开源框架，并通过 LoRA + 量化把部署门槛压到消费级显卡。对中小企业而言，多模态应用不再必然依赖云厂商的封闭接口。",
                "key_points": [
                    "统一多模态编码器，一次处理图像/视频/音频",
                    "支持 LoRA 参数高效微调，无需全量训练",
                    "4-bit 量化后可在 24GB 单卡运行",
                    "Apache 2.0 协议开源，社区生态完整",
                    "定位为闭源多模态 API 的开源替代",
                ],
                "deep_dive": {
                    "concept": "量化（Quantization）",
                    "content": "大白话：模型参数像高清照片，文件太大传不动；量化就是把它压缩成「标清版」，占内存少、跑得快，画质损失可控。技术原理：把权重从 16/32 位浮点数压缩到 4/8 位整数，配合校准集减少精度损失，显著降低显存占用与推理延迟。类比：把 4K 电影压成 1080P，手机也能流畅播放。",
                },
                "impact": {
                    "users": "开发者可在本地离线运行多模态模型，数据不出内网，适配数据敏感型行业。",
                    "pm": "多模态 + 本地部署的组合打开了一批新场景（客服质检、内容审核、文档解析），产品方案里可以把「本地多模态」作为差异化卖点。",
                    "industry": "开源框架 + 消费级硬件正在削弱云多模态 API 的垄断，模型层进一步商品化。",
                },
                "risks": [
                    "4-bit 量化在多模态任务上可能有精度损失（多源提及，幅度待实测）",
                    "视频理解能力与商业闭源模型仍有差距",
                    "开源项目依赖社区维护，长期稳定性需评估",
                ],
            },
            "diagram": {
                "title": "本地多模态应用架构",
                "steps": [
                    ["多模态输入", "图/视频/音频"],
                    ["统一编码器", "转特征向量"],
                    ["LoRA 微调层", "按业务定制"],
                    ["量化推理", "4-bit 低显存"],
                    ["应用输出", "离线部署"],
                ],
            },
            "terms": [
                {"term": "多模态", "en": "Multimodal", "explanation": "模型能同时理解文字、图像、声音等多种信息形态。", "analogy": "一个人既会看、又会听、还能读，而不是只会读文字。", "difficulty": "easy"},
                {"term": "LoRA", "en": "Low-Rank Adaptation", "explanation": "参数高效微调技术，只训练一小部分附加参数即可适配业务。", "analogy": "给成品衣服加几个口袋（小改动），不用整件重做。", "difficulty": "hard"},
                {"term": "量化", "en": "Quantization", "explanation": "压缩模型精度以降低显存与算力需求，代价是少量精度损失。", "analogy": "高清图压成标清图，省空间、加载快。", "difficulty": "medium"},
            ],
            "confidence": {"multi_source": True, "notes": "框架能力、LoRA/量化支持为多源确认；benchmark 效果为项目方公布。"},
        },
    },
    # ============ 4. 论文：机器人扩散策略（论文前沿） ============
    {
        "group": [
            {"source_id": "arxiv_ro", "title": "Diffusion Policy 2.0: Scaling visuomotor policy learning with action chunking and streaming",
             "url": "https://arxiv.org/abs/2608.xxxxx", "published": H(15),
             "content": "A new paper introduces Diffusion Policy 2.0, scaling visuomotor policy learning. Key contributions: action chunking with streaming inference, unified transformer backbone, and a dataset scaling study showing performance improves with data volume. The approach achieves state-of-the-art on simulated and real robot manipulation benchmarks."},
        ],
        "data": {
            "title": "论文前沿：Diffusion Policy 2.0 发布，机器人操作策略「以数据换能力」",
            "category": "论文前沿",
            "summary": "新论文提出 Diffusion Policy 2.0：统一 Transformer 骨干 + 动作分块流式推理，实验证明机器人操作能力随数据规模持续提升，为具身智能的「Scaling Law」再添证据。",
            "sections": {
                "overview": "具身智能领域最受关注的问题之一：机器人策略是否也存在「规模法则」？Diffusion Policy 2.0 用数据扩展实验给出积极回答——统一架构 + 更多数据，操作成功率持续上升。这意味着数据采集（遥操作、仿真）将成为具身智能的核心壁垒。",
                "key_points": [
                    "统一 Transformer 骨干，替代此前的 CNN/MLP 混合结构",
                    "动作分块（action chunking）+ 流式推理，兼顾精度与实时性",
                    "系统数据规模实验：数据量提升 10 倍，成功率持续提升",
                    "在模拟与真实机器人操作基准上达到 SOTA",
                    "为「机器人策略也存在 Scaling Law」提供证据",
                ],
                "deep_dive": {
                    "concept": "扩散策略（Diffusion Policy）",
                    "content": "大白话：把「该怎么做动作」当成「从噪声里一点点还原一张清晰的动作图」来求解，每一步都比上一部更接近正确答案。技术原理：扩散模型先学会把动作序列逐步加噪成高斯噪声，推理时从噪声反向去噪生成动作轨迹；相比直接回归，能更好地拟合多峰的动作分布（同一个指令可以有多种合理做法）。类比：画家先画一团糊的草稿，再一层层细化成清晰画作。",
                },
                "impact": {
                    "users": "机器人厂商可获得更强的操作策略基座，降低自研策略的门槛。",
                    "pm": "「数据规模决定能力」意味着产品策略上要优先投资数据采集管线；评估机器人供应商时，其数据规模与采集闭环能力比算法炫技更重要。",
                    "industry": "具身智能的竞争焦点正从算法创新转向数据工程与算力，形成新的数据飞轮壁垒。",
                },
                "risks": [
                    "论文结果来自特定基准与任务集，真实场景泛化性需验证",
                    "流式推理在低算力边缘设备上的部署成本未在论文中展开",
                    "单源报道（arXiv 论文），尚未经同行评议",
                ],
            },
            "diagram": {
                "title": "扩散策略训练-推理流程",
                "steps": [
                    ["采集示范数据", "遥操作/仿真"],
                    ["加噪训练", "动作逐步加噪"],
                    ["学去噪", "从噪声还原动作"],
                    ["推理生成", "反向去噪出轨迹"],
                    ["执行", "机械臂跟随"],
                ],
            },
            "terms": [
                {"term": "扩散模型", "en": "Diffusion Model", "explanation": "通过「加噪→学去噪」生成数据的模型，是图像生成与机器人策略的共同底座。", "analogy": "从一团马赛克逐步还原成清晰照片。", "difficulty": "hard"},
                {"term": "模仿学习", "en": "Imitation Learning", "explanation": "从人类示范数据中学习行为策略，机器人界的「照猫画虎」。", "analogy": "看师傅示范一百遍，学会自己干。", "difficulty": "easy"},
                {"term": "Scaling Law", "en": "规模法则", "explanation": "模型/数据规模增大时，能力持续提升的规律，是「大力出奇迹」的科学表述。", "analogy": "题库刷得越多，考试分越高。", "difficulty": "medium"},
            ],
            "confidence": {"multi_source": False, "notes": "单源报道：arXiv 预印本，未经同行评议。"},
        },
    },
    # ============ 5. 具身智能融资（行业动态） ============
    {
        "group": [
            {"source_id": "venturebeat", "title": "Embodied AI startups raised record $1.2B in Q2 as humanoid race heats up",
             "url": "https://venturebeat.com/ai/embodied-ai-funding-q2/", "published": H(20),
             "content": "VentureBeat reports embodied AI startups raised a record $1.2B in Q2, driven by humanoid robot makers and foundation-model-for-robots startups. Investors cite the VLA convergence and falling hardware costs as key catalysts."},
            {"source_id": "36kr", "title": "具身智能 Q2 融资创新高：人形机器人赛道吸金 12 亿美元",
             "url": "https://36kr.com/p/embodied-ai-q2", "published": H(18),
             "content": "据 36kr 报道，具身智能赛道 Q2 融资额创历史新高，人形机器人整机与机器人大模型公司最受资本追捧，投资机构认为 VLA 技术收敛与硬件成本下降是主要催化因素。"},
        ],
        "data": {
            "title": "具身智能 Q2 融资破纪录：12 亿美元涌入，人形机器人成资本焦点",
            "category": "行业动态",
            "summary": "具身智能赛道 Q2 融资额创历史新高（约 12 亿美元），人形机器人整机与「机器人大模型」公司最受追捧，VLA 技术收敛与硬件成本下降被视为核心催化。",
            "sections": {
                "overview": "资本正在用真金白银为「具身智能是 AI 下一个主战场」投票。Q2 融资破纪录背后是两个技术信号：VLA 路线收敛让投资人看到技术确定性，硬件成本下降让「量产」从 PPT 走向可计算。行业进入「整机 + 模型」双主线竞赛。",
                "key_points": [
                    "Q2 具身智能融资约 12 亿美元，创单季新高",
                    "人形机器人整机与机器人大模型公司最受追捧",
                    "VLA 技术路线收敛被视为关键催化剂",
                    "硬件成本（传感器、执行器）下降推动量产预期",
                    "一级市场估值分化加剧，头部标的争夺激烈",
                ],
                "deep_dive": {
                    "concept": "具身智能的商业化路径",
                    "content": "大白话：具身智能公司怎么赚钱？目前主要有三条路——卖整机（人形/机械臂）、卖大脑（机器人大模型授权/API）、卖数据（采集标注平台）。技术原理上三条路互相咬合：整机需要大脑，大脑需要数据，数据需要整机采集，形成飞轮。类比：像手机行业，造手机（整机）、做系统（模型）、做生态（数据）都能赚钱，但真正赢家通常是「系统+生态」通吃者。",
                },
                "impact": {
                    "users": "采购方关注点从「演示效果」转向「真实场景 ROI」，客户将要求可量化的部署数据。",
                    "pm": "融资热度不等于产品成熟，做 To B 方案时要警惕供应商「演示很强、交付很弱」；把供应商的数据规模、落地案例、维保体系纳入评估维度。",
                    "industry": "资本涌入将加速行业洗牌，缺乏数据飞轮的团队可能被整合；同时带动传感器、执行器等上游供应链机会。",
                },
                "risks": [
                    "融资额统计口径不同来源有差异（多源确认金额区间，精确值以报告为准）",
                    "高估值与实际商业化收入之间可能存在落差",
                    "「人形」形态是否是最优解仍有争议，部分团队转向专用形态",
                ],
            },
            "diagram": {
                "title": "具身智能商业飞轮",
                "steps": [
                    ["整机出货", "数据采集载体"],
                    ["场景数据", "遥操作/仿真积累"],
                    ["模型迭代", "VLA 能力提升"],
                    ["客户价值", "真实场景 ROI"],
                    ["融资扩大", "投入更多整机与数据"],
                ],
            },
            "terms": [
                {"term": "人形机器人", "en": "Humanoid Robot", "explanation": "外形与运动方式模仿人类的机器人，目标是适配人类环境。", "analogy": "为人类设计的世界里，长得像人、才能处处通用。", "difficulty": "easy"},
                {"term": "一级市场", "en": "Private Market", "explanation": "未上市公司的股权融资市场，投资人与机构在此布局早期项目。", "analogy": "买「未来可能上市的种子公司」的原始股。", "difficulty": "medium"},
                {"term": "数据飞轮", "en": "Data Flywheel", "explanation": "产品产生数据 → 数据提升模型 → 模型提升产品 → 更多数据的正循环。", "analogy": "滚雪球：雪越多滚得越大，越大粘的雪越多。", "difficulty": "medium"},
            ],
            "confidence": {"multi_source": True, "notes": "融资规模区间为多源确认；具体公司名单与估值细节部分属单源报道。"},
        },
    },
]


def main():
    init_db()
    cfg = load_config()
    db = SessionLocal()
    try:
        # 1. 同步 Source 表
        for s in cfg["sources"]:
            src = db.get(Source, s["id"])
            if src is None:
                db.add(Source(id=s["id"], name=s["name"], type=s.get("type", "rss"),
                              url=s.get("url", ""), category=s.get("category", "media"),
                              enabled=s.get("enabled", True)))
            else:
                src.name, src.url, src.category, src.enabled = s["name"], s.get("url", ""), s.get("category", "media"), s.get("enabled", True)
        db.commit()

        # 2. 灌入演示资讯
        created = 0
        for item in DEMO_NEWS:
            news = create_news_from_overview(db, item["group"], item["data"])
            created += 1
            print(f"  ✓ [{news.category}] {news.title[:40]}…")
        print(f"\n演示数据灌入完成：{created} 条资讯（含概念解释与逻辑图）。")
    finally:
        db.close()


if __name__ == "__main__":
    main()
