"""Leitura e gravação de `student_gamification` (Spec 11).

A transação pertence a quem chama; as funções recebem uma conexão aberta.
O perfil guarda só contadores e é indexado pelo pseudônimo do aluno.
"""

import json

from app.agents.gamification import (
    BADGES,
    BADGE_BY_ID,
    adapt,
    encouragement,
    level_state,
    new_profile,
)
from app.common import now
from app.db.database import get_body
from app.schemas.gamification import GameSummary


async def get_or_create_profile(conn, student_id: str) -> dict:
    rows = await conn.execute_fetchall(
        "SELECT body FROM student_gamification WHERE student_id=?", (student_id,)
    )
    if rows:
        return json.loads(rows[0]["body"])
    profile = new_profile(student_id, now())
    await conn.execute(
        "INSERT INTO student_gamification(student_id, body) VALUES(?,?)",
        (student_id, json.dumps(profile, ensure_ascii=False)),
    )
    return profile


async def save_profile(conn, student_id: str, profile: dict) -> None:
    await conn.execute(
        "UPDATE student_gamification SET body=? WHERE student_id=?",
        (json.dumps(profile, ensure_ascii=False), student_id),
    )


async def game_summary(conn, student_id: str) -> GameSummary:
    profile = await get_or_create_profile(conn, student_id)
    student = await get_body(conn, "students", student_id) or {}
    adaptation = adapt(student)
    level, in_level, to_next = level_state(profile["xp"])
    earned = set(profile["badges"])
    badges = [BADGE_BY_ID[code] for code in profile["badges"] if code in BADGE_BY_ID]
    next_badges = [badge for badge in BADGES if badge.id not in earned]
    return GameSummary(
        level=level,
        xp=profile["xp"],
        xp_in_level=in_level,
        xp_to_next=to_next,
        streak_days=profile["streak_days"],
        best_streak_days=profile["best_streak_days"],
        badges=badges,
        next_badges=next_badges,
        adaptation=adaptation,
        encouragement=encouragement(profile, adaptation),
    )