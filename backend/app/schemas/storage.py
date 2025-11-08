from pydantic import BaseModel


class UploadURLResponse(BaseModel):
    upload_url: str #временная ссылка для загрузки файла
    file_id: str #уникальный идентификатор файла
    method: str = "PUT" #метод HTTP для загрузки файла

class DownloadURLResponse(BaseModel):
    download_url: str #временная ссылка для скачивания файла
    filename: str

