from datetime import datetime, timedelta, timezone

from app.models import Task


async def add_done_task(
    session_factory, minutes, category_id=None, owner_id=1
):
    created = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
    async with session_factory() as session:
        session.add(
            Task(
                title="done",
                status="done",
                owner_id=owner_id,
                category_id=category_id,
                created_at=created,
                completed_at=created + timedelta(minutes=minutes),
            )
        )
        await session.commit()


async def new_task(client, auth, **fields):
    response = await client.post(
        "/tasks", json={"title": "new", **fields}, headers=auth
    )
    return response.json()["id"]


async def test_no_history(client, auth):
    task_id = await new_task(client, auth)
    response = await client.get(f"/tasks/{task_id}/estimate", headers=auth)
    assert response.status_code == 200
    assert response.json() == {"estimated_minutes": None, "based_on_tasks": 0}


async def test_average_of_all_tasks(client, auth, session_factory):
    await add_done_task(session_factory, minutes=30)
    await add_done_task(session_factory, minutes=90)
    task_id = await new_task(client, auth)

    response = await client.get(f"/tasks/{task_id}/estimate", headers=auth)
    assert response.json() == {"estimated_minutes": 60.0, "based_on_tasks": 2}


async def test_same_category_is_preferred(client, auth, session_factory):
    category = await client.post(
        "/categories", json={"name": "Work"}, headers=auth
    )
    category_id = category.json()["id"]
    await add_done_task(session_factory, minutes=20, category_id=category_id)
    await add_done_task(session_factory, minutes=500)
    task_id = await new_task(client, auth, category_id=category_id)

    response = await client.get(f"/tasks/{task_id}/estimate", headers=auth)
    assert response.json() == {"estimated_minutes": 20.0, "based_on_tasks": 1}


async def test_other_users_history_is_ignored(
    client, auth, other_auth, session_factory
):
    await add_done_task(session_factory, minutes=45, owner_id=2)
    task_id = await new_task(client, auth)

    response = await client.get(f"/tasks/{task_id}/estimate", headers=auth)
    assert response.json()["based_on_tasks"] == 0


async def test_estimate_missing_task(client, auth):
    response = await client.get("/tasks/999/estimate", headers=auth)
    assert response.status_code == 404
