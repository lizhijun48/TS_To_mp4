"""pytest 共享 fixtures 与配置。"""
import os
import sys

import pytest

# 确保 src 在导入路径中（兼容直接运行 pytest）
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture(scope="session")
def test_key():
    """返回固定的 16 字节测试密钥。"""
    return bytes(range(16))


@pytest.fixture(scope="session")
def test_iv_zero():
    """返回全零 16 字节 IV。"""
    return bytes(16)


@pytest.fixture
def temp_ts_file(tmp_path):
    """创建一个最小的合法 TS 文件（188 字节 × 8 包，sync byte 0x47）。"""

    def _make(filename="segment.ts", packets=8, with_sync=True):
        path = tmp_path / filename
        pkt = bytearray(188)
        if with_sync:
            pkt[0] = 0x47
        for i in range(1, 188):
            pkt[i] = (i * 13) & 0xFF
        # 使用大小写确保在 Windows 上也创建成功
        with open(str(path), "wb") as f:
            f.write(bytes(pkt) * packets)
        return str(path)

    return _make


def pytest_configure(config):
    """pytest 初始化配置钩子。"""
    config.addinivalue_line("markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
