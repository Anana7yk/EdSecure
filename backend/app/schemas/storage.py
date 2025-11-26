from pydantic import BaseModel, Field


class UploadURLResponse(BaseModel):
    upload_url: str = Field(
        ..., description="Временная ссылка для загрузки файла в хранилище."
    )
    file_id: str = Field(..., description="Уникальный идентификатор файла в хранилище.")
    method: str = Field(
        default="PUT",
        description="HTTP-метод, который используется для загрузки файла.",
        json_schema_extra={"example": "PUT"},
    )

    model_config = {
        "extra": "ignore",
    }


class DownloadURLResponse(BaseModel):
    download_url: str = Field(
        ..., description="Временная ссылка для скачивания файла из хранилища."
    )
    filename: str = Field(
        ...,
        description="Имя файла, которое будет предложено при скачивании.",
        json_schema_extra={"example": "video.mp4"},
    )

    model_config = {
        "extra": "ignore",
    }
