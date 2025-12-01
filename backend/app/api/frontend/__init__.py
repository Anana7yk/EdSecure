from fastapi import APIRouter

frontend_router = APIRouter()


def _include_routers():
    from app.api.frontend.player import router as player_router

    frontend_router.include_router(
        player_router, prefix="/player", tags=["video_player"]
    )


_include_routers()
