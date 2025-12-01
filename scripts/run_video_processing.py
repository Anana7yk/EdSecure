import sys
from pathlib import Path

# добавить backend в sys.path (чтобы можно было импортировать app.* при запуске из корня репо)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.video_processing_service import VideoProcessingService

input_file = Path("test_input.mp4")
out_dir = Path("out_hls")

svc = VideoProcessingService()
res = svc.transcode_to_hls(str(input_file), str(out_dir))
print("Master playlist:", res["master_playlist"])
print("Variants:", res["variant_playlists"])
print("Thumbnail:", res["thumbnail"])
print("Metadata:", res["metadata"])
