from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class CommonRequest(_message.Message):
    __slots__ = ("_client_type", "_client_version", "_client_id", "cuid", "net_type", "pversion", "cuid_galaxy2", "user_agent")
    _CLIENT_TYPE_FIELD_NUMBER: _ClassVar[int]
    _CLIENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    _CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    FROM_FIELD_NUMBER: _ClassVar[int]
    CUID_FIELD_NUMBER: _ClassVar[int]
    NET_TYPE_FIELD_NUMBER: _ClassVar[int]
    PVERSION_FIELD_NUMBER: _ClassVar[int]
    CUID_GALAXY2_FIELD_NUMBER: _ClassVar[int]
    USER_AGENT_FIELD_NUMBER: _ClassVar[int]
    _client_type: int
    _client_version: str
    _client_id: str
    cuid: str
    net_type: int
    pversion: str
    cuid_galaxy2: str
    user_agent: str
    def __init__(self, _client_type: _Optional[int] = ..., _client_version: _Optional[str] = ..., _client_id: _Optional[str] = ..., cuid: _Optional[str] = ..., net_type: _Optional[int] = ..., pversion: _Optional[str] = ..., cuid_galaxy2: _Optional[str] = ..., user_agent: _Optional[str] = ..., **kwargs) -> None: ...
