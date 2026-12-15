import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserResponse(BaseModel):
    """Schema representing user profile details."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    avatar_url: str | None = None
    phone_number: str | None = None
    bio: str | None = None
    has_password: bool = True
    email_verified: bool = False
    is_active: bool
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Schema for updating basic user profile information."""
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    avatar_url: str | None = Field(default=None, max_length=2048)
    phone_number: str | None = Field(default=None, max_length=20, pattern=r"^\+?[0-9 ()-]{6,20}$")
    bio: str | None = Field(default=None, max_length=500)


class ChangePasswordRequest(BaseModel):
    """Schema for changing a user's password."""
    old_password: str
    new_password: str = Field(min_length=6, max_length=128)
    code: str = Field(
        min_length=6, max_length=6, pattern=r"^\d{6}$", description="Code emailed for password_change."
    )
