from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_token, hash_password, new_id, verify_password
from app.db import get_db
from app.deps import current_user
from app.models import User
from app.schemas import LanguageIn, LoginIn, RegisterIn
from app.serialize import user_out

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_body(user: User) -> dict:
    return {"token": create_token(user.id, user.role), "user": user_out(user)}


@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == body.email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with that email already exists")
    user = User(
        id=new_id(),
        email=body.email,
        name=body.name,
        password_hash=hash_password(body.password),
        role="patient",
        language=body.language,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_body(user)


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is not recognised")
    return _token_body(user)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.patch("/me")
def update_me(body: LanguageIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.language = body.language
    db.add(user)
    db.commit()
    db.refresh(user)
    return user_out(user)
