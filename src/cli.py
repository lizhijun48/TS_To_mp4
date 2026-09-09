"""命令行入口：解析参数并编排处理流程。"""
from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from .merge import check_ffmpeg
from .process import process_directory, process_multiple_directories


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    p = argparse.ArgumentParser(
        description="TS 分片批量解密 / 合并为 MP4 工具 v2.0",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("-i", "--input", default=None,
                   help="视频源根目录（每个子文件夹为一个视频）。省略则运行时手动输入")
    p.add_argument("-o", "--output", default=None,
                   help="输出 MP4 文件目录，默认保存到输入根目录下")
    p.add_argument("--single", action="store_true",
                   help="处理单个 index 目录（兼容旧版调用方式）")
    p.add_argument("--no-interactive", action="store_true",
                   help="非交互模式，跳过手动选择，自动处理全部文件夹")
    p.add_argument("--key", default=None,
                   help="密钥文件路径；不指定则自动递归搜索 index 及其同级（视频源）目录下所有 .key 文件")
    p.add_argument("--iv", default=None,
                   help="IV：十六进制串或 IV 文件路径；省略则 IV=key（兼容旧源）")
    p.add_argument("--ffmpeg", default="ffmpeg",
                   help="FFmpeg 可执行文件路径（或命令名）")
    p.add_argument("--keep-source", action="store_true",
                   help="处理后保留源目录（默认移入回收站）")
    p.add_argument("--no-progress", action="store_true",
                   help="关闭 tqdm 进度条")
    p.add_argument("--gui", action="store_true",
                   help="启动图形界面（无需命令行/PyCharm，双击即用）")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    """命令行主入口，返回 0 表示成功、非 0 表示失败。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    # GUI 模式
    if args.gui:
        from .gui import main as gui_main
        return gui_main()

    # 检查 FFmpeg
    try:
        check_ffmpeg(args.ffmpeg)
    except RuntimeError as e:
        print(str(e))
        return 1

    # 获取输入目录
    if not args.input:
        user_root = input("请输入视频源根目录路径: ").strip()
        if not user_root:
            print("根目录路径不能为空，程序退出")
            return 1
        args.input = user_root

    show_progress = not args.no_progress

    try:
        if args.single:
            _handle_single(args, show_progress)
        else:
            process_multiple_directories(
                args.input, output_base_dir=args.output,
                interactive=not args.no_interactive,
                key_path=args.key, iv=args.iv,
                keep_source=args.keep_source,
                show_progress=show_progress, ffmpeg=args.ffmpeg,
            )
    except FileNotFoundError as e:
        print(f"\n文件路径错误: {str(e)}")
        return 1
    except Exception as e:
        print(f"\n程序运行异常: {str(e)}")
        return 1
    return 0


def _handle_single(args: argparse.Namespace, show_progress: bool) -> None:
    """处理 --single 单目录模式。"""
    if args.output:
        if args.output.endswith(".mp4"):
            output_file = args.output
        else:
            output_file = os.path.join(args.output, "output.mp4")
    else:
        parent_dir = os.path.dirname(os.path.abspath(args.input)) or os.getcwd()
        default_name = os.path.basename(parent_dir) or "output"
        output_file = os.path.join(parent_dir, f"{default_name}.mp4")

    if os.path.exists(output_file):
        print(f"已存在输出文件，跳过: {output_file}")
        return

    process_directory(args.input, output_file,
                      key_path=args.key, iv=args.iv,
                      show_progress=show_progress, ffmpeg=args.ffmpeg)


if __name__ == "__main__":
    sys.exit(main())
