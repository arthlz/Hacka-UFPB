"""Persistência da ampliação (Spec 10): mapa da sala, materiais, atividades e folhas.

As funções recebem uma conexão aberta; a transação pertence a quem chama.
As regras de integridade ficam aqui para a API e o motor de IA gravarem do mesmo jeito.
"""

import json

from app.common import ApiProblem, digest, new_id, now
from app.db.database import get_body
from app.privacy_gate.anonymizer import ensure_safe
from app.schemas.planning import (
    Activity,
    ClassroomLayout,
    MaterialLocator,
    MaterialUse,
    RoomMap,
    SheetOrigin,
    SheetTeacherView,
    SheetVersion,
    StudentSheetCopy,
)

MAX_CONTENT_BYTES = 64 * 1024
EDITABLE = {
    "title",
    "content",
    "recipients",
    "origin",
    "applied_supports",
    "teacher_view",
    "anonymization_audit_id",
}
VISIBLE_SHEET = (
    "SELECT s.body FROM sheets s JOIN activities a ON a.id=s.activity_id"
    " JOIN simulations x ON x.id=s.simulation_id"
    " WHERE s.deleted_at IS NULL AND a.deleted_at IS NULL AND x.deleted_at IS NULL"
)


def invalid(message):
    return ApiProblem(422, "VALIDATION_ERROR", message)


def conflict(message):
    return ApiProblem(409, "CONFLICT", message)


def missing(code="NOT_FOUND"):
    return ApiProblem(404, code, "Registro não encontrado.")


def stored(model):
    """JSON pronto para gravar. Nada com sentinela de PII chega ao disco."""
    body = model.model_dump_json()
    ensure_safe(body)
    return body


# Mapa habitual da sala


async def eligible_students(conn, classroom_id):
    """Perfis ativos que podem ocupar a sala: os dela e os compartilhados."""
    rows = await conn.execute_fetchall(
        "SELECT id FROM students WHERE deleted_at IS NULL AND"
        " (json_extract(body,'$.classroom_id') IS NULL OR json_extract(body,'$.classroom_id')=?)",
        (classroom_id,),
    )
    return {row[0] for row in rows}


async def check_room_map(conn, classroom_id, room_map):
    allowed = await eligible_students(conn, classroom_id)
    if any(p.student_id not in allowed for p in room_map.placements):
        raise invalid("O mapa posiciona um perfil que não pertence a esta sala.")


async def get_layout(conn, classroom_id):
    rows = await conn.execute_fetchall(
        "SELECT body FROM classroom_layouts WHERE classroom_id=?", (classroom_id,)
    )
    if not rows:
        return ClassroomLayout(classroom_id=classroom_id, room_map=RoomMap())
    layout = ClassroomLayout.model_validate_json(rows[0][0])
    # Um perfil removido sai do mapa sem exigir nova gravação.
    allowed = await eligible_students(conn, classroom_id)
    layout.room_map.placements = [
        p for p in layout.room_map.placements if p.student_id in allowed
    ]
    return layout


async def save_layout(conn, classroom_id, room_map, *, anonymization_audit_id=None):
    await check_room_map(conn, classroom_id, room_map)
    layout = ClassroomLayout(
        classroom_id=classroom_id,
        room_map=room_map,
        anonymization_audit_id=anonymization_audit_id,
        updated_at=now(),
    )
    await conn.execute(
        "INSERT INTO classroom_layouts(classroom_id,body) VALUES(?,?)"
        " ON CONFLICT(classroom_id) DO UPDATE SET body=excluded.body",
        (classroom_id, stored(layout)),
    )
    return layout


# Materiais usados por uma execução


def lesson_hash(lesson):
    return digest("".join(page["content_hash"] for page in lesson["pages"]))


def derive_materials(lesson, students):
    """Documento da aula e provas que sustentam as lacunas dos perfis escolhidos."""
    materials = [
        MaterialUse(
            material_id=lesson["id"],
            kind="LESSON",
            role="LESSON",
            origin="UPLOAD" if lesson.get("anonymization_audit_id") else "PRESET",
            title=lesson["filename"],
            content_hash=lesson_hash(lesson),
        )
    ]
    exams = {}
    for student in students:
        gap_map = student["gap_map"]
        exam_id = gap_map.get("source_exam_id")
        if not exam_id:
            continue
        exam = exams.setdefault(
            exam_id,
            MaterialUse(
                material_id=exam_id,
                kind="EXAM",
                role="EVIDENCE",
                origin="STUDENT_RECORD",
            ),
        )
        exam.locators += [
            MaterialLocator(
                student_id=student["id"],
                page_index=evidence.get("page_index"),
                question_id=evidence.get("question_id"),
                excerpt=evidence["excerpt"],
            )
            for pattern in gap_map["error_patterns"]
            for evidence in pattern["evidence"]
            if evidence["source"] == "exam"
        ]
    return materials + list(exams.values())


def materials_of(simulation):
    """Materiais gravados no aceite. Execuções antigas são lidas das cópias já guardadas."""
    saved = simulation.get("materials")
    if saved is None:
        return derive_materials(simulation["lesson"], simulation["students"])
    return [MaterialUse.model_validate(item) for item in saved]


async def reference_material(conn, material_id, note=None):
    """Referência associada à aula: outro documento ou uma folha já aprovada."""
    if material_id.startswith("sht_"):
        sheet = await get_sheet(conn, material_id)
        if sheet.status != "APPROVED":
            raise conflict("Aprove a folha antes de usá-la em outra aula.")
        return MaterialUse(
            material_id=sheet.id,
            kind="SHEET",
            role="REFERENCE",
            origin="GENERATED",
            title=sheet.title,
            content_hash=digest(json.dumps(sheet.content, sort_keys=True)),
            note=note,
            snapshot={"title": sheet.title, "content": sheet.content},
        )
    lesson = await get_body(conn, "lessons", material_id)
    if lesson is None:
        raise missing()
    return MaterialUse(
        material_id=lesson["id"],
        kind="LESSON",
        role="REFERENCE",
        origin="UPLOAD" if lesson.get("anonymization_audit_id") else "PRESET",
        title=lesson["filename"],
        content_hash=lesson_hash(lesson),
        note=note,
        snapshot=lesson,
    )


# Atividades


async def get_simulation(conn, simulation_id):
    body = await get_body(conn, "simulations", simulation_id)
    if body is None:
        raise missing("SIMULATION_NOT_FOUND")
    return body


def plan_adaptations(simulation):
    plan = simulation.get("judge_output") or {}
    return {
        adaptation["id"]: page["page_index"]
        for page in plan.get("page_by_page_plan", [])
        for adaptation in page["micro_adaptations"]
    }


async def create_activity(
    conn,
    simulation,
    *,
    title,
    page_index=None,
    description=None,
    grouping=None,
    adaptation_ids=(),
    anonymization_audit_id=None,
):
    pages = {page["page_index"] for page in simulation["lesson"]["pages"]}
    if page_index is not None and page_index not in pages:
        raise invalid("A página não existe no documento desta execução.")
    known = plan_adaptations(simulation)
    if any(
        known.get(item) is None or page_index not in (None, known[item])
        for item in adaptation_ids
    ):
        raise invalid("A adaptação não pertence ao plano desta página.")
    rows = await conn.execute_fetchall(
        "SELECT coalesce(max(position),0)+1 FROM activities"
        " WHERE simulation_id=? AND coalesce(page_index,0)=?",
        (simulation["id"], page_index or 0),
    )
    activity = Activity(
        id=new_id("act"),
        simulation_id=simulation["id"],
        page_index=page_index,
        position=rows[0][0],
        title=title,
        description=description,
        grouping=grouping,
        adaptation_ids=list(adaptation_ids),
        anonymization_audit_id=anonymization_audit_id,
        created_at=now(),
    )
    await conn.execute(
        "INSERT INTO activities(id,simulation_id,page_index,position,body) VALUES(?,?,?,?,?)",
        (
            activity.id,
            activity.simulation_id,
            page_index,
            activity.position,
            stored(activity),
        ),
    )
    return activity


async def get_activity(conn, activity_id):
    rows = await conn.execute_fetchall(
        "SELECT a.body FROM activities a JOIN simulations x ON x.id=a.simulation_id"
        " WHERE a.id=? AND a.deleted_at IS NULL AND x.deleted_at IS NULL",
        (activity_id,),
    )
    if not rows:
        raise missing()
    return Activity.model_validate_json(rows[0][0])


async def list_activities(conn, simulation_id):
    rows = await conn.execute_fetchall(
        "SELECT body FROM activities WHERE simulation_id=? AND deleted_at IS NULL"
        " ORDER BY coalesce(page_index,0), position",
        (simulation_id,),
    )
    return [Activity.model_validate_json(row[0]) for row in rows]


async def delete_activity(conn, activity_id):
    """Retira a atividade e suas folhas da consulta. A posição não é reaproveitada."""
    await conn.execute(
        "UPDATE activities SET deleted_at=? WHERE id=?", (now(), activity_id)
    )


# Folhas


def checked_sheet(simulation, sheet):
    """Regras que valem na criação e em cada edição do rascunho."""
    if not sheet.content:
        raise invalid("A folha precisa de conteúdo.")
    if len(json.dumps(sheet.content, ensure_ascii=False).encode()) > MAX_CONTENT_BYTES:
        raise ApiProblem(413, "PAYLOAD_TOO_LARGE", "Reduza o conteúdo da folha.")
    pseudonyms = {s["id"]: s["pseudonym"] for s in simulation["students"]}
    if len(set(sheet.recipients)) != len(sheet.recipients) or any(
        r not in pseudonyms for r in sheet.recipients
    ):
        raise invalid("Os destinatários precisam ser perfis desta execução.")
    if (sheet.kind == "ADAPTED") != bool(sheet.recipients):
        raise invalid(
            "A folha-base vai para a turma. A versão personalizada pede destinatários."
        )
    origin = sheet.origin
    if origin and origin.material_id:
        if origin.material_id not in {m.material_id for m in materials_of(simulation)}:
            raise invalid("O material de origem não faz parte desta execução.")
        pages = {page["page_index"] for page in simulation["lesson"]["pages"]}
        if (
            origin.material_id == simulation["lesson"]["id"]
            and origin.page_index is not None
            and origin.page_index not in pages
        ):
            raise invalid("A página de origem não existe no documento desta execução.")
    sheet.recipient_pseudonyms = [pseudonyms[r] for r in sheet.recipients]
    return sheet


async def create_sheet(
    conn,
    simulation,
    activity,
    *,
    kind,
    title,
    content,
    recipients=(),
    base_sheet_id=None,
    derived_from=None,
    origin=None,
    applied_supports=(),
    teacher_view=None,
    anonymization_audit_id=None,
):
    if (kind == "ADAPTED") != bool(base_sheet_id):
        raise invalid("A versão personalizada parte de uma folha-base da atividade.")
    for linked, same_kind in ((base_sheet_id, "BASE"), (derived_from, kind)):
        if not linked:
            continue
        other = await get_sheet(conn, linked)
        if other.activity_id != activity.id or other.kind != same_kind:
            raise invalid("A folha vinculada pertence a outra atividade ou tipo.")
    created = now()
    sheet = checked_sheet(
        simulation,
        SheetVersion(
            id=new_id("sht"),
            simulation_id=simulation["id"],
            activity_id=activity.id,
            kind=kind,
            base_sheet_id=base_sheet_id,
            derived_from=derived_from,
            title=title,
            recipients=list(recipients),
            origin=SheetOrigin.model_validate(origin) if origin else None,
            applied_supports=list(applied_supports),
            content=content,
            teacher_view=SheetTeacherView.model_validate(teacher_view or {}),
            anonymization_audit_id=anonymization_audit_id,
            created_at=created,
            updated_at=created,
        ),
    )
    await conn.execute(
        "INSERT INTO sheets(id,simulation_id,activity_id,base_sheet_id,kind,status,body)"
        " VALUES(?,?,?,?,?,?,?)",
        (
            sheet.id,
            sheet.simulation_id,
            sheet.activity_id,
            base_sheet_id,
            kind,
            sheet.status,
            stored(sheet),
        ),
    )
    return sheet


async def get_sheet(conn, sheet_id):
    rows = await conn.execute_fetchall(VISIBLE_SHEET + " AND s.id=?", (sheet_id,))
    if not rows:
        raise missing()
    return SheetVersion.model_validate_json(rows[0][0])


async def list_sheets(conn, *, simulation_id=None, activity_id=None, status=None):
    filters = {
        "s.simulation_id": simulation_id,
        "s.activity_id": activity_id,
        "s.status": status,
    }
    used = {column: value for column, value in filters.items() if value is not None}
    where = "".join(f" AND {column}=?" for column in used)
    rows = await conn.execute_fetchall(
        VISIBLE_SHEET + where + " ORDER BY s.rowid", tuple(used.values())
    )
    return [SheetVersion.model_validate_json(row[0]) for row in rows]


async def update_sheet(conn, simulation, sheet, changes):
    """Edita o rascunho. Tipo, folha-base e versão anterior não mudam."""
    if sheet.status == "APPROVED":
        raise conflict("A versão aprovada não muda. Crie outra versão a partir dela.")
    if set(changes) - EDITABLE:
        raise invalid(
            "Só o conteúdo, os destinatários e a visão docente são editáveis."
        )
    data = sheet.model_dump() | changes | {"updated_at": now()}
    sheet = checked_sheet(simulation, SheetVersion.model_validate(data))
    await conn.execute("UPDATE sheets SET body=? WHERE id=?", (stored(sheet), sheet.id))
    return sheet


async def approve_sheet(conn, sheet):
    """Decisão pedagógica do professor sobre esta versão. Repetir não muda nada."""
    if sheet.status == "APPROVED":
        return sheet
    sheet.status, sheet.approved_at = "APPROVED", now()
    sheet.updated_at = sheet.approved_at
    await conn.execute(
        "UPDATE sheets SET status='APPROVED', body=? WHERE id=?",
        (stored(sheet), sheet.id),
    )
    return sheet


async def delete_sheet(conn, sheet):
    if sheet.kind == "BASE":
        dependents = await conn.execute_fetchall(
            "SELECT 1 FROM sheets WHERE base_sheet_id=? AND deleted_at IS NULL LIMIT 1",
            (sheet.id,),
        )
        if dependents:
            raise conflict("Remova antes as versões personalizadas desta folha.")
    await conn.execute("UPDATE sheets SET deleted_at=? WHERE id=?", (now(), sheet.id))


def student_copy(sheet):
    """O estudante recebe o conteúdo da atividade. A visão docente fica de fora."""
    if sheet.status != "APPROVED":
        raise conflict("Aprove a versão antes de entregar a cópia ao estudante.")
    return StudentSheetCopy(
        sheet_id=sheet.id,
        title=sheet.title,
        content=sheet.content,
        approved_at=sheet.approved_at,
    )
