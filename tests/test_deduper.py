"""去重算法单测（8 用例）：归一化 / 相似度 / URL 精确 / 标题聚类 / 阈值。"""
from app.services.deduper import group_dicts, normalize_title, similarity


class TestNormalize:
    def test_lower_punct(self):
        assert normalize_title("OpenAI 发布 GPT-5!") == normalize_title("openai 发布 gpt5")

    def test_digits_to_n(self):
        assert normalize_title("Model 7 vs Model 8") == normalize_title("Model N vs Model N")


class TestSimilarity:
    def test_same_title_ratio_one(self):
        assert similarity("OpenAI launches new model", "OpenAI launches new model") == 1.0

    def test_different_titles_low_ratio(self):
        assert similarity("weather today in Beijing", "OpenAI launches new reasoning model") < 0.4


class TestGroup:
    def test_url_exact_dedup(self):
        items = [
            {"title": "A", "url": "https://x/1", "published": None},
            {"title": "B (same url)", "url": "https://x/1", "published": None},
        ]
        groups = group_dicts(items)
        assert len(groups) == 1

    def test_title_similarity_cluster(self):
        items = [
            {"title": "OpenAI launches new reasoning model", "url": "https://a/1", "published": None},
            {"title": "OpenAI launches new reasoning model", "url": "https://b/2", "published": None},
            {"title": "Weather update for Beijing", "url": "https://c/3", "published": None},
        ]
        groups = group_dicts(items)
        assert len(groups) == 2
        assert len(groups[0]) == 2  # 前两条同事件合并

    def test_threshold_lower_merges_more(self):
        items = [
            {"title": "OpenAI launches new reasoning model", "url": "https://a/1", "published": None},
            {"title": "OpenAI's new reasoning model arrives", "url": "https://b/2", "published": None},
        ]
        assert len(group_dicts(items, threshold=0.85)) == 2  # 默认阈值不合并
        assert len(group_dicts(items, threshold=0.70)) == 1  # 调低后合并

    def test_empty_and_single(self):
        assert group_dicts([]) == []
        assert len(group_dicts([{"title": "solo", "url": "https://s/1", "published": None}])) == 1
