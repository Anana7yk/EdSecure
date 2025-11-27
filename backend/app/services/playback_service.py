from sqlalchemy.orm import Session
from app.models.video import Video, VideoStatus
from typing import Optional
import logging
from uuid import UUID

logger = logging.getLogger(__name__)


class PlaybackService:
    def __init__(self, db: Session):
        self.db = db

    def get_video_by_id(self, video_id: str) -> Optional[Video]:
        """Получить видео по ID"""
        try:
            video_uuid = UUID(video_id)
            return self.db.query(Video).filter(Video.id == video_uuid).first()
        except Exception as e:
            logger.error(f"Error getting video {video_id}: {e}")
            return None

    def is_video_ready(self, video_id: str) -> bool:
        """Проверить, готово ли видео к воспроизведению"""
        video = self.get_video_by_id(video_id)
        return video is not None and video.status == VideoStatus.ready

    def get_manifest_url(self, video_id: str) -> str:
        """Получить presigned URL для HLS manifest"""
        from app.services.minio_service import MinIOService

        manifest_path = f"videos/{video_id}/manifest.m3u8"
        return MinIOService.generate_download_url(manifest_path, expires_minutes=60)

    def get_thumbnail_url(self, video_id: str) -> str:
        """Получить presigned URL для thumbnail"""
        from app.services.minio_service import MinIOService

        thumbnail_path = f"thumbnails/{video_id}/thumbnail.jpg"
        return MinIOService.generate_download_url(thumbnail_path, expires_minutes=60)
