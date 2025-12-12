from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class VariantSpec:
    name: str  # например "1080p"
    width: Optional[int]
    height: int
    video_bitrate: str  # например "5000k"
    audio_bitrate: str  # например "128k"
    maxrate: Optional[str] = None
    bufsize: Optional[str] = None


class VideoProcessingService:
    """
    Сервис для обработки видео:
      - transcode_to_hls(input_path, out_dir, username): транскодирует видео в HLS (варианты + master playlist)
      - generate_thumbnail(input_path, out_path): генерирует thumbnail (первый кадр по умолчанию)
      - extract_metadata(input_path): извлекает метаданные через ffprobe
    """

    # Спецификации вариантов качества (имя, ширина, высота, видеобитрейт, аудиобитрейт, maxrate, bufsize)
    DEFAULT_VARIANTS: List[VariantSpec] = [
        VariantSpec(
            "1080p", 1920, 1080, "5000k", "192k", maxrate="5350k", bufsize="10000k"
        ),
        VariantSpec(
            "720p", 1280, 720, "3000k", "128k", maxrate="3180k", bufsize="6000k"
        ),
        VariantSpec(
            "480p", 854, 480, "1500k", "128k", maxrate="1650k", bufsize="3000k"
        ),
        VariantSpec("360p", 640, 360, "800k", "96k", maxrate="880k", bufsize="1600k"),
    ]

    def __init__(self, ffmpeg_cmd: str = "ffmpeg", ffprobe_cmd: str = "ffprobe"):
        """
        Инициализация сервиса.

        :param ffmpeg_cmd: команда/путь к ffmpeg
        :param ffprobe_cmd: команда/путь к ffprobe
        """
        self.ffmpeg = ffmpeg_cmd
        self.ffprobe = ffprobe_cmd

    def extract_metadata(self, input_path: str) -> Dict[str, Any]:
        """
        Запустить ffprobe на input_path и вернуть упрощённые метаданные.

        Возвращаемая структура:
         {
           "duration": float | None,
           "video": {"codec": str, "width": int, "height": int} | None,
           "audio": {"codec": str} | None,
           "raw": {...}  # полный JSON от ffprobe
         }

        Генерирует subprocess.CalledProcessError при ошибке выполнения ffprobe.
        """
        cmd = [
            self.ffprobe,
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            input_path,
        ]
        out = subprocess.check_output(cmd)
        data = json.loads(out)
        result: Dict[str, Any] = {"raw": data}

        # duration из секции format
        duration = None
        fmt = data.get("format", {})
        if "duration" in fmt:
            try:
                duration = float(fmt["duration"])
            except Exception:
                duration = None
        result["duration"] = duration

        # выбрать первый видеопоток и первый аудиопоток
        v = None
        a = None
        for s in data.get("streams", []):
            if s.get("codec_type") == "video" and v is None:
                v = {
                    "codec": s.get("codec_name"),
                    "width": s.get("width"),
                    "height": s.get("height"),
                }
            elif s.get("codec_type") == "audio" and a is None:
                a = {"codec": s.get("codec_name")}
        result["video"] = v
        result["audio"] = a
        return result

    def _transcode_variant(
        self, input_path: str, variant: VariantSpec, out_dir: str, watermark: str
    ) -> Path:
        """
        Транскодировать входной файл в HLS сегменты и плейлист для одного варианта качества.

        Возвращает Path к файлу плейлиста варианта.
        """
        variant_dir = Path(out_dir) / variant.name
        variant_dir.mkdir(parents=True, exist_ok=True)
        playlist_path = variant_dir / "playlist.m3u8"
        segment_pattern = str(variant_dir / "seg%03d.ts")

        cmd = [
            self.ffmpeg,
            "-y",
            "-i",
            str(input_path),
            "-c:v",
            "libx264",
            "-b:v",
            variant.video_bitrate,
        ]

        # опциональные параметры maxrate/bufsize
        if variant.maxrate:
            cmd += ["-maxrate", variant.maxrate]
        if variant.bufsize:
            cmd += ["-bufsize", variant.bufsize]

        # масштабирование по высоте, сохраняем чётность ширины (-2), а также добавляем водяной знак
        # fmt: off
        cmd += [
			"-vf",
			f"drawtext=text='{watermark}':"
			"fontcolor=white@0.5:"
			"fontsize=28:"
			"shadowcolor=black:"
			"shadowx=2:"
			"shadowy=2:"
			"x='if("
				"eq(mod(floor(t/10)\,4)\,0)\,"
				"20,"
				"if("
					"eq(mod(floor(t/10)\,4)\,1)\,"
					"(w-tw-20),"
					"if("
						"eq(mod(floor(t/10)\,4)\,2)\,"
						"(w-tw-20),"
						"20"
					")"
				")"
			")':"
			"y='if("
				"eq(mod(floor(t/10)\,4)\,0)\,"
				"20,"
				"if("
					"eq(mod(floor(t/10)\,4)\,1)\,"
					"(h-th-20),"
					"if("
						"eq(mod(floor(t/10)\,4)\,2)\,"
						"20,"
						"(h-th-20)"
					")"
				")"
			")',"
			f"scale=-2:{variant.height}"
		]
        # fmt: on

        # аудио
        cmd += [
            "-c:a",
            "aac",
            "-b:a",
            variant.audio_bitrate,
            "-ar",
            "48000",
            # HLS параметры
            "-hls_time",
            "6",
            "-hls_playlist_type",
            "vod",
            "-hls_segment_filename",
            segment_pattern,
            str(playlist_path),
        ]

        subprocess.check_call(cmd)
        return playlist_path

    def _build_master_playlist(
        self,
        variants: List[VariantSpec],
        variant_playlists: List[Path],
        out_master: str,
    ) -> None:
        """
        Собрать master.m3u8, который ссылается на варианты (variant_playlists).

        Для каждого варианта указываем BANDWIDTH. Если известна высота/ширина, добавляем RESOLUTION.
        """
        out_master_path = Path(out_master)
        out_master_path.parent.mkdir(parents=True, exist_ok=True)
        lines: List[str] = ["#EXTM3U", "#EXT-X-VERSION:3"]
        for spec, playlist in zip(variants, variant_playlists):
            # вычислить примерный BANDWIDTH в битах/с
            try:
                v_k = int(spec.video_bitrate.rstrip("k"))
            except Exception:
                v_k = 0
            try:
                a_k = int(spec.audio_bitrate.rstrip("k"))
            except Exception:
                a_k = 0
            bandwidth = (v_k + a_k) * 1000

            attrs = [f"BANDWIDTH={bandwidth}"]

            # Добавляем RESOLUTION (теперь width задан в DEFAULT_VARIANTS)
            if spec.width and spec.height:
                attrs.append(f"RESOLUTION={spec.width}x{spec.height}")

            # Добавляем NAME (для отображения в плеере)
            attrs.append(f'NAME="{spec.name}"')

            attrs.append('CODECS="avc1.4d401f,mp4a.40.2"')
            lines.append(f'#EXT-X-STREAM-INF:{",".join(attrs)}')

            # Путь к файлу
            try:
                rel_path = os.path.relpath(
                    str(playlist), start=str(out_master_path.parent)
                )
            except Exception:
                rel_path = str(playlist)
            rel_path = rel_path.replace(os.sep, "/")
            lines.append(rel_path)

        out_master_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def generate_thumbnail(
        self, input_path: str, out_path: str, time: str = "00:00:00"
    ) -> None:
        """
        Сгенерировать thumbnail (один кадр) из видео.

        :param input_path: путь к входному видео
        :param out_path: путь для сохранения thumbnail (например jpg)
        :param time: момент времени для снимка, по умолчанию начало "00:00:00"
        """
        out_dir = Path(out_path).parent
        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            self.ffmpeg,
            "-y",
            "-ss",
            time,
            "-i",
            input_path,
            "-frames:v",
            "1",
            "-q:v",
            "2",
            out_path,
        ]
        subprocess.check_call(cmd)

    def transcode_to_hls(
        self,
        input_path: str,
        output_dir: str,
        username: str,
        variants: Optional[List[VariantSpec]] = None,
    ) -> Dict[str, Any]:
        """
        Высокоуровневая оркестрация процесса:
          - извлечь метаданные
          - транскодировать варианты (вызов _transcode_variant)
          - собрать master playlist
          - сгенерировать thumbnail

        Возвращает словарь:
          {
            "master_playlist": str,
            "variant_playlists": [str, ...],
            "thumbnail": str,
            "metadata": {...}
          }
        """
        variants = variants or self.DEFAULT_VARIANTS
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # извлечь метаданные (не критично для транскода, но полезно)
        metadata = {}
        try:
            metadata = self.extract_metadata(str(input_path))
        except subprocess.CalledProcessError:
            metadata = {"error": "ffprobe failed"}

        # задание текста для вотермарки, пока просто заглушка, в будущем следует использовать
        # уникальный код пользователя или что-то типа того
        watermark = username

        # транскодирование вариантов
        variant_playlists: List[Path] = []
        for spec in variants:
            pl = self._transcode_variant(str(input_path), spec, str(out_dir), watermark)
            variant_playlists.append(pl)

        # собрать master playlist
        master_path = out_dir / "master.m3u8"
        self._build_master_playlist(variants, variant_playlists, str(master_path))

        # сгенерировать thumbnail
        thumbnail_path = out_dir / "thumbnail.jpg"
        try:
            self.generate_thumbnail(
                str(input_path), str(thumbnail_path), time="00:00:00"
            )
        except subprocess.CalledProcessError:
            # не фатальная ошибка - оставим thumbnail отсутствующим
            thumbnail_path = Path("")

        return {
            "master_playlist": str(master_path),
            "variant_playlists": [str(p) for p in variant_playlists],
            "thumbnail": str(thumbnail_path) if thumbnail_path else None,
            "metadata": metadata,
        }
