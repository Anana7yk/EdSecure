"""
Пакет схем Pydantic для моделей приложения.
"""

from app.schemas.user import (
    CreateUserRequest,
    UpdateUserRequest,
    UserResponse,
    UserCreate,
    UserUpdate,
)

from app.schemas.video import (
    CreateVideoRequest,
    UpdateVideoRequest,
    VideoResponse,
)

from app.schemas.video_permission import (
    CreateVideoPermissionRequest,
    UpdateVideoPermissionRequest,
    VideoPermissionResponse,
)

from app.schemas.encryption_key import (
    CreateEncryptionKeyRequest,
    UpdateEncryptionKeyRequest,
    EncryptionKeyResponse,
)

from app.schemas.storage import (
    UploadURLResponse,
    DownloadURLResponse,
)

__all__ = [
    # User
    "CreateUserRequest",
    "UpdateUserRequest",
    "UserResponse",
    "UserCreate",
    "UserUpdate",
    # Video
    "CreateVideoRequest",
    "UpdateVideoRequest",
    "VideoResponse",
    # EncryptionKey
    "EncryptionKeyResponse",
    "CreateEncryptionKeyRequest",
    "UpdateEncryptionKeyRequest",
    # VideoPermission
    "VideoPermissionResponse",
    "CreateVideoPermissionRequest",
    "UpdateVideoPermissionRequest",
    # Storage
    "UploadURLResponse",
    "DownloadURLResponse",
]
