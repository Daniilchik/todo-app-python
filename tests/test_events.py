import json

from app.services import events


async def next_event(pubsub):
    message = await pubsub.get_message(
        ignore_subscribe_messages=True, timeout=1
    )
    return json.loads(message["data"]) if message else None


async def test_task_changes_are_published(client, auth, redis):
    async with redis.pubsub() as pubsub:
        await pubsub.subscribe(events.channel(1))
        await pubsub.get_message(timeout=1)

        task = await client.post("/tasks", json={"title": "A"}, headers=auth)
        url = f"/tasks/{task.json()['id']}"
        assert await next_event(pubsub) == {
            "event": "created",
            "task_id": 1,
            "title": "A",
            "status": "todo",
        }

        await client.put(url, json={"title": "B"}, headers=auth)
        event = await next_event(pubsub)
        assert (event["event"], event["title"]) == ("updated", "B")

        body = {"status": "done"}
        await client.patch(f"{url}/status", json=body, headers=auth)
        event = await next_event(pubsub)
        assert (event["event"], event["status"]) == ("status_changed", "done")

        # тот же статус второй раз: изменений нет, события тоже нет
        await client.patch(f"{url}/status", json=body, headers=auth)
        assert await next_event(pubsub) is None

        await client.delete(url, headers=auth)
        assert (await next_event(pubsub))["event"] == "deleted"


async def test_events_go_only_to_owner(client, auth, other_auth, redis):
    async with redis.pubsub() as pubsub:
        await pubsub.subscribe(events.channel(2))
        await pubsub.get_message(timeout=1)

        await client.post("/tasks", json={"title": "A"}, headers=auth)
        assert await next_event(pubsub) is None

        await client.post("/tasks", json={"title": "B"}, headers=other_auth)
        assert (await next_event(pubsub))["title"] == "B"


async def test_listen(client, auth, redis):
    stream = events.listen(redis, user_id=1)
    assert await anext(stream) == {"event": "connected"}

    await client.post("/tasks", json={"title": "A"}, headers=auth)
    event = await anext(stream)
    assert (event["event"], event["title"]) == ("created", "A")
    await stream.aclose()


async def test_events_stream_requires_auth(client):
    response = await client.get("/tasks/events")
    assert response.status_code == 401
