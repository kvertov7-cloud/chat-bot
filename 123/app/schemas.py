from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def non_empty(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Значение не может быть пустым")
    return value


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Zа-яА-ЯёЁ0-9_-]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", "password")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return non_empty(value)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: EmailStr
    created_at: datetime


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", "password")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return non_empty(value)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class SessionCreate(BaseModel):
    title: str = Field(default="Новый диалог", min_length=1, max_length=120)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return non_empty(value)


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    created_at: datetime


class MessageCreate(BaseModel):
    session_id: str = Field(min_length=1, max_length=36)
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("session_id", "text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return non_empty(value)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sender: Literal["user", "bot"]
    text: str
    created_at: datetime


class ChatResponse(BaseModel):
    user_message: MessageRead
    bot_message: MessageRead


class ErrorResponse(BaseModel):
    detail: str
