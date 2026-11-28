"""Gamificação determinística (Spec 11): adaptação, níveis e conquistas.

Tudo aqui é código puro, sem modelo e sem rede. A adaptação lê o mapa de
lacunas e os gatilhos sensoriais — nunca o `cognitive_profile`, para que o
diagnóstico não decida regra e o rótulo sensível não vaze ao navegador.
"""

from datetime import date, datetime, timedelta, timezone

from app.agents.practice import support_for
from app.schemas.gamification import Badge, GameAdaptation

# Barreiras que reduzem a densidade visual ou o movimento da interface.
REDUCED_VISUAL = {
    "TEXT_COMPREHENSION",
    "WORKING_MEMORY",
    "SENSORY_OVERLOAD",
    "ATTENTION_REGULATION",
}
REDUCED_MOTION = {"SENSORY_OVERLOAD"}
SHORT_PACE = {"WORKING_MEMORY", "SENSORY_OVERLOAD", "ATTENTION_REGULATION"}
CALM_TONE = {"SENSORY_OVERLOAD"}
SUGGEST_BREAKS = {"SENSORY_OVERLOAD", "ATTENTION_REGULATION"}

BARRIER_LABEL = {
    "PREREQUISITE_GAP": "um pré-requisito que precisa de reforço",
    "TEXT_COMPREHENSION": "a leitura de enunciados",
    "WORKING_MEMORY": "a memória de trabalho",
    "SENSORY_OVERLOAD": "a sobrecarga sensorial",
    "ATTENTION_REGULATION": "a atenção em tarefas longas",
}

BADGES = (
    Badge(
        id="primeiro-passo",
        title="Primeiro passo",
        description="Resolva a primeira questão.",
    ),
    Badge(
        id="trilha-completa",
        title="Trilha completa",
        description="Conclua uma trilha de prática.",
    ),
    Badge(
        id="sem-pistas",
        title="Autonomia",
        description="Conclua uma trilha sem erro e sem pista.",
    ),
    Badge(
        id="sequencia-3",
        title="Três dias seguidos",
        description="Pratique três dias seguidos.",
    ),
    Badge(
        id="sequencia-7",
        title="Uma semana",
        description="Pratique sete dias seguidos.",
    ),
    Badge(
        id="constancia-30",
        title="Um mês de prática",
        description="Alcance trinta dias de prática.",
    ),
    Badge(
        id="mestre-da-equacao",
        title="Mestre da equação",
        description="Conclua três trilhas.",
    ),
)

BADGE_ORDER = [badge.id for badge in BADGES]
BADGE_BY_ID = {badge.id: badge for badge in BADGES}


def first_high_barrier(profile: dict) -> str | None:
    for pattern in profile.get("gap_map", {}).get("error_patterns", []):
        if pattern.get("severity") == "HIGH":
            return pattern.get("barrier_type")
    return None


def all_barriers(profile: dict) -> set[str]:
    return {
        pattern.get("barrier_type")
        for pattern in profile.get("gap_map", {}).get("error_patterns", [])
        if pattern.get("barrier_type")
    }


def adapt(profile: dict) -> GameAdaptation:
    barriers = all_barriers(profile)
    barrier = first_high_barrier(profile)
    support = support_for(profile) if profile.get("gap_map") else "steps"
    if barrier:
        rationale = (
            "O apoio começa pela barreira de prioridade alta do seu mapa de "
            f"lacunas: {BARRIER_LABEL.get(barrier, 'a principal barreira')}."
        )
    else:
        rationale = "O apoio segue passos numerados, sem pressa."
    return GameAdaptation(
        support=support,
        pace="short" if barriers & SHORT_PACE else "normal",
        visual_density="reduced" if barriers & REDUCED_VISUAL else "standard",
        motion="reduced" if barriers & REDUCED_MOTION else "standard",
        timer_enabled=False,
        retry_unlimited=True,
        encourage_breaks=bool(barriers & SUGGEST_BREAKS),
        feedback_tone="calm" if barriers & CALM_TONE else "warm",
        rationale=rationale,
    )


def level_state(xp: int) -> tuple[int, int, int]:
    """Devolve (nível, saldo no nível, XP para o próximo nível). Curva 40*nível."""
    level, rest = 1, xp
    while rest >= 40 * level:
        rest -= 40 * level
        level += 1
    return level, rest, 40 * level


def today_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _is_yesterday(previous: str, current: str) -> bool:
    try:
        return date.fromisoformat(current) - date.fromisoformat(previous) == timedelta(
            days=1
        )
    except ValueError:
        return False


def new_profile(student_id: str, now_iso: str) -> dict:
    return {
        "schema_version": "1.0",
        "student_id": student_id,
        "xp": 0,
        "streak_days": 0,
        "best_streak_days": 0,
        "last_active_day": None,
        "sessions_completed": 0,
        "perfect_sessions": 0,
        "badges": [],
        "created_at": now_iso,
        "updated_at": now_iso,
    }


def grant_xp(profile: dict, amount: int) -> dict:
    profile["xp"] += amount
    return profile


def touch_streak(profile: dict, day: str) -> dict:
    last = profile["last_active_day"]
    if last == day:
        return profile
    if last is None:
        profile["streak_days"] = 1
    elif _is_yesterday(last, day):
        profile["streak_days"] += 1
    else:
        profile["streak_days"] = 1
    profile["last_active_day"] = day
    profile["best_streak_days"] = max(profile["best_streak_days"], profile["streak_days"])
    return profile


def record_completion(profile: dict, perfect: bool) -> dict:
    profile["sessions_completed"] += 1
    if perfect:
        profile["perfect_sessions"] += 1
    return profile


def earned_badge_ids(profile: dict) -> set[str]:
    earned: set[str] = set()
    if profile["xp"] >= 10:
        earned.add("primeiro-passo")
    if profile["sessions_completed"] >= 1:
        earned.add("trilha-completa")
    if profile["perfect_sessions"] >= 1:
        earned.add("sem-pistas")
    if profile["streak_days"] >= 3:
        earned.add("sequencia-3")
    if max(profile["streak_days"], profile["best_streak_days"]) >= 7:
        earned.add("sequencia-7")
    if profile["best_streak_days"] >= 30:
        earned.add("constancia-30")
    if profile["sessions_completed"] >= 3:
        earned.add("mestre-da-equacao")
    return earned


def settle(profile: dict) -> tuple[dict, list[str]]:
    """Reordena as conquistas em ordem de catálogo e devolve as recém-ganhas."""
    earned = earned_badge_ids(profile)
    previous = set(profile["badges"])
    profile["badges"] = [badge for badge in BADGE_ORDER if badge in earned]
    return profile, [badge for badge in BADGE_ORDER if badge in earned - previous]


def encouragement(profile: dict, adaptation: GameAdaptation) -> str:
    if profile["streak_days"] >= 2:
        return f"{profile['streak_days']} dias seguidos. Continue no seu ritmo."
    if adaptation.feedback_tone == "calm":
        return "No seu ritmo. Sem pressa."
    return "Muito bem! Continue no seu ritmo."