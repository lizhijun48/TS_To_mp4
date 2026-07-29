"""AES-CBC 解密 TS 分片，含自然排序与 IV 解析工具。

设计要点：
- 自然排序：数字按数值而非字典序，避免 98/979/980 这类片段顺序错乱。
- IV 可配置：旧源多为 IV == key；部分 HLS 流的 IV 是 16 字节 0 或来自
  m3u8 的 #EXT-X-KEY:IV=。这里把 IV 抽出来，由 resolve_iv 统一解析。
"""
from __future__ import annotations

import glob
import os
import re
from typing import List, Optional, Union

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

BLOCK_SIZE: int = AES.block_size  # AES 块大小固定为 16 字节

StrPath = Union[str, os.PathLike]


def natural_sort_key(s: str) -> list[Union[int, str]]:
    """自然排序键：切分数字段按数值排序，解决字典序导致的片段颠倒。"""
    return [int(text) if text.isdigit() else text.lower()
            for text in re.split(r'([0-9]+)', s)]


def load_key(key_path: StrPath) -> bytes:
    """加载 16/24/32 字节的 AES 密钥，并校验长度。"""
    with open(key_path, 'rb') as f:
        key = f.read()
    if len(key) not in (16, 24, 32):
        raise ValueError(
            f"密钥长度 {len(key)} 字节非法，AES 仅支持 16/24/32 字节"
        )
    return key


def _parse_hex_or_file(iv_arg: str, key: bytes) -> bytes:
    """将 --iv 参数解析为 16 字节 IV（内部辅助）。"""
    if os.path.isfile(iv_arg):
        with open(iv_arg, 'rb') as f:
            return f.read()
    try:
        return bytes.fromhex(iv_arg)
    except ValueError:
        raise ValueError(f"无法将 --iv 解析为十六进制或文件: {iv_arg}")


def resolve_iv(iv_arg: Optional[str], key: bytes) -> bytes:
    """根据 --iv 参数解析 CBC 模式的 IV。

    - iv_arg 为 None            -> 默认沿用 key 作为 IV（兼容旧源）
    - iv_arg 指向一个存在的文件 -> 读取该文件内容作为 IV
    - 否则                     -> 当作十六进制字符串解析（如 '0000...0000'）

    返回规范为 16 字节（AES 块大小）。
    """
    if iv_arg is None:
        return key

    iv = _parse_hex_or_file(iv_arg, key)

    if len(iv) != BLOCK_SIZE:
        raise ValueError(
            f"IV 长度 {len(iv)} 字节非法，AES-CBC 的 IV 必须为 {BLOCK_SIZE} 字节"
        )
    return iv


def parse_m3u8_iv(index_dir: StrPath, block_size: int = BLOCK_SIZE) -> Optional[bytes]:
    """在 index 目录及其父目录查找 *.m3u8，解析 #EXT-X-KEY 中的 IV。

    返回 16 字节 IV（bytes）；未找到或未声明 IV 时返回 None。
    这样无需手动传 --iv，绝大多数 HLS 流可自动正确处理。
    """
    search_dirs = (index_dir, os.path.dirname(index_dir))
    for d in search_dirs:
        pattern = os.path.join(glob.escape(d), "*.m3u8")
        for m3u8_path in glob.glob(pattern):
            try:
                with open(m3u8_path, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
            except OSError:
                continue
            for line in text.splitlines():
                if "EXT-X-KEY" in line and "IV=" in line:
                    m = re.search(r"IV=0x?([0-9A-Fa-f]+)", line)
                    if m:
                        try:
                            iv = bytes.fromhex(m.group(1))
                        except ValueError:
                            continue
                        if len(iv) == block_size:
                            return iv
    return None


def is_valid_ts_header(path: StrPath) -> bool:
    """检查文件首字节是否为 TS 同步字节 0x47（合法分片标志）。

    用于自动校验某个 IV 解密后是否产出合法 TS，从而无需用户手动判断。
    """
    try:
        with open(path, "rb") as fh:
            return fh.read(1) == b"\x47"
    except OSError:
        return False


def decrypt_file(input_path: StrPath, key: bytes, iv: bytes,
                 output_dir: StrPath) -> str:
    """AES-CBC 解密单个文件（IV 与密钥独立），去除 PKCS7 填充后落盘。"""
    cipher = AES.new(key, AES.MODE_CBC, iv=iv)
    os.makedirs(output_dir, exist_ok=True)

    with open(input_path, 'rb') as f:
        encrypted = f.read()

    decrypted = cipher.decrypt(encrypted)

    # 部分流不使用标准 PKCS7 填充，解密失败时保留原样
    try:
        decrypted = unpad(decrypted, BLOCK_SIZE)
    except ValueError:
        pass

    output_path = os.path.join(output_dir, os.path.basename(input_path))
    with open(output_path, 'wb') as f:
        f.write(decrypted)
    return output_path


def encrypt_file(input_path: StrPath, key: bytes, iv: bytes,
                 output_dir: StrPath) -> str:
    """对称加密单个文件，仅用于构造解密往返的测试样例。"""
    cipher = AES.new(key, AES.MODE_CBC, iv=iv)
    os.makedirs(output_dir, exist_ok=True)

    with open(input_path, 'rb') as f:
        data = f.read()

    encrypted = cipher.encrypt(pad(data, BLOCK_SIZE))
    output_path = os.path.join(output_dir, os.path.basename(input_path))
    with open(output_path, 'wb') as f:
        f.write(encrypted)
    return output_path
