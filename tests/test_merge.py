"""合并测试：仅在检测到 FFmpeg 时运行（否则跳过）。"""
import os
import shutil
import subprocess

import pytest

from src.merge import check_ffmpeg, merge_ts_files


def _make_valid_ts(path: str) -> None:
    """使用 FFmpeg 生成一个最小合法 MPEG-TS 文件（含实际视频流）。

    回避手工构造 PAT/PMT 的复杂性，直接让 FFmpeg 生成两帧关键帧。
    """
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=black:s=16x16:d=0.5,format=yuv420p",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-f", "mpegts", path,
        ],
        check=True, capture_output=True,
    )


@pytest.fixture(scope="module")
def ffmpeg():
    """返回可用的 FFmpeg 路径；不可用时跳过整个模块。"""
    if not shutil.which("ffmpeg"):
        pytest.skip("未安装 FFmpeg，跳过合并测试")
    try:
        return check_ffmpeg("ffmpeg")
    except RuntimeError:
        pytest.skip("未安装 FFmpeg，跳过合并测试")


def test_merge_creates_mp4(tmp_path, ffmpeg):
    seg1 = str(tmp_path / "seg001.ts")
    seg2 = str(tmp_path / "seg002.ts")
    _make_valid_ts(seg1)
    _make_valid_ts(seg2)

    out = str(tmp_path / "out.mp4")
    merge_ts_files([seg1, seg2], out, ffmpeg=ffmpeg)

    assert os.path.exists(out) and os.path.getsize(out) > 0
