INJECTION = "' OR '1'='1"


async def test_login_with_injection(client, tokens):
    response = await client.post(
        "/auth/login", data={"username": INJECTION, "password": INJECTION}
    )
    assert response.status_code == 401


async def test_injection_in_title_is_stored_as_text(client, auth):
    title = "x'; DROP TABLE tasks; --"
    response = await client.post("/tasks", json={"title": title}, headers=auth)
    assert response.status_code == 201

    response = await client.get("/tasks", headers=auth)
    assert response.status_code == 200
    assert [t["title"] for t in response.json()["items"]] == [title]


async def test_injection_in_query_params(client, auth):
    for query in ("category_id=1 OR 1=1", "sort_by=id;DROP TABLE tasks"):
        response = await client.get(f"/tasks?{query}", headers=auth)
        assert response.status_code == 422
