"""Leitor mock das fotos da sala: regras sobre a grade de claridade e cor.

Mede o que uma grade de 16x12 células permite (luz, reflexo, janelas claras,
superfície de quadro, tom do piso). O que não aparece em foto fica como estava
e sai marcado como DECLARED, para o professor conferir.
"""

from math import ceil, sqrt

from app.schemas.room import GRID_COLS, GRID_ROWS, RoomFeatures, RoomFinding, RoomReading

# Numa foto tirada do fundo da sala, o quadro ocupa o centro da parede.
BOARD_COLS, BOARD_ROWS = range(5, 11), range(1, 8)
NOT_VISIBLE = {
    "door": "A porta não foi identificada: confira de que lado do quadro ela fica.",
    "teacher_desk": "A mesa do professor não foi identificada: confira.",
    "outlets": "Tomadas não aparecem com segurança em foto: confira.",
    "resources": "Projetor, internet, som e impressos não aparecem em foto: confira a lista.",
    "student_count": "A lotação vem do cadastro da turma: confira as fileiras e as carteiras.",
}


def seat_grid(count):
    """Fileiras e colunas que acomodam a turma numa sala mais larga que funda."""
    cols = min(8, max(2, ceil(sqrt(count * 4 / 3))))
    return min(8, ceil(count / cols)), cols


def grid(photo):
    cells = zip(photo["luma"], photo["saturation"], photo["hue"], strict=True)
    return [
        (index % GRID_COLS, index // GRID_COLS, luma, sat, hue)
        for index, (luma, sat, hue) in enumerate(cells)
    ]


def runs(columns):
    """Quantos grupos de colunas vizinhas há: cada grupo é uma janela provável."""
    ordered = sorted(columns)
    return sum(1 for i, c in enumerate(ordered) if i == 0 or c - ordered[i - 1] > 1)


def measure(photo):
    cells = grid(photo)
    blown = [(c, r) for c, r, luma, sat, _ in cells if luma >= 232 and sat <= 40]
    # Janelas ficam na parede, acima do piso.
    wall = [(c, r) for c, r in blown if r < GRID_ROWS - 3]
    sides = {
        "left": [c for c, _ in wall if c < BOARD_COLS.start],
        "right": [c for c, _ in wall if c >= BOARD_COLS.stop],
    }
    board_area = [
        (luma, sat, hue)
        for c, r, luma, sat, hue in cells
        if c in BOARD_COLS and r in BOARD_ROWS
    ]
    board_like = sum(
        (150 <= luma < 232 and sat <= 28) or (40 <= luma <= 120 and sat >= 25 and 90 <= hue <= 170)
        for luma, sat, hue in board_area
    )
    floor = [(sat, hue) for _, r, _, sat, hue in cells if r >= GRID_ROWS - 2]
    warm = sum(sat >= 35 and 15 <= hue <= 50 for sat, hue in floor)
    return {
        "luma": sum(luma for _, _, luma, _, _ in cells) / len(cells),
        "blown": len(blown) / len(cells),
        "sides": sides,
        "board": board_like / len(board_area) >= 0.2,
        "board_glare": sum(c in BOARD_COLS and r in BOARD_ROWS for c, r in blown) >= 3,
        "wood": warm / len(floor) >= 0.5,
    }


def read_room(payload):
    room, photos = payload["classroom"], [measure(p) for p in payload["photos"]]
    features = RoomFeatures.model_validate(payload["current"])
    findings = []

    def found(field, basis, confidence, note):
        findings.append(RoomFinding(field=field, basis=basis, confidence=confidence, note=note))

    light = sum(p["luma"] for p in photos) / len(photos)
    features.lighting = "dim" if light < 85 else "bright" if light > 170 else "even"
    label = {"dim": "pouca luz", "even": "luz equilibrada", "bright": "muita claridade"}
    found(
        "lighting", "PHOTO", 0.7,
        f"Claridade média das fotos em {round(light / 255 * 100)}%: {label[features.lighting]}.",
    )

    left = sum(len(p["sides"]["left"]) for p in photos)
    right = sum(len(p["sides"]["right"]) for p in photos)
    if max(left, right) >= 4:
        side = "left" if left >= right else "right"
        features.windows = side
        features.window_count = min(
            4, max(1, max(runs(set(p["sides"][side])) for p in photos))
        )
        found(
            "windows", "PHOTO", 0.45,
            f"Áreas muito claras na parede {'esquerda' if side == 'left' else 'direita'} "
            "indicam janelas desse lado. Confira o lado e a quantidade.",
        )
    else:
        found(
            "windows", "DECLARED", 0.3,
            "Nenhuma janela clara apareceu nas fotos: confira o lado e a quantidade.",
        )

    features.board = features.board or any(p["board"] for p in photos)
    resources = list(room["available_resources"])
    if any(p["board"] for p in photos):
        if "whiteboard" not in resources:
            resources.append("whiteboard")
        found(
            "board", "PHOTO", 0.4,
            "Uma superfície lisa e clara ocupa a parede do fundo: parece o quadro.",
        )
    else:
        found("board", "DECLARED", 0.3, "O quadro não foi identificado nas fotos: confira.")

    if features.board and any(p["board_glare"] for p in photos):
        features.glare = "board"
        found(
            "glare", "PHOTO", 0.5,
            "Há áreas estouradas de luz sobre o quadro: quem senta desse lado pode não enxergar.",
        )
    elif max(p["blown"] for p in photos) >= 0.15:
        features.glare = "windows"
        found(
            "glare", "PHOTO", 0.5,
            "A luz das janelas estoura boa parte da foto: há reflexo forte em parte da sala.",
        )
    else:
        features.glare = "none"
        found("glare", "PHOTO", 0.5, "Sem áreas estouradas de luz nas fotos.")

    wood = sum(p["wood"] for p in photos) * 2 >= len(photos)
    features.floor = "wood" if wood else "tile"
    found(
        "floor", "PHOTO", 0.4,
        "O tom do chão na parte de baixo das fotos parece "
        + ("madeira ou taco." if wood else "piso frio (cerâmica ou cimento)."),
    )

    noise = room["noise_level"]
    if not wood and features.windows != "none" and features.window_count >= 2 and noise == "low":
        noise = "moderate"
        found(
            "noise_level", "PHOTO", 0.3,
            "Piso frio e janelas amplas costumam aumentar o eco: sugeri barulho moderado.",
        )
    else:
        found(
            "noise_level", "DECLARED", 0.3,
            "Barulho não aparece em foto: mantive o que a turma já tinha.",
        )

    features.rows, features.cols = seat_grid(room["student_count"])
    for field, note in NOT_VISIBLE.items():
        found(field, "DECLARED", 0.3, note)

    return RoomReading(
        classroom_id=room["id"],
        photo_count=len(photos),
        features=features,
        noise_level=noise,
        student_count=room["student_count"],
        available_resources=resources,
        findings=findings,
    )
