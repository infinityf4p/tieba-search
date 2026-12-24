from tieba_search._proto import CommonRequest_pb2 as _CommonRequest_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PbPageRequestData(_message.Message):
    __slots__ = ("mark", "kz", "lz", "r", "pid", "with_floor", "floor_rn", "rn", "scr_w", "scr_h", "scr_dip", "q_type", "pn", "common", "forum_id", "floor_sort_type", "source_type")
    MARK_FIELD_NUMBER: _ClassVar[int]
    KZ_FIELD_NUMBER: _ClassVar[int]
    LZ_FIELD_NUMBER: _ClassVar[int]
    R_FIELD_NUMBER: _ClassVar[int]
    PID_FIELD_NUMBER: _ClassVar[int]
    WITH_FLOOR_FIELD_NUMBER: _ClassVar[int]
    FLOOR_RN_FIELD_NUMBER: _ClassVar[int]
    RN_FIELD_NUMBER: _ClassVar[int]
    SCR_W_FIELD_NUMBER: _ClassVar[int]
    SCR_H_FIELD_NUMBER: _ClassVar[int]
    SCR_DIP_FIELD_NUMBER: _ClassVar[int]
    Q_TYPE_FIELD_NUMBER: _ClassVar[int]
    PN_FIELD_NUMBER: _ClassVar[int]
    COMMON_FIELD_NUMBER: _ClassVar[int]
    FORUM_ID_FIELD_NUMBER: _ClassVar[int]
    FLOOR_SORT_TYPE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_TYPE_FIELD_NUMBER: _ClassVar[int]
    mark: int
    kz: int
    lz: int
    r: int
    pid: int
    with_floor: int
    floor_rn: int
    rn: int
    scr_w: int
    scr_h: int
    scr_dip: float
    q_type: int
    pn: int
    common: _CommonRequest_pb2.CommonRequest
    forum_id: int
    floor_sort_type: int
    source_type: int
    def __init__(self, mark: _Optional[int] = ..., kz: _Optional[int] = ..., lz: _Optional[int] = ..., r: _Optional[int] = ..., pid: _Optional[int] = ..., with_floor: _Optional[int] = ..., floor_rn: _Optional[int] = ..., rn: _Optional[int] = ..., scr_w: _Optional[int] = ..., scr_h: _Optional[int] = ..., scr_dip: _Optional[float] = ..., q_type: _Optional[int] = ..., pn: _Optional[int] = ..., common: _Optional[_Union[_CommonRequest_pb2.CommonRequest, _Mapping]] = ..., forum_id: _Optional[int] = ..., floor_sort_type: _Optional[int] = ..., source_type: _Optional[int] = ...) -> None: ...

class PbPageRequest(_message.Message):
    __slots__ = ("data",)
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: PbPageRequestData
    def __init__(self, data: _Optional[_Union[PbPageRequestData, _Mapping]] = ...) -> None: ...
