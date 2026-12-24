from tieba_search._proto import CommonRequest_pb2 as _CommonRequest_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PbFloorRequestData(_message.Message):
    __slots__ = ("kz", "pid", "spid", "pn", "scr_w", "scr_h", "scr_dip", "common", "is_comm_reverse", "forum_id", "ori_ugc_type")
    KZ_FIELD_NUMBER: _ClassVar[int]
    PID_FIELD_NUMBER: _ClassVar[int]
    SPID_FIELD_NUMBER: _ClassVar[int]
    PN_FIELD_NUMBER: _ClassVar[int]
    SCR_W_FIELD_NUMBER: _ClassVar[int]
    SCR_H_FIELD_NUMBER: _ClassVar[int]
    SCR_DIP_FIELD_NUMBER: _ClassVar[int]
    COMMON_FIELD_NUMBER: _ClassVar[int]
    IS_COMM_REVERSE_FIELD_NUMBER: _ClassVar[int]
    FORUM_ID_FIELD_NUMBER: _ClassVar[int]
    ORI_UGC_TYPE_FIELD_NUMBER: _ClassVar[int]
    kz: int
    pid: int
    spid: int
    pn: int
    scr_w: int
    scr_h: int
    scr_dip: float
    common: _CommonRequest_pb2.CommonRequest
    is_comm_reverse: int
    forum_id: int
    ori_ugc_type: int
    def __init__(self, kz: _Optional[int] = ..., pid: _Optional[int] = ..., spid: _Optional[int] = ..., pn: _Optional[int] = ..., scr_w: _Optional[int] = ..., scr_h: _Optional[int] = ..., scr_dip: _Optional[float] = ..., common: _Optional[_Union[_CommonRequest_pb2.CommonRequest, _Mapping]] = ..., is_comm_reverse: _Optional[int] = ..., forum_id: _Optional[int] = ..., ori_ugc_type: _Optional[int] = ...) -> None: ...

class PbFloorRequest(_message.Message):
    __slots__ = ("data",)
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: PbFloorRequestData
    def __init__(self, data: _Optional[_Union[PbFloorRequestData, _Mapping]] = ...) -> None: ...
