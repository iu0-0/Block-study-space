from pydantic import BaseModel, EmailStr, Field


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    name: str | None = Field(default=None, max_length=100)


class UserOut(BaseModel):
    id: int
    email: str
    name: str | None = None
    profile_picture: str | None = None
    role: str


class ProfileUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    profile_picture: str | None = Field(default=None, max_length=2_000_000)


class ChangePassword(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str = Field(min_length=10, max_length=1024)
    new_password: str = Field(min_length=8, max_length=72)
