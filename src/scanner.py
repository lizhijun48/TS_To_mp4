"""目录扫描：安全 glob、发现视频源文件夹、清洗输出文件名。"""
from __future__ import annotations

import glob
import os
from typing import List, Tuple

from .decrypt import natural_sort_key

StrPath = str | os.PathLike


def glob_files(directory: StrPath, pattern: str) -> list[str]:
    """安全匹配文件，兼容包含方括号、空格等特殊字符的目录名。"""
    escaped_dir = glob.escape(str(directory))
    return glob.glob(os.path.join(escaped_dir, pattern))


def safe_filename(name: str, max_len: int = 100) -> str:
    """清洗文件名中的非法字符，并压缩连续下划线。"""
    # 替换非字母数字/空格/连字符/下划线的字符
    clean = "".join(
        c if c.isalnum() or c in (" ", "-", "_") else "_" for c in name
    ).strip()

    # 压缩连续下划线
    while "__" in clean:
        clean = clean.replace("__", "_")

    # 清洗后若不含任何字母数字（如 "!!!" -> "_"），回退为 "video"
    if not any(c.isalnum() for c in clean):
        clean = "video"

    if len(clean) > max_len:
        clean = clean[:max_len].rstrip()
    return clean


def discover_video_dirs(root_dir: StrPath) -> list[str]:
    """返回根目录下的子文件夹名列表（一个子文件夹即一个视频源）。"""
    root_dir = os.path.abspath(str(root_dir))
    entries = os.listdir(root_dir)
    return [d for d in entries if os.path.isdir(os.path.join(root_dir, d))]


def find_key_files(index_dir: StrPath, recursive: bool = True) -> list[str]:
    """查找 index 目录下的加密密钥(.key)文件。

    自动覆盖：
    - index_dir 本身及其所有子文件夹（递归）
    - index_dir 的父级目录（即与 index 同级的视频源文件夹，如 S1/）及其所有子文件夹
    这样即使 .key 放在 index 的同级文件夹（如 S1/key.key 而非 S1/index/key.key）
    也能被自动找到。

    recursive=False 时仅在 index_dir 直接子级查找（保持旧版行为）。
    """
    index_dir = str(index_dir)
    roots = [index_dir]
    parent = os.path.dirname(os.path.abspath(index_dir))
    # 父级存在且不同于自身时，额外搜索父级（覆盖与 index 同级的 .key）
    if parent and os.path.abspath(parent) != os.path.abspath(index_dir):
        roots.append(parent)

    found: list[str] = []
    for r in roots:
        escaped = glob.escape(r)
        pattern = os.path.join(escaped, "**", "*.key") if recursive else os.path.join(escaped, "*.key")
        found.extend(glob.glob(pattern, recursive=recursive))
    # 去重并稳定排序
    return sorted(set(found))


def scan_index(index_dir: StrPath) -> tuple[list[str], list[str]]:
    """扫描 index 目录，返回 (已自然排序的 ts 文件列表, key 文件列表)。

    key 文件自动递归搜索 index 及其同级（视频源文件夹）下的所有 .key 文件。
    """
    ts_files = sorted(glob_files(index_dir, "*.ts"), key=natural_sort_key)
    key_files = find_key_files(index_dir, recursive=True)
    return ts_files, key_files
