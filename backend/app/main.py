from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Conversation, Message, User, UserSession, utcnow
from .providers import ProviderNotConfigured, ProviderRequestError, build_provider
from .security import (
    SESSION_DAYS,
    hash_password,
    hash_session_token,
    new_session_token,
    session_expiry,
    verify_password,
)


class Settings(BaseSettings):
    provider: str = "mock"
    api_key: str = ""
    model: str = ""
    base_url: str = "https://api.openai.com/v1"
    cookie_secure: bool = False
    model_config = SettingsConfigDict(env_prefix="SIMURGH_", env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(
    title="SIMURGH AI API",
    description="An extensible, provider-neutral AI platform foundation.",
    version="0.3.0",
)


@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    response: str
    provider: str
    model: str
    conversation_id: int


def public_user(user: User):
    return {"id": user.id, "email": user.email, "created_at": user.created_at}


def set_session_cookie(response: Response, token: str):
    response.set_cookie(
        key="simurgh_session",
        value=token,
        max_age=SESSION_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def create_session(db: Session, user: User, response: Response):
    token = new_session_token()
    db.add(UserSession(user_id=user.id, token_hash=hash_session_token(token), expires_at=session_expiry()))
    db.commit()
    set_session_cookie(response, token)


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("simurgh_session")
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    session = db.scalar(select(UserSession).where(UserSession.token_hash == hash_session_token(token)))
    if session is None:
        raise HTTPException(status_code=401, detail="Session is invalid or expired.")
    expires = session.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        db.delete(session)
        db.commit()
        raise HTTPException(status_code=401, detail="Session is invalid or expired.")
    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account is unavailable.")
    return user


def owned_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation:
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@app.get("/health")
async def health():
    return {"status": "ok", "service": "simurgh-ai", "version": "0.3.0"}


@app.post("/api/v1/auth/register", status_code=201)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    user = User(email=email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
    db.refresh(user)
    create_session(db, user, response)
    return public_user(user)


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(user.password_hash, payload.password):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    create_session(db, user, response)
    return public_user(user)


@app.post("/api/v1/auth/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("simurgh_session")
    if token:
        session = db.scalar(select(UserSession).where(UserSession.token_hash == hash_session_token(token)))
        if session is not None:
            db.delete(session)
            db.commit()
    response.delete_cookie("simurgh_session", path="/", httponly=True, secure=settings.cookie_secure, samesite="lax")
    return {"status": "ok"}


@app.get("/api/v1/auth/me")
def me(user: User = Depends(current_user)):
    return public_user(user)


@app.get("/api/v1/conversations")
def list_conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc())
    ).all()
    return [{"id": row.id, "title": row.title, "created_at": row.created_at, "updated_at": row.updated_at} for row in rows]


@app.post("/api/v1/conversations", status_code=201)
def create_conversation(user: User = Depends(current_user), db: Session = Depends(get_db)):
    conversation = Conversation(user_id=user.id)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return {"id": conversation.id, "title": conversation.title, "created_at": conversation.created_at}


@app.get("/api/v1/conversations/{conversation_id}")
def get_conversation(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conversation = owned_conversation(db, user.id, conversation_id)
    return {
        "id": conversation.id,
        "title": conversation.title,
        "messages": [
            {"id": item.id, "role": item.role, "content": item.content, "created_at": item.created_at}
            for item in conversation.messages
        ],
    }


@app.delete("/api/v1/conversations/{conversation_id}")
def delete_conversation(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conversation = owned_conversation(db, user.id, conversation_id)
    db.delete(conversation)
    db.commit()
    return {"status": "deleted", "conversation_id": conversation_id}


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    conversation = (
        owned_conversation(db, user.id, request.conversation_id)
        if request.conversation_id is not None
        else Conversation(user_id=user.id)
    )
    try:
        provider = build_provider(settings.provider, settings.api_key, settings.model, settings.base_url)
        result = await provider.complete(request.message)
    except ProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ProviderRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if conversation.id is None:
        conversation.title = request.message.strip().replace("\n", " ")[:80] or "گفتگوی جدید"
        db.add(conversation)
        db.flush()
    db.add(Message(conversation_id=conversation.id, role="user", content=request.message))
    db.add(Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result.text,
        provider=result.provider,
        model=result.model,
    ))
    conversation.updated_at = utcnow()
    db.commit()
    return ChatResponse(
        response=result.text,
        provider=result.provider,
        model=result.model,
        conversation_id=conversation.id,
    )


# Serve the PWA shell from the same origin when the frontend directory is present.
frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
if frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
