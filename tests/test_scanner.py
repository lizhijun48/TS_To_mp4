"""扫描 / 文件名清洗测试。无需 FFmpeg。"""
from src.scanner import safe_filename


def test_safe_filename_strips_special_chars():
    name = "[视频流]CCTV-462 这是一个视频TS源文件29：密钥KEY文件"
    out = safe_filename(name)
    assert "[" not in out and "]" not in out and "：" not in out
    assert "CCTV-462" in out


def test_safe_filename_compresses_underscores():
    assert "__" not in safe_filename("a::b##c")


def test_safe_filename_empty_fallback():
    assert safe_filename("!!!") == "video"


def test_safe_filename_max_len():
    long = "x" * 200
    assert len(safe_filename(long)) <= 100
