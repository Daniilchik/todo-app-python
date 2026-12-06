from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, Task


async def get_category(
    session: AsyncSession, user_id: int, category_id: int
) -> Category:
    category = await session.get(Category, category_id)
    if category is None or category.owner_id != user_id:
        raise HTTPException(404, "Category not found")
    return category


async def list_categories(
    session: AsyncSession, user_id: int
) -> list[Category]:
    stmt = (
        select(Category)
        .where(Category.owner_id == user_id)
        .order_by(Category.name)
    )
    return list(await session.scalars(stmt))


async def save_category(session: AsyncSession, category: Category) -> Category:
    session.add(category)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409, "Category already exists")
    return category


async def delete_category(session: AsyncSession, category: Category) -> None:
    # задачи остаются, но уже без категории
    await session.execute(
        update(Task)
        .where(Task.category_id == category.id)
        .values(category_id=None)
    )
    await session.delete(category)
    await session.commit()
