from tieba_search._proto import Agree_pb2 as _Agree_pb2
from tieba_search._proto import Lbs_pb2 as _Lbs_pb2
from tieba_search._proto import PbContent_pb2 as _PbContent_pb2
from tieba_search._proto import SubPost_pb2 as _SubPost_pb2
from tieba_search._proto import User_pb2 as _User_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Post(_message.Message):
    __slots__ = ("id", "floor", "time", "content", "lbs_info", "sub_post_number", "sub_post_list", "author_id", "author", "zan", "post_zan", "agree", "is_fold", "tid", "advertisement")
    ID_FIELD_NUMBER: _ClassVar[int]
    FLOOR_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    LBS_INFO_FIELD_NUMBER: _ClassVar[int]
    SUB_POST_NUMBER_FIELD_NUMBER: _ClassVar[int]
    SUB_POST_LIST_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_ID_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_FIELD_NUMBER: _ClassVar[int]
    ZAN_FIELD_NUMBER: _ClassVar[int]
    POST_ZAN_FIELD_NUMBER: _ClassVar[int]
    AGREE_FIELD_NUMBER: _ClassVar[int]
    IS_FOLD_FIELD_NUMBER: _ClassVar[int]
    TID_FIELD_NUMBER: _ClassVar[int]
    ADVERTISEMENT_FIELD_NUMBER: _ClassVar[int]
    id: int
    floor: int
    time: int
    content: _containers.RepeatedCompositeFieldContainer[_PbContent_pb2.PbContent]
    lbs_info: _Lbs_pb2.Lbs
    sub_post_number: int
    sub_post_list: _SubPost_pb2.SubPost
    author_id: int
    author: _User_pb2.User
    zan: Zan
    post_zan: PbPostZan
    agree: _Agree_pb2.Agree
    is_fold: int
    tid: int
    advertisement: Advertisement
    def __init__(self, id: _Optional[int] = ..., floor: _Optional[int] = ..., time: _Optional[int] = ..., content: _Optional[_Iterable[_Union[_PbContent_pb2.PbContent, _Mapping]]] = ..., lbs_info: _Optional[_Union[_Lbs_pb2.Lbs, _Mapping]] = ..., sub_post_number: _Optional[int] = ..., sub_post_list: _Optional[_Union[_SubPost_pb2.SubPost, _Mapping]] = ..., author_id: _Optional[int] = ..., author: _Optional[_Union[_User_pb2.User, _Mapping]] = ..., zan: _Optional[_Union[Zan, _Mapping]] = ..., post_zan: _Optional[_Union[PbPostZan, _Mapping]] = ..., agree: _Optional[_Union[_Agree_pb2.Agree, _Mapping]] = ..., is_fold: _Optional[int] = ..., tid: _Optional[int] = ..., advertisement: _Optional[_Union[Advertisement, _Mapping]] = ...) -> None: ...

class PbPostZan(_message.Message):
    __slots__ = ("zan_num", "has_zan")
    ZAN_NUM_FIELD_NUMBER: _ClassVar[int]
    HAS_ZAN_FIELD_NUMBER: _ClassVar[int]
    zan_num: int
    has_zan: int
    def __init__(self, zan_num: _Optional[int] = ..., has_zan: _Optional[int] = ...) -> None: ...

class Zan(_message.Message):
    __slots__ = ("num", "is_liked")
    NUM_FIELD_NUMBER: _ClassVar[int]
    IS_LIKED_FIELD_NUMBER: _ClassVar[int]
    num: int
    is_liked: int
    def __init__(self, num: _Optional[int] = ..., is_liked: _Optional[int] = ...) -> None: ...

class Advertisement(_message.Message):
    __slots__ = ("time", "advertisement_id")
    TIME_FIELD_NUMBER: _ClassVar[int]
    ADVERTISEMENT_ID_FIELD_NUMBER: _ClassVar[int]
    time: int
    advertisement_id: str
    def __init__(self, time: _Optional[int] = ..., advertisement_id: _Optional[str] = ...) -> None: ...
