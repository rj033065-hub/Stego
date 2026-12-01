from fastapi import APIRouter, status
from app.core.config import settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Returns current status and metadata of the steganography platform backend service.",
)
async def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        application=settings.PROJECT_NAME,
        version=settings.VERSION,
    )

