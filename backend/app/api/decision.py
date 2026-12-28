"""Water/fertilizer decision API."""

from fastapi import APIRouter, HTTPException

from app.contracts.decision import DecisionRequest, DecisionResponse
from app.modules.decision.service import DecisionService

router = APIRouter(prefix="/decision", tags=["decision"])


@router.post("/plan", response_model=DecisionResponse)
def create_plan(payload: DecisionRequest) -> DecisionResponse:
    try:
        return DecisionService().plan(payload)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
