# TS → MP4 工具箱 (ts2mp4-toolkit) v2.0

把本地下载的 TS 视频源（含 AES 加密分片）批量解密、合并为单个 MP4。
纯命令行、零云端依赖，适合归档与批量处理。

> 由旧版单文件脚本 `TS_To_mp4_*.py` 重构而来：拆分模块、IV 可配置、FFmpeg 启动前检测。

## 功能
- 自动扫描根目录下的多个视频源文件夹（每子文件夹 = 一个视频）
- 对每个 `<视频源>/index/` 目录里的 `.ts` 分片做**自然排序**后合并，避免片段颠倒
- 若存在 `.key`，先用 **AES-CBC** 解密，再合并
- **IV 自动识别**：优先用显式 `--iv`，否则自动从 `index.m3u8` 的 `#EXT-X-KEY` 读取 IV，
  并用首片校验（TS 同步字节 `0x47`）自动选出正确的 IV；都没有时才回退 `IV=key`（兼容旧源）。
  **绝大多数 HLS 流无需手动传 `--iv`**。
- 合并后默认把源缓存文件夹移入**系统回收站**（可 `--keep-source` 保留）
- `tqdm` 进度条；中文 / 空格 / 特殊字符目录名兼容

## 推荐目录结构
```
D:/index/                    # 根目录（-i 指向这里）
├── S1/                     # 第一个视频源文件夹
│   ├── index/              # ts 文件
│   │   ├── 0001.ts
│   │   └── 0002.ts
│   └── S1.key              # 加密 key（可与 index 同级，或放在 index 内/子目录）
├── S2/
│   ├── index/
│   │   ├── 0001.ts
│   │   └── 0002.ts
│   └── S2.key
└── ...
```

> 未指定 `--key` 时，会自动递归搜索每个视频源的 `index` 目录**及其同级目录**（如 `S1/`）下所有 `.key` 文件，找到即用。

## 安装
```bat
cd d:\00_Projects\ts2mp4-toolkit
pip install -r requirements.txt
```
并安装 **FFmpeg** 且加入系统 `PATH`（或运行时用 `--ffmpeg` 指定路径）。

## 用法
```bat
rem 方式 0（最方便）：图形界面，双击即用，无需命令行 / PyCharm
python run.py --gui
rem 或直接双击 start_gui.bat

rem 方式 1：交互式（运行时手动选目录）
python run.py

rem 方式 2：指定根目录，自动处理全部，输出到指定目录
python run.py -i D:/index -o D:/output --no-interactive

rem 方式 3：处理单个 index 目录
python run.py --single -i D:/index/S1/index -o D:/out/S1.mp4

rem 自定义 IV（十六进制，16 字节）；一般无需传，会自动从 m3u8 读取
python run.py -i D:/index --iv 00000000000000000000000000000000

rem 自定义 IV（来自文件）
python run.py -i D:/index --iv D:/index/iv.bin

rem 保留源目录（不进回收站）
python run.py -i D:/index --keep-source
```

> IV 省略时：`--iv` 显式 > `index.m3u8` 的 `EXT-X-KEY` IV（自动）> `IV=key`（默认）。
> 程序会用首片解密结果自动校验，选错 IV 也不会静默产出花屏文件。

## IV 说明（v2.0 新增）
AES-CBC 的 IV 长度必须为 16 字节。三种解析方式：
- **省略 `--iv`** → IV 沿用 key（兼容旧源，绝大多数情况）
- `--iv <十六进制>` → 如 `0000...0000`（32 个十六进制字符 = 16 字节）
- `--iv <文件路径>` → 读取该文件内容作为 IV

若 key / IV 长度非法，启动即报错提示，不会静默产出坏文件。

## 项目结构
```
ts2mp4-toolkit/
├── src/
│   ├── decrypt.py     # AES-CBC 解密 / 自然排序 / IV 解析
│   ├── merge.py       # FFmpeg concat 合并 + FFmpeg 检测
│   ├── scanner.py     # 目录扫描 / 文件名清洗
│   ├── cleanup.py     # 跨平台回收站
│   ├── process.py     # 编排：单目录 / 批量处理
│   └── cli.py         # 命令行入口
├── tests/             # 单元测试（解密 / IV / 排序 / 清洗 / 合并）
├── examples/
│   └── make_and_run_sample.py  # 用户视角端到端样例
├── requirements.txt
├── run.py             # 启动入口
└── start.bat
```

## 验证
```bat
rem 单元测试（合并测试在无 FFmpeg 时自动跳过）
python -m pytest tests/ -q

rem 端到端样例（需 FFmpeg）：造假 key 加密分片并跑通全链路
python examples/make_and_run_sample.py
```

## 与旧版脚本的差异
| 项 | 旧版 | v2.0 |
|---|---|---|
| 结构 | 单文件 470 行 | `src/` 按职责拆分 |
| IV | 硬编码 = key | `--iv` 可配置（hex / 文件）|
| FFmpeg | 缺失时抛底层异常 | 启动前检测并中文提示 |
| key 校验 | 无 | 长度非 16/24/32 即报错 |
| 测试 | 无 | `tests/` + 端到端样例 |

## 打包为 Windows exe

使用 PyInstaller 打包成独立可执行文件（用户无需安装 Python）。

```bat
pip install pyinstaller
pyinstaller ts2mp4.spec
```

- 产物在 `dist\ts2mp4\ts2mp4.exe`（单目录模式，含图形界面）。
- 运行 `build.bat` 会**自动**从系统 PATH 复制 `ffmpeg.exe` 到 `dist\ts2mp4\`；
  若 PATH 中没有 ffmpeg，请手动把 `ffmpeg.exe` 放到 `dist\ts2mp4\`（与 exe 同目录）。
  程序优先在同目录查找 ffmpeg（见 `src/merge.py` 的 `check_ffmpeg`），目标机无需配置 PATH。
- 双击 `dist\ts2mp4\ts2mp4.exe` 即可打开图形界面使用（无需安装 Python / PyCharm）。

用法（打包后）：

```bat
ts2mp4.exe -i D:/index -o D:/output --no-interactive
ts2mp4.exe -i D:/index --iv 00000000000000000000000000000000
```

> 说明：当前为单目录打包（便于捆绑 ffmpeg）。若想要单个 exe 文件，可改用
> `pyinstaller --onefile --console run.py`，但需自行处理 ffmpeg 的释放逻辑（从
> 临时目录 `_MEIPASS` 写出后再调用）。

