from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """Schema for user account registration."""
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    """Schema for user authentication credentials."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Access token returned after authentication; the refresh token travels in an HttpOnly cookie."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
