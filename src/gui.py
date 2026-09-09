"""图形界面：双击即用，无需命令行 / PyCharm / 手动传 IV。

用法：
    python run.py --gui        # 源码方式
    ts2mp4.exe --gui           # 打包后
"""
from __future__ import annotations

import builtins
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from typing import Any, Callable

from .process import process_directory, process_multiple_directories

# 重定义标准 print 函数的类型别名
PrintFunc = Callable[[str], None]


class App:
    """TS → MP4 工具箱主窗口。"""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("TS → MP4 工具箱")
        root.geometry("700x520")
        root.minsize(600, 400)

        # 输入目录行
        tk.Label(root, text="视频源目录:").grid(
            row=0, column=0, sticky="w", padx=8, pady=6)
        self.input_var = tk.StringVar()
        tk.Entry(root, textvariable=self.input_var, width=62).grid(
            row=0, column=1, padx=4)
        tk.Button(root, text="选择", command=self._pick_input).grid(
            row=0, column=2, padx=4)

        # 输出目录行
        tk.Label(root, text="输出目录:").grid(
            row=1, column=0, sticky="w", padx=8, pady=6)
        self.output_var = tk.StringVar()
        tk.Entry(root, textvariable=self.output_var, width=62).grid(
            row=1, column=1, padx=4)
        tk.Button(root, text="选择", command=self._pick_output).grid(
            row=1, column=2, padx=4)

        # 密钥文件行（可选；留空则自动搜索 index 及其同级目录下的 .key）
        tk.Label(root, text="密钥文件(可选):").grid(
            row=2, column=0, sticky="w", padx=8, pady=6)
        self.key_var = tk.StringVar()
        tk.Entry(root, textvariable=self.key_var, width=62).grid(
            row=2, column=1, padx=4)
        tk.Button(root, text="选择", command=self._pick_key).grid(
            row=2, column=2, padx=4)

        # 选项复选框
        self.single_var = tk.BooleanVar()
        tk.Checkbutton(
            root, text="仅处理单个 index 目录（否则批量处理其下所有视频）",
            variable=self.single_var,
        ).grid(row=3, column=0, columnspan=3, sticky="w", padx=8)

        self.keep_var = tk.BooleanVar()
        tk.Checkbutton(
            root, text="保留源文件（不移到回收站）",
            variable=self.keep_var,
        ).grid(row=4, column=0, columnspan=3, sticky="w", padx=8)

        # 开始按钮
        self.start_btn = tk.Button(
            root, text="开始转换", width=16, height=1,
            command=self._start, bg="#2e8b57", fg="white",
        )
        self.start_btn.grid(row=5, column=1, pady=8)

        # 日志区域
        self.log = scrolledtext.ScrolledText(root, state="disabled", height=18)
        self.log.grid(row=6, column=0, columnspan=3, padx=8, pady=8, sticky="nsew")

        # 布局权重
        root.grid_rowconfigure(5, weight=1)
        root.grid_columnconfigure(1, weight=1)

        # 初始提示
        self._log_line("提示：IV 会自动从 m3u8 读取，无需手动设置。")
        self._log_line("选择目录后点击【开始转换】即可。\n")

    # ------------------------------------------------------------------
    # UI 交互
    # ------------------------------------------------------------------
    def _pick_input(self) -> None:
        d = filedialog.askdirectory()
        if d:
            self.input_var.set(d)

    def _pick_output(self) -> None:
        d = filedialog.askdirectory()
        if d:
            self.output_var.set(d)

    def _pick_key(self) -> None:
        f = filedialog.askopenfilename(
            filetypes=[("密钥文件", "*.key"), ("所有文件", "*.*")])
        if f:
            self.key_var.set(f)

    def _log_line(self, text: str) -> None:
        """向日志区域追加一行文本（线程安全地操作 Tk 控件）。"""
        def _write():
            self.log.configure(state="normal")
            self.log.insert("end", text + "\n")
            self.log.configure(state="disabled")
            self.log.see("end")
        # 确保在主线程执行 Tk 操作
        self.root.after(0, _write)

    # ------------------------------------------------------------------
    # 任务调度
    # ------------------------------------------------------------------
    def _start(self) -> None:
        in_dir = self.input_var.get().strip()
        if not in_dir or not os.path.isdir(in_dir):
            messagebox.showerror("错误", "请先选择有效的视频源目录")
            return
        self.start_btn.configure(state="disabled")
        threading.Thread(
            target=self._run,
            args=(in_dir, self.output_var.get().strip(),
                  self.key_var.get().strip()),
            daemon=True,
        ).start()

    def _run(self, in_dir: str, out_dir: str, key_path: str) -> None:
        old_print = builtins.print
        builtins.print = self._log_line
        try:
            key_path = key_path or None
            if self.single_var.get():
                if not out_dir:
                    out_dir = os.path.dirname(os.path.abspath(in_dir))
                output_file = (
                    out_dir if out_dir.endswith(".mp4")
                    else os.path.join(out_dir, "output.mp4")
                )
                process_directory(in_dir, output_file, key_path=key_path,
                                  show_progress=False)
            else:
                process_multiple_directories(
                    in_dir, output_base_dir=out_dir or None,
                    interactive=False, key_path=key_path,
                    keep_source=self.keep_var.get(),
                    show_progress=False,
                )
            self._log_line("\n===== 全部完成 =====")
        except Exception as e:
            self._log_line(f"\n出错: {e}")
        finally:
            builtins.print = old_print
            self.start_btn.configure(state="normal")


def main() -> int:
    """启动 GUI 主循环。"""
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    main()
