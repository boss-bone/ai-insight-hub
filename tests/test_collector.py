"""采集器单测（6 用例）：关键词过滤 / 时间窗 / HTML 清洗 / RSS 解析 / 入库去重。"""
import datetime
import time
import types

from app.services.collector import (collect, keyword_hit, parse_datetime,
                                    parse_since, strip_html)


class TestFilter:
    def test_keyword_hit_english(self):
        assert keyword_hit("OpenAI releases GPT-5", ["AI", "LLM"]) is True
        assert keyword_hit("Weather report for tomorrow", ["AI", "LLM"]) is False

    def test_keyword_hit_chinese(self):
        assert keyword_hit("人工智能进入新阶段", ["人工智能"]) is True
        assert keyword_hit("今日菜谱推荐", ["人工智能"]) is False

    def test_strip_html(self):
        assert strip_html("<p>Hello <b>World</b></p>") == "Hello World"
        assert strip_html("") == ""


class TestTime:
    def test_parse_datetime(self):
        dt = parse_datetime(time.struct_time((2026, 8, 19, 10, 0, 0, 0, 0, -1)))
        assert dt == datetime.datetime(2026, 8, 19, 10, 0)

    def test_parse_since(self):
        assert parse_since("2026-08-01") == datetime.datetime(2026, 8, 1, 0, 0)
        assert parse_since("") is None
        assert parse_since("bad-date") is None


class TestRssFetch:
    def test_fetch_rss_keyword_and_time_filter(self, monkeypatch):
        _RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel>
          <item><title>OpenAI launches new model</title>
            <link>https://example.com/a/1</link>
            <description>Great AI news for everyone</description>
            <pubDate>Tue, 19 Aug 2026 10:00:00 GMT</pubDate></item>
          <item><title>Weather update</title>
            <link>https://example.com/a/2</link>
            <description>Rainy day in Beijing</description>
            <pubDate>Mon, 18 Aug 2026 08:00:00 GMT</pubDate></item>
        </channel></rss>"""

        class FakeResp:
            content = _RSS

            def raise_for_status(self):
                pass

        class FakeClient:
            def __init__(self, *a, **k):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            def get(self, url):
                return FakeResp()

        monkeypatch.setattr(
            "app.services.collector.httpx", types.SimpleNamespace(Client=FakeClient)
        )
        from app.services.collector import _fetch_source

        items, err = _fetch_source(
            {"id": "t", "url": "https://example.com/feed", "type": "rss"}, None, 10, ["OpenAI"]
        )
        assert err is None
        assert len(items) == 1  # Weather 被关键词过滤
        assert items[0]["title"] == "OpenAI launches new model"
        assert items[0]["published"] == datetime.datetime(2026, 8, 19, 10, 0)


class TestCollect:
    def test_collect_writes_and_url_dedup(self, monkeypatch, db_session):
        fake_items = [
            {"title": "AI news A", "url": "https://x/1", "content": "c1", "published": None},
            {"title": "AI news B", "url": "https://x/2", "content": "c2", "published": None},
        ]

        def fake_fetch(source, since_dt, max_items, keywords):
            return fake_items, None

        monkeypatch.setattr("app.services.collector._fetch_source", fake_fetch)
        srcs = [{"id": "s1", "type": "rss", "url": "https://x", "name": "S1",
                 "category": "media", "enabled": True}]

        r1 = collect(db_session, "job-t1", since="2026-08-01", max_items=10,
                     concurrency=2, keywords=[], sources=srcs)
        assert r1["s1"]["kept"] == 2

        # 第二次同 URL 应全部去重（库内去重）
        r2 = collect(db_session, "job-t2", since="2026-08-01", max_items=10,
                     concurrency=2, keywords=[], sources=srcs)
        assert r2["s1"]["kept"] == 0
