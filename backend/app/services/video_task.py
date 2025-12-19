import shutil
import os
from pathlib import Path
from app.services.minio_service import minio_service
from app.services.video_processing_service import VideoProcessingService
import logging

processor = VideoProcessingService()

logger = logging.getLogger("app.video_task")


def run_transcoding_task(video_id: str, user_id: str, username: str):
    logger.info(f"Starting task for video {video_id}, user {user_id}")
    tmp_dir = Path(f"/tmp/transcode/{user_id}_{video_id}")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    input_file = tmp_dir / "input.mp4"
    output_hls_dir = tmp_dir / "hls"

    try:
        # Скачиваем
        logger.info(f"Downloading raw/{video_id}.mp4 from MinIO...")
        response = minio_service.get_object(f"raw/{video_id}.mp4")
        with open(input_file, "wb") as f:
            f.write(response.read())

        # Транскодируем
        logger.info(f"Starting FFmpeg transcoding for {username}...")
        processor.transcode_to_hls(
            input_path=str(input_file),
            output_dir=str(output_hls_dir),
            username=username,
        )

        # Загружаем
        logger.info(f"Uploading HLS segments to MinIO...")
        for root, dirs, files in os.walk(output_hls_dir):
            for file in files:
                local_path = Path(root) / file
                rel_path = local_path.relative_to(output_hls_dir)
                minio_path = f"hls/{user_id}/{video_id}/{rel_path}"

                with open(local_path, "rb") as f_data:
                    file_stat = os.stat(local_path)
                    # Определяем MIME-тип
                    content_type = "video/MP2T"
                    if file.endswith(".m3u8"):
                        content_type = "application/vnd.apple.mpegurl"
                    if file.endswith(".jpg"):
                        content_type = "image/jpeg"

                    minio_service.upload_file(
                        minio_path, f_data, file_stat.st_size, content_type
                    )
        logger.info("Transcoding task finished successfully!")

    except Exception as e:
        logger.error(f"Error in transcoding task: {str(e)}", exc_info=True)
        raise e
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
