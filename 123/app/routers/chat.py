import uuid
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.bot import generate_reply
from app.database import get_db
from app.models import ChatSession, Message, User
from app.schemas import ChatResponse, MessageCreate, MessageRead, SessionCreate, SessionRead
from app.security import get_current_user

router = APIRouter(prefix="/chat", tags=["Чат"])


def validate_session_id(session_id: str) -> str:
    try:
        return str(uuid.UUID(session_id))
    except (ValueError, AttributeError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректный ID сессии")


async def owned_session(session_id: str, user: User, db: AsyncSession) -> ChatSession:
    normalized = validate_session_id(session_id)
    session = await db.scalar(select(ChatSession).where(ChatSession.id == normalized, ChatSession.user_id == user.id))
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Сессия не найдена")
    return session


@router.post("/session", response_model=SessionRead, status_code=status.HTTP_201_CREATED, summary="Создать сессию чата")
async def create_session(
    payload: SessionCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatSession:
    session = ChatSession(id=str(uuid.uuid4()), title=payload.title, user_id=user.id)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions", response_model=list[SessionRead], summary="Получить сессии пользователя")
async def list_sessions(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[ChatSession]:
    result = await db.scalars(select(ChatSession).where(ChatSession.user_id == user.id).order_by(ChatSession.created_at.desc()))
    return list(result.all())


@router.post("/message", response_model=ChatResponse, status_code=status.HTTP_201_CREATED, summary="Отправить сообщение боту")
async def send_message(
    payload: MessageCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatResponse:
    session = await owned_session(payload.session_id, user, db)
    user_message = Message(session_id=session.id, sender="user", text=payload.text)
    bot_message = Message(session_id=session.id, sender="bot", text=generate_reply(payload.text))
    db.add_all([user_message, bot_message])
    await db.commit()
    await db.refresh(user_message)
    await db.refresh(bot_message)
    return ChatResponse(user_message=user_message, bot_message=bot_message)


@router.get("/history/{session_id}", response_model=list[MessageRead], summary="Получить историю диалога")
async def get_history(
    session_id: str = Path(..., min_length=1, max_length=36),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Message]:
    session = await owned_session(session_id, user, db)
    result = await db.scalars(select(Message).where(Message.session_id == session.id).order_by(Message.created_at.asc(), Message.id.asc()))
    return list(result.all())
