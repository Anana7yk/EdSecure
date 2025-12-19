import logging
import uuid
from fastapi import APIRouter, BackgroundTasks, Body, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_404_NOT_FOUND
from sqlalchemy.orm import Session
from app.api.v1.dependencies import get_current_user, get_db
from app.services.video_service import video_service
from app.models.video import VideoStatus
from app.services.video_task import run_transcoding_task
from app.services.minio_service import minio_service

router = APIRouter(tags=["player"])
templates = Jinja2Templates(directory="templates")
analytics_logger = logging.getLogger("app.player.analytics")


@router.get("/watch", response_class=HTMLResponse)
async def watch_list(request: Request, db: Session = Depends(get_db)):
    """
    Список видео. Получает данные из БД.
    """
    # Получаем список готовых видео из БД
    videos_db = video_service.list_videos(db)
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
async def player_page(
    request: Request,
    video_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    video = video_service.get_video_by_id(db, uuid.UUID(video_id))
    if not video:
        raise HTTPException(404)

    user_id = str(current_user.id)
    master_key = f"hls/{user_id}/{video_id}/master.m3u8"
    is_ready = minio_service.file_exists(master_key)
    return templates.TemplateResponse(
        "player.html",
        {
            "request": request,
            "video_id": video_id,
            "video_title": video.title,
            "is_ready": is_ready,
            "video_url": f"/frontend/media/{user_id}/{video_id}/master.m3u8",
            "thumbnail_url": f"/frontend/media/{user_id}/{video_id}/thumbnail.jpg",
        },
    )


@router.post("/process/{video_id}")
async def start_processing(
    video_id: str,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    # Запускаем задачу в фоне
    background_tasks.add_task(
        run_transcoding_task,
        video_id,
        str(current_user.id),
        f"{current_user.first_name} {current_user.last_name}",
    )
    return {"status": "started"}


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
