# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（单目录、控制台程序）。

构建：pyinstaller ts2mp4.spec
产物：dist/ts2mp4/ts2mp4.exe
注意：需将 ffmpeg.exe 复制到 dist/ts2mp4/ 与 exe 同目录。
"""
import sys

block_cipher = None

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'src', 'src.decrypt', 'src.merge', 'src.scanner',
        'src.cleanup', 'src.process', 'src.cli', 'src.gui',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ts2mp4',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_tracebacks=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ts2mp4',
)
