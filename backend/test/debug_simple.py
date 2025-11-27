#!/usr/bin/env python3
"""
Упрощенная диагностика без загрузки всего приложения
"""
import sys
import os

# Добавляем корневую директорию в path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("=== Basic imports ===")

try:
    # Проверим базовые импорты
    from app.api.v1.playback import router

    print("✅ playback router imported")

    from app.services.playback_service import PlaybackService

    print("✅ PlaybackService imported")

    from app.schemas.playback import VideoManifestResponse

    print("✅ schemas imported")

    print("🎉 All playback components import successfully!")

except ImportError as e:
    print(f"❌ Import failed: {e}")
    import traceback

    traceback.print_exc()
