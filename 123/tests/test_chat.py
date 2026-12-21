import uuid
import pytest


async def register_and_login(client):
    username = f"user_{uuid.uuid4().hex[:8]}"
    response = await client.post("/auth/register", json={"username": username, "email": f"{username}@example.com", "password": "strongpass123"})
    assert response.status_code == 201
    response = await client.post("/auth/login", json={"username": username, "password": "strongpass123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.asyncio
async def test_create_session(client):
    headers = await register_and_login(client)
    response = await client.post("/chat/session", headers=headers, json={"title": "Проблема с доступом"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Проблема с доступом"
    assert len(data["id"]) == 36


@pytest.mark.asyncio
async def test_send_message_saves_user_and_bot(client):
    headers = await register_and_login(client)
    session = (await client.post("/chat/session", headers=headers, json={})).json()
    response = await client.post("/chat/message", headers=headers, json={"session_id": session["id"], "text": "Я забыл пароль"})
    assert response.status_code == 201
    data = response.json()
    assert data["user_message"]["sender"] == "user"
    assert data["bot_message"]["sender"] == "bot"
    assert "парол" in data["bot_message"]["text"].lower()


@pytest.mark.asyncio
async def test_history_returns_both_messages_and_rejects_empty_text(client):
    headers = await register_and_login(client)
    session = (await client.post("/chat/session", headers=headers, json={})).json()
    await client.post("/chat/message", headers=headers, json={"session_id": session["id"], "text": "Спасибо"})
    history = await client.get(f"/chat/history/{session['id']}", headers=headers)
    assert history.status_code == 200
    assert [message["sender"] for message in history.json()] == ["user", "bot"]
    invalid = await client.post("/chat/message", headers=headers, json={"session_id": session["id"], "text": "   "})
    assert invalid.status_code == 422
