from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import (
    create_access_token,
    get_current_user,
    get_db,
    hash_password,
    verify_password,
)
from app.core.consent import CONSENT_VERSION
from app.core.rate_limit import limit_delete_account, limit_login, limit_register
from app.models import measurements as measurements_model
from app.models import schemas
from app.models import user as user_model

router = APIRouter(prefix="/auth")


def _user_response(user: user_model.User) -> schemas.UserResponse:
    return schemas.UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        has_photo_consent=user.consent_version == CONSENT_VERSION,
    )


@router.post(
    "/register", response_model=schemas.UserResponse, dependencies=[Depends(limit_register)]
)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(user_model.User).filter_by(email=user.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = user_model.User(
        id=str(uuid4()),
        email=user.email,
        name=user.name,
        hashed_password=hash_password(user.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return _user_response(new_user)


@router.post("/login", dependencies=[Depends(limit_login)])
def login(data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = db.query(user_model.User).filter_by(email=data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(data={"sub": user.id})
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=schemas.UserResponse)
def read_users_me(current_user: user_model.User = Depends(get_current_user)):
    return _user_response(current_user)


@router.delete("/me", status_code=204, dependencies=[Depends(limit_delete_account)])
def delete_account(
    data: schemas.AccountDelete,
    db: Session = Depends(get_db),
    current_user: user_model.User = Depends(get_current_user),
):
    """Permanently delete the signed-in user and all of their measurements.

    The password is asked again so that a stolen or forgotten session cannot
    erase the account. A wrong password returns 403, not 401, because the token
    itself is valid.
    """
    if not verify_password(data.password, current_user.hashed_password):
        raise HTTPException(status_code=403, detail="Wrong password")

    db.query(measurements_model.BodyMeasurement).filter_by(user_id=current_user.id).delete()
    db.delete(current_user)
    db.commit()


@router.post("/me/consent", response_model=schemas.UserResponse)
def grant_consent(
    data: schemas.ConsentGrant,
    db: Session = Depends(get_db),
    current_user: user_model.User = Depends(get_current_user),
):
    """Record consent to photo processing, with the text version and the time."""
    if data.version != CONSENT_VERSION:
        raise HTTPException(
            status_code=409, detail="The consent text has changed. Reload the page."
        )
    current_user.consent_version = data.version
    current_user.consented_at = datetime.utcnow()
    db.commit()
    return _user_response(current_user)


@router.delete("/me/consent", status_code=204)
def withdraw_consent(
    db: Session = Depends(get_db),
    current_user: user_model.User = Depends(get_current_user),
):
    """Withdraw the consent. Saved measurements stay until the account is deleted."""
    current_user.consent_version = None
    current_user.consented_at = None
    db.commit()
