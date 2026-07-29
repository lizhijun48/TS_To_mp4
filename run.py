"""项目启动入口：以包方式运行 CLI，保证相对导入正常工作。"""
import sys

from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
