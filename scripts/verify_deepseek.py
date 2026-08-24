"""DeepSeek 接入验证脚本 — 小规模真实采集 + AI 整合，验证「外文翻译 + 深度解读 + 概念标注」

用法: ./.venv/bin/python scripts/verify_deepseek.py
验证后自动清理写入库的测试条目，不污染演示数据。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal  # noqa: E402
from app.models import Concept, News, RawItem  # noqa: E402
from app.services import collector, deduper, summarizer  # noqa: E402

# 验证用源：3 个英文源（验证翻译）+ 1 个中文源（验证多源整合）
WANTED = ["openai", "techcrunch", "arxiv_ro", "jiqizhixin"]
MAX_GROUPS = 4  # 只整合前 4 组，控制 token 消耗


async def verify():
    cfg = json.load(open(Path(__file__).resolve().parent.parent / "config.json", encoding="utf-8"))
    sources = [s for s in cfg["sources"] if s["id"] in WANTED]
    print(f"验证源: {[s['id'] for s in sources]}")
    print(f"DeepSeek Key: {'已配置' if __import__('app.config', fromlist=['settings']).settings.deepseek_api_key else '未配置'}")

    db = SessionLocal()
    job_id = f"verify_{int(time.time())}"
    # 记录验证前最大 news id，验证后清理
    max_before = db.query(News.id).order_by(News.id.desc()).first()
    max_before = max_before[0] if max_before else 0
    t0 = time.time()

    # ---- 采集 ----
    stats = await collector.collect(db, job_id=job_id, sources=sources)
    print(f"\n[采集] {stats['ok_sources']} 源成功 / {stats['fail_sources']} 失败, raw={stats['raw_items']} 条, {round(time.time()-t0, 1)}s")

    raw_items = [
        {"source_id": r.source_id, "title": r.title, "url": r.url, "content": r.content or "", "published": r.fetched_at}
        for r in db.query(RawItem).filter(RawItem.job_id == job_id).all()
    ]
    existing = deduper.load_existing_news_titles(db)
    groups = deduper.group_items(raw_items, existing)
    print(f"[去重] {len(raw_items)} 条 → {len(groups)} 组，取前 {MAX_GROUPS} 组做 AI 整合验证...")

    # ---- AI 整合 ----
    passed = 0
    for i, g in enumerate(groups[:MAX_GROUPS]):
        try:
            news = await summarizer.summarize_group(g)
            # summarize_group 内部 session commit 后对象属性过期（expire_on_commit），
            # 不能直接访问返回对象；改为从当前 session 查询本次新增的 news
            fresh = db.query(News).filter(News.id > max_before).order_by(News.id.desc()).first()
            if fresh is None:
                print(f"\n整合 #{i+1}: 数据库未新增 news")
                continue
            passed += 1
            conf = json.loads(fresh.confidence or "{}")
            diagram = json.loads(fresh.diagram or "{}")
            terms = db.query(Concept).filter(Concept.news_id == fresh.id).all()
            print(f"\n===== 整合 #{i+1}（{len(g)} 个来源）=====")
            print(f"标题    : {fresh.title}")
            print(f"分类    : {fresh.category} | 多源: {fresh.multi_source} | 质量分: {fresh.quality_score}")
            print(f"摘要    : {fresh.summary[:160]}")
            print(f"可信度  : {conf.get('notes', '')[:70]}")
            print(f"概念({len(terms)}): " + "; ".join(f"{t.term}({t.en})[{t.difficulty}]" for t in terms[:4]))
            print(f"逻辑图  : {len(diagram.get('steps', []))} 步")
            body_preview = fresh.body.replace("\n", " ")[:200]
            print(f"正文预览: {body_preview}")
        except Exception as e:  # noqa: BLE001
            print(f"\n整合 #{i+1} 失败: {type(e).__name__}: {str(e)[:150]}")

    # ---- 清理验证数据 ----
    db.query(RawItem).filter(RawItem.job_id == job_id).delete()
    news_ids = [r[0] for r in db.query(News.id).filter(News.id > max_before).all()]
    if news_ids:
        db.query(Concept).filter(Concept.news_id.in_(news_ids)).delete(synchronize_session=False)
        db.query(News).filter(News.id.in_(news_ids)).delete(synchronize_session=False)
    db.commit()
    db.close()
    print(f"\n[完成] {passed}/{MAX_GROUPS} 组 AI 整合成功，耗时 {round(time.time()-t0, 1)}s（验证数据已清理）")


if __name__ == "__main__":
    asyncio.run(verify())
