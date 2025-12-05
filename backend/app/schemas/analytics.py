from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, UUID4
from enum import Enum


class ViewingEventTypeEnum(str, Enum):
    PLAY = "play"
    PAUSE = "pause"
    SEEK = "seek"
    COMPLETE = "complete"
    BUFFER = "buffer"
    QUALITY_CHANGE = "quality_change"


class ViewingSessionBase(BaseModel):
    video_id: UUID4
    device_type: Optional[str] = None
    browser: Optional[str] = None
    ip_address: Optional[str] = None


class ViewingSessionCreate(ViewingSessionBase):
    total_video_duration: float


class ViewingSessionResponse(ViewingSessionBase):
    id: UUID4
    user_id: UUID4
    start_time: datetime
    end_time: Optional[datetime] = None
    max_watched_time: float
    progress_percentage: float
    status: str
    
    class Config:
        from_attributes = True


class ViewingEventBase(BaseModel):
    event_type: ViewingEventTypeEnum
    video_time: float
    event_data: Optional[Dict[str, Any]] = None
    playback_rate: float = 1.0
    quality: Optional[str] = None


class ViewingEventCreate(ViewingEventBase):
    session_id: UUID4


class ViewingEventResponse(ViewingEventBase):
    id: UUID4
    session_id: UUID4
    timestamp: datetime
    
    class Config:
        from_attributes = True