"""解密 / IV 解析 / 加密-解密往返测试。无需 FFmpeg。"""
from src.decrypt import (
    decrypt_file, encrypt_file, load_key, natural_sort_key, resolve_iv,
)


def test_natural_sort_key() -> None:
    names = ["ts10.ts", "ts2.ts", "ts1.ts"]
    assert sorted(names, key=natural_sort_key) == ["ts1.ts", "ts2.ts", "ts10.ts"]


def test_load_key_length_check(tmp_path) -> None:
    bad = tmp_path / "bad.key"
    bad.write_bytes(b"short")
    try:
        load_key(str(bad))
        assert False, "应当因长度非法而抛错"
    except ValueError:
        pass


def test_resolve_iv_default_equals_key(test_key) -> None:
    assert resolve_iv(None, test_key) == test_key


def test_resolve_iv_hex(test_key) -> None:
    assert resolve_iv("00" * 16, test_key) == bytes(16)


def test_resolve_iv_file(tmp_path, test_key) -> None:
    iv_file = tmp_path / "iv.bin"
    iv_file.write_bytes(bytes(16))
    assert resolve_iv(str(iv_file), test_key) == bytes(16)


def test_resolve_iv_bad_length(test_key) -> None:
    try:
        resolve_iv("00", test_key)
        assert False
    except ValueError:
        pass


def test_encrypt_decrypt_roundtrip(tmp_path) -> None:
    plain = tmp_path / "plain.bin"
    # 使用固定 key + IV（非全零默认）
    key = bytes(range(16))
    iv = bytes(16)  # 全零 IV

    with open(str(plain), "wb") as f:
        f.write(bytes(1024))

    enc_dir = tmp_path / "enc"
    dec_dir = tmp_path / "dec"
    enc_path = encrypt_file(str(plain), key, iv, str(enc_dir))
    dec_path = decrypt_file(enc_path, key, iv, str(dec_dir))

    assert open(str(plain), "rb").read() == open(dec_path, "rb").read()
