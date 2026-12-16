"""Сквозной тест: проходит весь пользовательский сценарий по HTTP.

Нужен запущенный сервис (docker compose up), адрес задаётся
переменной E2E_BASE_URL. Запуск: pytest examples
"""

import json
import os
from uuid import uuid4

import httpx
import pytest

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:8000")


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL, timeout=10) as client:
        try:
            client.get("/health")
        except httpx.ConnectError:
            pytest.skip(f"service is not running at {BASE_URL}")
        yield client


def read_event(lines) -> dict:
    # строки без data это пустые разделители и keepalive-комментарии
    for line in lines:
        if line.startswith("data:"):
            return json.loads(line.removeprefix("data:"))
    raise AssertionError("event stream closed")


def test_full_scenario(client):
    login = f"user_{uuid4().hex[:8]}"
    password = "secret123"

    # регистрация и вход
    response = client.post(
        "/auth/register",
        json={
            "first_name": "Ivan",
            "last_name": "Petrov",
            "login": login,
            "password": password,
        },
    )
    assert response.status_code == 201

    response = client.post(
        "/auth/login", data={"username": login, "password": password}
    )
    assert response.status_code == 200
    tokens = response.json()
    client.headers["Authorization"] = f"Bearer {tokens['access_token']}"

    # категория и задачи
    response = client.post("/categories", json={"name": "Work"})
    assert response.status_code == 201
    category_id = response.json()["id"]

    response = client.post(
        "/tasks",
        json={
            "title": "Write report",
            "priority": 3,
            "category_id": category_id,
        },
    )
    assert response.status_code == 201
    report_id = response.json()["id"]

    response = client.post("/tasks", json={"title": "Buy milk", "priority": 1})
    assert response.status_code == 201
    milk_id = response.json()["id"]

    # редактирование и отметка выполнения
    response = client.put(
        f"/tasks/{milk_id}",
        json={"title": "Buy milk and bread", "priority": 2},
    )
    assert response.json()["title"] == "Buy milk and bread"

    response = client.patch(
        f"/tasks/{report_id}/status", json={"status": "done"}
    )
    assert response.json()["status"] == "done"

    # фильтры, сортировка, пагинация
    response = client.get("/tasks", params={"status": "done"})
    assert [t["id"] for t in response.json()["items"]] == [report_id]

    response = client.get("/tasks", params={"category_id": category_id})
    assert response.json()["total"] == 1

    response = client.get(
        "/tasks", params={"sort_by": "priority", "order": "desc", "limit": 1}
    )
    page = response.json()
    assert page["total"] == 2
    assert [t["id"] for t in page["items"]] == [report_id]

    # прогноз строится по уже выполненной задаче
    response = client.get(f"/tasks/{milk_id}/estimate")
    assert response.json()["based_on_tasks"] == 1

    # события о задачах приходят через Redis pub/sub
    with client.stream("GET", "/tasks/events") as stream:
        lines = stream.iter_lines()
        assert read_event(lines) == {"event": "connected"}
        response = client.post("/tasks", json={"title": "Call mom"})
        event = read_event(lines)
        assert event["event"] == "created"
        assert event["task_id"] == response.json()["id"]

    # удаление
    assert client.delete(f"/tasks/{milk_id}").status_code == 204
    assert client.get(f"/tasks/{milk_id}").status_code == 404

    # смена пароля отзывает старый refresh-токен
    response = client.post(
        "/auth/change-password",
        json={"old_password": password, "new_password": "new-secret456"},
    )
    assert response.status_code == 204

    response = client.post(
        "/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 401

    response = client.post(
        "/auth/login", data={"username": login, "password": "new-secret456"}
    )
    assert response.status_code == 200
    new_tokens = response.json()

    response = client.post(
        "/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]}
    )
    assert response.status_code == 200
