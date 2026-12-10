async def create_task(client, auth, **fields):
    response = await client.post(
        "/tasks", json={"title": "Task", **fields}, headers=auth
    )
    assert response.status_code == 201
    return response.json()


async def test_create(client, auth):
    task = await create_task(client, auth, title="Buy milk", priority=3)
    assert task["title"] == "Buy milk"
    assert task["status"] == "todo"
    assert task["priority"] == 3
    assert task["completed_at"] is None


async def test_create_validation(client, auth):
    for body in ({"title": ""}, {"title": "A", "priority": 5}, {}):
        response = await client.post("/tasks", json=body, headers=auth)
        assert response.status_code == 422


async def test_create_with_unknown_category(client, auth):
    response = await client.post(
        "/tasks", json={"title": "A", "category_id": 999}, headers=auth
    )
    assert response.status_code == 404


async def test_get(client, auth):
    task = await create_task(client, auth)
    response = await client.get(f"/tasks/{task['id']}", headers=auth)
    assert response.status_code == 200
    assert response.json() == task


async def test_get_missing(client, auth):
    assert (await client.get("/tasks/999", headers=auth)).status_code == 404


async def test_update(client, auth):
    task = await create_task(client, auth, description="old")
    response = await client.put(
        f"/tasks/{task['id']}",
        json={"title": "New title", "priority": 1},
        headers=auth,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["priority"] == 1
    assert body["description"] is None


async def test_delete(client, auth):
    task = await create_task(client, auth)
    response = await client.delete(f"/tasks/{task['id']}", headers=auth)
    assert response.status_code == 204
    response = await client.get(f"/tasks/{task['id']}", headers=auth)
    assert response.status_code == 404


async def test_set_status(client, auth):
    task = await create_task(client, auth)
    url = f"/tasks/{task['id']}/status"

    response = await client.patch(url, json={"status": "done"}, headers=auth)
    assert response.status_code == 200
    assert response.json()["status"] == "done"
    assert response.json()["completed_at"] is not None

    response = await client.patch(url, json={"status": "todo"}, headers=auth)
    assert response.json()["status"] == "todo"
    assert response.json()["completed_at"] is None


async def test_set_unknown_status(client, auth):
    task = await create_task(client, auth)
    response = await client.patch(
        f"/tasks/{task['id']}/status", json={"status": "later"}, headers=auth
    )
    assert response.status_code == 422


async def test_filter_by_status(client, auth):
    done = await create_task(client, auth, title="done")
    await create_task(client, auth, title="todo")
    await client.patch(
        f"/tasks/{done['id']}/status", json={"status": "done"}, headers=auth
    )

    response = await client.get("/tasks?status=done", headers=auth)
    assert [t["title"] for t in response.json()["items"]] == ["done"]
    response = await client.get("/tasks?status=todo", headers=auth)
    assert [t["title"] for t in response.json()["items"]] == ["todo"]


async def test_filter_by_category(client, auth):
    category = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    category_id = category.json()["id"]
    await create_task(client, auth, title="work", category_id=category_id)
    await create_task(client, auth, title="other")

    response = await client.get(
        f"/tasks?category_id={category_id}", headers=auth
    )
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "work"


async def test_pagination(client, auth):
    for i in range(5):
        await create_task(client, auth, title=f"task {i}")

    response = await client.get("/tasks?limit=2&offset=2", headers=auth)
    body = response.json()
    assert body["total"] == 5
    assert [t["title"] for t in body["items"]] == ["task 2", "task 3"]

    response = await client.get("/tasks?limit=2&offset=4", headers=auth)
    assert [t["title"] for t in response.json()["items"]] == ["task 4"]


async def test_pagination_limits(client, auth):
    for query in ("limit=0", "limit=101", "offset=-1"):
        response = await client.get(f"/tasks?{query}", headers=auth)
        assert response.status_code == 422


async def test_sort_by_priority(client, auth):
    await create_task(client, auth, title="low", priority=1)
    await create_task(client, auth, title="high", priority=3)
    await create_task(client, auth, title="medium", priority=2)

    response = await client.get(
        "/tasks?sort_by=priority&order=desc", headers=auth
    )
    titles = [t["title"] for t in response.json()["items"]]
    assert titles == ["high", "medium", "low"]


async def test_sort_by_due_date(client, auth):
    await create_task(client, auth, title="no date")
    await create_task(
        client, auth, title="later", due_date="2030-05-01T10:00:00Z"
    )
    await create_task(
        client, auth, title="sooner", due_date="2030-01-01T10:00:00Z"
    )

    response = await client.get("/tasks?sort_by=due_date", headers=auth)
    titles = [t["title"] for t in response.json()["items"]]
    assert titles == ["sooner", "later", "no date"]


async def test_sort_by_unknown_field(client, auth):
    response = await client.get("/tasks?sort_by=password_hash", headers=auth)
    assert response.status_code == 422


async def test_requires_auth(client):
    assert (await client.get("/tasks")).status_code == 401
    assert (
        await client.post("/tasks", json={"title": "A"})
    ).status_code == 401


async def test_other_user_task_is_hidden(client, auth, other_auth):
    task = await create_task(client, auth)
    url = f"/tasks/{task['id']}"

    assert (await client.get("/tasks", headers=other_auth)).json()[
        "total"
    ] == 0
    assert (await client.get(url, headers=other_auth)).status_code == 404
    response = await client.put(url, json={"title": "X"}, headers=other_auth)
    assert response.status_code == 404
    response = await client.delete(url, headers=other_auth)
    assert response.status_code == 404
