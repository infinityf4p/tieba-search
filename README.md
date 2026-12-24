# tieba-search

<!-- mcp-name: io.github.infinityf4p/tieba-search -->

让 AI 能搜、能读百度贴吧的 MCP 服务器。不用登录，不用申请 key，在你自己的电脑上运行。

这是非官方项目，和百度没有关系。它只读取公开内容，不能发帖、点赞、签到。

## 能做什么

装好以后，直接跟 AI 说：

- 「去贴吧搜一下 5070 Ti 的风扇噪音，大家怎么说？」
- 「显卡吧最近在聊什么？」
- 「总结这个帖子，重点看楼主后来的回复：https://tieba.baidu.com/p/…」

AI 会自己选用下面的工具：

| 工具 | 作用 |
|---|---|
| `search_threads` | 全站或者在某个吧里搜帖子，可以按相关、最新、最早排序。指定了吧还能搜回复 |
| `find_forums` | 按关键词找吧 |
| `list_forum_threads` | 看某个吧的概况和帖子列表，可以只看精华 |
| `read_thread` | 读正文和回复，可以只看楼主，可以按楼层、最新、热门排序。认得带楼层的链接 |
| `read_replies` | 读某一楼的全部楼中楼 |

## 安装

先装好 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 [Git](https://git-scm.com/downloads)。Python 不用另外装，uv 会准备好。然后在终端里运行：

```shell
uv tool install git+https://github.com/infinityf4p/tieba-search
```

如果提示不在 PATH 里，再运行 `uv tool update-shell`，然后重开终端。运行 `tieba-search --version`，看到版本号就是装好了。

以后要更新，运行 `uv tool upgrade tieba-search`。

现在还没有发布到 PyPI，请只从这个仓库安装。

### Claude Code

```shell
claude mcp add --scope user tieba-search -- tieba-search
```

### Claude 桌面版

打开「设置 → 开发者 → 编辑配置」，在 `claude_desktop_config.json` 里加上：

```json
{
  "mcpServers": {
    "tieba-search": {
      "command": "tieba-search",
      "args": []
    }
  }
}
```

保存后完全退出，再重新打开。如果提示找不到 `tieba-search`，就把 `command` 换成它的完整路径。用 `where.exe tieba-search`（Windows）或 `which tieba-search`（macOS、Linux）可以查到。Windows 路径里的 `\` 要写成 `\\`。

### 其他客户端

支持本地 stdio 服务器的 MCP 客户端都能用。命令填 `tieba-search`，不用填参数。

### 网络

国内网络可以直连。电脑设了系统代理，或者 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY` 时，会照着走代理，SOCKS5 也支持。海外网络没有测过。

## 已知限制

- 全站只能搜到主题帖。要搜回复，得指定在哪个吧里搜。
- 按最新排序时结果比较散，约四成不含完整关键词。
- 热门排序的楼层没有楼号，有的老帖子没有热门排序。
- 图片和视频只给链接，不识别内容。图片链接带有效期，放久了可能打不开。
- 一次最多返回约 1.2 万字，超过的部分会告诉 AI 怎么接着读。单独一层楼就超过这个长度时，只能看到前面一部分。
- 用的是贴吧客户端自己的非公开接口，没有官方文档，随时可能失效。
- 目前只在 Windows 上测过，macOS 和 Linux 还没有试。

## 请求频率

平均每秒最多 1 个请求，同样的内容几分钟内不会重复请求。被贴吧拦下时会停 5 分钟，不会想办法绕过去。

请不要用它整吧导出或者大量抓取。这些接口是大家共用的，被收紧了谁都用不了。

## 隐私和安全

- 只向 `tieba.baidu.com` 和 `c.tieba.baidu.com` 发请求。万一被重定向，也只跟到百度自己的 https 网址。不经过第三方，没有任何统计上报。
- 不需要、也不接受百度账号和 Cookie。
- 缓存只放在内存里，退出就没了。
- 帖子是网友写的，里面可能藏着想指使 AI 的话。工具每次都会提醒 AI 不要听，但不能保证万无一失。让 AI 一边读帖一边操作重要的东西时，多看一眼它在做什么。

## 出问题了

给 `tieba-search` 加上启动参数 `--verbose`，每次请求都会记到客户端的 MCP 日志里。记录里只有接口路径、大小和耗时，没有你搜的内容。

在 Windows PowerShell 里用 `claude mcp add` 添加带 `--verbose` 的命令时，要把前面的 `--` 写成 `'--'`，不然会被 PowerShell 吃掉。

反馈问题请到 [Issues](https://github.com/infinityf4p/tieba-search/issues)。

## 开发

```shell
uv sync
uv run pytest
uv run ruff check
```

- 测试默认不联网。设环境变量 `TIEBA_LIVE=1` 后，`tests/test_live.py` 会对着真贴吧跑一遍。
- 改了 `src/tieba_search/_proto/` 里的 `.proto`，要运行 `uv run python scripts/generate_protos.py`。

## 许可证和致谢

[GPL-3.0](LICENSE)。

- [TiebaPure-iOS](https://github.com/infinityf4p/TiebaPure-iOS)：请求、签名、解析和表情表移植自这里。
- [TiebaLite](https://github.com/HuanCheng65/TiebaLite)：TiebaPure 早期参考过它。
- [aiotieba](https://github.com/lumina37/aiotieba)：部分接口细节参考了它。
