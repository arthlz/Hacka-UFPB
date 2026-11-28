from typing import Literal

from app.schemas.base import BaseModel

Role = Literal["regente", "aee", "coordenacao", "gestao", "outra"]
Network = Literal["", "municipal", "estadual", "federal", "privada"]
Stage = Literal["infantil", "iniciais", "finais", "medio", "eja"]


class TeacherProfile(BaseModel):
    name: str
    email: str
    role: Role
    school: str = ""
    network: Network = ""
    stages: list[Stage] = []
    subjects: str = ""
    created_at: str


class AuthSession(BaseModel):
    schema_version: str = "1.0"
    token: str
    expires_at: str
    profile: TeacherProfile
