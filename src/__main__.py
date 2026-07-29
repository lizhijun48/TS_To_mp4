"""支持通过 python -m src 启动 CLI。"""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
