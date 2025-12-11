# VideoProcessingService

Описание
--------
VideoProcessingService — сервис для обработки видео: извлечение метаданных (ffprobe), генерация миниатюры (thumbnail) и транскодирование в HLS (несколько качеств + master playlist). Предназначен для использования внутри backend-приложения (например, в `backend/app/services`).

Требования
---------
- ffmpeg (с поддержкой HLS) — доступна команда `ffmpeg`
- ffprobe — доступна команда `ffprobe`
- Python 3.11 (совместимо со средой проекта)
- При необходимости — доступ к MinIO/облаку для загрузки артефактов (реализация загрузки в MinIO не обязательна и может быть интегрирована отдельно)

Файловая структура выходных артефактов
--------------------------------------
При вызове `transcode_to_hls(input_path, output_dir, username)` в `output_dir` создаются:
- `master.m3u8` — мастер-плейлист
- папки для каждого качества, например `1080p/playlist.m3u8` и сегменты `1080p/seg001.ts`, ...
- `thumbnail.jpg` — миниатюра (первый кадр)
- (опционально) дополнительные логи/metadata

API (кратко)
------------
Класс: `VideoProcessingService(ffmpeg_cmd="ffmpeg", ffprobe_cmd="ffprobe")`

Методы:
- `extract_metadata(input_path: str) -> dict`
  Возвращает упрощённые метаданные: duration, video (codec,width,height), audio (codec) и полный JSON ffprobe в ключе `raw`. Выбрасывает `subprocess.CalledProcessError` при ошибке ffprobe.

- `generate_thumbnail(input_path: str, out_path: str, time: str = "00:00:00") -> None`
  Генерирует одно изображение (jpg) из видео в момент `time` (по умолчанию первый кадр).

- `transcode_to_hls(input_path: str, output_dir: str, username: str, variants: Optional[List[VariantSpec]] = None) -> dict`
  Полная оркестрация: извлекает метаданные, транскодирует заданные (или дефолтные) варианты в HLS, собирает `master.m3u8` и генерирует thumbnail. Возвращает словарь с путями (`master_playlist`, `variant_playlists`, `thumbnail`) и `metadata`. Добавляется водяной знак с текстом `username`.

Пример использования
--------------------
```python
from app.services.video_processing_service import VideoProcessingService

svc = VideoProcessingService()
res = svc.transcode_to_hls("/tmp/input.mp4", "/tmp/output", "John Smith")
print("Master:", res["master_playlist"])
print("Variants:", res["variant_playlists"])
print("Thumbnail:", res["thumbnail"])
print("Metadata:", res["metadata"])
```

Этот скрипт есть в scripts/run_video_processing.py

Запуск скрипта
--------------

По умолчанию скрипт берёт исходные видео из `videos/video_material` и кладёт HLS-артефакты в `videos/hls_material`, создавая отдельную папку для каждого видео.

- Обработать все видео из папки по умолчанию:
```bash
python3 scripts/run_video_processing.py
```

- Обработать один конкретный файл:
```bash
python3 scripts/run_video_processing.py --single videos/video_material/example.mp4
```

- Указать свои папки (источник и назначение):
```bash
python3 scripts/run_video_processing.py --source path/to/input_folder --dest path/to/output_folder
```

Просмотр результата локально
---------------------------

1. После обработки для каждого файла будет создана своя папка в `videos/hls_material/<video_name>` с `master.m3u8`, папками 1080p/720p/480p/360p и сегментами, а также `thumbnail.jpg`.

2. Поднять статический HTTP-сервер, указывая папку конкретного видео (например для видео `myvideo`):
```bash
python3 -m http.server 8576 --directory videos/hls_material/myvideo
```

3. В другом терминале воспроизвести HLS-поток:
```bash
ffplay http://localhost:8576/master.m3u8
# или открыть URL в VLC: http://localhost:8576/master.m3u8
```

Примечания
---------
- Убедитесь, что в системе установлены `ffmpeg` и `ffprobe`.
- Для тестового файла можно сгенерировать пример:
```bash
ffmpeg -f lavfi -i testsrc=duration=8:size=1280x720:rate=25 -f lavfi -i sine=frequency=1000 \
  -c:v libx264 -c:a aac videos/video_material/test_input.mp4
```
Пример команд ffmpeg (используемые внутри)
------------------------------------------
- Транскодирование варианта (пример):
```
ffmpeg -y -i input.mp4 -c:v libx264 -b:v 3000k -maxrate 3180k -bufsize 6000k \
  -vf "scale=-2:720" -c:a aac -b:a 128k -ar 48000 \
  -hls_time 6 -hls_playlist_type vod -hls_segment_filename '720p/seg%03d.ts' 720p/playlist.m3u8
```
- Генерация thumbnail:
```
ffmpeg -y -ss 00:00:00 -i input.mp4 -frames:v 1 -q:v 2 thumbnail.jpg
```
- Получение метаданных:
```
ffprobe -v quiet -print_format json -show_format -show_streams input.mp4
```

Интеграция с MinIO / хранилищем
------------------------------
Сервис не навязывает способ хранения. После получения файлов в `output_dir` можно:
- загрузить артефакты в MinIO (presigned URL / API)
- или оставить их на диске/в томе и отдавать через CDN
