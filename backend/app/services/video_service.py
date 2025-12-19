from sqlalchemy.orm import Session
from app.models import Video
from app.schemas.video import VideoCreate
from uuid import UUID, uuid4
from app.models import VideoStatus
from app.schemas.video import VideoUpdate


class VideoService:
    def create_video(
        self, db: Session, video_create: VideoCreate, owner_id: UUID
    ) -> Video:
        # Генерируем ID один раз
        video_id = uuid4()
        data = video_create.model_dump()

        if not data.get("owner_id"):
            data["owner_id"] = owner_id

        # Принудительно ставим path равным video_id,
        # чтобы роутер /frontend/media/{video_id}/ знал, где искать
        db_video = Video(
            id=video_id,
            path=str(video_id),
            status=VideoStatus.pending,
            **{
                k: v for k, v in data.items() if k != "path"
            }  # избегаем дублирования path из payload
        )

        db.add(db_video)
        db.commit()
        db.refresh(db_video)
        return db_video

    def get_video_by_id(self, db: Session, video_id: UUID) -> Video | None:
        result = db.query(Video).filter(Video.id == video_id).first()
        return result

    def list_videos(
        self,
        db: Session,
        owner_id: UUID | None = None,
        video_status: VideoStatus | None = None,
    ) -> list[Video]:
        query = db.query(Video)
        if owner_id:
            query = query.filter(Video.owner_id == owner_id)
        if video_status:
            query = query.filter(Video.status == video_status)
        return query.all()

    def update_video(
        self, db: Session, video_id: UUID, video_update: VideoUpdate
    ) -> Video | None:
        db_video = db.query(Video).filter(Video.id == video_id).first()
        if not db_video:
            return None
        for key, value in video_update.model_dump(exclude_unset=True).items():
            setattr(db_video, key, value)
        db.commit()
        db.refresh(db_video)
        return db_video

    def delete_video(self, db: Session, video_id: UUID) -> bool:
        deleted_count = (
            db.query(Video)
            .filter(Video.id == video_id)
            .delete(synchronize_session=False)
        )
        db.commit()
        return deleted_count > 0


video_service = VideoService()
