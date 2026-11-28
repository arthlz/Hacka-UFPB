import json

from app.common import ApiProblem, digest
from app.db.database import get_body


async def require(conn, table, key):
    body = await get_body(conn, table, key)
    if body is None:
        raise ApiProblem(
            404,
            "SIMULATION_NOT_FOUND" if table == "simulations" else "NOT_FOUND",
            "Registro não encontrado.",
        )
    return body


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False))


async def lookup_key(conn, scope, key, signature):
    if key:
        rows = await conn.execute_fetchall(
            "SELECT fingerprint,object_id FROM idempotency WHERE scope=? AND key_hash=?",
            (scope, digest(key)),
        )
        if rows:
            if rows[0][0] != signature:
                raise ApiProblem(
                    409, "CONFLICT", "A chave já foi usada com outro conteúdo."
                )
            return rows[0][1]


async def save_key(conn, scope, key, signature, object_id):
    if key:
        await conn.execute(
            "INSERT INTO idempotency VALUES (?,?,?,?)",
            (scope, digest(key), signature, object_id),
        )
