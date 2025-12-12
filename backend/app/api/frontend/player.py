import logging
import uuid
from fastapi import APIRouter, Body, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_404_NOT_FOUND
from sqlalchemy.orm import Session
from app.api.v1.dependencies import get_db
from app.services.video_service import video_service
from app.models.video import VideoStatus

router = APIRouter(tags=["player"])
templates = Jinja2Templates(directory="templates")
analytics_logger = logging.getLogger("app.player.analytics")


@router.get("/watch", response_class=HTMLResponse)
async def watch_list(request: Request, db: Session = Depends(get_db)):
    """
    Список видео. Получает данные из БД.
    """
    # Получаем список всех готовых видео из БД
    videos_db = video_service.list_videos(db, video_status=VideoStatus.ready)
    videos_list = []

    for v in videos_db:
        videos_list.append(
            {
                "id": str(v.id),
                "name": v.title,
                "mtime": v.created_at.strftime("%Y-%m-%d %H:%M"),
                "thumbnail_url": f"/frontend/media/{str(v.id)}/thumbnail.jpg",
            }
        )

    return templates.TemplateResponse(
        "watch_list.html",
        {"request": request, "videos": videos_list, "error": None},
    )


@router.get("/watch/{video_id}", response_class=HTMLResponse)
async def player_page(request: Request, video_id: str, db: Session = Depends(get_db)):
    """
    Страница плеера. Генерирует URL, указывающий на наш проксирующий маршрут /media/.
    """
    try:
        video_uuid = uuid.UUID(video_id)
    except ValueError:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Invalid video ID format."
        )

    video = video_service.get_video_by_id(db, video_uuid)

    if not video or video.status != VideoStatus.ready or not video.path:
        raise HTTPException(
            status_code=HTTP_404_NOT_FOUND, detail="Video not found or not ready."
        )
    video_url = f"/frontend/media/{video_id}/master.m3u8"

    thumbnail_url = f"/frontend/media/{video_id}/thumbnail.jpg"

    return templates.TemplateResponse(
        "player.html",
        {
            "request": request,
            "video_id": video_id,
            "video_title": video.title,
            "video_url": video_url,
            "thumbnail_url": thumbnail_url,
        },
    )


@router.post("/analytics")
async def player_analytics(payload: dict = Body(...)):
    """
    Получает аналитические события от плеера и логирует их в app.log.
    payload: { event, video_id, position, timestamp, ... }
    """
    event = payload.get("event", "unknown")
    video_id = payload.get("video_id", "N/A")
    position = payload.get("position", 0)
    analytics_logger.info(
        "PLAYER_EVENT | EVENT=%s | VIDEO_ID=%s | POS=%.2f | RAW=%s",
        event,
        video_id,
        position,
        payload,
    )
    return JSONResponse({"status": "ok"})
