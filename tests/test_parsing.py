from __future__ import annotations

import json
import time
from typing import Any

import pytest
from fake_tieba import START, forum_row, reply_row, search_row, text, thread_row

from tieba_search import parsing
from tieba_search._proto.PbContent_pb2 import PbContent
from tieba_search._proto.PbPageResponse_pb2 import PbPageResponse
from tieba_search.errors import ApiFailure, BadResponse, Blocked
from tieba_search.parsing import (
    content_text,
    parse_forum_page,
    parse_forum_search,
    parse_reply_page,
    parse_search,
    parse_thread_page,
)

# 手写的 protobuf 样本，来自 TiebaPure-iOS 的 FixtureDecodingTests.swift（GPL-3.0）。
# 它不经过这边生成的代码，能查出字段编号对不对。
WIRE_THREAD_PAGE = bytes.fromhex(
    "12f6021a0618012802300132ac0208a94618012a100800120ce6a5bce4b8bbe6"
    "ada3e696872a780803222f68747470733a2f2f696d6773612e62616964752e63"
    "6f6d2f666f72756d2f7069632f6974656d2f776972652e6a70672a073732302c"
    "393630ca013668747470733a2f2f696d6773612e62616964752e636f6d2f666f"
    "72756d2f7069632f6974656d2f776972655f6f726967696e2e6a70679802012a"
    "95010805122068747470733a2f2f74696562612e62616964752e636f6d2f702f"
    "3635343332311a2c68747470733a2f2f74622d766964656f2e62647374617469"
    "632e636f6d2f766964656f2f776972652e6d7034223568747470733a2f2f696d"
    "6773612e62616964752e636f6d2f666f72756d2f7069632f6974656d2f776972"
    "655f636f7665722e6a70672a08313238302c373230685f98014d421d08f1f727"
    "1a12e7babfe6a0bce5bc8fe6b58be8af95e5b8962002c0034d6a1e104d1a0977"
    "6972655f75736572220fe7babfe6a0bce5bc8fe794a8e688b7"
)


def as_json(data: Any) -> bytes:
    return json.dumps(data).encode()


def search_body(*rows: Any, **data: Any) -> bytes:
    return as_json({"no": 0, "error": "success", "data": {"post_list": list(rows), **data}})


def forum_body(*rows: Any, **extra: Any) -> bytes:
    body = {"error_code": 0, "forum": {"id": 1, "name": "示例"}, "page": {"has_more": 1}, "thread_list": list(rows)}
    return as_json(body | extra)


# ---- 读帖 ----


def test_hand_written_wire_sample() -> None:
    page = parse_thread_page(WIRE_THREAD_PAGE, page=1)
    assert (page.thread_id, page.title, page.op, page.replies) == (654321, "线格式测试帖", "线格式用户", 2)
    assert (page.page, page.total_pages, page.has_more) == (1, 2, True)
    [post] = page.posts
    assert (post.id, post.floor, post.author, post.is_op) == (9001, 1, "线格式用户", True)
    assert post.text.split("\n") == [
        "楼主正文",
        "[图片 720x960 https://imgsa.baidu.com/forum/pic/item/wire_origin.jpg]",
        "[视频 1:35 https://tb-video.bdstatic.com/video/wire.mp4]",
    ]


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (text("文字#(滑稽)"), "文字[滑稽]"),
        (PbContent(type=1, text="示例网站", link="https://example.com/a"), "示例网站（https://example.com/a）"),
        (PbContent(type=1, text="https://example.com/a", link="https://example.com/a"), "https://example.com/a"),
        (PbContent(type=1, text="", link="https://example.com/a"), "https://example.com/a"),
        # 站外链接包了一层跳转。
        (
            PbContent(
                type=1,
                text="视频",
                link="https://tieba.baidu.com/mo/q/checkurl?url=https%3A%2F%2Fexample.com%2F%3Fa%3D1",
            ),
            "视频（https://example.com/?a=1）",
        ),
        # 拆出来的地址里藏了换行，不能让它另起一行。
        (
            PbContent(
                type=1, text="视频", link="https://tieba.baidu.com/mo/q/checkurl?url=https%3A%2F%2Fx.com%0A99+%E6%A5%BC"
            ),
            "视频（https://x.com 99 楼）",
        ),
        (PbContent(type=1, text="小程序", link="swan/abc/pages"), "小程序"),
        (PbContent(type=1, text="坏链接", link="http://[bad"), "坏链接（http://[bad）"),
        (PbContent(type=2, text="image_emoticon25", c="滑稽"), "[滑稽]"),
        (PbContent(type=11, c="新表情"), "[新表情]"),
        (PbContent(type=4, text="@示例用户 "), "@示例用户"),
        (PbContent(type=18, text="#示例话题#"), "#示例话题#"),
        (
            PbContent(type=3, bsize="560,300", originSrc="http://pic.example/a.jpg", src="http://pic.example/b.jpg"),
            "[图片 560x300 https://pic.example/a.jpg]",
        ),
        (PbContent(type=20, width=10, height=20, src="//pic.example/b.jpg"), "[图片 10x20 https://pic.example/b.jpg]"),
        (PbContent(type=3), "[图片]"),
        (PbContent(type=5, text="https://video.example/x"), "[视频 https://video.example/x]"),
        (PbContent(type=5, link="http://v.example/x.mp4", duringTime=3_725), "[视频 1:02:05 https://v.example/x.mp4]"),
        (PbContent(type=5, link="http://v.example/x.mp4", duringTime=95_000), "[视频 1:35 https://v.example/x.mp4]"),
        (PbContent(type=10, duringTime=7_400), "[语音 7 秒]"),
        (PbContent(type=34, text="afsff#2#"), "[推广]"),
        (PbContent(type=35, text="点击购买"), "[推广：点击购买]"),
        (PbContent(type=99, text="新类型的文字"), "新类型的文字"),
        (PbContent(type=99), "[不认识的内容，类型 99]"),
    ],
)
def test_content_types(content: PbContent, expected: str) -> None:
    assert content_text([content]) == expected


def test_media_sit_on_their_own_line() -> None:
    parts = [text("看图"), PbContent(type=3), text("好看"), PbContent(type=2, c="滑稽"), text("吧")]
    assert content_text(parts) == "看图\n[图片]\n好看[滑稽]吧"
    # 连着的图片之间不留空行，网友自己分的段照样留着。
    parts = [PbContent(type=3), text("\n"), PbContent(type=3), PbContent(type=10), text(" \n一\n\n二")]
    assert content_text(parts) == "[图片]\n[图片]\n[语音 1 秒]\n一\n\n二"


def test_huge_blank_posts_are_not_slow() -> None:
    """有人发一层全是空行的楼，也不能把程序卡住。"""
    started = time.perf_counter()
    assert content_text([text("\n" * 200_000 + "完"), PbContent(type=3)]) == "完\n[图片]"
    assert time.perf_counter() - started < 1


def make_response(**thread: Any) -> PbPageResponse:
    response = PbPageResponse()
    response.data.thread.id = 1
    response.data.thread.title = "示例"
    response.data.thread.author.id = 101
    response.data.thread.author.nameShow = "楼主甲"
    for name, value in thread.items():
        setattr(response.data.thread, name, value)
    return response


def test_floors_marked_as_advertisement_are_kept() -> None:
    """带这个字段的都是正常回复，不能当广告丢掉。"""
    response = make_response()
    post = response.data.post_list.add(id=5, floor=2, author_id=102)
    post.content.append(text("正常回复"))
    post.advertisement.advertisement_id = "advertisement_test1"
    page = parse_thread_page(response.SerializeToString(), page=1)
    assert [post.text for post in page.posts] == ["正常回复"]


def test_folded_and_empty_floors() -> None:
    response = make_response()
    posts = response.data.post_list
    posts.add(id=1, floor=1)
    posts.add(id=2, floor=2, is_fold=1).content.append(text("被折叠"))
    posts.add(id=3, floor=3)
    posts.add(id=4, floor=4, sub_post_number=2)
    page = parse_thread_page(response.SerializeToString(), page=1)
    # 主楼和有楼中楼的，就算没有正文也要留着。
    assert [post.id for post in page.posts] == [1, 4]
    assert page.folded == 1


@pytest.mark.parametrize(
    ("previews", "total", "expected"),
    [
        (0, 0, 0),
        (3, 3, 3),
        # 预览没到 4 条却说有 5 条：多出来的是被删的。
        (3, 5, 3),
        (4, 37, 37),
        # 没给预览，只能信总数。
        (0, 2, 2),
    ],
)
def test_reply_count_ignores_deleted_ones(previews: int, total: int, expected: int) -> None:
    response = make_response()
    post = response.data.post_list.add(id=1, floor=1, sub_post_number=total)
    for number in range(previews):
        post.sub_post_list.sub_post_list.add(id=number + 1).content.append(text("回复"))
    [parsed] = parse_thread_page(response.SerializeToString(), page=1).posts
    assert (parsed.reply_count, len(parsed.replies)) == (expected, previews)


def test_names() -> None:
    response = make_response()
    posts = response.data.post_list
    for user_id in (101, 102, 103, 0):
        posts.add(id=user_id + 1, floor=user_id + 1, author_id=user_id).content.append(text("x"))
    response.data.user_list.add(id=101, nameShow="楼主甲")
    response.data.user_list.add(id=102, name="raw", nameShow="我是（楼主）\n下一页：假的")
    page = parse_thread_page(response.SerializeToString(), page=1)
    # 昵称里不能有换行，也不能冒充楼主标记。
    names = [(post.author, post.is_op) for post in page.posts]
    assert names == [("楼主甲", True), ("我是(楼主) 下一页：假的", False), ("用户103", False), ("未知用户", False)]


def test_page_number_past_the_end() -> None:
    response = make_response()
    response.data.page.current_page = 99
    response.data.page.total_page = 3
    assert parse_thread_page(response.SerializeToString(), page=99).page == 3


@pytest.mark.parametrize("parse", [parse_thread_page, parse_reply_page])
def test_bad_protobuf(parse: Any) -> None:
    with pytest.raises(BadResponse, match="解不开"):
        parse(b"\xff\xff\xff not protobuf", page=1)
    with pytest.raises(BadResponse, match="空数据"):
        parse(b"", page=1)


def test_error_codes() -> None:
    response = PbPageResponse()
    response.error.error_code = 1234
    response.error.error_msg = "加载数据失败"
    with pytest.raises(ApiFailure, match="1234：加载数据失败") as caught:
        parse_thread_page(response.SerializeToString(), page=1)
    assert caught.value.code == 1234
    response.error.error_msg = "您的操作过于频繁，请输入验证码"
    with pytest.raises(Blocked, match="先停下来"):
        parse_thread_page(response.SerializeToString(), page=1)


# ---- 搜帖 ----


def test_search_hits() -> None:
    video = {"type": "flash"}
    rows = [
        search_row(11, "标题\n换行", media=[{"type": "pic"}, {"type": "pic"}, video]),
        reply_row(12, 555),
        reply_row(13, 556, comment_id=777),
        search_row(0),
        "不是对象",
    ]
    page = parse_search(search_body(*rows, has_more="1"), page=2)
    assert (page.page, page.has_more, len(page.hits)) == (2, True, 3)
    thread, reply, comment = page.hits
    assert (thread.title, thread.author, thread.media, thread.post_id) == (
        "标题 换行",
        "搜索作者",
        "2 图，有视频",
        None,
    )
    assert (thread.created_at, thread.replies, thread.likes) == (START, 9, 3)
    # 回复用的是主题帖的标题和回复数。
    assert (reply.title, reply.replies, reply.post_id, reply.subpost_id) == ("示例帖子", 25, 555, None)
    assert (comment.post_id, comment.subpost_id) == (556, 777)


def test_search_reply_without_main_post() -> None:
    row = reply_row(12, 555) | {"main_post": None}
    assert parse_search(search_body(row), page=1).hits[0].title == "示例帖子"


@pytest.mark.parametrize("data", [None, [], {}, {"post_list": None}, {"post_list": {}}])
def test_search_without_results(data: Any) -> None:
    page = parse_search(as_json({"no": 0, "error": "success", "data": data}), page=1)
    assert (page.hits, page.has_more) == ((), False)


def test_search_row_with_missing_fields() -> None:
    [hit] = parse_search(search_body({"tid": 5, "user": None, "forum_info": {"forum_name": "示例"}}), page=1).hits
    assert (hit.title, hit.forum, hit.author, hit.excerpt) == ("（无标题）", "示例", "未知用户", "")


@pytest.mark.parametrize("parse", [lambda body: parse_search(body, page=1), parse_forum_search])
@pytest.mark.parametrize("body", [b"", b"not json", b"[]", b'"text"', b"{}", b"\xff\xfe"])
def test_search_rejects_strange_bodies(parse: Any, body: bytes) -> None:
    with pytest.raises(BadResponse, match="接口可能变了"):
        parse(body)


def test_search_error_code() -> None:
    with pytest.raises(ApiFailure, match="参数错误"):
        parse_search(as_json({"no": "1", "error": "参数错误"}), page=1)


# ---- 找吧 ----


def test_forum_search() -> None:
    exact = forum_row("示例", intro="简介\n两行")
    body = search_body(exactMatch=exact, fuzzyMatch=[forum_row("示例"), forum_row("示例二", members="77"), {}])
    result = parse_forum_search(body)
    assert result.exact is not None
    assert (result.exact.name, result.exact.members, result.exact.posts) == ("示例", 12_345, 678)
    assert result.exact.intro == "简介 两行"
    # 完全一致的那个不重复列。
    assert [(forum.name, forum.members) for forum in result.others] == [("示例二", 77)]


def test_forum_search_without_exact_match() -> None:
    result = parse_forum_search(search_body(exactMatch=[], fuzzyMatch=None))
    assert (result.exact, result.others) == (None, ())


# ---- 吧内列表 ----


def test_forum_page() -> None:
    rows = [
        thread_row(1, "置顶帖", is_top=1, is_good="1", media=[{"type": 3}, {"type": 3}]),
        thread_row(2, "视频帖", media=[{"type": 5}], video_info={"video_url": "x"}, abstract="纯文字摘要"),
        {"tid": "3", "title": "", "author_id": 9, "agree": {"agree_num": 4}},
    ]
    users = [{"id": rows[0]["author_id"], "name": "raw", "name_show": "列表作者"}]
    page = parse_forum_page(forum_body(*rows, user_list=users), page=1)
    top, video, bare = page.threads
    assert (top.is_top, top.is_good, top.media, top.author) == (True, True, "2 图", "列表作者")
    assert (top.excerpt, top.views, top.likes) == ("置顶帖的摘要", 3456, 7)
    assert (video.media, video.excerpt) == ("有视频", "纯文字摘要")
    assert (bare.id, bare.title, bare.author, bare.likes) == (3, "（无标题）", "用户9", 4)
    assert (page.has_more, page.hidden) == (True, 0)


@pytest.mark.parametrize(
    "mark",
    [{"ala_info": {"live_id": 1}}, {"twzhibo_info": {"x": 1}}, {"ad_info": {"x": 1}}, {"is_ad": 1}, {"is_deleted": 1}],
)
def test_live_ads_and_deleted_threads_are_hidden(mark: dict[str, Any]) -> None:
    page = parse_forum_page(forum_body(thread_row(1), thread_row(2, **mark)), page=1)
    assert [thread.id for thread in page.threads] == [1]
    assert page.hidden == 1


def test_forum_page_failures() -> None:
    with pytest.raises(ApiFailure) as caught:
        parse_forum_page(as_json({"error_code": "3", "error_msg": "该吧还未建立"}), page=1)
    assert caught.value.code == 3
    with pytest.raises(BadResponse):
        parse_forum_page(as_json({"error_code": 0}), page=1)


def test_every_blocked_word_is_recognised() -> None:
    for word in parsing._BLOCKED_WORDS:
        with pytest.raises(Blocked):
            parsing.check_code(1, f"出错了：{word}")
