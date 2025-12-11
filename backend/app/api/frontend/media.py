import logging
import os

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from app.services.minio_service import minio_service

router = APIRouter(tags=["media"])
logger = logging.getLogger(__name__)


async def _read_minio_object_text(minio_key: str) -> str:
    """
    Получаем объект из MinIO и возвращаем его как строку UTF-8.
    Закрываем соединение корректно.
    """
    try:
        obj = await run_in_threadpool(minio_service.get_object, minio_key)
        raw = await run_in_threadpool(obj.read)
    finally:
        try:
            obj.close()
            obj.release_conn()
        except Exception:
            pass

    try:
        return raw.decode("utf-8")
    except Exception as e:
        logger.debug("Decoding error for key %s: %s", minio_key, e)
        raise


def _make_backend_uri(video_id: str, base_dir: str, rel: str) -> str:
    """
    Нормализует относительный путь и возвращает URI на backend.
    base_dir - директория текущего плейлиста (может быть "").
    rel - относительный путь как в плейлисте (может иметь ведущий '/')
    """
    rel = rel.lstrip("/")
    child = f"{base_dir}/{rel}" if base_dir else rel
    return f"/frontend/media/{video_id}/{child}"


def _transform_playlist_text(text: str, video_id: str, current_path: str) -> str:
    """
    Переписывает относительные пути в плейлисте (master или variant).
    current_path — путь запроса в виде "480p/playlist.m3u8" или "master.m3u8"
    """
    base_dir = os.path.dirname(current_path)
    lines = text.splitlines()
    out = []

    for line in lines:
        stripped = line.strip()
        if (
            not stripped
            or stripped.startswith("#")
            or stripped.startswith("http://")
            or stripped.startswith("https://")
        ):
            out.append(line)
            continue

        new_uri = _make_backend_uri(video_id, base_dir, stripped)
        prefix = line[: len(line) - len(line.lstrip())]
        out.append(prefix + new_uri)

    return "\n".join(out)


@router.get("/{video_id}/master.m3u8")
async def get_master_manifest(video_id: str):
    """
    Return transformed master.m3u8 (relative URIs -> /frontend/media/{video_id}/...).
    """
    minio_key = f"hls/{video_id}/master.m3u8"
    logger.debug("Serving master manifest for %s -> %s", video_id, minio_key)

    try:
        text = await _read_minio_object_text(minio_key)
    except Exception as e:
        logger.error("Failed to read master manifest %s: %s", minio_key, e)
        raise HTTPException(
            status_code=404, detail="Master manifest not found or failed to process."
        )

    transformed = _transform_playlist_text(text, video_id, "master.m3u8")
    # небольшой кеш, чтобы не дергать бэкенд постоянно
    headers = {"Cache-Control": "public, max-age=5"}
    return Response(
        content=transformed, media_type="application/vnd.apple.mpegurl", headers=headers
    )


@router.get("/{video_id}/{path:path}")
async def get_signed_media(video_id: str, path: str):
    """
    - If .m3u8 -> fetch from MinIO, transform relative links to backend URIs, return 200.
    - Else (binary segment) -> generate presigned URL and redirect (307).
    """
    minio_key = f"hls/{video_id}/{path}"
    logger.debug("Media request video=%s path=%s -> key=%s", video_id, path, minio_key)

    if path.endswith(".m3u8"):
        try:
            text = await _read_minio_object_text(minio_key)
        except Exception as e:
            logger.error("Failed to fetch playlist %s: %s", minio_key, e)
            raise HTTPException(
                status_code=404, detail="Playlist not found or failed to process"
            )

        transformed = _transform_playlist_text(text, video_id, path)
        headers = {"Cache-Control": "public, max-age=5"}
        return Response(
            content=transformed,
            media_type="application/vnd.apple.mpegurl",
            headers=headers,
        )

    # binary resource (segment, thumbnail, etc.)
    try:
        signed_url = await run_in_threadpool(
            minio_service.get_hls_stream_url, minio_key
        )
        logger.debug("Redirecting to signed URL for %s -> %s", minio_key, signed_url)
        return RedirectResponse(url=signed_url, status_code=307)
    except Exception as e:
        logger.error("Failed to sign media key %s: %s", minio_key, e)
        raise HTTPException(
            status_code=404, detail="Media file not found or failed to sign."
        )
