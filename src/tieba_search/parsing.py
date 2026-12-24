"""把接口返回转成 models 里的数据。

楼层和正文的取法移植自 TiebaPure-iOS 的 Domain/Mapping 和 TiebaContentFilter.swift（GPL-3.0），
有改动：带 `advertisement` 字段的楼层照常保留，那些都是正常回复，不是广告。
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.parse import parse_qs, urlsplit

from google.protobuf.message import DecodeError

from ._proto.PbContent_pb2 import PbContent
from ._proto.PbFloorResponse_pb2 import PbFloorResponse
from ._proto.PbPageResponse_pb2 import PbPageResponse
from ._proto.Post_pb2 import Post as ProtoPost
from ._proto.SubPostList_pb2 import SubPostList
from ._proto.User_pb2 import User
from .emoticons import emoticon, replace_tokens
from .errors import ApiFailure, BadResponse, Blocked
from .models import Forum, ForumPage, ForumSearch, Post, Reply, ReplyPage, SearchHit, SearchPage, ThreadItem, ThreadPage
from .text import clean, one_line
from .transport import BLOCKED_ADVICE

# 每层楼最多附带几条楼中楼预览。读帖时按这个数要。
REPLY_PREVIEW = 4

_CHANGED = "接口可能变了，先不要再试。"
_BLOCKED_WORDS = ("验证码", "安全验证", "频繁", "风控", "访问受限", "异常访问")


# ---- 宽松取值：JSON 里数字常常是字符串，该是数组的地方可能是 null ----


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _str(value: Any) -> str:
    return "" if value is None or isinstance(value, (dict, list, bool)) else str(value)


def _dict(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}


def _dicts(value: Any) -> list[Mapping[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _first(*values: Any) -> str:
    """第一个清理之后不为空的文字。"""
    for value in values:
        text = one_line(_str(value))
        if text:
            return text
    return ""


def _author(user_id: int, *names: Any) -> str:
    # 「（楼主）」是工具加的标记，昵称里不许有。
    name = _first(*names).replace("（楼主）", "(楼主)")
    return name or (f"用户{user_id}" if user_id else "未知用户")


def _https(url: str) -> str:
    url = url.strip()
    if url.startswith("//"):
        return f"https:{url}"
    if url.startswith("http://"):
        return f"https://{url[len('http://') :]}"
    return url if url.startswith("https://") else ""


def check_code(code: int, message: str) -> None:
    if code == 0:
        return
    if any(word in message for word in _BLOCKED_WORDS):
        raise Blocked(f"贴吧拦下了这次请求：{message}（{code}）。{BLOCKED_ADVICE}")
    raise ApiFailure(code, one_line(message))


def _load_json(body: bytes) -> Mapping[str, Any]:
    try:
        data = json.loads(body)
    except ValueError as error:
        raise BadResponse(f"贴吧返回的内容不是 JSON。{_CHANGED}") from error
    if not isinstance(data, dict):
        raise BadResponse(f"贴吧返回的 JSON 结构不对。{_CHANGED}")
    return data


def _search_data(body: bytes) -> Mapping[str, Any]:
    root = _load_json(body)
    if "no" not in root:
        raise BadResponse(f"贴吧返回的 JSON 结构不对。{_CHANGED}")
    check_code(_int(root["no"]), _str(root.get("error")))
    return _dict(root.get("data"))


# ---- 搜帖 ----


def _media_summary(kinds: Iterable[str]) -> str:
    kinds = list(kinds)
    images, videos = kinds.count("pic"), kinds.count("flash")
    return "，".join(part for part in (f"{images} 图" if images else "", "有视频" if videos else "") if part)


def _hit(item: Mapping[str, Any]) -> SearchHit | None:
    thread_id = _int(item.get("tid"))
    if thread_id <= 0:
        return None
    user, main = _dict(item.get("user")), _dict(item.get("main_post"))
    title = replace_tokens(_str(item.get("title")))
    replies = _int(item.get("post_num"))
    post_id = subpost_id = None
    # type：1 主题帖，2 回复，3 楼中楼。
    if _int(item.get("type")) in (2, 3) and _int(item.get("pid")) > 0:
        post_id = _int(item.get("pid"))
        subpost_id = _int(item.get("cid")) or None
        title = replace_tokens(_str(main.get("title"))) or title.removeprefix("回复：")
        replies = _int(main.get("post_num"))
    excerpt = one_line(replace_tokens(_str(item.get("content"))))
    return SearchHit(
        thread_id=thread_id,
        title=_first(title) or "（无标题）",
        forum=_first(item.get("forum_name"), _dict(item.get("forum_info")).get("forum_name")),
        author=_author(_int(user.get("user_id")), user.get("show_nickname"), user.get("user_name")),
        created_at=_int(item.get("time")),
        replies=replies,
        likes=_int(item.get("like_num")),
        excerpt=excerpt,
        media=_media_summary(_str(media.get("type")) for media in _dicts(item.get("media"))),
        post_id=post_id,
        subpost_id=subpost_id,
    )


def parse_search(body: bytes, *, page: int) -> SearchPage:
    data = _search_data(body)
    hits = [hit for item in _dicts(data.get("post_list")) if (hit := _hit(item)) is not None]
    return SearchPage(page=page, has_more=_int(data.get("has_more")) == 1, hits=tuple(hits))


# ---- 找吧 ----


def _forum(item: Mapping[str, Any]) -> Forum | None:
    name = _first(item.get("forum_name"))
    if not name:
        return None
    return Forum(
        id=_int(item.get("forum_id")),
        name=name,
        members=_int(item.get("concern_num_ori")),
        posts=_int(item.get("post_num_ori")),
        slogan=_first(item.get("slogan")),
        intro=_first(item.get("intro")),
    )


def parse_forum_search(body: bytes) -> ForumSearch:
    data = _search_data(body)
    exact = _forum(_dict(data.get("exactMatch")))
    others = [forum for item in _dicts(data.get("fuzzyMatch")) if (forum := _forum(item)) is not None]
    return ForumSearch(exact=exact, others=tuple(f for f in others if exact is None or f.name != exact.name))


# ---- 吧内列表 ----


def _abstract(value: Any) -> str:
    if isinstance(value, list):
        return "".join(_str(part.get("text")) for part in _dicts(value))
    return _str(value)


def _is_hidden_thread(item: Mapping[str, Any]) -> bool:
    """直播、广告和已删除的帖子。"""
    return bool(
        item.get("ala_info")
        or item.get("twzhibo_info")
        or item.get("ad_info")
        or _int(item.get("is_ad")) == 1
        or _int(item.get("is_deleted")) == 1
    )


def _thread_item(item: Mapping[str, Any], users: Mapping[int, str]) -> ThreadItem | None:
    thread_id = _int(item.get("id")) or _int(item.get("tid"))
    if thread_id <= 0:
        return None
    author_id = _int(item.get("author_id")) or _int(_dict(item.get("author")).get("id"))
    excerpt = one_line(replace_tokens(_abstract(item.get("abstract"))))
    images = len(_dicts(item.get("media")))
    return ThreadItem(
        id=thread_id,
        title=_first(replace_tokens(_str(item.get("title")))) or "（无标题）",
        author=_author(author_id, users.get(author_id)),
        created_at=_int(item.get("create_time")),
        last_reply_at=_int(item.get("last_time_int")),
        replies=_int(item.get("reply_num")),
        likes=_int(item.get("agree_num")) or _int(_dict(item.get("agree")).get("agree_num")),
        views=_int(item.get("view_num")),
        excerpt=excerpt,
        # 视频帖的 media 里那张图是视频封面，不算图。
        media=_media_summary(["flash"] if item.get("video_info") else ["pic"] * images),
        is_top=_int(item.get("is_top")) == 1,
        is_good=_int(item.get("is_good")) == 1,
    )


def parse_forum_page(body: bytes, *, page: int) -> ForumPage:
    root = _load_json(body)
    check_code(_int(root.get("error_code")), _str(root.get("error_msg")))
    info = _dict(root.get("forum"))
    name = _first(info.get("name"))
    if not name:
        raise BadResponse(f"贴吧没有返回吧的信息。{_CHANGED}")
    users = {
        _int(user.get("id")): _first(user.get("name_show"), user.get("nick"), user.get("name"))
        for user in _dicts(root.get("user_list"))
    }
    items = _dicts(root.get("thread_list"))
    visible = [item for item in items if not _is_hidden_thread(item)]
    return ForumPage(
        forum=Forum(
            id=_int(info.get("id")),
            name=name,
            members=_int(info.get("member_num")),
            threads=_int(info.get("thread_num")),
            posts=_int(info.get("post_num")),
            slogan=_first(info.get("slogan")),
        ),
        page=page,
        has_more=_int(_dict(root.get("page")).get("has_more")) == 1,
        threads=tuple(thread for item in visible if (thread := _thread_item(item, users)) is not None),
        hidden=len(items) - len(visible),
    )


# ---- 读帖和楼中楼 ----


def _unwrap(url: str) -> str:
    """站外链接被包了一层跳转，拆出真正的地址。"""
    try:
        parts = urlsplit(url)
    except ValueError:  # 链接是网友填的，可能根本不是网址
        return url
    if not parts.path.endswith("/checkurl"):
        return url
    return parse_qs(parts.query).get("url", [url])[0]


def _link(content: PbContent) -> str:
    title, url = one_line(content.text), one_line(_unwrap(content.link.strip()))
    if not url.startswith(("https://", "http://")) or url == title:
        return title
    return f"{title}（{url}）" if title else url


def _image(content: PbContent) -> str:
    candidates = (
        content.originSrc,
        content.bigCdnSrc,
        content.bigSrc,
        content.cdnSrc,
        content.cdnSrcActive,
        content.src,
        content.dynamic,
    )
    url = next((secure for candidate in candidates if (secure := _https(candidate))), "")
    size = [_int(part) for part in content.bsize.split(",")]
    width, height = size if len(size) == 2 else (content.width, content.height)
    dimensions = f"{width}x{height}" if width > 0 and height > 0 else ""
    return "[" + " ".join(part for part in ("图片", dimensions, url) if part) + "]"


def _duration(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


def _video(content: PbContent) -> str:
    # 单位不统一：大于 10000 的是毫秒，其余是秒。
    raw = int(content.duringTime)
    seconds = raw // 1000 if raw > 10_000 else raw
    # link 是贴吧自己的视频文件；外站视频只有 text，放的是网页地址。
    page = content.text.strip()
    url = _https(content.link) or (page if page.startswith(("https://", "http://")) else "")
    return "[" + " ".join(part for part in ("视频", _duration(seconds) if seconds else "", url) if part) + "]"


# 图片这类东西前后的记号，最后换成一个换行。正文里不会有这个字符，有也当换行处理。
_BREAK = "\0"


def content_text(contents: Iterable[PbContent]) -> str:
    """正文转成一段文字。图片、视频和语音各占一行，留下占位和链接。"""
    parts: list[str] = []
    for content in contents:
        match content.type:
            case 1:
                parts.append(_link(content))
            case 2 | 11:
                parts.append(emoticon(content.text, content.c))
            case 3 | 20:
                parts += [_BREAK, _image(content), _BREAK]
            case 5:
                parts += [_BREAK, _video(content), _BREAK]
            case 10:
                seconds = max(1, round(content.duringTime / 1000))
                parts += [_BREAK, f"[语音 {seconds} 秒]", _BREAK]
            case 34:
                # 推广卡片的旧写法，文字是 afsff#2# 这样的内部代码。
                parts.append("[推广]")
            case 35 | 36 | 37:
                parts.append(f"[推广：{one_line(content.text)}]" if content.text.strip() else "[推广]")
            case 0 | 4 | 9 | 18 | 27 | 40:
                parts.append(replace_tokens(content.text))
            case _:
                # 没见过的类型：有文字就给文字，没有也说一声，免得 AI 以为这里什么都没有。
                parts.append(replace_tokens(content.text) or f"[不认识的内容，类型 {content.type}]")
    pieces = (piece.strip() for piece in "".join(parts).split(_BREAK))
    return clean("\n".join(piece for piece in pieces if piece))


class _People:
    """按 id 查昵称，顺便认出楼主。"""

    def __init__(self, users: Iterable[User], op_id: int) -> None:
        # 同一个人可能出现几次，有的只有 id 没有名字。
        self._names = {user.id: name for user in users if (name := _first(user.nameShow, user.name))}
        self._op_id = op_id

    @property
    def op(self) -> str:
        return _author(self._op_id, self._names.get(self._op_id))

    def resolve(self, item: ProtoPost | SubPostList) -> tuple[str, bool]:
        user_id = item.author.id or item.author_id
        name = _author(user_id, item.author.nameShow, item.author.name, self._names.get(user_id))
        return name, user_id != 0 and user_id == self._op_id


def _reply(proto: SubPostList, people: _People) -> Reply:
    author, is_op = people.resolve(proto)
    return Reply(
        id=proto.id,
        author=author,
        is_op=is_op,
        created_at=proto.time,
        likes=proto.agree.agreeNum,
        text=one_line(content_text(proto.content)),
    )


def _post(proto: ProtoPost, people: _People, *, reply_count: int | None = None) -> Post:
    author, is_op = people.resolve(proto)
    preview = proto.sub_post_list.sub_post_list
    replies = tuple(reply for item in preview if (reply := _reply(item, people)).text)
    if reply_count is None:
        # 预览没到上限，说明已经全在这里了。总数更大是因为算上了被删的。
        complete = 0 < len(preview) < REPLY_PREVIEW
        reply_count = len(replies) if complete else max(proto.sub_post_number, len(replies))
    return Post(
        id=proto.id,
        floor=proto.floor,
        author=author,
        is_op=is_op,
        created_at=proto.time,
        likes=proto.agree.agreeNum or proto.post_zan.zan_num or proto.zan.num,
        text=content_text(proto.content),
        reply_count=reply_count,
        replies=replies,
    )


def parse_thread_page(body: bytes, *, page: int) -> ThreadPage:
    response = PbPageResponse()
    try:
        response.ParseFromString(body)
    except DecodeError as error:
        raise BadResponse(f"贴吧返回的内容解不开。{_CHANGED}") from error
    check_code(response.error.error_code, response.error.error_msg or response.error.user_msg)
    data = response.data
    if not response.HasField("data") or data.thread.id <= 0:
        raise BadResponse(f"贴吧返回了空数据。{_CHANGED}")
    thread = data.thread
    people = _People((*data.user_list, thread.author), thread.author.id or thread.authorId)
    kept = [proto for proto in data.post_list if proto.id and not proto.is_fold]
    posts = [_post(proto, people) for proto in kept]
    if data.first_floor_post.id:
        main_post = _post(data.first_floor_post, people)
    else:
        main_post = next((post for post in posts if post.floor == 1), None)
    total_pages = max(data.page.total_page, 1)
    return ThreadPage(
        thread_id=thread.id,
        title=_first(replace_tokens(thread.title)) or "（无标题）",
        forum_id=data.forum.id or thread.forumId,
        forum=_first(data.forum.name, thread.forumName),
        op=people.op,
        replies=thread.replyNum,
        # 页码越界时接口照抄请求里的页码，内容却是最后一页。
        page=min(data.page.current_page or page, total_pages),
        total_pages=total_pages,
        has_more=data.page.has_more == 1,
        posts=tuple(post for post in posts if post.text or post.reply_count or post.floor == 1),
        folded=sum(1 for proto in data.post_list if proto.id and proto.is_fold),
        # 发帖时间要看主楼。thread.createTime 其实是这一页第一层的时间，每页都不一样。
        main_post=main_post,
    )


def parse_reply_page(body: bytes, *, page: int) -> ReplyPage:
    response = PbFloorResponse()
    try:
        response.ParseFromString(body)
    except DecodeError as error:
        raise BadResponse(f"贴吧返回的内容解不开。{_CHANGED}") from error
    check_code(response.error.error_code, response.error.error_msg or response.error.user_msg)
    data = response.data
    if not response.HasField("data") or data.post.id <= 0:
        raise BadResponse(f"贴吧返回了空数据。{_CHANGED}")
    thread = data.thread
    people = _People((thread.author,), thread.author.id or thread.authorId)
    return ReplyPage(
        thread_id=thread.id,
        title=_first(replace_tokens(thread.title)) or "（无标题）",
        forum_id=data.forum.id,
        forum=_first(data.forum.name),
        post=_post(data.post, people, reply_count=data.page.total_count),
        page=page,
        total_pages=max(data.page.total_page, 1),
        total=data.page.total_count,
        replies=tuple(reply for item in data.subpost_list if (reply := _reply(item, people)).text),
    )
