"""Module B: Complete Indian Legal AI explorer endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.controllers.app_controller import AppController, get_controller
from backend.schemas.api_schemas import CategoryInfo, LegalRecordSummary

router = APIRouter(prefix="/laws", tags=["Module B: Indian Laws"])


@router.get("/categories", response_model=list[CategoryInfo])
def indian_law_categories(
    controller: AppController = Depends(get_controller),
) -> list[CategoryInfo]:
    return controller.list_categories("indian_law")


@router.get("/search", response_model=list[LegalRecordSummary])
def search_laws(
    module: str | None = Query(default=None),
    category_slug: str | None = Query(default=None),
    jurisdiction: str | None = Query(default=None),
    q: str | None = Query(default=None),
    controller: AppController = Depends(get_controller),
) -> list[LegalRecordSummary]:
    return controller.filter_records(
        module=module,
        category_slug=category_slug,
        jurisdiction=jurisdiction,
        query=q,
    )


@router.get("/inventory")
def dataset_inventory(
    controller: AppController = Depends(get_controller),
) -> dict[str, Any]:
    return controller.get_inventory()
