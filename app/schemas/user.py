from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


def check_password_bytes(value: str) -> str:
    # bcrypt принимает не больше 72 байт
    if len(value.encode()) > 72:
        raise ValueError("password is too long")
    return value


Password = Annotated[
    str,
    Field(min_length=8, max_length=72),
    AfterValidator(check_password_bytes),
]


class UserCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "first_name": "Ivan",
                "last_name": "Petrov",
                "login": "ivan",
                "password": "secret123",
            }
        }
    )

    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    login: str = Field(
        min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$"
    )
    password: Password


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    login: str


class PasswordChange(BaseModel):
    old_password: str
    new_password: Password


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
