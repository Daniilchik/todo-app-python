from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ACCESS, decode_token
from app.db.redis import get_redis
from app.db.session import get_session
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

SessionDep = Annotated[AsyncSession, Depends(get_session)]
RedisDep = Annotated[Redis, Depends(get_redis)]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> User:
    error = HTTPException(
        401, "Invalid token", headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        payload = decode_token(token, ACCESS)
    except jwt.InvalidTokenError:
        raise error
    user = await session.get(User, int(payload["sub"]))
    if user is None:
        raise error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
