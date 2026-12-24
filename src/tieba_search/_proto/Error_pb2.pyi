from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Error(_message.Message):
    __slots__ = ("error_code", "error_msg", "user_msg")
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    ERROR_MSG_FIELD_NUMBER: _ClassVar[int]
    USER_MSG_FIELD_NUMBER: _ClassVar[int]
    error_code: int
    error_msg: str
    user_msg: str
    def __init__(self, error_code: _Optional[int] = ..., error_msg: _Optional[str] = ..., user_msg: _Optional[str] = ...) -> None: ...
