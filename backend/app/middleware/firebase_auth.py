"""Firebase Auth-verifisering for sky-API."""

from __future__ import annotations

import os
from typing import Any

from fastapi import Depends, HTTPException, Request

from app.config import settings

_firebase_app = None


def _init_firebase() -> None:
    global _firebase_app
    if _firebase_app is not None:
        return
    if not settings.firebase_project_id:
        return
    import firebase_admin
    from firebase_admin import credentials

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return

    cred_path = settings.google_application_credentials
    if cred_path and os.path.isfile(cred_path):
        cred = credentials.Certificate(cred_path)
        _firebase_app = firebase_admin.initialize_app(cred, {
            "projectId": settings.firebase_project_id,
        })
    else:
        _firebase_app = firebase_admin.initialize_app(options={
            "projectId": settings.firebase_project_id,
        })


async def get_current_user(request: Request) -> dict[str, Any] | None:
    if not settings.require_firebase_auth:
        return None

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Mangler Firebase ID-token")

    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Ugyldig Authorization-header")

    try:
        _init_firebase()
        from firebase_admin import auth as firebase_auth

        decoded = firebase_auth.verify_id_token(token)
        return decoded
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Ugyldig token: {exc}") from exc


def require_user(user: dict[str, Any] | None = Depends(get_current_user)) -> dict[str, Any]:
    if user is None:
        raise HTTPException(status_code=401, detail="Autentisering påkrevd")
    return user
