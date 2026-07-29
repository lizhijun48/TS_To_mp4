"""用 FFmpeg 将多个 TS 分片合并为单个 MP4。"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import List, Optional, Sequence

from .decrypt import natural_sort_key

StrPath = str | os.PathLike
CmdResult = subprocess.CompletedProcess


def _ffmpeg_candidates(ffmpeg: str) -> list[str]:
    """返回待查找 ffmpeg 的候选路径：同目录（exe/dist）优先于 PATH。"""
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    candidates = [os.path.join(here, ffmpeg), os.path.join(exe_dir, ffmpeg)]
    if os.sep == "\\":
        candidates += [os.path.join(here, ffmpeg + ".exe"),
                       os.path.join(exe_dir, ffmpeg + ".exe")]
    return candidates


def check_ffmpeg(ffmpeg: str = "ffmpeg") -> str:
    """检测 FFmpeg 可执行文件是否可用，返回其路径。

    查找顺序：
    1. 若 ffmpeg 含路径分隔符 -> 直接作为文件路径校验；
    2. 否则优先在 exe 同目录查找（打包后 dist 目录放 ffmpeg.exe 即可）；
    3. 最后回退到系统 PATH（shutil.which）。
    """
    # 含路径分隔符 = 用户指定了具体路径
    has_sep = os.sep in ffmpeg or (os.altsep is not None and os.altsep in ffmpeg)
    if has_sep:
        if os.path.isfile(ffmpeg):
            return ffmpeg
    else:
        for candidate in _ffmpeg_candidates(ffmpeg):
            if os.path.isfile(candidate):
                return candidate
        found = shutil.which(ffmpeg)
        if found:
            return found
    raise RuntimeError(
        "未检测到 FFmpeg。请将 ffmpeg.exe 放在本程序同目录，"
        "或安装 FFmpeg 并加入系统 PATH，或通过 --ffmpeg 指定路径。"
    )


def merge_ts_files(ts_files: Sequence[StrPath], output_path: StrPath,
                   ffmpeg: str = "ffmpeg") -> None:
    """使用 FFmpeg concat demuxer 合并 TS 分片（内置自然排序兜底）。"""
    # 自然排序
    ts_files_sorted = sorted(ts_files, key=lambda p: natural_sort_key(os.path.basename(str(p))))

    # 确保输出目录存在
    output_dir = os.path.dirname(os.path.abspath(str(output_path))) or "."
    os.makedirs(output_dir, exist_ok=True)
    list_path = os.path.join(output_dir, "concat_list.txt")

    with open(list_path, "w", encoding="utf-8") as f:
        for file_path in ts_files_sorted:
            abs_path = os.path.abspath(str(file_path))
            # concat demuxer 的路径：在单引号内直接使用原生路径分隔符。
            # 路径中若含单引号，转义为 '\\''（结束当前引号 + 转义引号 + 重开引号）。
            escaped = abs_path.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")

    try:
        subprocess.run(
            [
                ffmpeg, "-f", "concat", "-safe", "0",
                "-i", list_path,
                "-c", "copy", "-movflags", "+faststart", "-y",
                str(output_path),
            ],
            check=True, stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as e:
        err = e.stderr
        if isinstance(err, bytes):
            err = err.decode("utf-8", errors="ignore")
        raise RuntimeError(f"FFmpeg 合并失败: {err}")
    finally:
        if os.path.exists(list_path):
            os.remove(list_path)
