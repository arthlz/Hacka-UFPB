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
        read_plan(client, run)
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
