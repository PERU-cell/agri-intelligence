import hashlib
import hmac
import io
import json
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import select

from backend import crop, disease
from backend.db import Base, History, Scheme, Session, Token, User, engine

HERE = Path(__file__).parent


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with Session.begin() as s:
        if not s.scalar(select(Scheme).limit(1)):
            s.add_all(Scheme(**row) for row in json.loads((HERE / "schemes.json").read_text()))
    yield


app = FastAPI(title="Agri Intelligence API", lifespan=lifespan)


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=8, max_length=128)


class Farm(BaseModel):
    N: float = Field(ge=0, le=200)
    P: float = Field(ge=0, le=200)
    K: float = Field(ge=0, le=250)
    ph: float = Field(ge=0, le=14)
    temperature: float = Field(ge=-10, le=55)
    humidity: float = Field(ge=0, le=100)
    rainfall: float = Field(ge=0, le=500)
    water: Literal["low", "medium", "high"]
    land: Literal["well_drained", "waterlogged"]
    area_hectares: float = Field(gt=0, le=10000)


def hash_password(password: str, salt: bytes) -> str:
    return salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000).hex()


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(user_id: int) -> dict:
    token = secrets.token_urlsafe(32)
    with Session.begin() as s:
        s.add(Token(token_hash=digest(token), user_id=user_id, expires=time.time() + 86400))
    return {"token": token}


def current_user(authorization: str = Header("")) -> int:
    with Session() as s:
        row = s.get(Token, digest(authorization.removeprefix("Bearer ")))
    if not row or row.expires < time.time():
        raise HTTPException(401, "Please log in")
    return row.user_id


def save(user_id, kind, request, result):
    with Session.begin() as s:
        s.add(History(user_id=user_id, kind=kind, request=request, result=result))


@app.post("/api/register", status_code=201)
def register(c: Credentials):
    with Session.begin() as s:
        if s.scalar(select(User).where(User.username == c.username)):
            raise HTTPException(409, "Username already taken")
        user = User(username=c.username, password_hash=hash_password(c.password, secrets.token_bytes(16)))
        s.add(user)
    return issue_token(user.id)


@app.post("/api/login")
def login(c: Credentials):
    with Session() as s:
        user = s.scalar(select(User).where(User.username == c.username))
    if not user or not hmac.compare_digest(
        user.password_hash, hash_password(c.password, bytes.fromhex(user.password_hash.split(":")[0]))
    ):
        raise HTTPException(401, "Wrong username or password")
    return issue_token(user.id)


@app.post("/api/disease")
def detect(file: UploadFile = File(...), user_id: int = Depends(current_user)):
    raw = file.file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(413, "Image must be under 5 MB")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except Exception:
        raise HTTPException(400, "That file is not a readable image")
    result = disease.predict(image)
    save(user_id, "disease", {"filename": file.filename}, result)
    return result


@app.post("/api/crop")
def crops(farm: Farm, user_id: int = Depends(current_user)):
    result = {"recommendations": crop.recommend(farm.model_dump())}
    save(user_id, "crop", farm.model_dump(), result)
    return result


@app.get("/api/schemes")
def schemes(situation: Literal["normal", "summer", "dry_drought", "wet_drought"] = "normal", woman: bool = False):
    with Session() as s:
        rows = s.scalars(select(Scheme)).all()
    found = [r for r in rows if situation in r.situations and (woman or not r.women_focus)]
    found.sort(key=lambda r: not r.women_focus)
    return [{k: getattr(r, k) for k in ("name", "benefit", "eligibility", "women_focus", "source")} for r in found]


@app.get("/api/history")
def history(user_id: int = Depends(current_user)):
    with Session() as s:
        rows = s.scalars(select(History).where(History.user_id == user_id).order_by(History.id.desc()).limit(20)).all()
    return [{"kind": r.kind, "created": r.created.isoformat() + "Z", "result": r.result} for r in rows]


app.mount("/", StaticFiles(directory=HERE.parent / "frontend", html=True))
