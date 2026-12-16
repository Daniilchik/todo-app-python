# Todo App

Бэкенд приложения для управления задачами. Пользователь регистрируется,
создаёт категории и задачи, отмечает их выполненными, фильтрует и сортирует
список. Сервис также прогнозирует время выполнения задачи по истории
пользователя.

Стек: FastAPI, Pydantic, SQLAlchemy (async), Alembic, PostgreSQL, Redis,
PyTest, Docker Compose.

## Запуск в Docker

```bash
git clone https://github.com/Daniilchik/todo-app-python.git
cd todo-app-python
docker compose up --build
```

Поднимаются три контейнера: приложение, PostgreSQL и Redis. При старте
приложение само применяет миграции, поэтому база создаётся при первом запуске.

Документация API: http://localhost:8000/docs

## Локальный запуск

Нужны Python 3.12 и запущенный Redis. База по умолчанию SQLite.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Настройки читаются из переменных окружения или файла `.env`,
пример в `.env.example`.

## Тесты

```bash
pytest
```

Тесты используют SQLite в памяти и fakeredis, внешние сервисы не нужны.

Сквозной тест проходит весь сценарий по HTTP на запущенном сервисе:

```bash
docker compose up -d --build
pytest examples
```

## API

Авторизация: JWT. Access-токен передаётся в заголовке
`Authorization: Bearer <token>`. Refresh-токены одноразовые и хранятся
в Redis, после смены пароля они отзываются.

Запросы к базе идут через SQLAlchemy с параметрами, а поле сортировки
выбирается из фиксированного списка, поэтому SQL-инъекции не проходят.
Пароли хранятся в виде bcrypt-хеша.

| Метод | Путь | Описание |
|---|---|---|
| POST | /auth/register | регистрация |
| POST | /auth/login | вход, выдаёт access и refresh токены |
| POST | /auth/refresh | обновление токенов |
| POST | /auth/change-password | смена пароля |
| GET | /auth/me | текущий пользователь |
| POST | /categories | создать категорию |
| GET | /categories | список категорий |
| PUT | /categories/{id} | переименовать категорию |
| DELETE | /categories/{id} | удалить категорию |
| POST | /tasks | создать задачу |
| GET | /tasks | список задач |
| GET | /tasks/events | поток событий о задачах (SSE) |
| GET | /tasks/{id} | получить задачу |
| PUT | /tasks/{id} | изменить задачу |
| PATCH | /tasks/{id}/status | изменить статус |
| DELETE | /tasks/{id} | удалить задачу |
| GET | /tasks/{id}/estimate | прогноз времени выполнения |

Параметры списка задач: `status` (todo, done), `category_id`,
`sort_by` (created_at, priority, due_date), `order` (asc, desc),
`limit`, `offset`.

Прогноз считается как среднее время выполнения завершённых задач
пользователя в той же категории. Если таких задач нет, берутся все
его завершённые задачи.

События: при создании, изменении, смене статуса и удалении задачи сервис
публикует сообщение в канал Redis `tasks:<id пользователя>`. Эндпоинт
`/tasks/events` подписывается на этот канал и отдаёт события клиенту
в реальном времени:

```bash
curl -N http://localhost:8000/tasks/events -H "Authorization: Bearer <token>"
```

## Структура

```
app/
  api/        эндпоинты
  core/       настройки и работа с токенами и паролями
  db/         подключение к базе и Redis
  models/     модели SQLAlchemy
  schemas/    схемы Pydantic
  services/   бизнес-логика
alembic/      миграции
tests/        тесты API
examples/     сквозной тест
```
