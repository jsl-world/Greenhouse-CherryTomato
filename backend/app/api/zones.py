"""Greenhouse zone query endpoints."""

from fastapi import APIRouter, HTTPException, Request

from app.contracts.common import ZoneSummary

router = APIRouter(prefix="/zones", tags=["greenhouse"])


@router.get("", response_model=list[ZoneSummary])
def list_zones(request: Request) -> list[ZoneSummary]:
    try:
        return request.app.state.neo4j.list_zones()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Neo4j is unavailable") from exc
