"""Authentication & registration schemas."""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Self-registration request.

    Security rule: Users can NEVER choose their own role during normal registration.
    The optional `role` field is accepted solely so the backend can explicitly reject
    unauthorized self-promotion attempts (e.g., {"role": "admin"}) with HTTP 403.
    """

    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    role: str | None = None

