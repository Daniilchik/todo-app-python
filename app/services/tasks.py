from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Task, TaskStatus
from app.models.task import utcnow
from app.schemas.task import SortField, SortOrder, TaskCreate
from app.services.categories import get_category


async def get_task(session: AsyncSession, user_id: int, task_id: int) -> Task:
    task = await session.get(Task, task_id)
    if task is None or task.owner_id != user_id:
        raise HTTPException(404, "Task not found")
    return task


async def create_task(
    session: AsyncSession, user_id: int, data: TaskCreate
) -> Task:
    if data.category_id is not None:
        await get_category(session, user_id, data.category_id)
    task = Task(owner_id=user_id, **data.model_dump())
    session.add(task)
    await session.commit()
    return task


async def update_task(
    session: AsyncSession, task: Task, data: TaskCreate
) -> Task:
    if data.category_id is not None:
        await get_category(session, task.owner_id, data.category_id)
    for field, value in data.model_dump().items():
        setattr(task, field, value)
    await session.commit()
    return task


async def set_status(
    session: AsyncSession, task: Task, status: TaskStatus
) -> Task:
    if task.status != status:
        task.status = status
        task.completed_at = utcnow() if status == TaskStatus.DONE else None
        await session.commit()
    return task


async def delete_task(session: AsyncSession, task: Task) -> None:
    await session.delete(task)
    await session.commit()


async def list_tasks(
    session: AsyncSession,
    user_id: int,
    status: TaskStatus | None,
    category_id: int | None,
    sort_by: SortField,
    order: SortOrder,
    limit: int,
    offset: int,
) -> tuple[list[Task], int]:
    stmt = select(Task).where(Task.owner_id == user_id)
    if status is not None:
        stmt = stmt.where(Task.status == status)
    if category_id is not None:
        stmt = stmt.where(Task.category_id == category_id)

    total = await session.scalar(
        select(func.count()).select_from(stmt.subquery())
    )

    # поле сортировки берётся из enum, а не из произвольной строки запроса
    column = getattr(Task, sort_by.value)
    column = column.desc() if order == SortOrder.DESC else column.asc()
    stmt = stmt.order_by(column.nulls_last(), Task.id)
    tasks = await session.scalars(stmt.limit(limit).offset(offset))
    return list(tasks), total or 0
