from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.models import Category
from app.schemas.category import CategoryCreate, CategoryRead
from app.services import categories as category_service

router = APIRouter(prefix="/categories", tags=["categories"])


@router.post("", response_model=CategoryRead, status_code=201)
async def create_category(
    data: CategoryCreate, user: CurrentUser, session: SessionDep
):
    category = Category(name=data.name, owner_id=user.id)
    return await category_service.save_category(session, category)


@router.get("", response_model=list[CategoryRead])
async def list_categories(user: CurrentUser, session: SessionDep):
    return await category_service.list_categories(session, user.id)


@router.put("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: int,
    data: CategoryCreate,
    user: CurrentUser,
    session: SessionDep,
):
    category = await category_service.get_category(
        session, user.id, category_id
    )
    category.name = data.name
    return await category_service.save_category(session, category)


@router.delete("/{category_id}", status_code=204)
async def delete_category(
    category_id: int, user: CurrentUser, session: SessionDep
):
    category = await category_service.get_category(
        session, user.id, category_id
    )
    await category_service.delete_category(session, category)
