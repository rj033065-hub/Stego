from fastapi import APIRouter
from app.api.routes.health import router as health_router
from app.api.routes.steganography import router as steganography_router
from app.api.routes.analysis import router as analysis_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="")
api_router.include_router(steganography_router, prefix="")
api_router.include_router(analysis_router, prefix="")
