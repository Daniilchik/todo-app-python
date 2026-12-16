import json
from collections.abc import AsyncIterator

from redis.asyncio import Redis

from app.models import Task


def channel(user_id: int) -> str:
    return f"tasks:{user_id}"


async def publish(redis: Redis, event: str, task: Task) -> None:
    message = {
        "event": event,
        "task_id": task.id,
        "title": task.title,
        "status": task.status,
    }
    await redis.publish(channel(task.owner_id), json.dumps(message))


async def listen(redis: Redis, user_id: int) -> AsyncIterator[dict]:
    async with redis.pubsub() as pubsub:
        await pubsub.subscribe(channel(user_id))
        # клиент узнаёт, что подписка оформлена и события уже не потеряются
        yield {"event": "connected"}
        async for message in pubsub.listen():
            if message["type"] == "message":
                yield json.loads(message["data"])
