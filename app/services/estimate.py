from statistics import mean

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Task, TaskStatus
from app.schemas.task import TaskEstimate


async def get_durations(
    session: AsyncSession, task: Task, same_category: bool
) -> list[float]:
    stmt = select(Task.created_at, Task.completed_at).where(
        Task.owner_id == task.owner_id,
        Task.status == TaskStatus.DONE,
        Task.id != task.id,
    )
    if same_category:
        stmt = stmt.where(Task.category_id == task.category_id)
    rows = await session.execute(stmt)
    return [(done - created).total_seconds() for created, done in rows]


async def estimate_task(session: AsyncSession, task: Task) -> TaskEstimate:
    """Прогноз времени выполнения задачи.

    Считаем среднее время выполнения завершённых задач пользователя
    в той же категории. Если таких нет, берём все его завершённые задачи.
    """
    durations = []
    if task.category_id is not None:
        durations = await get_durations(session, task, same_category=True)
    if not durations:
        durations = await get_durations(session, task, same_category=False)
    if not durations:
        return TaskEstimate(estimated_minutes=None, based_on_tasks=0)
    return TaskEstimate(
        estimated_minutes=round(mean(durations) / 60, 1),
        based_on_tasks=len(durations),
    )
