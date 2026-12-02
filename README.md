# Todo App

Бэкенд приложения для управления задачами на FastAPI.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Документация API: http://127.0.0.1:8000/docs
