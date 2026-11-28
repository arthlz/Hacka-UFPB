import hashlib
import sqlite3

ACCOUNT = {
    "name": "Ana Teste",
    "email": "ana.teste@example.org",
    "password": "senha-segura-123",
    "role": "regente",
    "school": "Escola Municipal do Bairro",
    "network": "municipal",
    "stages": ["finais"],
    "subjects": "Matemática",
}


def register(client, **overrides):
    response = client.post("/api/auth/register", json=ACCOUNT | overrides)
    return response


def token_of(client, **overrides):
    response = register(client, **overrides)
    assert response.status_code == 201, response.text
    return response.json()["token"]


def test_register_login_and_me(client):
    created = register(client)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["schema_version"] == "1.0"
    assert body["token"]
    assert body["profile"]["email"] == ACCOUNT["email"]
    assert body["profile"]["name"] == ACCOUNT["name"]
    assert body["profile"]["school"] == ACCOUNT["school"]

    me = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {body['token']}"}
    )
    assert me.status_code == 200
    assert me.json()["role"] == "regente"

    login = client.post(
        "/api/auth/login",
        json={"email": ACCOUNT["email"].upper(), "password": ACCOUNT["password"]},
    )
    assert login.status_code == 200, login.text
    assert login.json()["token"] != body["token"]
    assert login.json()["profile"]["email"] == ACCOUNT["email"]


def test_duplicate_email_is_case_insensitive(client):
    assert register(client).status_code == 201
    repeated = register(client, email=ACCOUNT["email"].upper())
    assert repeated.status_code == 409
    assert repeated.json()["code"] == "EMAIL_IN_USE"


def test_wrong_password_and_unknown_email_share_the_message(client):
    assert register(client).status_code == 201
    wrong = client.post(
        "/api/auth/login",
        json={"email": ACCOUNT["email"], "password": "senha-errada"},
    )
    unknown = client.post(
        "/api/auth/login",
        json={"email": "ninguem@example.org", "password": ACCOUNT["password"]},
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["code"] == unknown.json()["code"] == "INVALID_CREDENTIALS"
    assert wrong.json()["message"] == unknown.json()["message"]


def test_password_is_not_stored_in_plain_text(app, client):
    assert register(client).status_code == 201
    assert register(
        client,
        name="Bruno Teste",
        email="bruno.teste@example.org",
    ).status_code == 201
    with sqlite3.connect(app.state.db.path) as conn:
        rows = conn.execute(
            "SELECT password_hash, body FROM users ORDER BY rowid"
        ).fetchall()
    assert len(rows) == 2
    assert all(ACCOUNT["password"] not in row[0] for row in rows)
    assert all(ACCOUNT["password"] not in row[1] for row in rows)
    assert all(row[0].startswith("pbkdf2_sha256$") for row in rows)
    # Mesma senha, sais diferentes: um vazamento não revela contas iguais.
    assert rows[0][0] != rows[1][0]


def test_session_stores_only_the_token_hash(app, client):
    token = token_of(client)
    with sqlite3.connect(app.state.db.path) as conn:
        rows = conn.execute("SELECT token_hash FROM auth_sessions").fetchall()
    assert len(rows) == 1
    assert rows[0][0] != token
    assert rows[0][0] == hashlib.sha256(token.encode()).hexdigest()


def test_expired_session_is_rejected(app, client):
    token = token_of(client)
    with sqlite3.connect(app.state.db.path) as conn:
        conn.execute(
            "UPDATE auth_sessions SET expires_at = ?",
            ("2000-01-01T00:00:00Z",),
        )
        conn.commit()
    response = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_logout_revokes_the_token(client):
    token = token_of(client)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_update_profile(client):
    token = token_of(client)
    headers = {"Authorization": f"Bearer {token}"}
    updated = client.put(
        "/api/auth/me",
        headers=headers,
        json={"name": "Ana Beatriz Teste", "school": "Outra escola"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Ana Beatriz Teste"
    assert updated.json()["school"] == "Outra escola"
    assert updated.json()["email"] == ACCOUNT["email"]
    assert client.get("/api/auth/me", headers=headers).json()["name"] == (
        "Ana Beatriz Teste"
    )


def test_weak_password_and_invalid_email(client):
    weak = register(client, password="1234567")
    assert weak.status_code == 422
    assert weak.json()["code"] == "WEAK_PASSWORD"
    invalid = register(client, email="sem-arroba")
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "INVALID_EMAIL"


def test_delete_account(client):
    token = token_of(client)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.delete("/api/auth/me", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    login = client.post(
        "/api/auth/login",
        json={"email": ACCOUNT["email"], "password": ACCOUNT["password"]},
    )
    assert login.status_code == 401


def test_demo_endpoints_stay_open(client):
    assert client.get("/api/classrooms").status_code == 200
    assert client.get("/health").status_code == 200
