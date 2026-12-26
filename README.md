# tieba-search

<!-- mcp-name: io.github.infinityf4p/tieba-search -->

`tieba-search` 是一个非官方的百度贴吧 MCP 服务器。你可以在 Claude、Codex 等客户端里搜索公开帖子，也可以贴上原帖链接，查看楼主的后续更新和楼中楼。

> 在显卡吧搜一下「5070 Ti 风扇异响」。看看楼主们后来是怎么解决的，附上原帖链接。

服务在本机运行，无需提供百度账号、Cookie 或 API 密钥。所有工具均为只读，不支持发帖、点赞或签到。

## 安装

已在 Windows 和 macOS（Apple 芯片）上测试。Linux 尚未验证。

### 让 AI 帮你安装

把下面这段话发给 Claude Code、Codex 等能在本机执行命令的 AI 助手。

```text
请帮我从 https://github.com/infinityf4p/tieba-search 安装 tieba-search。
按 README 把它接入当前客户端，保留其他 MCP 服务的配置。
装好后用 find_forums 搜索「显卡」，确认能找到显卡吧。
```

验证通过后，可以直接跳到[使用示例](#使用示例)。

### 手动安装

项目尚未发布到 PyPI，请直接从 GitHub 安装。先准备好 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 [Git](https://git-scm.com/downloads)。如果本机没有 Python 3.11 或更高版本，uv 会自动下载。

```sh
uv tool install git+https://github.com/infinityf4p/tieba-search
tieba-search --version
```

如果终端提示找不到 `tieba-search`，运行 `uv tool update-shell`，重新打开终端后再检查版本。以后可用 `uv tool upgrade tieba-search` 更新。

## 配置客户端

按客户端选择下列配置之一。客户端会自动启动 `tieba-search`，通过标准输入输出（stdio）与它通信。

### [Claude Code](https://code.claude.com/docs/en/mcp)

```sh
claude mcp add --scope user tieba-search -- tieba-search
```

### [Codex CLI](https://developers.openai.com/codex/mcp/)

```sh
codex mcp add tieba-search -- tieba-search
```

### [Claude 桌面版](https://modelcontextprotocol.io/docs/develop/connect-local-servers)

打开「设置 → 开发者 → 编辑配置」，在 `claude_desktop_config.json` 中添加以下配置。如果已有 `mcpServers`，只需在其中添加 `tieba-search` 这一项。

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

为避免桌面应用找不到命令，建议把 `command` 的值换成可执行文件的完整路径。保存后，完全退出并重新打开 Claude。

- macOS 下运行 `command -v tieba-search` 查看路径。
- Windows 下运行 `where.exe tieba-search` 查看路径。写入 JSON 时，将路径中的 `\` 写成 `\\`。

### 其他客户端

选择 stdio 作为连接方式，启动命令填 `tieba-search`，参数留空。

## 使用示例

新建一个对话，先查帖子，再针对感兴趣的内容追问。

> 列出显卡吧的前五篇精华帖，附上链接。
>
> 第二篇里，楼主后来又补充了什么？按时间顺序整理一下。
>
> 第 5 楼下面还有哪些回复？楼主回应了吗？

## 工具

| 工具 | 用途 |
| --- | --- |
| `find_forums` | 按关键词查找贴吧，返回吧名、关注数和帖子数 |
| `list_forum_threads` | 按发帖时间或最后回复时间浏览吧内帖子，也可以只看精华帖 |
| `search_threads` | 全站搜索主题帖，或在指定的吧内搜索主题帖和回复 |
| `read_thread` | 通过链接或帖子 ID 读取正文和回复。可只看楼主，也可按楼层、时间或热度排序 |
| `read_replies` | 根据 `read_thread` 返回的 `post_id` 分页读取楼中楼 |

链接带有 `pid` 时，`read_thread` 默认从对应楼层开始读。每次最多读取 5 页，返回内容的上限约为 1.2 万个字符。长帖会在结果末尾给出续读提示。如果单层内容就超过上限，超出的部分会被截断。

## 已知限制

- 搜索默认按相关性排序。按最新发布排序时，部分结果可能不包含完整关键词。
- 热门回复通常没有楼号，部分旧帖不支持热门排序。
- 图片和视频只提供链接，服务不会识别其中的内容。图片链接可能过期。
- 项目使用贴吧客户端的非公开接口。接口变动可能导致部分功能暂时不可用。

## 网络与隐私

- 请求发往 `tieba.baidu.com` 和 `c.tieba.baidu.com`，重定向仅限百度域名下的 HTTPS 地址。
- 支持 HTTP 和 SOCKS5 代理，可通过系统设置或 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY` 环境变量配置。
- 搜索结果和帖子在内存中缓存 3 分钟，退出服务后清空。服务不收集使用统计。
- 平均每秒发送 1 个请求。遇到验证码、HTTP 403 或 429 时，服务暂停请求 5 分钟。请勿用于批量抓取或整吧导出。
- 帖子中可能包含诱导 AI 执行操作的文字。服务会标注内容来源。如果客户端请求执行命令或修改文件，请先核对操作是否符合你的意图。

## 排查问题

启动时加上 `--verbose`，即可在客户端的 MCP 日志中查看请求路径、状态码、响应大小和耗时。使用上面的 JSON 配置时，将 `"args": []` 改为 `"args": ["--verbose"]`。

在 [Issues](https://github.com/infinityf4p/tieba-search/issues) 反馈问题时，请附上操作系统、客户端名称、`tieba-search --version` 的输出和相关报错。

## 开发与测试

在仓库根目录运行以下命令。默认测试使用模拟数据，不会访问贴吧。

```sh
uv sync --locked
uv run pytest
uv run ruff check
```

如果 macOS 上的测试报错 `ModuleNotFoundError: No module named 'tieba_search'`，请检查 `.venv` 中的 `.pth` 文件是否被标记为隐藏。也可以用 `uv run --no-editable pytest` 测试打包后的代码。

如需连接贴吧验证全部五个工具，在 macOS 或 Linux 上运行 `TIEBA_LIVE=1 uv run pytest tests/test_live.py`。在 PowerShell 中，先设置 `$env:TIEBA_LIVE = "1"`，再运行 `uv run pytest tests/test_live.py`。

修改 `src/tieba_search/_proto/` 下的 `.proto` 文件后，运行 `uv run python scripts/generate_protos.py` 重新生成 Python 代码。

## 许可与致谢

本项目采用 [GPL-3.0-only](LICENSE) 许可证。

请求构造、签名、数据解析和表情映射移植自 [TiebaPure-iOS](https://github.com/infinityf4p/TiebaPure-iOS)，部分接口细节参考了 [aiotieba](https://github.com/lumina37/aiotieba)。TiebaPure 早期开发时参考了 [TiebaLite](https://github.com/HuanCheng65/TiebaLite)。
