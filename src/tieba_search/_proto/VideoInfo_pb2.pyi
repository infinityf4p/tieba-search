from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class VideoInfo(_message.Message):
    __slots__ = ("videoUrl", "videoDuration", "videoWidth", "videoHeight", "thumbnailUrl")
    VIDEOURL_FIELD_NUMBER: _ClassVar[int]
    VIDEODURATION_FIELD_NUMBER: _ClassVar[int]
    VIDEOWIDTH_FIELD_NUMBER: _ClassVar[int]
    VIDEOHEIGHT_FIELD_NUMBER: _ClassVar[int]
    THUMBNAILURL_FIELD_NUMBER: _ClassVar[int]
    videoUrl: str
    videoDuration: int
    videoWidth: int
    videoHeight: int
    thumbnailUrl: str
    def __init__(self, videoUrl: _Optional[str] = ..., videoDuration: _Optional[int] = ..., videoWidth: _Optional[int] = ..., videoHeight: _Optional[int] = ..., thumbnailUrl: _Optional[str] = ...) -> None: ...
