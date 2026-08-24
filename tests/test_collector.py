"""采集器测试 — PDF 源支持与标题提取"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.collector import _extract_pdf_title  # noqa: E402


def test_extract_pdf_title_normal():
    text = "\nThe 10 Themes Defining AI\nEngineering in 2026\n\nDistilled from 50 expert talks"
    assert _extract_pdf_title(text) == "The 10 Themes Defining AI"


def test_extract_pdf_title_skips_page_markers():
    text = "\nPage 3\nwww.example.com\nReport Title Here\nSome body text"
    assert _extract_pdf_title(text) == "Report Title Here"


def test_extract_pdf_title_fallback():
    assert _extract_pdf_title("") == "AI Engineer 行业报告"
    assert _extract_pdf_title("  \n\n  ") == "AI Engineer 行业报告"
