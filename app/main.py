from fastapi import FastAPI

from app.api import auth, categories, health, tasks
from app.core.config import settings

app = FastAPI(title=settings.app_name, debug=settings.debug)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(tasks.router)
