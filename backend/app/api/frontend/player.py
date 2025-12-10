from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Body, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_404_NOT_FOUND
from app.core.config import settings
import logging

router = APIRouter(tags=["player"])

VIDEOS_PATH_CONTAINER = Path(settings.VIDEOS_PATH_CONTAINER).resolve()
templates = Jinja2Templates(directory="templates")

analytics_logger = logging.getLogger("app.player.analytics")


@router.get("/watch", response_class=HTMLResponse)
async def watch(request: Request):
    """
    Список видео. Ищем master.m3u8.
    """
    videos = []

    base = VIDEOS_PATH_CONTAINER
    if not base.exists() or not base.is_dir():
        return templates.TemplateResponse(
            "watch_list.html",
            {"request": request, "videos": [], "error": "Папка с видео не найдена."},
        )

    for p in sorted(base.iterdir()):
        if p.is_dir():
            # Ищем master.m3u8 (новый стандарт) или index.m3u8 (старый)
            has_master = (p / "master.m3u8").exists()
            has_index = (p / "index.m3u8").exists()

            # Есть ли превью?
            has_thumb = (p / "thumbnail.jpg").exists()
            thumb_url = (
                f"/frontend/player/stream/{p.name}/thumbnail.jpg" if has_thumb else None
            )

            if has_master or has_index:
                mtime_timestamp = p.stat().st_mtime
                formatted_mtime = datetime.fromtimestamp(mtime_timestamp).strftime(
                    "%Y-%m-%d %H:%M"
                )
                videos.append(
                    {
                        "id": p.name,
                        "name": p.name,
                        "mtime": formatted_mtime,
                        "thumbnail_url": thumb_url,
                    }
                )

    return templates.TemplateResponse(
        "watch_list.html",
        {"request": request, "videos": videos, "error": None},
    )


@router.get("/watch/{video_id}", response_class=HTMLResponse)
async def player_page(request: Request, video_id: str):
    video_path = VIDEOS_PATH_CONTAINER / video_id

    if (video_path / "master.m3u8").exists():
        playlist_file = "master.m3u8"
    else:
        playlist_file = "index.m3u8"

    video_url = f"/frontend/player/stream/{video_id}/{playlist_file}"

    thumbnail_url = None
    if (video_path / "thumbnail.jpg").exists():
        thumbnail_url = f"/frontend/player/stream/{video_id}/thumbnail.jpg"

    return templates.TemplateResponse(
        "player.html",
        {
            "request": request,
            "video_id": video_id,
            "video_url": video_url,
            "thumbnail_url": thumbnail_url,
        },
    )


# :path позволяет захватывать вложенные пути по типу "720p/seg000.ts"
@router.get("/stream/{video_id}/{file_path:path}")
async def stream_hls_file(video_id: str, file_path: str):
    requested_path = (VIDEOS_PATH_CONTAINER / video_id / file_path).resolve()
    if not str(requested_path).startswith(str(VIDEOS_PATH_CONTAINER)):
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Not found")

    if not requested_path.exists() or not requested_path.is_file():
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Not found")

    suffix = requested_path.suffix.lower()
    headers = {}

    if suffix == ".m3u8":
        headers["Content-Type"] = "application/vnd.apple.mpegurl"
    elif suffix == ".ts":
        headers["Content-Type"] = "video/MP2T"
    elif suffix == ".jpg" or suffix == ".jpeg":
        headers["Content-Type"] = "image/jpeg"

    return FileResponse(str(requested_path), headers=headers)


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
