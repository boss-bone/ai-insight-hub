"""去重模块单元测试"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services import deduper  # noqa: E402


def _item(source_id, title, url):
    return {"source_id": source_id, "title": title, "url": url, "content": "", "published": None}


class TestTitleSimilarity:
    def test_same_title(self):
        assert deduper.title_similarity("OpenAI 发布新模型", "OpenAI 发布新模型") == 1.0

    def test_similar_news(self):
        a = "Unitree G2 humanoid robot VLA launch"
        b = "Unitree G2 humanoid robot VLA launch event"
        assert deduper.title_similarity(a, b) > 0.85

    def test_different_topics(self):
        a = "DeepSeek releases reasoning model"
        b = "Apple reports quarterly earnings"
        assert deduper.title_similarity(a, b) < 0.6

    def test_punctuation_insensitive(self):
        assert deduper.title_similarity("A: B — C", "A B C") == 1.0


class TestGroupItems:
    def test_same_url_groups(self):
        items = [
            _item("a", "Title One", "https://x.com/1"),
            _item("b", "Title One (different wording)", "https://x.com/1"),
        ]
        groups = deduper.group_items(items)
        assert len(groups) == 1
        assert len(groups[0]) == 2

    def test_similar_titles_groups(self):
        items = [
            _item("a", "Unitree G2 humanoid robot VLA launch", "https://x.com/a"),
            _item("b", "Unitree G2 humanoid robot VLA launch event", "https://y.com/b"),
        ]
        groups = deduper.group_items(items)
        assert len(groups) == 1

    def test_distinct_stories_stay_separate(self):
        items = [
            _item("a", "OpenAI releases new model", "https://x.com/1"),
            _item("b", "Tesla robotaxi expansion", "https://y.com/2"),
        ]
        groups = deduper.group_items(items)
        assert len(groups) == 2

    def test_existing_titles_filtered(self):
        items = [_item("a", "OpenAI releases new model", "https://x.com/1")]
        groups = deduper.group_items(items, existing_news_titles={"OpenAI releases new model"})
        assert len(groups) == 0

    def test_priority_sort(self):
        """组内排序：官方源优先于媒体源"""
        items = [
            _item("techcrunch", "Company X releases product", "https://x.com/1"),
            _item("openai", "Company X releases product", "https://x.com/1"),
        ]
        groups = deduper.group_items(items)
        assert groups[0][0]["source_id"] == "openai"
