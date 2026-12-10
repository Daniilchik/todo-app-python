async def test_create_and_list(client, auth):
    response = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Work"

    await client.post("/categories", json={"name": "Home"}, headers=auth)
    response = await client.get("/categories", headers=auth)
    assert [c["name"] for c in response.json()] == ["Home", "Work"]


async def test_duplicate_name(client, auth):
    await client.post("/categories", json={"name": "Work"}, headers=auth)
    response = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    assert response.status_code == 409


async def test_empty_name(client, auth):
    response = await client.post(
        "/categories", json={"name": ""}, headers=auth
    )
    assert response.status_code == 422


async def test_update(client, auth):
    created = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    category_id = created.json()["id"]
    response = await client.put(
        f"/categories/{category_id}", json={"name": "Job"}, headers=auth
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Job"


async def test_delete_keeps_tasks(client, auth):
    created = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    category_id = created.json()["id"]
    task = await client.post(
        "/tasks",
        json={"title": "Report", "category_id": category_id},
        headers=auth,
    )

    response = await client.delete(f"/categories/{category_id}", headers=auth)
    assert response.status_code == 204

    task = await client.get(f"/tasks/{task.json()['id']}", headers=auth)
    assert task.status_code == 200
    assert task.json()["category_id"] is None


async def test_requires_auth(client):
    assert (await client.get("/categories")).status_code == 401


async def test_other_user_category_is_hidden(client, auth, other_auth):
    created = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    category_id = created.json()["id"]

    assert (await client.get("/categories", headers=other_auth)).json() == []
    response = await client.put(
        f"/categories/{category_id}", json={"name": "X"}, headers=other_auth
    )
    assert response.status_code == 404
    response = await client.delete(
        f"/categories/{category_id}", headers=other_auth
    )
    assert response.status_code == 404
