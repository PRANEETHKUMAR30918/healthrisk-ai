"""Authentication schemas."""
import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator


class UserRegister(BaseModel):
    email: str = Field(..., min_length=2, max_length=255, description="Email address or username")
    password: str = Field(..., min_length=12, max_length=72, description="At least 12 characters; bcrypt supports up to 72 bytes")
    full_name: str = Field(..., min_length=2, max_length=255)
    date_of_birth: Optional[date] = None
    sex: Optional[str] = None

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 UTF-8 bytes.")
        return value


class UserLogin(BaseModel):
    email: str = Field(..., description="Email address or username (e.g. doctor)")
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Optional[str] = "patient"
    user_id: Optional[uuid.UUID] = None
    email: Optional[str] = None
    full_name: Optional[str] = None
    patient_id: Optional[uuid.UUID] = None


class TokenData(BaseModel):
    user_id: uuid.UUID
    email: str
    role: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    patient_id: Optional[uuid.UUID] = None

    model_config = ConfigDict(from_attributes=True)
