from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class PbContent(_message.Message):
    __slots__ = ("type", "text", "link", "src", "bsize", "bigSrc", "cdnSrc", "bigCdnSrc", "c", "voiceMD5", "duringTime", "uid", "dynamic", "width", "height", "originSrc", "originSize", "showOriginalBtn", "cdnSrcActive")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    TEXT_FIELD_NUMBER: _ClassVar[int]
    LINK_FIELD_NUMBER: _ClassVar[int]
    SRC_FIELD_NUMBER: _ClassVar[int]
    BSIZE_FIELD_NUMBER: _ClassVar[int]
    BIGSRC_FIELD_NUMBER: _ClassVar[int]
    CDNSRC_FIELD_NUMBER: _ClassVar[int]
    BIGCDNSRC_FIELD_NUMBER: _ClassVar[int]
    C_FIELD_NUMBER: _ClassVar[int]
    VOICEMD5_FIELD_NUMBER: _ClassVar[int]
    DURINGTIME_FIELD_NUMBER: _ClassVar[int]
    UID_FIELD_NUMBER: _ClassVar[int]
    DYNAMIC_FIELD_NUMBER: _ClassVar[int]
    WIDTH_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    ORIGINSRC_FIELD_NUMBER: _ClassVar[int]
    ORIGINSIZE_FIELD_NUMBER: _ClassVar[int]
    SHOWORIGINALBTN_FIELD_NUMBER: _ClassVar[int]
    CDNSRCACTIVE_FIELD_NUMBER: _ClassVar[int]
    type: int
    text: str
    link: str
    src: str
    bsize: str
    bigSrc: str
    cdnSrc: str
    bigCdnSrc: str
    c: str
    voiceMD5: str
    duringTime: int
    uid: int
    dynamic: str
    width: int
    height: int
    originSrc: str
    originSize: int
    showOriginalBtn: int
    cdnSrcActive: str
    def __init__(self, type: _Optional[int] = ..., text: _Optional[str] = ..., link: _Optional[str] = ..., src: _Optional[str] = ..., bsize: _Optional[str] = ..., bigSrc: _Optional[str] = ..., cdnSrc: _Optional[str] = ..., bigCdnSrc: _Optional[str] = ..., c: _Optional[str] = ..., voiceMD5: _Optional[str] = ..., duringTime: _Optional[int] = ..., uid: _Optional[int] = ..., dynamic: _Optional[str] = ..., width: _Optional[int] = ..., height: _Optional[int] = ..., originSrc: _Optional[str] = ..., originSize: _Optional[int] = ..., showOriginalBtn: _Optional[int] = ..., cdnSrcActive: _Optional[str] = ...) -> None: ...
