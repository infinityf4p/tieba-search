from tieba_search._proto import SubPostList_pb2 as _SubPostList_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SubPost(_message.Message):
    __slots__ = ("pid", "sub_post_list")
    PID_FIELD_NUMBER: _ClassVar[int]
    SUB_POST_LIST_FIELD_NUMBER: _ClassVar[int]
    pid: int
    sub_post_list: _containers.RepeatedCompositeFieldContainer[_SubPostList_pb2.SubPostList]
    def __init__(self, pid: _Optional[int] = ..., sub_post_list: _Optional[_Iterable[_Union[_SubPostList_pb2.SubPostList, _Mapping]]] = ...) -> None: ...
