"""Authentication endpoints for LowZAI."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.authentication.auth_handler import get_current_user
from backend.controllers.app_controller import AppController, get_controller
from backend.schemas.api_schemas import AuthResponse, LoginRequest, SignupRequest, UserProfile

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse)
def signup(
    payload: SignupRequest,
    controller: AppController = Depends(get_controller),
) -> AuthResponse:
    return controller.signup(payload)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    controller: AppController = Depends(get_controller),
) -> AuthResponse:
    return controller.login(payload)


@router.get("/me", response_model=UserProfile)
def me(current_user: dict[str, Any] = Depends(get_current_user)) -> UserProfile:
    return UserProfile(
        id=current_user["id"],
        full_name=current_user["full_name"],
        email=current_user["email"],
        preferred_language=current_user["preferred_language"],
        role=current_user["role"],
    )
