"""DeepSeek 链路小规模验证：4 源 → 采集 → 去重 → 前 4 组 AI 整合 → 打印 → 清理。

用法：
  python scripts/verify_deepseek.py          # 验证后自动清理
  python scripts/verify_deepseek.py --keep   # 保留本次验证产物

依赖 .env 中 DEEPSEEK_API_KEY；未配置则自动降级 Mock 并给出提示。
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai.providers.router import get_provider, configured
from app.database import SessionLocal, init_db
from app.models import News, RawItem, UpdateLog
from app.services.collector import collect
from app.services.deduper import group_items
from app.services.summarizer import (fallback_news, materialize,
                                     summarize_group_offline)

VERIFY_SOURCES = ["hn_ai", "techcrunch", "arxiv_ai", "theverge"]
JOB_ID = f"verify-{datetime.now().strftime('%H%M%S')}"


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--keep", action="store_true", help="保留验证产物")
    opts = args.parse_args()

    init_db()
    session = SessionLocal()
    created_news_ids: list[int] = []
    try:
        if not configured("batch"):
            print("⚠️  未配置 DEEPSEEK_API_KEY，将使用 Mock 降级（仅验证链路，非真实 AI 输出）\n")
        else:
            print("✅ DeepSeek Key 已配置，将调用真实模型\n")

        print(f"[1/4] 采集 {len(VERIFY_SOURCES)} 个源 (max_items=5/源)…")
        results = collect(session, JOB_ID, max_items=5, only_source_ids=VERIFY_SOURCES)
        raw_total = sum(v["kept"] for v in results.values())
        print(f"      原始条目: {raw_total}")
        for sid, st in results.items():
            flag = "" if st["error"] is None else f" ⚠️ {st['error']}"
            print(f"      {sid}: 抓取 {st['fetched']} → 保留 {st['kept']}{flag}")

        items = session.query(RawItem).filter_by(job_id=JOB_ID).all()
        groups = group_items(items)
        print(f"\n[2/4] 去重聚类: {len(items)} 条 → {len(groups)} 组")

        provider = get_provider("batch")
        print(f"\n[3/4] AI 整合前 {min(4, len(groups))} 组…")
        for g in groups[:4]:
            ov = summarize_group_offline(provider, g, JOB_ID)
            if ov:
                news = materialize(session, g, ov, JOB_ID)
                created_news_ids.append(news.id)
                print(f"      ✅ [{news.category}] {news.title[:50]} (概念 {len(ov['concepts'])} 个, 可信度 {ov['confidence']})")
            else:
                fb = fallback_news(session, g, JOB_ID)
                created_news_ids.append(fb.id)
                print(f"      ⚠️  AI 整合失败 → 本地降级: {fb.title[:50]}")
        session.commit()

        print("\n[4/4] 验证结果：")
        if created_news_ids:
            from app.models import Concept
            for nid in created_news_ids:
                n = session.get(News, nid)
                concepts = session.query(Concept).filter_by(news_id=nid).count()
                print(f"      news#{nid} | {n.category} | 概念 {concepts} 个 | 可信度 {n.confidence}")
        print("\n✅ 链路验证完成。")
        print("   提示：POST /api/update/trigger 可手动触发一次完整更新（27 源全量）。")
    finally:
        if not opts.keep:
            session.query(Concept).filter(Concept.news_id.in_(created_news_ids)).delete(
                synchronize_session=False) if created_news_ids else None
            if created_news_ids:
                session.query(News).filter(News.id.in_(created_news_ids)).delete(synchronize_session=False)
            session.query(RawItem).filter_by(job_id=JOB_ID).delete()
            session.query(UpdateLog).filter_by(job_id=JOB_ID).delete()
            session.commit()
            print("（已自动清理验证产物）")
        session.close()


if __name__ == "__main__":
    main()
