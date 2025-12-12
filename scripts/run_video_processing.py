import sys
from pathlib import Path
import argparse
import time
from typing import Set

# добавить backend в sys.path (чтобы можно было импортировать app.* при запуске из корня репо)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.video_processing_service import VideoProcessingService


def is_video_file(p: Path, exts: Set[str]) -> bool:
    """Проверить, что файл имеет видео-расширение"""
    return p.is_file() and p.suffix.lower() in exts


def unique_out_dir(base: Path, stem: str) -> Path:
    """
    Вернуть уникальную папку для вывода.
    Если base/stem уже существует — добавить временную метку.
    """
    candidate = base / stem
    if not candidate.exists():
        return candidate
    return base / f"{stem}_{int(time.time())}"


def process_file(
    svc: VideoProcessingService, input_path: Path, out_base: Path, username: str
) -> None:
    """Обработать один файл: транскод и thumbnail"""
    print(f"[INFO] Обработка: {input_path}")
    out_dir = unique_out_dir(out_base, input_path.stem)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        res = svc.transcode_to_hls(str(input_path), str(out_dir), username)
        print(f"[OK] {input_path.name} -> {res['master_playlist']}")
    except Exception as e:
        print(f"[ERROR] Ошибка при обработке {input_path.name}: {e}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Транскодирование видео в HLS (папка -> папка)"
    )
    parser.add_argument(
        "--source",
        "-s",
        type=str,
        default="../videos/video_material",
        help="Папка с исходными видео (по умолчанию videos/video_material)",
    )
    parser.add_argument(
        "--dest",
        "-d",
        type=str,
        default="../videos/",
        help="Папка для HLS артефактов (по умолчанию videos/hls_material)",
    )
    parser.add_argument(
        "--username",
        "-u",
        type=str,
        default="John Smith",
        help="Username пользователя, под которого мы обрабатываем видео",
    )
    parser.add_argument(
        "--single",
        "-f",
        type=str,
        help="Обработать один файл (путь к файлу). Если указан, игнорирует --source",
    )
    args = parser.parse_args()

    source = Path(args.source)
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)
    username = args.username

    svc = VideoProcessingService()

    exts = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".flv", ".m4v"}

    if args.single:
        p = Path(args.single)
        if not p.exists() or not p.is_file():
            print(f"[ERROR] Файл не найден: {p}")
            return
        process_file(svc, p, dest, username)
        return

    if not source.exists() or not source.is_dir():
        print(f"[ERROR] Папка-источник не найдена: {source}")
        return

    files = sorted([p for p in source.iterdir() if is_video_file(p, exts)])
    if not files:
        print(f"[WARN] Видео не найдены в папке: {source}")
        return

    for p in files:
        process_file(svc, p, dest, username)


if __name__ == "__main__":
    main()
