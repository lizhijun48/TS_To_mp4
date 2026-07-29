"""编排层：把扫描 / 解密 / 合并 / 清理串成单次与批量任务。"""
from __future__ import annotations

import os
import shutil
from typing import List, Optional, Sequence

from tqdm import tqdm

from .cleanup import move_to_trash
from .decrypt import (decrypt_file, is_valid_ts_header, load_key,
                       parse_m3u8_iv, resolve_iv)
from .merge import merge_ts_files
from .scanner import discover_video_dirs, safe_filename, scan_index

StrPath = str | os.PathLike


def _cleanup_temp_dir(temp_dir: StrPath) -> None:
    """安全清空并删除临时目录。"""
    if not os.path.exists(temp_dir):
        return
    for fname in os.listdir(temp_dir):
        try:
            os.remove(os.path.join(temp_dir, fname))
        except OSError:
            pass
    try:
        os.rmdir(temp_dir)
    except OSError:
        pass


def process_directory(index_dir: StrPath, output_file: StrPath,
                      key_path: Optional[str] = None, iv: Optional[str] = None,
                      show_progress: bool = True, ffmpeg: str = "ffmpeg") -> None:
    """处理单个 index 目录：自动选 IV 后解密再合并为 MP4。

    IV 选择策略（无需用户手传 --iv）：
      1. 显式 --iv（最高优先，手动覆盖）
      2. 自动从 m3u8 解析的 EXT-X-KEY IV
      3. 默认 IV = key（兼容旧源）
    并用首片解密结果校验（TS 同步字节 0x47），自动选中能产出合法 TS 的 IV。
    """
    index_dir = str(index_dir)
    output_file = str(output_file)

    ts_files, key_files = scan_index(index_dir)
    if not ts_files:
        raise FileNotFoundError(f"目录中未找到 TS 文件: {index_dir}")

    total = len(ts_files)
    temp_dir = os.path.join(index_dir, "_decrypted")
    os.makedirs(temp_dir, exist_ok=True)

    try:
        if key_files or key_path:
            key = load_key(key_path) if key_path else load_key(key_files[0])

            # 候选 IV 顺序：显式 > m3u8 自动解析 > key(默认)
            candidates: list[tuple[str, bytes]] = []
            if iv is not None:
                candidates.append(("自定义", resolve_iv(iv, key)))
            m3u8_iv = parse_m3u8_iv(index_dir)
            if m3u8_iv is not None:
                candidates.append(("m3u8自动", m3u8_iv))
            candidates.append(("key(默认)", key))

            # 用首片验证，自动选出能解密出合法 TS 的 IV
            chosen_desc, actual_iv = candidates[-1]
            for desc, cand_iv in candidates:
                test_out = decrypt_file(ts_files[0], key, cand_iv, temp_dir)
                if is_valid_ts_header(test_out):
                    chosen_desc, actual_iv = desc, cand_iv
                    break
                os.remove(test_out)

            print(f"检测到加密密钥，正在解密 {total} 个分片 (IV={chosen_desc})...")

            iterator = tqdm(ts_files, desc="解密TS分片") if show_progress else ts_files
            decrypted = []
            for ts in iterator:
                decrypted.append(decrypt_file(ts, key, actual_iv, temp_dir))
            ts_files = decrypted
        else:
            print(f"未发现密钥，直接合并 {total} 个分片...")

        merge_ts_files(ts_files, output_file, ffmpeg=ffmpeg)
        print(f"\n转换完成: {os.path.abspath(output_file)}")
    finally:
        _cleanup_temp_dir(temp_dir)


def select_directories(subdirs: Sequence[str]) -> list[str]:
    """交互式让用户选择要处理的目录（单/范围/all/quit）。"""
    print("\n发现以下视频文件夹:")
    for i, subdir in enumerate(subdirs, 1):
        print(f"{i}. {subdir}")
    print("\n请选择要处理的文件夹:")
    print("- 输入数字选择单个文件夹 (例如: 1)")
    print("- 输入数字范围选择多个文件夹 (例如: 1-3)")
    print("- 输入 'all' 处理所有文件夹")
    print("- 输入 'quit' 退出")

    while True:
        choice = input("\n您的选择: ").strip().lower()
        if choice == "quit":
            return []
        if choice == "all":
            return list(subdirs)
        if "-" in choice:
            try:
                start, end = map(int, choice.split("-"))
                if 1 <= start <= end <= len(subdirs):
                    return list(subdirs[start - 1:end])
                print("范围无效，请重新输入")
            except ValueError:
                print("格式错误，请使用格式如 '1-3'")
            continue
        try:
            index = int(choice)
            if 1 <= index <= len(subdirs):
                return [subdirs[index - 1]]
            print("数字超出范围，请重新输入")
        except ValueError:
            print("请输入有效的数字、范围或 'all'")


def process_multiple_directories(root_dir: StrPath,
                                  output_base_dir: Optional[str] = None,
                                  interactive: bool = True,
                                  key_path: Optional[str] = None,
                                  iv: Optional[str] = None,
                                  keep_source: bool = False,
                                  show_progress: bool = True,
                                  ffmpeg: str = "ffmpeg") -> None:
    """批量处理根目录下的多个视频源文件夹。"""
    root_dir = os.path.abspath(str(root_dir))
    if not output_base_dir:
        output_base_dir = root_dir
    else:
        output_base_dir = os.path.abspath(output_base_dir)
        os.makedirs(output_base_dir, exist_ok=True)

    subdirs = discover_video_dirs(root_dir)
    if not subdirs:
        raise FileNotFoundError(f"根目录中未找到子文件夹: {root_dir}")

    if interactive:
        selected = select_directories(subdirs)
        if not selected:
            print("用户取消操作")
            return
        subdirs = selected

    total_video = len(subdirs)
    processed_count = 0
    for vid_idx, subdir_name in enumerate(subdirs, start=1):
        video_dir = os.path.join(root_dir, subdir_name)
        index_dir = os.path.join(video_dir, "index")
        print(f"\n{'=' * 20} 视频总进度 {vid_idx}/{total_video} {'=' * 20}")
        print(f"当前处理文件夹：{subdir_name}")

        if not os.path.exists(index_dir):
            print(f"跳过 '{subdir_name}': 未找到 index 目录")
            continue

        ts_files, _ = scan_index(index_dir)
        if not ts_files:
            print(f"跳过 '{subdir_name}': index 目录中未找到 TS 文件")
            continue

        out_name = safe_filename(subdir_name)
        output_file = os.path.join(output_base_dir, f"{out_name}.mp4")
        if os.path.exists(output_file):
            print(f"已存在输出 MP4，跳过：{output_file}")
            continue

        try:
            process_directory(index_dir, output_file, key_path=key_path,
                              iv=iv, show_progress=show_progress, ffmpeg=ffmpeg)
            processed_count += 1
            if not keep_source:
                try:
                    move_to_trash(video_dir)
                    print(f"已将源缓存文件夹移至回收站: {video_dir}")
                except Exception as e:
                    print(f"警告: 无法将源文件夹移到回收站: {e}")
        except Exception as e:
            print(f"处理 '{subdir_name}' 时出错: {str(e)}")
            continue

    print(f"\n{'=' * 20} 全部任务执行结束 {'=' * 20}")
    print(f"成功处理视频：{processed_count}/{total_video} 个")
