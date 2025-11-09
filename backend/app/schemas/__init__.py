"""
Пакет схем Pydantic для моделей приложения.
"""

from app.schemas.user import (
    CreateUserRequest,
    UpdateUserRequest,
    UserResponse,
)

from app.schemas.video import (
    CreateVideoRequest,
    UpdateVideoRequest,
    VideoResponse,
    EncryptionKeyResponse,
    VideoPermissionResponse,
)

from app.schemas.video_permission import (
    CreateVideoPermissionRequest,
    UpdateVideoPermissionRequest,
    VideoPermissionResponse as VideoPermissionFullResponse,
)

from app.schemas.encryption_key import (
    CreateEncryptionKeyRequest,
    UpdateEncryptionKeyRequest,
    EncryptionKeyResponse as EncryptionKeyFullResponse,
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

    # Video
    "CreateVideoRequest",
    "UpdateVideoRequest",
    "VideoResponse",

    # EncryptionKey
    "EncryptionKeyResponse",
    "CreateEncryptionKeyRequest",
    "UpdateEncryptionKeyRequest",
    "EncryptionKeyFullResponse",

    # VideoPermission
    "VideoPermissionResponse",
    "CreateVideoPermissionRequest",
    "UpdateVideoPermissionRequest",
    "VideoPermissionFullResponse",

    # Storage
    "UploadURLResponse",
    "DownloadURLResponse",
]