# Чат-бот поддержки

Веб-приложение на FastAPI: пользователь регистрируется, создаёт сессию диалога, пишет сообщения и получает ответы бота. Диалог доступен по REST (`POST /chat/message`) и по WebSocket (`/ws/chat`). Тематика бота в примере — поддержка интернет-магазина.

## Возможности

- Регистрация и вход, пароли хранятся как bcrypt-хэш, доступ по JWT.
- Сессии диалога, привязанные к пользователю; чужая сессия недоступна (404).
- Бот отвечает по ключевым словам и шаблонам, есть ответ по умолчанию.
- Каждая пара «вопрос + ответ» сохраняется в БД одной транзакцией.
- Асинхронные эндпоинты, SQLAlchemy 2.0 (async), миграции Alembic.
- Логирование запросов, ошибок и событий авторизации.
- Документация Swagger UI на `/docs`.

## Требования

- Python 3.11+

## Установка

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # включает зависимости для тестов
cp .env.example .env                  # и задайте свой JWT_SECRET
```

## Миграции

База данных создаётся только через Alembic:

```bash
alembic upgrade head
```

Новая миграция после изменения моделей:

```bash
alembic revision --autogenerate -m "описание изменений"
alembic upgrade head
```

## Запуск

```bash
uvicorn app.main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Проверка работы: http://127.0.0.1:8000/health

## Тесты

```bash
pytest -v
```

Тесты используют временную SQLite-базу в `tmp_path`, основную БД не трогают.

## Примеры запросов

Ниже примеры для `curl` (с `127.0.0.1:8000`).

**1. Регистрация**

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "ivan_petrov", "password": "secret123"}'
```

Ответ `201`:

```json
{"id": 1, "username": "ivan_petrov", "created_at": "2026-12-19T19:00:00Z"}
```

**2. Вход и получение токена**

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "ivan_petrov", "password": "secret123"}'
```

Ответ:

```json
{"access_token": "eyJhbGciOi...", "token_type": "bearer"}
```

Дальше сохраните токен в переменную: `TOKEN="eyJhbGciOi..."`.

**3. Создание сессии**

```bash
curl -X POST http://127.0.0.1:8000/chat/session \
  -H "Authorization: Bearer $TOKEN"
```

Ответ `201`:

```json
{"id": "3f2b8c1e-5a7d-4e9b-8c2a-1d6f0e9b7a43", "user_id": 1, "created_at": "2026-12-19T19:01:00Z"}
```

**4. Отправка сообщения**

```bash
curl -X POST http://127.0.0.1:8000/chat/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "3f2b8c1e-5a7d-4e9b-8c2a-1d6f0e9b7a43", "text": "Как оформить возврат?"}'
```

Ответ:

```json
{
  "user_message": {"id": 1, "sender": "user", "text": "Как оформить возврат?", "created_at": "..."},
  "bot_message": {"id": 2, "sender": "bot", "text": "Возврат товара возможен в течение 14 дней...", "created_at": "..."}
}
```

**5. История диалога**

```bash
curl http://127.0.0.1:8000/chat/history/3f2b8c1e-5a7d-4e9b-8c2a-1d6f0e9b7a43 \
  -H "Authorization: Bearer $TOKEN"
```

**Возможные ошибки**

| Ситуация | Код | Ответ |
|---|---|---|
| Пустой текст сообщения | 422 | ошибка валидации Pydantic |
| Некорректный формат session_id | 422 | ошибка валидации |
| Сессия не найдена или чужая | 404 | `{"detail": "Сессия не найдена"}` |
| Нет токена или токен просрочен | 401 | `{"detail": "..."}` |
| Имя пользователя занято | 409 | `{"detail": "Пользователь с таким именем уже существует"}` |

## WebSocket

Адрес: `ws://127.0.0.1:8000/ws/chat?token=<JWT>&session_id=<UUID>`

Токен и сессия проверяются при подключении. Сообщения передаются в JSON.

```javascript
const ws = new WebSocket(
  `ws://127.0.0.1:8000/ws/chat?token=${TOKEN}&session_id=${SESSION_ID}`
);

ws.onmessage = (event) => console.log(JSON.parse(event.data));
// {"type": "reply", "user_message": {...}, "bot_message": {...}}

ws.send(JSON.stringify({ text: "Где мой заказ?" }));
```

При ошибке сервер присылает `{"type": "error", "detail": "..."}`. При неверном токене или чужой сессии соединение закрывается с кодом 1008.

> Токен передаётся в query-параметре, потому что браузерный WebSocket не умеет добавлять заголовки. В продакшене такое соединение нужно пускать только по HTTPS/WSS.

## Структура проекта

```
chat-bot/
├── app/
│   ├── main.py           # создание приложения, middleware, обработчики ошибок
│   ├── core/             # config, security (bcrypt, JWT), exceptions, logging
│   ├── db/               # Base, движок и сессии, get_db
│   ├── models/           # User, ChatSession, Message
│   ├── schemas/          # Pydantic-схемы запросов и ответов
│   ├── services/         # auth.py, chat.py, bot.py (логика ответов бота)
│   └── api/              # auth.py, chat.py, ws.py, deps.py
├── migrations/           # Alembic: env.py и версии миграций
├── tests/                # conftest.py (фикстуры), test_chat.py
├── alembic.ini
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── .env.example
```

Разделение на слои: маршруты (`api`) только принимают и возвращают данные, вся логика находится в `services`, а `models` и `schemas` не зависят от HTTP.

## Что можно доработать

- Тематика и правила бота: достаточно изменить `RULES` в `app/services/bot.py`.
- Перейти на PostgreSQL: поменять `DATABASE_URL` на `postgresql+asyncpg://...` и установить `asyncpg`.
- Добавить refresh-токены и выход из системы.
- Ограничить частоту запросов к `/auth/login`.
