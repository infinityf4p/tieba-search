from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class SimpleForum(_message.Message):
    __slots__ = ("id", "name", "avatar", "memberNum", "postNum")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    AVATAR_FIELD_NUMBER: _ClassVar[int]
    MEMBERNUM_FIELD_NUMBER: _ClassVar[int]
    POSTNUM_FIELD_NUMBER: _ClassVar[int]
    id: int
    name: str
    avatar: str
    memberNum: int
    postNum: int
    def __init__(self, id: _Optional[int] = ..., name: _Optional[str] = ..., avatar: _Optional[str] = ..., memberNum: _Optional[int] = ..., postNum: _Optional[int] = ...) -> None: ...
