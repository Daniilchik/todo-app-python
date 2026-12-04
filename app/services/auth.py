from datetime import timedelta

import jwt
from fastapi import HTTPException
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    ACCESS,
    REFRESH,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.user import TokenPair, UserCreate


def refresh_key(user_id: int, jti: str) -> str:
    return f"refresh:{user_id}:{jti}"


async def register_user(session: AsyncSession, data: UserCreate) -> User:
    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        login=data.login,
        password_hash=hash_password(data.password),
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409, "Login is already taken")
    return user


async def authenticate(
    session: AsyncSession, login: str, password: str
) -> User:
    user = await session.scalar(select(User).where(User.login == login))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Incorrect login or password")
    return user


async def issue_tokens(redis: Redis, user_id: int) -> TokenPair:
    access_lifetime = timedelta(minutes=settings.access_token_minutes)
    refresh_lifetime = timedelta(days=settings.refresh_token_days)
    access_token, _ = create_token(user_id, ACCESS, access_lifetime)
    refresh_token, jti = create_token(user_id, REFRESH, refresh_lifetime)
    await redis.set(refresh_key(user_id, jti), "1", ex=refresh_lifetime)
    return TokenPair(access_token=access_token, refresh_token=refresh_token)


async def refresh_tokens(redis: Redis, refresh_token: str) -> TokenPair:
    try:
        payload = decode_token(refresh_token, REFRESH)
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid refresh token")
    user_id = int(payload["sub"])
    # refresh-токен одноразовый: если ключа уже нет, токен отозван
    deleted = await redis.delete(refresh_key(user_id, payload["jti"]))
    if not deleted:
        raise HTTPException(401, "Invalid refresh token")
    return await issue_tokens(redis, user_id)


async def change_password(
    session: AsyncSession,
    redis: Redis,
    user: User,
    old_password: str,
    new_password: str,
) -> None:
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(400, "Incorrect old password")
    user.password_hash = hash_password(new_password)
    await session.commit()
    # после смены пароля все выданные refresh-токены перестают работать
    async for key in redis.scan_iter(refresh_key(user.id, "*")):
        await redis.delete(key)
