from tests.conftest import USER, register_and_login


async def test_register(client):
    response = await client.post("/auth/register", json=USER)
    assert response.status_code == 201
    body = response.json()
    assert body["login"] == "ivan"
    assert "password" not in body
    assert "password_hash" not in body


async def test_register_duplicate_login(client):
    await client.post("/auth/register", json=USER)
    response = await client.post("/auth/register", json=USER)
    assert response.status_code == 409


async def test_register_short_password(client):
    response = await client.post(
        "/auth/register", json={**USER, "password": "123"}
    )
    assert response.status_code == 422


async def test_login(client):
    tokens = await register_and_login(client, USER)
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"]
    assert tokens["refresh_token"]


async def test_login_wrong_password(client):
    await client.post("/auth/register", json=USER)
    response = await client.post(
        "/auth/login", data={"username": "ivan", "password": "wrong-pass"}
    )
    assert response.status_code == 401


async def test_me(client, auth):
    response = await client.get("/auth/me", headers=auth)
    assert response.status_code == 200
    assert response.json()["login"] == "ivan"


async def test_me_without_token(client):
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_refresh_token_is_not_access_token(client, tokens):
    headers = {"Authorization": f"Bearer {tokens['refresh_token']}"}
    response = await client.get("/auth/me", headers=headers)
    assert response.status_code == 401


async def test_refresh(client, tokens):
    body = {"refresh_token": tokens["refresh_token"]}
    response = await client.post("/auth/refresh", json=body)
    assert response.status_code == 200
    new_tokens = response.json()
    headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
    assert (await client.get("/auth/me", headers=headers)).status_code == 200

    # старый refresh-токен второй раз не принимается
    response = await client.post("/auth/refresh", json=body)
    assert response.status_code == 401


async def test_refresh_with_garbage(client):
    response = await client.post(
        "/auth/refresh", json={"refresh_token": "not-a-token"}
    )
    assert response.status_code == 401


async def test_change_password(client, tokens, auth):
    response = await client.post(
        "/auth/change-password",
        json={"old_password": "secret123", "new_password": "new-secret456"},
        headers=auth,
    )
    assert response.status_code == 204

    old = await client.post(
        "/auth/login", data={"username": "ivan", "password": "secret123"}
    )
    assert old.status_code == 401
    new = await client.post(
        "/auth/login", data={"username": "ivan", "password": "new-secret456"}
    )
    assert new.status_code == 200

    # refresh-токен, выданный до смены пароля, отозван
    response = await client.post(
        "/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 401


async def test_change_password_wrong_old(client, auth):
    response = await client.post(
        "/auth/change-password",
        json={"old_password": "wrong-pass", "new_password": "new-secret456"},
        headers=auth,
    )
    assert response.status_code == 400
