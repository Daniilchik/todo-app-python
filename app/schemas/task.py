from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models import TaskStatus


class SortField(StrEnum):
    CREATED_AT = "created_at"
    PRIORITY = "priority"
    DUE_DATE = "due_date"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    priority: int = Field(default=2, ge=1, le=3)
    due_date: datetime | None = None
    category_id: int | None = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: int
    due_date: datetime | None
    created_at: datetime
    completed_at: datetime | None
    category_id: int | None


class TaskPage(BaseModel):
    items: list[TaskRead]
    total: int
    limit: int
    offset: int


class TaskEstimate(BaseModel):
    estimated_minutes: float | None
    based_on_tasks: int
