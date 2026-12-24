from tieba_search._proto import Abstract_pb2 as _Abstract_pb2
from tieba_search._proto import Agree_pb2 as _Agree_pb2
from tieba_search._proto import AlaLiveInfo_pb2 as _AlaLiveInfo_pb2
from tieba_search._proto import Media_pb2 as _Media_pb2
from tieba_search._proto import PbContent_pb2 as _PbContent_pb2
from tieba_search._proto import SimpleForum_pb2 as _SimpleForum_pb2
from tieba_search._proto import User_pb2 as _User_pb2
from tieba_search._proto import VideoInfo_pb2 as _VideoInfo_pb2
from tieba_search._proto import Voice_pb2 as _Voice_pb2
from tieba_search._proto import ZhiBoInfoTW_pb2 as _ZhiBoInfoTW_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ThreadInfo(_message.Message):
    __slots__ = ("id", "threadId", "title", "replyNum", "viewNum", "lastTimeInt", "isTop", "isGood", "is_voice_thread", "author", "_abstract", "media", "voice_info", "forumId", "forumName", "firstPostId", "createTime", "collect_status", "collect_mark_pid", "authorId", "twzhibo_info", "videoInfo", "ala_info", "agreeNum", "agree", "firstPostContent", "forumInfo", "isDeleted")
    ID_FIELD_NUMBER: _ClassVar[int]
    THREADID_FIELD_NUMBER: _ClassVar[int]
    TITLE_FIELD_NUMBER: _ClassVar[int]
    REPLYNUM_FIELD_NUMBER: _ClassVar[int]
    VIEWNUM_FIELD_NUMBER: _ClassVar[int]
    LASTTIMEINT_FIELD_NUMBER: _ClassVar[int]
    ISTOP_FIELD_NUMBER: _ClassVar[int]
    ISGOOD_FIELD_NUMBER: _ClassVar[int]
    IS_VOICE_THREAD_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_FIELD_NUMBER: _ClassVar[int]
    _ABSTRACT_FIELD_NUMBER: _ClassVar[int]
    MEDIA_FIELD_NUMBER: _ClassVar[int]
    VOICE_INFO_FIELD_NUMBER: _ClassVar[int]
    FORUMID_FIELD_NUMBER: _ClassVar[int]
    FORUMNAME_FIELD_NUMBER: _ClassVar[int]
    FIRSTPOSTID_FIELD_NUMBER: _ClassVar[int]
    CREATETIME_FIELD_NUMBER: _ClassVar[int]
    COLLECT_STATUS_FIELD_NUMBER: _ClassVar[int]
    COLLECT_MARK_PID_FIELD_NUMBER: _ClassVar[int]
    AUTHORID_FIELD_NUMBER: _ClassVar[int]
    TWZHIBO_INFO_FIELD_NUMBER: _ClassVar[int]
    VIDEOINFO_FIELD_NUMBER: _ClassVar[int]
    ALA_INFO_FIELD_NUMBER: _ClassVar[int]
    AGREENUM_FIELD_NUMBER: _ClassVar[int]
    AGREE_FIELD_NUMBER: _ClassVar[int]
    FIRSTPOSTCONTENT_FIELD_NUMBER: _ClassVar[int]
    FORUMINFO_FIELD_NUMBER: _ClassVar[int]
    ISDELETED_FIELD_NUMBER: _ClassVar[int]
    id: int
    threadId: int
    title: str
    replyNum: int
    viewNum: int
    lastTimeInt: int
    isTop: int
    isGood: int
    is_voice_thread: int
    author: _User_pb2.User
    _abstract: _containers.RepeatedCompositeFieldContainer[_Abstract_pb2.Abstract]
    media: _containers.RepeatedCompositeFieldContainer[_Media_pb2.Media]
    voice_info: _containers.RepeatedCompositeFieldContainer[_Voice_pb2.Voice]
    forumId: int
    forumName: str
    firstPostId: int
    createTime: int
    collect_status: int
    collect_mark_pid: str
    authorId: int
    twzhibo_info: _ZhiBoInfoTW_pb2.ZhiBoInfoTW
    videoInfo: _VideoInfo_pb2.VideoInfo
    ala_info: _AlaLiveInfo_pb2.AlaLiveInfo
    agreeNum: int
    agree: _Agree_pb2.Agree
    firstPostContent: _containers.RepeatedCompositeFieldContainer[_PbContent_pb2.PbContent]
    forumInfo: _SimpleForum_pb2.SimpleForum
    isDeleted: int
    def __init__(self, id: _Optional[int] = ..., threadId: _Optional[int] = ..., title: _Optional[str] = ..., replyNum: _Optional[int] = ..., viewNum: _Optional[int] = ..., lastTimeInt: _Optional[int] = ..., isTop: _Optional[int] = ..., isGood: _Optional[int] = ..., is_voice_thread: _Optional[int] = ..., author: _Optional[_Union[_User_pb2.User, _Mapping]] = ..., _abstract: _Optional[_Iterable[_Union[_Abstract_pb2.Abstract, _Mapping]]] = ..., media: _Optional[_Iterable[_Union[_Media_pb2.Media, _Mapping]]] = ..., voice_info: _Optional[_Iterable[_Union[_Voice_pb2.Voice, _Mapping]]] = ..., forumId: _Optional[int] = ..., forumName: _Optional[str] = ..., firstPostId: _Optional[int] = ..., createTime: _Optional[int] = ..., collect_status: _Optional[int] = ..., collect_mark_pid: _Optional[str] = ..., authorId: _Optional[int] = ..., twzhibo_info: _Optional[_Union[_ZhiBoInfoTW_pb2.ZhiBoInfoTW, _Mapping]] = ..., videoInfo: _Optional[_Union[_VideoInfo_pb2.VideoInfo, _Mapping]] = ..., ala_info: _Optional[_Union[_AlaLiveInfo_pb2.AlaLiveInfo, _Mapping]] = ..., agreeNum: _Optional[int] = ..., agree: _Optional[_Union[_Agree_pb2.Agree, _Mapping]] = ..., firstPostContent: _Optional[_Iterable[_Union[_PbContent_pb2.PbContent, _Mapping]]] = ..., forumInfo: _Optional[_Union[_SimpleForum_pb2.SimpleForum, _Mapping]] = ..., isDeleted: _Optional[int] = ...) -> None: ...
