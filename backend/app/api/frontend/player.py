from datetime import datetime
from fastapi import APIRouter, Body, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_404_NOT_FOUND
from app.models import User
from pathlib import Path
from app.core.config import settings

router = APIRouter(tags=["player"])

VIDEOS_PATH_CONTAINER = Path(settings.VIDEOS_PATH_CONTAINER).resolve()
templates = Jinja2Templates(directory="templates")


@router.get("/watch", response_class=HTMLResponse)
async def watch(request: Request):
    """
    Список всех видео (каталогов) в VIDEOS_PATH_CONTAINER.
    Каждая папка считается video_id — по клику открывается /frontend/player/watch/{video_id}
    """
    videos = []

    # проверим, что папка существует
    base = VIDEOS_PATH_CONTAINER
    if not base.exists() or not base.is_dir():
        return templates.TemplateResponse(
            "watch_list.html",
            {"request": request, "videos": [], "error": "Папка с видео не найдена."},
        )

    # перебираем поддиректории
    for p in sorted(base.iterdir()):
        if p.is_dir():
            # проверим есть ли index.m3u8 внутри (тогда считаем это видео)
            has_m3u8 = (p / "index.m3u8").exists()
            mtime_timestamp = p.stat().st_mtime
            formatted_mtime = datetime.fromtimestamp(mtime_timestamp).strftime(
                "%Y-%m-%d %H:%M"
            )
            videos.append(
                {
                    "id": p.name,
                    "name": p.name,  # пока что название и id одно и то же
                    "has_m3u8": has_m3u8,
                    "mtime": formatted_mtime,
                }
            )

    return templates.TemplateResponse(
        "watch_list.html",
        {"request": request, "videos": videos, "error": None},
    )


@router.get("/watch/{video_id}", response_class=HTMLResponse)
async def player_page(request: Request, video_id: str):
    video_url = f"/frontend/player/stream/{video_id}/index.m3u8"
    return templates.TemplateResponse(
        "player.html",
        {"request": request, "video_id": video_id, "video_url": video_url},
    )


@router.get("/stream/{video_id}/{filename}")
async def stream_hls_file(video_id: str, filename: str):
    requested_path = (VIDEOS_PATH_CONTAINER / video_id / filename).resolve()
    if not str(requested_path).startswith(str(VIDEOS_PATH_CONTAINER)):
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Not found")
    if not requested_path.exists() or not requested_path.is_file():
        raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Not found")
    headers = {}
    if requested_path.suffix == ".m3u8":
        headers["Content-Type"] = "application/vnd.apple.mpegurl"
    elif requested_path.suffix == ".ts":
        headers["Content-Type"] = "video/MP2T"
    return FileResponse(str(requested_path), headers=headers)


@router.post("/analytics")
async def player_analytics(payload: dict = Body(...)):
    """
    Получает аналитические события от плеера.
    payload: { event, video_id, position, timestamp, ... }
    """
    # дописать после добавления логгера
    # logging.info("Player analytics: %s", payload)
    return JSONResponse({"status": "ok"})
