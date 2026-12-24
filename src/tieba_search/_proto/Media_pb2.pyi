from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Media(_message.Message):
    __slots__ = ("type", "bigPic", "srcPic", "width", "height", "originPic", "originSize", "dynamicPic", "showOriginalBtn")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    BIGPIC_FIELD_NUMBER: _ClassVar[int]
    SRCPIC_FIELD_NUMBER: _ClassVar[int]
    WIDTH_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    ORIGINPIC_FIELD_NUMBER: _ClassVar[int]
    ORIGINSIZE_FIELD_NUMBER: _ClassVar[int]
    DYNAMICPIC_FIELD_NUMBER: _ClassVar[int]
    SHOWORIGINALBTN_FIELD_NUMBER: _ClassVar[int]
    type: int
    bigPic: str
    srcPic: str
    width: int
    height: int
    originPic: str
    originSize: int
    dynamicPic: str
    showOriginalBtn: int
    def __init__(self, type: _Optional[int] = ..., bigPic: _Optional[str] = ..., srcPic: _Optional[str] = ..., width: _Optional[int] = ..., height: _Optional[int] = ..., originPic: _Optional[str] = ..., originSize: _Optional[int] = ..., dynamicPic: _Optional[str] = ..., showOriginalBtn: _Optional[int] = ...) -> None: ...
