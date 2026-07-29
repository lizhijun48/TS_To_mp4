"""用户视角端到端样例：用假 key 造 3 个加密 TS 分片，走完整解密+合并流程。

用途：
- 验证全链路（扫描/解密/IV/合并）在无真实视频源时也能跑通；
- 作为回归演示，配合 pytest 之外的「肉眼可见」执行过程。

依赖 FFmpeg（合并步骤需要）。运行：python examples/make_and_run_sample.py
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.decrypt import encrypt_file  # noqa: E402

# 用一个确定性的 16 字节 key（避免依赖随机，便于复现）
KEY = bytes(range(16))
IV = bytes(16)  # 16 字节全 0，演示「自定义 IV」路径

from src.process import process_directory  # noqa: E402
from src.merge import check_ffmpeg  # noqa: E402


def main():
    try:
        check_ffmpeg()
    except RuntimeError as e:
        print(str(e))
        return 1

    root = tempfile.mkdtemp(prefix="ts2mp4_sample_")
    index_dir = os.path.join(root, "Demo视频", "index")
    os.makedirs(index_dir)
    enc_dir = os.path.join(index_dir, "_enc_tmp")

    # 1) 造 3 个明文分片并加密（加密产物放到独立临时目录，避免与明文同名被误删）
    for i in range(3):
        plain = os.path.join(index_dir, f"{i:04d}.txt")
        with open(plain, "wb") as f:
            f.write(f"这是第 {i} 个 TS 分片的示例内容".encode("utf-8"))
        enc = encrypt_file(plain, KEY, IV, enc_dir)
        os.remove(plain)  # 删除明文
        os.rename(enc, os.path.join(index_dir, f"{i:04d}.ts"))
    if os.path.isdir(enc_dir):
        os.rmdir(enc_dir)

    # 2) 写密钥文件（让自动发现路径生效）
    with open(os.path.join(index_dir, "Demo视频.key"), "wb") as f:
        f.write(KEY)

    out = os.path.join(root, "Demo视频.mp4")
    print(f"[sample] 已生成加密 TS 分片于: {index_dir}")
    # 3) 走真实处理流程，明确指定自定义 IV
    process_directory(index_dir, out, iv="00" * 16, show_progress=True)
    print(f"[sample] 输出文件大小: {os.path.getsize(out)} 字节")
    print("[sample] 全链路验证通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
