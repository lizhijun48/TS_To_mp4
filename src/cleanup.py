"""跨平台回收站清理：优先 send2trash，回退到系统原生实现。"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import shutil
import subprocess
import sys
from typing import Optional

try:
    from send2trash import send2trash as _send2trash
except ImportError:  # send2trash 为可选依赖
    _send2trash = None

StrPath = str | os.PathLike


def move_to_trash(path: StrPath) -> None:
    """将路径移入系统回收站；无可用方案时抛出明确异常。"""
    path = str(path)
    if not os.path.exists(path):
        return

    if _send2trash is not None:
        _send2trash(path)
        return

    if sys.platform.startswith("win"):
        _windows_trash(path)
        return

    if sys.platform == "darwin" and shutil.which("osascript"):
        escaped = os.path.abspath(path).replace('"', '\\"')
        script = f'tell application "Finder" to delete POSIX file "{escaped}"'
        subprocess.run(["osascript", "-e", script], check=True,
                       capture_output=True)
        return

    # Linux 回退：依次尝试 gio / trash-put / kioclient / gvfs-trash
    _trash_commands = (
        ("gio", "trash"),
        ("trash-put",),
        ("kioclient5", "move"),
        ("gvfs-trash",),
    )
    for cmd in _trash_commands:
        if shutil.which(cmd[0]):
            subprocess.run(
                [*cmd, path],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return

    raise RuntimeError(
        "未找到可用的回收站命令，请安装 send2trash 或在 Linux 上安装 "
        "gio/trash-put/gvfs-trash。"
    )


def _windows_trash(path: str) -> None:
    """通过 Windows Shell API 将文件移入回收站。"""

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", ctypes.wintypes.HWND),
            ("wFunc", ctypes.c_uint),
            ("pFrom", ctypes.wintypes.LPCWSTR),
            ("pTo", ctypes.wintypes.LPCWSTR),
            ("fFlags", ctypes.c_uint),
            ("fAnyOperationsAborted", ctypes.wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", ctypes.wintypes.LPCWSTR),
        ]

    FO_DELETE = 3
    FOF_ALLOWUNDO = 0x40
    FOF_NOCONFIRMATION = 0x10

    op = SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = FO_DELETE
    op.pFrom = os.path.abspath(path) + "\0\0"
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION

    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if result != 0:
        raise RuntimeError(f"SHFileOperationW 返回 {result}")
