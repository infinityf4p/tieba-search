"""解析后的数据。只留工具要用到的字段，文字都已经清理过。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Forum:
    id: int
    name: str
    members: int = 0
    threads: int = 0
    posts: int = 0
    slogan: str = ""
    intro: str = ""


@dataclass(frozen=True, slots=True)
class ForumSearch:
    exact: Forum | None
    others: tuple[Forum, ...]


@dataclass(frozen=True, slots=True)
class ThreadItem:
    """吧内列表里的一个主题帖。"""

    id: int
    title: str
    author: str
    created_at: int
    last_reply_at: int
    replies: int
    likes: int
    views: int
    excerpt: str
    media: str
    is_top: bool
    is_good: bool


@dataclass(frozen=True, slots=True)
class ForumPage:
    forum: Forum
    page: int
    has_more: bool
    threads: tuple[ThreadItem, ...]
    hidden: int = 0


@dataclass(frozen=True, slots=True)
class SearchHit:
    """一条搜索结果。`post_id` 有值时，命中的是回复或楼中楼，不是主题帖。"""

    thread_id: int
    title: str
    forum: str
    author: str
    created_at: int
    replies: int
    likes: int
    excerpt: str
    media: str
    post_id: int | None = None
    subpost_id: int | None = None

    @property
    def key(self) -> tuple[int, int, int]:
        return self.thread_id, self.post_id or 0, self.subpost_id or 0


@dataclass(frozen=True, slots=True)
class SearchPage:
    page: int
    has_more: bool
    hits: tuple[SearchHit, ...]


@dataclass(frozen=True, slots=True)
class Reply:
    """楼中楼里的一条。"""

    id: int
    author: str
    is_op: bool
    created_at: int
    likes: int
    text: str


@dataclass(frozen=True, slots=True)
class Post:
    """一层楼。热门排序时接口不给楼号，`floor` 是 0。"""

    id: int
    floor: int
    author: str
    is_op: bool
    created_at: int
    likes: int
    text: str
    reply_count: int = 0
    replies: tuple[Reply, ...] = ()


@dataclass(frozen=True, slots=True)
class ThreadPage:
    """读帖接口的一页。`posts` 总是接口给的顺序。"""

    thread_id: int
    title: str
    forum_id: int
    forum: str
    op: str
    replies: int
    page: int
    total_pages: int
    has_more: bool
    posts: tuple[Post, ...]
    folded: int = 0
    # 第 1 页里有主楼。从某一楼开始读时，接口会另外附上。其他页没有。
    main_post: Post | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class ReplyPage:
    """某一楼的楼中楼。"""

    thread_id: int
    title: str
    forum_id: int
    forum: str
    post: Post
    page: int
    total_pages: int
    total: int
    replies: tuple[Reply, ...]
