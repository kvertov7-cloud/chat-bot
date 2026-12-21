# SupportBot — чат-бот технической поддержки

Итоговый проект по курсу «Разработка программных модулей. Продвинутый Python». Приложение принимает вопросы пользователя, отвечает по набору ключевых слов и сохраняет обе стороны диалога в базе данных.

## Возможности

- регистрация и вход по JWT;
- безопасное хэширование паролей алгоритмом Argon2;
- создание пользовательских сессий чата;
- отправка сообщений через `POST /chat/message`;
- ответы бота по ключевым словам и ответ по умолчанию;
- получение истории только собственных сессий;
- асинхронные эндпойнты FastAPI и SQLAlchemy;
- миграции Alembic;
- автоматические тесты с изолированной временной SQLite-базой;
- логирование HTTP-запросов и необработанных ошибок;
- Swagger UI по адресу `/docs` и простая веб-страница по адресу `/`.

## Структура проекта

```text
app/
  main.py                 # создание FastAPI-приложения, CORS, логирование
  config.py               # настройки из переменных окружения
  database.py             # асинхронный движок SQLAlchemy
  models.py               # User, ChatSession, Message
  schemas.py              # Pydantic-запросы и ответы
  security.py             # Argon2, JWT и зависимость текущего пользователя
  bot.py                  # правила и генерация ответов
  routers/auth.py         # регистрация и авторизация
  routers/chat.py         # сессии, сообщения и история
  static/index.html       # демонстрационный клиент
alembic/                  # конфигурация и миграции базы данных
tests/                    # изолированные API-тесты
```

## Установка и запуск

Требуется Python 3.11 или новее.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1

pip install -r requirements.txt
cp .env.example .env       # Windows: copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Откройте `http://127.0.0.1:8000/` для веб-интерфейса или `http://127.0.0.1:8000/docs` для Swagger UI.

## Примеры API

### Регистрация

```bash
curl -X POST http://127.0.0.1:8000/auth/register \\
  -H "Content-Type: application/json" \\
  -d '{"username":"student","email":"student@example.com","password":"strongpass123"}'
```

### Вход

```bash
curl -X POST http://127.0.0.1:8000/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"username":"student","password":"strongpass123"}'
```

Скопируйте значение `access_token` и используйте его в заголовке `Authorization: Bearer <token>`.

### Создание сессии

```bash
curl -X POST http://127.0.0.1:8000/chat/session \\
  -H "Authorization: Bearer <token>" \\
  -H "Content-Type: application/json" \\
  -d '{"title":"Мой вопрос"}'
```

### Сообщение боту

```bash
curl -X POST http://127.0.0.1:8000/chat/message \\
  -H "Authorization: Bearer <token>" \\
  -H "Content-Type: application/json" \\
  -d '{"session_id":"<session-id>","text":"Я забыл пароль"}'
```

Ответ содержит `user_message` и `bot_message`. Оба объекта сохраняются в таблице `messages`.

### История

```bash
curl http://127.0.0.1:8000/chat/history/<session-id> \\
  -H "Authorization: Bearer <token>"
```

## Тесты

```bash
python -m pytest -q
```

Тесты проверяют создание сессии, сохранение сообщения пользователя и ответа бота, получение истории и валидацию пустого текста. Для каждого теста создаётся временная SQLite-база, поэтому рабочие данные не меняются.

## Что показать на защите

1. Запустить миграции и сервер.
2. Открыть Swagger UI, выполнить регистрацию и вход.
3. Передать токен через кнопку **Authorize**.
4. Создать сессию, отправить вопрос «Я забыл пароль» и показать пару сообщений в ответе.
5. Запросить историю и показать два сохранённых сообщения.
6. Отправить пустой текст и показать ошибку валидации `422`.
7. Запустить `python -m pytest -q`.

## Короткие объяснения архитектурных решений

- FastAPI выбран за асинхронные обработчики, типизацию и автоматическую OpenAPI-документацию.
- SQLAlchemy 2.0 работает через `AsyncSession`. Связи пользователя, сессии и сообщений отражены внешними ключами.
- Пароль не хранится в исходном виде. В базе лежит Argon2-хэш.
- JWT содержит идентификатор пользователя и срок действия. Зависимость `get_current_user` проверяет токен на защищённых маршрутах.
- При каждом запросе к сессии выполняется проверка `session.user_id == current_user.id`, поэтому пользователь не видит чужую историю.
- Валидация Pydantic отклоняет пустые строки, слишком длинные значения и некорректный email.
- Бот отделён в `app/bot.py`, поэтому правила ответов можно расширять без изменения API.
