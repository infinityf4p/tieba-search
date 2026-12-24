"""给 test_stdio.py 启动的：真的走 stdio，连的是假贴吧。"""

from fake_tieba import demo

from tieba_search.server import create_server

if __name__ == "__main__":
    create_server(demo().transport).run("stdio")
