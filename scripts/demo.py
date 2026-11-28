"""Percorre a mesma API pública que atende a interface. Usa exclusivamente as fixtures sintéticas."""

import json
import os
import tempfile
from pathlib import Path

import httpx
from make_fixtures import FIXTURES, generate


def read_plan(client, job):
    with client.stream("GET", job["events_url"]) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("data: "):
                event = json.loads(line[6:])
                print(
                    f"{event['progress_pct']:3}% {event['status']}  {event['message']}",
                    flush=True,
                )
    response = client.get(job["result_url"])
    response.raise_for_status()
    result = response.json()
    if result["status"] != "COMPLETED":
        raise SystemExit("Simulação interrompida.")
    plan = result["judge_output"]
    for row in plan["page_by_page_plan"]:
        print(f"  Página {row['page_index']} · {row['adapted_plan_for_page']}")
    meter = result["telemetry"]
    print(
        f"{plan['plan_total_minutes']} min de aula · {meter['total_latency_ms']:.1f} ms · US$ {meter['estimated_cost_usd']:.2f} ({meter['provider']})"
    )
    return result


def targeted(result, pseudonym):
    """Primeira microadaptação do plano dirigida a um estudante, com a página dela."""
    return next(
        (page["page_index"], adaptation)
        for page in result["judge_output"]["page_by_page_plan"]
        for adaptation in page["micro_adaptations"]
        if pseudonym in adaptation["target_pseudonyms"]
    )


def materials(client, post, result):
    """Uma atividade, a folha da turma e a versão de um estudante, até a cópia impressa."""
    sid = result["id"]
    page, adaptation = targeted(result, "[ALUNO_C]")
    activity = post(
        f"simulations/{sid}/activities",
        json={
            "title": "Resolução individual",
            "page_index": page,
            "grouping": "individual",
            "adaptation_ids": [adaptation["id"]],
        },
    )
    statement = {
        "statement": "Resolva x/2 + 3 = 7.",
        "instructions": ["Mostre cada passo."],
    }
    base = post(
        f"activities/{activity['id']}/sheets",
        json={
            "kind": "BASE",
            "title": "Folha da turma",
            "content": statement,
            "origin": {"material_id": result["lesson"]["id"], "page_index": page},
        },
    )
    version = post(
        f"activities/{activity['id']}/sheets",
        json={
            "kind": "ADAPTED",
            "title": "Folha com exemplo guiado",
            "base_sheet_id": base["id"],
            "recipients": ["stu_defasagem"],
            "applied_supports": [adaptation["action_title"]],
            "content": statement | {"supports": ["Exemplo: x/2 = 4, então x = 8."]},
            "teacher_view": {
                "rationale": "Retoma a fração antes de isolar a incógnita."
            },
        },
    )
    approved = post(f"sheets/{version['id']}/approve")
    copy = client.get(f"/api/sheets/{version['id']}/student-copy")
    copy.raise_for_status()
    print(
        f"\nMateriais · página {page}: {base['title']} e {version['title']} "
        f"para {', '.join(approved['recipient_pseudonyms'])}"
    )
    print(
        f"  Cópia do estudante ({approved['status']}): {sorted(copy.json()['content'])}"
    )
    return adaptation


def after_class(client, post, result, adaptation):
    """O professor conta como foi a aula e decide o que entra no PEI."""
    sid = result["id"]
    told = (
        "A aula coube no tempo. O aluno C terminou a página 4 com o exemplo no quadro."
    )
    preview = post(f"simulations/{sid}/post-lesson/preview", data={"account": told})
    record = post(
        f"simulations/{sid}/post-lesson",
        json={
            "account": preview["privacy"]["sanitized_text"],
            "reviewed": True,
            "actual_duration_minutes": 50,
            "adaptations": [
                {"adaptation_id": adaptation["id"], "applied": True, "worked": "YES"}
            ],
            "participation": [
                {
                    "student_id": "stu_defasagem",
                    "completed_activity": "YES",
                    "needed_support": True,
                }
            ],
        },
    )["record"]
    print("\nDepois da aula · sugestões para o PEI")
    for suggestion in record["pei_suggestions"]:
        print(f"  {suggestion['pseudonym']} · {suggestion['text']}")
    chosen = record["pei_suggestions"][0]
    post(f"pei-suggestions/{chosen['id']}/decision", json={"decision": "APPROVED"})
    updates = client.get(f"/api/students/{chosen['student_id']}/pei-updates")
    updates.raise_for_status()
    print(
        f"  PEI aprovado de {chosen['pseudonym']}: {updates.json()['total']} atualização"
    )


def main():
    base_url = os.getenv("API_URL", "http://127.0.0.1:8000")
    with (
        tempfile.TemporaryDirectory() as directory,
        httpx.Client(base_url=base_url, timeout=95, trust_env=False) as client,
    ):

        def post(path, **kwargs):
            response = client.post("/api/" + path, **kwargs)
            response.raise_for_status()
            return response.json()

        folder = Path(directory)
        generate(folder)
        lesson = post(
            "lessons/upload",
            files={
                "file": (
                    "aula.pdf",
                    (folder / "aula_matematica_6slides.pdf").read_bytes(),
                )
            },
        )
        demo = json.loads((FIXTURES / "presets.json").read_text())["demo_live_input"]
        fields = {"teacher_observations": demo["teacher_observations"]}
        files = {
            "exam_file": (
                "prova.pdf",
                (folder / "prova_corrigida_com_pii.pdf").read_bytes(),
            )
        }
        preview = post("students/preview-privacy", data=fields, files=files)
        print(preview["privacy"]["sanitized_text"])
        # Revisão automatizada limitada aos dados fictícios conhecidos desta demonstração.
        student = post(
            "students",
            data=fields
            | {
                "reviewed": "true",
                "cognitive_profile": demo["cognitive_profile"],
                "classroom_id": "cls_restrita",
                "sensory_triggers": json.dumps(demo["sensory_triggers"]),
            },
            files=files,
        )["student"]
        print(
            "Lacunas:",
            ", ".join(p["topic"] for p in student["gap_map"]["error_patterns"]),
        )
        run = post(
            "simulations/run",
            json={
                "lesson_id": lesson["lesson"]["id"],
                "classroom_id": "cls_restrita",
                "student_ids": [
                    "stu_tea",
                    "stu_dislexia",
                    "stu_defasagem",
                    student["id"],
                ],
                "reviewed": True,
            },
        )
        result = read_plan(client, run)
        after_class(client, post, result, materials(client, post, result))
        print("\nSala equipada · reavaliação completa com os perfis compartilhados")
        read_plan(
            client,
            post(
                "simulations/switch-context",
                json={
                    "base_simulation_id": run["simulation_id"],
                    "target_classroom_id": "cls_completa",
                },
            ),
        )


if __name__ == "__main__":
    main()
