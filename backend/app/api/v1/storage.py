import uuid
from fastapi import APIRouter, Depends, HTTPException
from app.services.minio_service import minio_service
from app.schemas import UploadURLResponse, DownloadURLResponse
from fastapi import UploadFile, File, Response
from app.api.v1.dependencies import get_current_user
from app.models.user import User
from starlette.concurrency import (
    run_in_threadpool,
)

router = APIRouter(tags=["storage"])


@router.post(
    "/upload-url", response_model=UploadURLResponse
)  # обработчик POST запроса, с гарантией ответа в схеме UploadURLResponse
async def generate_upload_url(
    current_user: User = Depends(get_current_user),
):
    """
    Генерирует presigned URL для загрузки видео
    Фронтенд должен использовать этот URL для прямого upload в MinIO
    """
    # Генерируем уникальный ID для файла
    file_id = f"{uuid.uuid4()}.mp4"

    try:
        upload_url = minio_service.generate_upload_url(
            file_id
        )  # получаем presigned URL от MinIO сервиса
        return UploadURLResponse(upload_url=upload_url, file_id=file_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Не удалось сгенерировать ссылку для загрузки: {str(e)}",
        )


@router.get("/download-url/{file_id}", response_model=DownloadURLResponse)
async def generate_download_url(
    file_id: str,
    current_user: User = Depends(get_current_user),
):
    """
    Генерирует presigned URL для скачивания видео
    """
    if not minio_service.file_exists(file_id):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        download_url = minio_service.generate_download_url(file_id)
        return DownloadURLResponse(download_url=download_url, filename=file_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Не удалось сгенерировать ссылку для скачивания: {str(e)}",
        )


@router.post("/upload", status_code=200)
async def upload_file_via_backend(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """Загружает файл через бэкэнд"""
    file_id = f"{uuid.uuid4()}-{file.filename}"
    try:
        # Запускаем синхронную функцию в пуле потоков
        await run_in_threadpool(
            minio_service.upload_file, file_id, file.file, file.size, file.content_type
        )
        return {"message": "File uploaded successfully", "file_id": file_id}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Ошибка при загрузке файла через бэкэнд: {str(e)}"
        )


@router.get("/download/{object_name}")
async def download_file_via_backend(
    object_name: str,
    current_user: User = Depends(get_current_user),
):
    """Скачивает файл через бэкэнд"""
    if not minio_service.file_exists(object_name):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        response_object = minio_service.get_object(object_name)
        return Response(
            content=response_object.read(),
            media_type="application/octet-stream",
            headers={"Content-Disposition": f"attachment; filename={object_name}"},
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при скачивании файла через бэкэнд: {str(e)}",
        )


@router.post("/create-bucket", status_code=201)
async def create_new_bucket(
    bucket_name: str,
    current_user: User = Depends(get_current_user),
):  # Принимаем bucket_name как параметр строки запроса
    """Создает новый бакет в MinIO"""
    try:
        bucket_created = await run_in_threadpool(
            minio_service.create_bucket, bucket_name
        )
        if bucket_created:
            return {
                "message": f"Бакет '{bucket_name}' успешно создан.",
                "bucket_name": bucket_name,
            }
        else:
            return {
                "message": f"Бакет '{bucket_name}' уже существует.",
                "bucket_name": bucket_name,
            }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Ошибка при создании бакета: {str(e)}"
        )
