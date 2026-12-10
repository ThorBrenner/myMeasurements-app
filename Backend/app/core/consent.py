"""Consent to the processing of body photos.

The text shown to the user lives in the frontend
(``Frontend/src/lib/consent.ts``). Change ``CONSENT_VERSION`` in both places
whenever that text changes in substance; users are then asked again.
"""

from fastapi import Depends, HTTPException

from app.core.auth import get_current_user
from app.models.user import User

CONSENT_VERSION = "2026-12-10"


def require_photo_consent(current_user: User = Depends(get_current_user)) -> None:
    """Refuse photo processing without consent to the current text."""
    if current_user.consent_version != CONSENT_VERSION:
        raise HTTPException(status_code=403, detail="Consent is required to analyse photos")
