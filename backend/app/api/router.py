"""Aggregate API router."""

from fastapi import APIRouter

from app.api import decision, health, zones

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(decision.router)
api_router.include_router(zones.router)
