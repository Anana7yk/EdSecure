import uuid
from fastapi import APIRouter, HTTPException
from app.services.minio_service import minio_service
from app.schemas import UploadURLResponse, DownloadURLResponse

router = APIRouter(tags=["storage"])  # группа эндпоинтов для работы с хранилищем


@router.post(
    "/upload-url", response_model=UploadURLResponse
)  # обработчик POST запроса, с гарантией ответа в схеме UploadURLResponse
async def generate_upload_url():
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
async def generate_download_url(file_id: str):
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
