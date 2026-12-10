from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

PASSWORD_MIN_LENGTH = 8
# bcrypt only reads the first 72 bytes of a password.
PASSWORD_MAX_BYTES = 72


class PredictionResponse(BaseModel):
    """Response model for predictions"""

    success: bool
    measurements: Dict[str, float]
    message: str
    confidence: Optional[float] = None


class ErrorResponse(BaseModel):
    """Error response model"""

    success: bool = False
    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response"""

    status: str
    model_loaded: bool
    version: str


class UserBase(BaseModel):
    email: EmailStr
    name: str


class UserCreate(UserBase):
    password: str = Field(min_length=PASSWORD_MIN_LENGTH)

    @field_validator("password")
    @classmethod
    def _fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > PASSWORD_MAX_BYTES:
            raise ValueError(f"Password must be at most {PASSWORD_MAX_BYTES} bytes")
        return value


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class AccountDelete(BaseModel):
    password: str = Field(description="Current password, to confirm the deletion")


class UserInDB(UserBase):
    id: str
    hashed_password: str


class UserResponse(UserBase):
    id: str
    has_photo_consent: bool = False


class ConsentGrant(BaseModel):
    version: str = Field(description="Version of the consent text the user accepted")


class BodyMeasurementBase(BaseModel):
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    chest_cm: Optional[float] = None
    waist_cm: Optional[float] = None
    hip_cm: Optional[float] = None
    thigh_cm: Optional[float] = None
    bicep_cm: Optional[float] = None
    ankle_cm: Optional[float] = None
    arm_length_cm: Optional[float] = None
    calf_cm: Optional[float] = None
    forearm_cm: Optional[float] = None
    leg_length_cm: Optional[float] = None
    shoulder_breadth_cm: Optional[float] = None
    shoulder_to_crotch_cm: Optional[float] = None
    wrist_cm: Optional[float] = None


class BodyMeasurementCreate(BodyMeasurementBase):
    pass


class BodyMeasurementResponse(BodyMeasurementBase):
    id: str
    user_id: str
    timestamp: datetime

    class Config:
        orm_mode = True
