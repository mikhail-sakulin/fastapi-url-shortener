from fastapi import APIRouter

from app.presentation.api.v1.routes import auth, short_urls


router = APIRouter(prefix="/api/v1")
router.include_router(short_urls.router)
router.include_router(auth.router)
