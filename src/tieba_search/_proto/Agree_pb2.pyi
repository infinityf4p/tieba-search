from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Agree(_message.Message):
    __slots__ = ("agreeNum", "hasAgree", "disagreeNum")
    AGREENUM_FIELD_NUMBER: _ClassVar[int]
    HASAGREE_FIELD_NUMBER: _ClassVar[int]
    DISAGREENUM_FIELD_NUMBER: _ClassVar[int]
    agreeNum: int
    hasAgree: int
    disagreeNum: int
    def __init__(self, agreeNum: _Optional[int] = ..., hasAgree: _Optional[int] = ..., disagreeNum: _Optional[int] = ...) -> None: ...
