"""System health endpoint."""

from fastapi import APIRouter, Request

from app.contracts.common import HealthResponse
from app.core.config import settings

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    neo4j = request.app.state.neo4j
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.version,
        neo4j_connected=neo4j.verify_connectivity(),
    )
