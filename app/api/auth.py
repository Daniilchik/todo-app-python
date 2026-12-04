from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, RedisDep, SessionDep
from app.schemas.user import (
    PasswordChange,
    RefreshRequest,
    TokenPair,
    UserCreate,
    UserRead,
)
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
async def register(data: UserCreate, session: SessionDep):
    return await auth_service.register_user(session, data)


@router.post("/login", response_model=TokenPair)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    redis: RedisDep,
):
    user = await auth_service.authenticate(
        session, form.username, form.password
    )
    return await auth_service.issue_tokens(redis, user.id)


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, redis: RedisDep):
    return await auth_service.refresh_tokens(redis, data.refresh_token)


@router.post("/change-password", status_code=204)
async def change_password(
    data: PasswordChange,
    user: CurrentUser,
    session: SessionDep,
    redis: RedisDep,
):
    await auth_service.change_password(
        session, redis, user, data.old_password, data.new_password
    )


@router.get("/me", response_model=UserRead)
async def me(user: CurrentUser):
    return user
