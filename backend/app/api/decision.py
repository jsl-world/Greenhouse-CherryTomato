"""Water/fertilizer decision API."""

from fastapi import APIRouter, HTTPException

from app.contracts.calibration import CalibrationRequest, CalibrationResponse
from app.contracts.decision import (
    ComparisonResponse,
    DecisionRequest,
    DecisionResponse,
)
from app.modules.decision.calibration import CalibrationService
from app.modules.decision.service import DecisionService

router = APIRouter(prefix="/decision", tags=["decision"])


@router.post("/plan", response_model=DecisionResponse)
def create_plan(payload: DecisionRequest) -> DecisionResponse:
    try:
        return DecisionService().plan(payload)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/compare", response_model=ComparisonResponse)
def compare_plan(payload: DecisionRequest) -> ComparisonResponse:
    try:
        return DecisionService().compare(payload)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/calibrate", response_model=CalibrationResponse)
def calibrate_parameters(payload: CalibrationRequest) -> CalibrationResponse:
    try:
        return CalibrationService().calibrate(payload)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
