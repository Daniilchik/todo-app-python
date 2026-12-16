import pytest
from fakeredis import FakeAsyncRedis
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.redis import get_redis
from app.db.session import get_session
from app.main import app

USER = {
    "first_name": "Ivan",
    "last_name": "Petrov",
    "login": "ivan",
    "password": "secret123",
}
OTHER_USER = {**USER, "login": "maria", "first_name": "Maria"}


@pytest.fixture
async def session_factory():
    # база в памяти, для каждого теста новая
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def redis():
    return FakeAsyncRedis(decode_responses=True)


@pytest.fixture
async def client(session_factory, redis):
    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_redis] = lambda: redis
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


async def register_and_login(client: AsyncClient, user: dict) -> dict:
    await client.post("/auth/register", json=user)
    response = await client.post(
        "/auth/login",
        data={"username": user["login"], "password": user["password"]},
    )
    return response.json()


@pytest.fixture
async def tokens(client):
    return await register_and_login(client, USER)


@pytest.fixture
async def auth(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.fixture
async def other_auth(client):
    tokens = await register_and_login(client, OTHER_USER)
    return {"Authorization": f"Bearer {tokens['access_token']}"}
