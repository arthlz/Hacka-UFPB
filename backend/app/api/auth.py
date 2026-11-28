import base64
import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import aiosqlite
from fastapi import APIRouter, Request, Response
from pydantic import Field

from app.common import ApiProblem, new_id, now
from app.schemas.auth import AuthSession, Network, Role, Stage, TeacherProfile
from app.schemas.base import BaseModel

router = APIRouter(prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PASSWORD_MIN = 8
PASSWORD_MAX = 128
DEFAULT_ITERATIONS = 600_000


class RegisterInput(BaseModel):
    name: str
    email: str
    password: str
    role: Role
    school: str = ""
    network: Network = ""
    stages: list[Stage] = Field(default_factory=list)
    subjects: str = ""


class LoginInput(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    name: str | None = None
    role: Role | None = None
    school: str | None = None
    network: Network | None = None
    stages: list[Stage] | None = None
    subjects: str | None = None


@dataclass
class Account:
    id: str
    profile: TeacherProfile


def b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def hash_password(password: str, iterations: int = DEFAULT_ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${b64(salt)}${b64(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            base64.b64decode(salt),
            int(iterations),
        )
        return hmac.compare_digest(candidate, base64.b64decode(expected))
    except (TypeError, ValueError):
        return False


# Verifica a senha mesmo quando o e-mail não existe, para o tempo de resposta
# não revelar quais e-mails têm conta.
DUMMY_HASH = hash_password("senha-que-nao-existe")


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise ApiProblem(
            422,
            "INVALID_EMAIL",
            "Confira o e-mail: falta o @ ou o final, como .com ou .br.",
        )
    return email


def checked_password(value: str) -> str:
    if len(value) < PASSWORD_MIN:
        raise ApiProblem(
            422, "WEAK_PASSWORD", "A senha precisa ter pelo menos 8 caracteres."
        )
    if len(value) > PASSWORD_MAX:
        raise ApiProblem(
            422, "WEAK_PASSWORD", "A senha pode ter no máximo 128 caracteres."
        )
    return value


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise ApiProblem(
            401, "UNAUTHORIZED", "Entre na sua conta para continuar."
        )
    return token.strip()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def issue_session(conn, user_id: str, ttl_days: int) -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    expires_at = (
        (datetime.now(timezone.utc) + timedelta(days=ttl_days))
        .isoformat()
        .replace("+00:00", "Z")
    )
    await conn.execute(
        "INSERT INTO auth_sessions(token_hash,user_id,created_at,expires_at)"
        " VALUES(?,?,?,?)",
        (token_hash(token), user_id, now(), expires_at),
    )
    return token, expires_at


async def current_account(request: Request) -> Account:
    token = bearer_token(request)
    hashed = token_hash(token)
    expired = False
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            "SELECT s.user_id, s.expires_at, u.body FROM auth_sessions s"
            " JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
            (hashed,),
        )
        if not rows:
            raise ApiProblem(
                401, "UNAUTHORIZED", "Sua sessão expirou. Entre de novo."
            )
        row = rows[0]
        if row["expires_at"] <= now():
            await conn.execute(
                "DELETE FROM auth_sessions WHERE token_hash = ?", (hashed,)
            )
            expired = True
        else:
            account = Account(
                id=row["user_id"],
                profile=TeacherProfile.model_validate(json.loads(row["body"])),
            )
    if expired:
        raise ApiProblem(401, "UNAUTHORIZED", "Sua sessão expirou. Entre de novo.")
    return account


@router.post("/register", status_code=201, response_model=AuthSession)
async def register(request: Request, form: RegisterInput):
    settings = request.app.state.settings
    name = form.name.strip()
    if len(name) < 2:
        raise ApiProblem(
            422, "VALIDATION_ERROR", "Escreva como podemos chamar você."
        )
    email = normalize_email(form.email)
    checked_password(form.password)
    profile = TeacherProfile(
        name=name,
        email=email,
        role=form.role,
        school=form.school.strip(),
        network=form.network,
        stages=form.stages,
        subjects=form.subjects.strip(),
        created_at=now(),
    )
    async with request.app.state.db.connection() as conn:
        existing = await conn.execute_fetchall(
            "SELECT 1 FROM users WHERE email = ?", (email,)
        )
        if existing:
            raise ApiProblem(
                409,
                "EMAIL_IN_USE",
                "Já existe uma conta com este e-mail. Tente entrar.",
            )
        user_id = new_id("usr")
        try:
            await conn.execute(
                "INSERT INTO users(id,email,password_hash,body,created_at)"
                " VALUES(?,?,?,?,?)",
                (
                    user_id,
                    email,
                    hash_password(form.password, settings.password_iterations),
                    profile.model_dump_json(),
                    profile.created_at,
                ),
            )
        except aiosqlite.IntegrityError:
            raise ApiProblem(
                409,
                "EMAIL_IN_USE",
                "Já existe uma conta com este e-mail. Tente entrar.",
            ) from None
        token, expires_at = await issue_session(
            conn, user_id, settings.session_ttl_days
        )
    return AuthSession(token=token, expires_at=expires_at, profile=profile)


@router.post("/login", response_model=AuthSession)
async def login(request: Request, form: LoginInput):
    settings = request.app.state.settings
    email = form.email.strip().lower()
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            "SELECT id, password_hash, body FROM users WHERE email = ?", (email,)
        )
        record = rows[0] if rows else None
        encoded = record["password_hash"] if record else DUMMY_HASH
        valid = verify_password(form.password, encoded)
        if record is None or not valid:
            raise ApiProblem(
                401, "INVALID_CREDENTIALS", "E-mail ou senha incorretos."
            )
        profile = TeacherProfile.model_validate(json.loads(record["body"]))
        token, expires_at = await issue_session(
            conn, record["id"], settings.session_ttl_days
        )
    return AuthSession(token=token, expires_at=expires_at, profile=profile)


@router.get("/me", response_model=TeacherProfile)
async def me(request: Request):
    return (await current_account(request)).profile


@router.put("/me", response_model=TeacherProfile)
async def update_me(request: Request, form: ProfileUpdate):
    account = await current_account(request)
    changes = {
        key: value
        for key, value in form.model_dump(exclude_unset=True).items()
        if value is not None
    }
    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if len(changes["name"]) < 2:
            raise ApiProblem(
                422, "VALIDATION_ERROR", "Escreva como podemos chamar você."
            )
    for key in ("school", "subjects"):
        if key in changes:
            changes[key] = changes[key].strip()
    updated = TeacherProfile.model_validate(
        account.profile.model_dump() | changes
    )
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "UPDATE users SET body = ? WHERE id = ?",
            (updated.model_dump_json(), account.id),
        )
    return updated


@router.post("/logout", status_code=204)
async def logout(request: Request):
    token = bearer_token(request)
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash(token),)
        )
    return Response(status_code=204)


@router.delete("/me", status_code=204)
async def delete_me(request: Request):
    account = await current_account(request)
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "DELETE FROM auth_sessions WHERE user_id = ?", (account.id,)
        )
        await conn.execute("DELETE FROM users WHERE id = ?", (account.id,))
    return Response(status_code=204)
