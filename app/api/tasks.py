from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.sse import EventSourceResponse

from app.api.deps import CurrentUser, RedisDep, SessionDep
from app.models import TaskStatus
from app.schemas.task import (
    SortField,
    SortOrder,
    TaskCreate,
    TaskEstimate,
    TaskPage,
    TaskRead,
    TaskStatusUpdate,
)
from app.services import estimate as estimate_service
from app.services import events as event_service
from app.services import tasks as task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskRead, status_code=201)
async def create_task(
    data: TaskCreate, user: CurrentUser, session: SessionDep, redis: RedisDep
):
    task = await task_service.create_task(session, user.id, data)
    await event_service.publish(redis, "created", task)
    return task


@router.get("", response_model=TaskPage)
async def list_tasks(
    user: CurrentUser,
    session: SessionDep,
    status: TaskStatus | None = None,
    category_id: int | None = None,
    sort_by: SortField = SortField.CREATED_AT,
    order: SortOrder = SortOrder.ASC,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = await task_service.list_tasks(
        session, user.id, status, category_id, sort_by, order, limit, offset
    )
    return TaskPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/events", response_class=EventSourceResponse)
async def task_events(user: CurrentUser, session: SessionDep, redis: RedisDep):
    user_id = user.id
    # поток открыт долго, соединение с базой на это время не держим
    await session.close()
    async for event in event_service.listen(redis, user_id):
        yield event


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, user: CurrentUser, session: SessionDep):
    return await task_service.get_task(session, user.id, task_id)


@router.get("/{task_id}/estimate", response_model=TaskEstimate)
async def estimate_task(task_id: int, user: CurrentUser, session: SessionDep):
    task = await task_service.get_task(session, user.id, task_id)
    return await estimate_service.estimate_task(session, task)


@router.put("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    data: TaskCreate,
    user: CurrentUser,
    session: SessionDep,
    redis: RedisDep,
):
    task = await task_service.get_task(session, user.id, task_id)
    task = await task_service.update_task(session, task, data)
    await event_service.publish(redis, "updated", task)
    return task


@router.patch("/{task_id}/status", response_model=TaskRead)
async def set_status(
    task_id: int,
    data: TaskStatusUpdate,
    user: CurrentUser,
    session: SessionDep,
    redis: RedisDep,
):
    task = await task_service.get_task(session, user.id, task_id)
    changed = task.status != data.status
    task = await task_service.set_status(session, task, data.status)
    if changed:
        await event_service.publish(redis, "status_changed", task)
    return task


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: int, user: CurrentUser, session: SessionDep, redis: RedisDep
):
    task = await task_service.get_task(session, user.id, task_id)
    await task_service.delete_task(session, task)
    await event_service.publish(redis, "deleted", task)
