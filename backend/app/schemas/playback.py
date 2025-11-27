from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class VideoManifestResponse(BaseModel):
    video_id: UUID
    manifest_url: str
    expires_in: int
    status: str


class ThumbnailResponse(BaseModel):
    video_id: UUID
    thumbnail_url: str
    expires_in: int
    status: str


class ErrorResponse(BaseModel):
    error: str
    message: str
    detail: Optional[str] = None
