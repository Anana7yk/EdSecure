import logging
import os
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from app.services.minio_service import minio_service

router = APIRouter(tags=["media"])
logger = logging.getLogger(__name__)


async def _read_minio_object_text(minio_key: str) -> str:
    try:
        obj = await run_in_threadpool(minio_service.get_object, minio_key)
        raw = await run_in_threadpool(obj.read)
        obj.close()
        obj.release_conn()
        return raw.decode("utf-8")
    except Exception as e:
        logger.error("Error reading MinIO key %s: %s", minio_key, e)
        raise


def _make_backend_uri(user_id: str, video_id: str, base_dir: str, rel: str) -> str:
    rel = rel.lstrip("/")
    child = f"{base_dir}/{rel}" if base_dir else rel
    # соблюдаем структуру: /frontend/media/{user_id}/{video_id}/{path}
    return f"/frontend/media/{user_id}/{video_id}/{child}"


def _transform_playlist_text(
    text: str, user_id: str, video_id: str, current_path: str
) -> str:
    base_dir = os.path.dirname(current_path)
    lines = text.splitlines()
    out = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("http"):
            out.append(line)
            continue
        # Передаем user_id в генератор ссылок
        new_uri = _make_backend_uri(user_id, video_id, base_dir, stripped)
        out.append(new_uri)
    return "\n".join(out)


# Роут для мастер-манифеста
@router.get("/{user_id}/{video_id}/master.m3u8")
@router.head("/{user_id}/{video_id}/master.m3u8")
async def get_master_manifest(user_id: str, video_id: str):
    minio_key = f"hls/{user_id}/{video_id}/master.m3u8"

    try:
        text = await _read_minio_object_text(minio_key)
        transformed = _transform_playlist_text(text, user_id, video_id, "master.m3u8")
        return Response(content=transformed, media_type="application/vnd.apple.mpegurl")
    except Exception:
        raise HTTPException(status_code=404)


# Общий роут для сегментов, вложенных плейлистов и картинок
@router.get("/{user_id}/{video_id}/{path:path}")
@router.head("/{user_id}/{video_id}/{path:path}")
async def get_signed_media(user_id: str, video_id: str, path: str):
    minio_key = f"hls/{user_id}/{video_id}/{path}"

    # Если это вложенный плейлист (например, 480p/playlist.m3u8)
    if path.endswith(".m3u8"):
        try:
            text = await _read_minio_object_text(minio_key)
            transformed = _transform_playlist_text(text, user_id, video_id, path)
            return Response(
                content=transformed, media_type="application/vnd.apple.mpegurl"
            )
        except Exception:
            raise HTTPException(status_code=404)

    # Если это сегмент (.ts) или картинка (.jpg)
    try:
        signed_url = await run_in_threadpool(
            minio_service.get_hls_stream_url, minio_key
        )
        return RedirectResponse(url=signed_url, status_code=307)
    except Exception:
        raise HTTPException(status_code=404)
