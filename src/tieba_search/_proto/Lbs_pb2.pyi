from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Lbs(_message.Message):
    __slots__ = ("lat", "lng", "name", "sn", "distance")
    LAT_FIELD_NUMBER: _ClassVar[int]
    LNG_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    SN_FIELD_NUMBER: _ClassVar[int]
    DISTANCE_FIELD_NUMBER: _ClassVar[int]
    lat: str
    lng: str
    name: str
    sn: str
    distance: str
    def __init__(self, lat: _Optional[str] = ..., lng: _Optional[str] = ..., name: _Optional[str] = ..., sn: _Optional[str] = ..., distance: _Optional[str] = ...) -> None: ...
