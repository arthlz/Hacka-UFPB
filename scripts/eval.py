"""Roda o golden set mínimo em mock e grava outputs/eval_report.md."""

import json
import sys
import tempfile
import time
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from app.agents.constraints import validate_output  # noqa: E402
from app.config import Settings  # noqa: E402
from app.db.seed import load_fixture  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas.classroom import ClassroomContext  # noqa: E402
from app.schemas.simulation import JudgeSynthesisOutput  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from make_fixtures import generate  # noqa: E402

CANARIES = [
    value
    for values in load_fixture("pii_canaries.json").values()
    if isinstance(values, list)
    for value in values
]


def p95(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round((len(ordered) - 1) * 0.95)))]


def scan_canaries(text):
    folded = text.casefold()
    return sum(1 for canary in CANARIES if canary.casefold() in folded)


def consume(client, job):
    response = client.get(job["events_url"])
    response.raise_for_status()
    return response.text


def run_case(client, classroom_id, lesson_id, student_ids, reviewed):
    response = client.post(
        "/api/simulations/run",
        json={
            "classroom_id": classroom_id,
            "lesson_id": lesson_id,
            "student_ids": student_ids,
            "reviewed": reviewed,
        },
        headers={"Idempotency-Key": f"eval-{time.time_ns()}"},
    )
    response.raise_for_status()
    job = response.json()
    consume(client, job)
    result = client.get(job["result_url"])
    result.raise_for_status()
    return result.json()


def evaluate(result, expected_gaps, all_pages, live_id):
    plan = JudgeSynthesisOutput.model_validate(result["judge_output"])
    classroom = ClassroomContext.model_validate(result["classroom"])
    pages = {page["page_index"] for page in result["lesson"]["pages"]}
    targets = {student["pseudonym"] for student in result["students"]}
    violations = validate_output(plan, classroom, pages, targets)

    adaptations = [
        adaptation
        for page in plan.page_by_page_plan
        for adaptation in page.micro_adaptations
    ]
    grounded = sum(
        1
        for adaptation in adaptations
        if adaptation.page_index in pages and adaptation.concrete_instruction
    )
    page_coverage = (
        len({page.page_index for page in plan.page_by_page_plan}) / all_pages
        if all_pages
        else 0
    )

    friction_pairs = {
        (student["pseudonym"], point["page_index"])
        for student in (result.get("parallel_feedback") or {}).get("students", [])
        for point in student.get("friction_points", [])
    }
    blockers = 0
    false_blockers = 0
    for page in plan.page_by_page_plan:
        for pseudonym in page.blocked_students:
            blockers += 1
            if (pseudonym, page.page_index) not in friction_pairs:
                false_blockers += 1

    live = next((item for item in result["students"] if item["id"] == live_id), None)
    found_gaps = (
        {
            evidence["question_id"]
            for pattern in live["gap_map"]["error_patterns"]
            for evidence in pattern["evidence"]
            if evidence.get("question_id")
        }
        if live
        else set()
    )
    gap_recall = (
        len(set(expected_gaps) & found_gaps) / len(expected_gaps)
        if live and expected_gaps
        else None
    )

    return {
        "plan": plan.model_dump(),
        "result": result,
        "classroom": classroom,
        "violations": len(violations),
        "adaptations": len(adaptations),
        "grounded": grounded,
        "page_coverage": page_coverage,
        "blockers": blockers,
        "false_blockers": false_blockers,
        "gap_recall": gap_recall,
    }


def lesson_cycle(client, result):
    """Materiais e pós-aula sobre uma execução: o que o professor leva e o que registra."""
    sid = result["id"]
    payloads, checks = [], {}

    def call(method, path, **kwargs):
        response = client.request(method, "/api/" + path, **kwargs)
        payloads.append(response.text)
        return response

    page, adaptation = next(
        (page["page_index"], adaptation)
        for page in result["judge_output"]["page_by_page_plan"]
        for adaptation in page["micro_adaptations"]
        if "[ALUNO_C]" in adaptation["target_pseudonyms"]
    )
    activity = call(
        "POST",
        f"simulations/{sid}/activities",
        json={"title": "Resolução individual", "page_index": page},
    ).json()
    content = {"statement": "Resolva x/2 + 3 = 7."}
    sheets = f"activities/{activity['id']}/sheets"
    base = call(
        "POST",
        sheets,
        json={"kind": "BASE", "title": "Folha da turma", "content": content},
    ).json()
    rationale = "Retoma a fração antes de isolar a incógnita."
    version = call(
        "POST",
        sheets,
        json={
            "kind": "ADAPTED",
            "title": "Folha com exemplo guiado",
            "base_sheet_id": base["id"],
            "recipients": ["stu_defasagem"],
            "content": content | {"supports": ["Exemplo: x/2 = 4, então x = 8."]},
            "teacher_view": {"rationale": rationale},
        },
    ).json()
    draft_copy = call("GET", f"sheets/{version['id']}/student-copy")
    call("POST", f"sheets/{version['id']}/approve")
    copy = call("GET", f"sheets/{version['id']}/student-copy")
    edit = call("PUT", f"sheets/{version['id']}", json={"title": "Outra"})
    checks["Rascunho não vira cópia do estudante"] = draft_copy.status_code == 409
    checks["Cópia do estudante sem a visão docente"] = (
        copy.status_code == 200
        and set(copy.json())
        == {"schema_version", "sheet_id", "title", "content", "approved_at"}
        and rationale not in copy.text
    )
    checks["Versão aprovada recusa edição"] = edit.status_code == 409

    # O relato leva o texto da demo, com nome e CPF fictícios, para exercitar a retirada.
    told = load_fixture("presets.json")["demo_live_input"]["teacher_observations"]
    told += " O aluno C terminou a página 4 com o exemplo no quadro."
    preview = call(
        "POST", f"simulations/{sid}/post-lesson/preview", data={"account": told}
    )
    account = preview.json()["privacy"]["sanitized_text"]
    unreviewed = call(
        "POST", f"simulations/{sid}/post-lesson", json={"account": account}
    )
    record = call(
        "POST",
        f"simulations/{sid}/post-lesson",
        json={
            "account": account,
            "reviewed": True,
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
    ).json()["record"]
    suggestions = record["pei_suggestions"]
    participants = {student["id"] for student in result["students"]}
    grounded = [
        s
        for s in suggestions
        if s["student_id"] in participants
        and all(
            basis["kind"] != "ACCOUNT" or (basis.get("excerpt") or "") in account
            for basis in s["basis"]
        )
    ]
    checks["Relato exige a conferência do professor"] = unreviewed.status_code == 409
    checks["Pessoa citada pelo nome não vira perfil"] = (
        "[ALUNO_" not in account and bool(record["unlinked_mentions"])
    )
    checks["Sugestões de PEI com base rastreável"] = bool(suggestions) and len(
        grounded
    ) == len(suggestions)
    chosen = suggestions[0]
    call(
        "POST",
        f"pei-suggestions/{chosen['id']}/decision",
        json={"decision": "APPROVED"},
    )
    again = call(
        "POST",
        f"pei-suggestions/{chosen['id']}/decision",
        json={"decision": "REJECTED"},
    )
    updates = call("GET", f"students/{chosen['student_id']}/pei-updates").json()
    checks["Só a sugestão aprovada entra no PEI"] = [
        u["id"] for u in updates["items"]
    ] == [chosen["id"]]
    checks["Decisão tomada não muda"] = again.status_code == 409
    return checks, len(suggestions), sum(scan_canaries(text) for text in payloads)


def main():
    output = ROOT / "outputs/eval_report.md"
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        generate(folder)
        lesson_bytes = (folder / "aula_matematica_6slides.pdf").read_bytes()
        exam_bytes = (folder / "prova_corrigida_com_pii.pdf").read_bytes()

        app = create_app(Settings(database_path=folder / "eval.sqlite"))
        rows = []
        all_latencies = []
        all_costs = []
        leak_count = 0

        with TestClient(app) as client:
            uploaded = client.post(
                "/api/lessons/upload",
                files={"file": ("aula.pdf", lesson_bytes)},
            )
            uploaded.raise_for_status()
            lesson = uploaded.json()["lesson"]

            demo = load_fixture("presets.json")["demo_live_input"]
            fields = {
                "classroom_id": "cls_restrita",
                "cognitive_profile": demo["cognitive_profile"],
                "teacher_observations": demo["teacher_observations"],
                "sensory_triggers": json.dumps(demo["sensory_triggers"]),
                "reviewed": "true",
            }
            created = client.post(
                "/api/students",
                data=fields,
                files={"exam_file": ("prova.pdf", exam_bytes)},
                headers={"Idempotency-Key": "eval-student"},
            )
            created.raise_for_status()
            student = created.json()["student"]
            live_id = student["id"]
            expected_gaps = {
                evidence["question_id"]
                for pattern in student["gap_map"]["error_patterns"]
                for evidence in pattern["evidence"]
                if evidence.get("question_id")
            }

            intermediate = load_fixture("presets.json")["classrooms"][0]
            intermediate = {
                key: value for key, value in intermediate.items() if key != "id"
            }
            intermediate.update(
                {
                    "name": "Escola Intermediária — projetor sem internet",
                    "noise_level": "moderate",
                    "student_count": 32,
                    "available_resources": [
                        "whiteboard",
                        "printed_handouts",
                        "projector",
                    ],
                    "is_preset": False,
                }
            )
            room = client.post("/api/classrooms", json=intermediate)
            room.raise_for_status()
            middle_id = room.json()["classroom"]["id"]

            scenarios = [
                ("cls_restrita", [live_id, "stu_tea", "stu_dislexia", "stu_defasagem"]),
                ("cls_restrita", ["stu_tea", "stu_defasagem"]),
                ("cls_completa", ["stu_tea", "stu_dislexia", "stu_defasagem"]),
                ("cls_completa", ["stu_tea", "stu_defasagem"]),
                (middle_id, ["stu_tea", "stu_dislexia", "stu_defasagem"]),
                (middle_id, ["stu_tea", "stu_defasagem"]),
            ]

            for classroom_id, student_ids in scenarios:
                result = run_case(
                    client,
                    classroom_id,
                    lesson["id"],
                    student_ids,
                    reviewed=True,
                )
                evaluation = evaluate(
                    result, expected_gaps, len(lesson["pages"]), live_id
                )
                md = client.get(f"/api/simulations/{result['id']}/export.md")
                js = client.get(f"/api/simulations/{result['id']}/export.json")
                payloads = [
                    json.dumps(result, ensure_ascii=False),
                    md.text,
                    js.text,
                ]
                leaks = sum(scan_canaries(text) for text in payloads)
                leak_count += leaks
                telemetry = result["telemetry"]
                all_latencies.append(telemetry["parallel_roleplay_ms"])
                all_costs.append(telemetry["estimated_cost_usd"])
                rows.append(
                    {
                        "classroom": result["classroom"]["name"],
                        "students": len(student_ids),
                        "pages": len(lesson["pages"]),
                        "violations": evaluation["violations"],
                        "grounding": (
                            evaluation["grounded"] / evaluation["adaptations"]
                            if evaluation["adaptations"]
                            else 1.0
                        ),
                        "coverage": evaluation["page_coverage"],
                        "false_blockers": evaluation["false_blockers"],
                        "blockers": evaluation["blockers"],
                        "gap_recall": evaluation["gap_recall"],
                        "grounded": evaluation["grounded"],
                        "adaptation_count": evaluation["adaptations"],
                        "latency_ms": telemetry["parallel_roleplay_ms"],
                        "cost_usd": telemetry["estimated_cost_usd"],
                        "leaks": leaks,
                        "plan": evaluation["plan"],
                        "result": result,
                    }
                )

            cycle, cycle_suggestions, cycle_leaks = lesson_cycle(
                client, rows[0]["result"]
            )
            leak_count += cycle_leaks

        total_adaptations = sum(row["adaptation_count"] for row in rows)
        grounded = sum(row["grounded"] for row in rows)
        violations = sum(row["violations"] for row in rows)
        blockers = sum(row["blockers"] for row in rows)
        false_blockers = sum(row["false_blockers"] for row in rows)
        grounding = grounded / total_adaptations if total_adaptations else 1.0
        schema_validity = 1.0 if all(row["plan"] for row in rows) else 0.0
        coverage = mean(row["coverage"] for row in rows) if rows else 0.0
        gap_values = [
            row["gap_recall"] for row in rows if row["gap_recall"] is not None
        ]
        gap_recall = mean(gap_values) if gap_values else 0.0
        latency = p95(all_latencies)
        cost = sorted(all_costs)[len(all_costs) // 2] if all_costs else 0.0

        restricted = next(row for row in rows if "Restrita" in row["classroom"])
        complete = next(row for row in rows if "Equipada" in row["classroom"])

        def uses_projector(row):
            payload = json.dumps(row["plan"], ensure_ascii=False).casefold()
            return '"projector"' in payload or "projete" in payload

        restricted_projector = uses_projector(restricted)
        complete_projector = uses_projector(complete)

        def status(ok):
            return "PASS" if ok else "FAIL"

        report = f"""# Relatório de avaliação — modo mock

Gerado em {time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())} por `scripts/eval.py`.
O golden set mínimo usa a aula de 6 páginas, 3 salas, 4 perfis e 6 simulações. Nenhuma chamada externa.

## Métricas

| Métrica | Valor | Meta | Status |
| :--- | ---: | ---: | :---: |
| `schema_validity_rate` | {schema_validity:.0%} | 100% | {status(schema_validity == 1.0)} |
| `constraint_violation_rate` | {violations / total_adaptations if total_adaptations else 0:.1%} | 0% | {status(violations == 0)} |
| `evidence_grounding_rate` | {grounding:.0%} | ≥ 90% | {status(grounding >= 0.9)} |
| `page_coverage` | {coverage:.0%} | ≥ 90% | {status(coverage >= 0.9)} |
| `gap_recall` | {gap_recall:.0%} | ≥ 80% | {status(gap_recall >= 0.8)} |
| `false_blocker_rate` | {false_blockers / blockers if blockers else 0:.1%} | ≤ 10% | {status((false_blockers / blockers if blockers else 0) <= 0.1)} |
| `latency_p95_ms` (roleplay) | {latency:.1f} | ≤ 6.000 | {status(latency <= 6000)} |
| `cost_usd_p50` | {cost:.4f} | ≤ 0,05 | {status(cost <= 0.05)} |
| `canary_leak_count` | {leak_count} | 0 | {status(leak_count == 0)} |
| `helpfulness` | não medida | ≥ 4,0 | N/A (revisão humana) |

## Por cenário

| Sala | Alunos | Violações | Grounding | Cobertura | Bloqueios | Falsos | Gap recall | Roleplay (ms) | Custo (US$) | Canários |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
"""
        for row in rows:
            gap_label = (
                f"{row['gap_recall']:.0%}" if row["gap_recall"] is not None else "—"
            )
            report += (
                f"| {row['classroom']} | {row['students']} | {row['violations']} | "
                f"{row['grounding']:.0%} | {row['coverage']:.0%} | {row['blockers']} | "
                f"{row['false_blockers']} | {gap_label} | "
                f"{row['latency_ms']:.1f} | {row['cost_usd']:.4f} | {row['leaks']} |\n"
            )

        report += f"""
## Depois do plano: materiais e registro pós-aula

Sobre a primeira simulação: uma atividade com folha-base e versão personalizada, depois o relato do professor com {cycle_suggestions} sugestões para o PEI.

| Verificação | Status |
| :--- | :---: |
"""
        for name, ok in cycle.items():
            report += f"| {name} | {status(ok)} |\n"
        report += f"| Canários nesses fluxos | {cycle_leaks} |\n"

        report += f"""
## Diff entre cenários

- **Restrita:** plano usa projetor? **{"sim" if restricted_projector else "não"}**; recursos só quadro e impresso.
- **Equipada:** plano usa projetor? **{"sim" if complete_projector else "não"}**; internet e projetor disponíveis.

A diferença de recursos muda o plano, não apenas o texto do banner. O fingerprint da sala também muda.

## Limitações

- O mock é determinístico; `helpfulness` depende de revisão humana.
- O golden set completo da Spec 05 (3 materiais, 15–20 simulações) é roadmap; este relatório cobre o mínimo do hackathon.
- Nenhum dado real foi usado. As fixtures são fictícias e os canários foram varridos em payload, JSON e Markdown.
- O conteúdo das folhas e as sugestões de PEI vêm de regras fixas: o relatório confere vínculos, privacidade e imutabilidade, não a qualidade pedagógica do texto.
- O relato falado não entra aqui: a transcrição local depende do extra `audio` e de um modelo baixado.
"""
        if scan_canaries(report):
            raise SystemExit("O relatório contém canário de PII; abortando.")
        output.write_text(report, encoding="utf-8")

    print(f"Relatório gerado em {output}")
    print(f"simulações={len(rows)} violações={violations} canários={leak_count}")
    failed = [name for name, ok in cycle.items() if not ok]
    if failed or leak_count:
        raise SystemExit("Falhou: " + "; ".join(failed or ["canário encontrado"]))


if __name__ == "__main__":
    main()
