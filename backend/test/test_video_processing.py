import os
from pathlib import Path
from app.services.video_processing_service import VideoProcessingService, VariantSpec


def test_transcode_to_hls_orchestration(tmp_path, monkeypatch):
    svc = VideoProcessingService(ffmpeg_cmd="ffmpeg", ffprobe_cmd="ffprobe")
    input_file = tmp_path / "input.mp4"
    input_file.write_bytes(b"fake")  # пустой файл — не используется из-за моков

    # Мокаем extract_metadata
    monkeypatch.setattr(
        svc,
        "extract_metadata",
        lambda p: {
            "duration": 10.0,
            "video": {"codec": "h264", "width": 1280, "height": 720},
            "audio": {"codec": "aac"},
            "raw": {},
        },
    )

    # Мокаем _transcode_variant: создаёт плейлист и возвращает путь
    def fake_transcode_variant(input_path, variant, out_dir, watermark):
        variant_dir = Path(out_dir) / variant.name
        variant_dir.mkdir(parents=True, exist_ok=True)
        pl = variant_dir / "playlist.m3u8"
        pl.write_text(f"#FAKE PLAYLIST {variant.name}\n", encoding="utf-8")
        return pl

    monkeypatch.setattr(svc, "_transcode_variant", fake_transcode_variant)

    # Мокаем generate_thumbnail: создаёт файл
    def fake_thumb(inp, out, time="00:00:00"):
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text("jpg", encoding="utf-8")

    monkeypatch.setattr(svc, "generate_thumbnail", fake_thumb)

    out_dir = tmp_path / "out"
    result = svc.transcode_to_hls(
        str(input_file), str(out_dir), "test", variants=svc.DEFAULT_VARIANTS[:2]
    )  # тестируем два варианта

    assert "master_playlist" in result
    assert Path(result["master_playlist"]).exists()
    assert len(result["variant_playlists"]) == 2
    for p in result["variant_playlists"]:
        assert Path(p).exists()
    assert result["thumbnail"] is not None and Path(result["thumbnail"]).exists()
    assert result["metadata"]["duration"] == 10.0
