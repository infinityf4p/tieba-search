from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class User(_message.Message):
    __slots__ = ("id", "name", "nameShow", "portrait", "level_id", "portraith", "ip", "fans_num", "concern_num", "sex", "my_like_num", "intro", "has_concerned", "tb_age", "gender", "privSets", "likeForum", "bg_pic", "thread_num", "agree_num", "level_influence", "total_agree_num", "tieba_uid", "level_name", "ip_address", "display_intro")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    NAMESHOW_FIELD_NUMBER: _ClassVar[int]
    PORTRAIT_FIELD_NUMBER: _ClassVar[int]
    LEVEL_ID_FIELD_NUMBER: _ClassVar[int]
    PORTRAITH_FIELD_NUMBER: _ClassVar[int]
    IP_FIELD_NUMBER: _ClassVar[int]
    FANS_NUM_FIELD_NUMBER: _ClassVar[int]
    CONCERN_NUM_FIELD_NUMBER: _ClassVar[int]
    SEX_FIELD_NUMBER: _ClassVar[int]
    MY_LIKE_NUM_FIELD_NUMBER: _ClassVar[int]
    INTRO_FIELD_NUMBER: _ClassVar[int]
    HAS_CONCERNED_FIELD_NUMBER: _ClassVar[int]
    TB_AGE_FIELD_NUMBER: _ClassVar[int]
    GENDER_FIELD_NUMBER: _ClassVar[int]
    PRIVSETS_FIELD_NUMBER: _ClassVar[int]
    LIKEFORUM_FIELD_NUMBER: _ClassVar[int]
    BG_PIC_FIELD_NUMBER: _ClassVar[int]
    THREAD_NUM_FIELD_NUMBER: _ClassVar[int]
    AGREE_NUM_FIELD_NUMBER: _ClassVar[int]
    LEVEL_INFLUENCE_FIELD_NUMBER: _ClassVar[int]
    TOTAL_AGREE_NUM_FIELD_NUMBER: _ClassVar[int]
    TIEBA_UID_FIELD_NUMBER: _ClassVar[int]
    LEVEL_NAME_FIELD_NUMBER: _ClassVar[int]
    IP_ADDRESS_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_INTRO_FIELD_NUMBER: _ClassVar[int]
    id: int
    name: str
    nameShow: str
    portrait: str
    level_id: int
    portraith: str
    ip: str
    fans_num: int
    concern_num: int
    sex: int
    my_like_num: int
    intro: str
    has_concerned: int
    tb_age: str
    gender: int
    privSets: PrivSets
    likeForum: _containers.RepeatedCompositeFieldContainer[LikeForumInfo]
    bg_pic: str
    thread_num: int
    agree_num: int
    level_influence: str
    total_agree_num: int
    tieba_uid: str
    level_name: str
    ip_address: str
    display_intro: str
    def __init__(self, id: _Optional[int] = ..., name: _Optional[str] = ..., nameShow: _Optional[str] = ..., portrait: _Optional[str] = ..., level_id: _Optional[int] = ..., portraith: _Optional[str] = ..., ip: _Optional[str] = ..., fans_num: _Optional[int] = ..., concern_num: _Optional[int] = ..., sex: _Optional[int] = ..., my_like_num: _Optional[int] = ..., intro: _Optional[str] = ..., has_concerned: _Optional[int] = ..., tb_age: _Optional[str] = ..., gender: _Optional[int] = ..., privSets: _Optional[_Union[PrivSets, _Mapping]] = ..., likeForum: _Optional[_Iterable[_Union[LikeForumInfo, _Mapping]]] = ..., bg_pic: _Optional[str] = ..., thread_num: _Optional[int] = ..., agree_num: _Optional[int] = ..., level_influence: _Optional[str] = ..., total_agree_num: _Optional[int] = ..., tieba_uid: _Optional[str] = ..., level_name: _Optional[str] = ..., ip_address: _Optional[str] = ..., display_intro: _Optional[str] = ...) -> None: ...

class PrivSets(_message.Message):
    __slots__ = ("like",)
    LIKE_FIELD_NUMBER: _ClassVar[int]
    like: int
    def __init__(self, like: _Optional[int] = ...) -> None: ...

class LikeForumInfo(_message.Message):
    __slots__ = ("forum_name", "forum_id")
    FORUM_NAME_FIELD_NUMBER: _ClassVar[int]
    FORUM_ID_FIELD_NUMBER: _ClassVar[int]
    forum_name: str
    forum_id: int
    def __init__(self, forum_name: _Optional[str] = ..., forum_id: _Optional[int] = ...) -> None: ...
