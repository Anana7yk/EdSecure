from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.db.session import get_db
from app.services.playback_service import PlaybackService
from app.schemas.playback import VideoManifestResponse, ThumbnailResponse, ErrorResponse
from app.models.video import VideoStatus

router = APIRouter(tags=["playback"])

def get_playback_service(db: Session = Depends(get_db)) -> PlaybackService:
    return PlaybackService(db)

@router.get(
    "/play/{video_id}/manifest",
    response_model=VideoManifestResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse}
    }
)
async def get_video_manifest(
    video_id: UUID,
    playback_service: PlaybackService = Depends(get_playback_service)
):
    """
    Get HLS manifest URL for video playback
    """
    video = playback_service.get_video_by_id(str(video_id))
    
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "VIDEO_NOT_FOUND", 
                "message": "Video not found"
            }
        )
    
    if video.status != VideoStatus.ready:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "VIDEO_NOT_READY",
                "message": "Video is not ready for playback",
                "detail": f"Current status: {video.status.value}"
            }
        )
    
    try:
        manifest_url = playback_service.get_manifest_url(str(video_id))
        
        return VideoManifestResponse(
            video_id=video_id,
            manifest_url=manifest_url,
            expires_in=3600,
            status="success"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "STORAGE_ERROR",
                "message": "Failed to generate manifest URL",
                "detail": str(e)
            }
        )

@router.get(
    "/thumbnails/{video_id}",
    response_model=ThumbnailResponse,
    responses={
        404: {"model": ErrorResponse}
    }
)
async def get_thumbnail(
    video_id: UUID,
    playback_service: PlaybackService = Depends(get_playback_service)
):
    """
    Get thumbnail URL for video
    """
    video = playback_service.get_video_by_id(str(video_id))
    
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "VIDEO_NOT_FOUND",
                "message": "Video not found"
            }
        )
    
    try:
        thumbnail_url = playback_service.get_thumbnail_url(str(video_id))
        
        return ThumbnailResponse(
            video_id=video_id,
            thumbnail_url=thumbnail_url,
            expires_in=3600,
            status="success"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "STORAGE_ERROR",
                "message": "Failed to generate thumbnail URL",
                "detail": str(e)
            }
        )