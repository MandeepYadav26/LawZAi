"""Module A: Traffic Law AI explorer endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.controllers.app_controller import AppController, get_controller
from backend.schemas.api_schemas import CategoryInfo, LegalRecordSummary

router = APIRouter(prefix="/traffic", tags=["Module A: Traffic Laws"])


@router.get("/categories", response_model=list[CategoryInfo])
def traffic_categories(
    controller: AppController = Depends(get_controller),
) -> list[CategoryInfo]:
    return controller.list_categories("traffic_law")


@router.get("/laws", response_model=list[LegalRecordSummary])
def traffic_laws(
    category_slug: str | None = Query(default=None),
    vehicle_type: str | None = Query(default=None),
    jurisdiction: str | None = Query(default=None),
    q: str | None = Query(default=None),
    controller: AppController = Depends(get_controller),
) -> list[LegalRecordSummary]:
    return controller.filter_records(
        module="traffic_law",
        category_slug=category_slug,
        vehicle_type=vehicle_type,
        jurisdiction=jurisdiction,
        query=q,
    )
