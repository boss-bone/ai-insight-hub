"""单元测试：清洗与去重算法。"""
import pytest

from backend.processor.cleaner import clean_item, normalize_title, remove_noise, strip_html
from backend.processor.dedup import deduplicate, is_duplicate, title_similarity


class TestCleaner:
    def test_strip_html(self):
        assert strip_html("<p>hello <b>world</b></p>") == "hello world"

    def test_remove_noise(self):
        text = "【Sponsored】点击领取大礼包 这是一条正常内容"
        cleaned = remove_noise(text)
        assert "Sponsored" not in cleaned
        assert "正常内容" in cleaned

    def test_normalize_title(self):
        # 数字归一化为 N，标点/大小写忽略
        assert normalize_title("OpenAI 发布 GPT-5!") == "openai发布gptn" or \
               normalize_title("OpenAI 发布 GPT-5!") == "openai发布gptN"


class TestDedup:
    def test_title_similarity_exact(self):
        assert title_similarity("OpenAI发布GPT-5", "OpenAI发布GPT-5") == 1.0

    def test_title_similarity_similar(self):
        s = title_similarity("OpenAI 发布 GPT-5 大模型", "OpenAI 发布 GPT-5 模型")
        assert s > 0.6

    def test_is_duplicate_threshold(self):
        a = {"title": "OpenAI 发布 GPT-5 大模型", "summary": "OpenAI 发布新一代旗舰模型"}
        b = {"title": "OpenAI 发布 GPT-5 大模型", "summary": "OpenAI 发布新一代旗舰模型"}
        assert is_duplicate(a, b, threshold=0.85) is True

    def test_is_duplicate_distinct(self):
        a = {"title": "OpenAI 发布 GPT-5", "summary": "旗舰模型"}
        b = {"title": "欧盟通过新的人工智能法案", "summary": "监管"}
        assert is_duplicate(a, b, threshold=0.85) is False

    def test_deduplicate_groups(self):
        items = [
            {"title": "Anthropic 发布 Claude 4 大模型", "summary": "新旗舰", "source_id": "a"},
            {"title": "Anthropic 发布 Claude 4 大模型", "summary": "新旗舰", "source_id": "b"},
            {"title": "谷歌推出 Gemini 2 模型", "summary": "多模态", "source_id": "c"},
        ]
        groups = deduplicate(items, threshold=0.85)
        assert len(groups) == 2
        assert len(groups[0]) == 2  # 两条同名合并
