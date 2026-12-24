"""命令行入口。stdout 只给 MCP 协议用，别的输出一律走 stderr。"""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="tieba-search",
        description="给 AI 用的百度贴吧检索 MCP 服务器，走 stdio。平时由 AI 客户端启动，不用自己运行。",
    )
    parser.add_argument("--version", action="version", version=f"tieba-search {__version__}")
    parser.add_argument("--verbose", action="store_true", help="把每次请求记到 stderr，排查问题时用")
    arguments = parser.parse_args()

    if not sys.stderr.isatty():
        # 客户端会把 stderr 存成日志，按 UTF-8 读。中文 Windows 默认写的是 GBK。
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    if arguments.verbose:
        logging.getLogger("tieba_search").setLevel(logging.DEBUG)
    if sys.stdin.isatty():
        print(
            "tieba-search 已启动，正在等 AI 客户端连接。它不是给人直接用的，"
            "接入办法见 https://github.com/infinityf4p/tieba-search 。按 Ctrl+C 退出。",
            file=sys.stderr,
        )

    # 放在这里再导入，--help 和 --version 才不用等。
    from .server import create_server

    try:
        create_server().run("stdio")
    except KeyboardInterrupt:
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
