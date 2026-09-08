"""
Authentication Routes
======================
Handles user login via dynamic credentials verification (ID & Password)
or Firebase ID token verification.
"""

import logging
from fastapi import APIRouter, HTTPException

from backend.models.schemas import LoginRequest, LoginResponse, DynamicLoginRequest
from backend.services.auth_service import login_with_token, authenticate_dynamic

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login-dynamic", response_model=LoginResponse)
async def login_dynamic(request: DynamicLoginRequest):
    """
    Authenticate dynamically using ID and Password.
    - Admin: 'admin' / password
    - Professor: 5-digit ID / password
    - Student: 7-digit ID / password
    """
    try:
        result = await authenticate_dynamic(request.id, request.password)
        return LoginResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Dynamic login error: {e}")
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate a user with a Firebase or local ID token.
    """
    try:
        result = await login_with_token(request.id_token)
        return LoginResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")
