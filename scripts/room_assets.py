"""Gera os sprites leves do mapa da sala em frontend/public/sala.

Os originais ficam em imagens/ (dois pisos passam de 7 MB e 70 MB) e não são
servidos. Rode com um Python que tenha Pillow: `python3 scripts/room_assets.py`.
"""

import unicodedata
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "imagens"
TARGET = ROOT / "frontend/public/sala"

# origem (sem acento) -> (destino, lado maior em px). O dobro do tamanho em tela.
SPRITES = {
    "cadeira.do.prof.vazia": ("cadeira-professor", 200),
    "cadeira.vermelha.aluno.neurodivergente": ("cadeira-acompanhado", 132),
    "caderia.azul.aluno.normal": ("cadeira-turma", 132),
    "janela": ("janela", 260),
    "mesa.do.prof": ("mesa-professor", 440),
    "porta": ("porta", 300),
    "prof.atvdnamao": ("professor-atividade", 330),
    "prof.empe": ("professor-em-pe", 330),
    "prof.pilotonamao": ("professor-piloto", 330),
    "prof.sentado": ("professor-sentado", 240),
    "quadro": ("quadro", 640),
} | {f"aluno{n}": (f"aluno-{n}", 140) for n in range(1, 16)}

# O chao.png repete um bloco com emendas visíveis. Usa-se um trecho sem emenda,
# repetido em 2x2 com as fileiras de baixo espelhadas para casar as tábuas.
FLOORS = {
    "chao": ("piso-madeira", (8, 8, 1048, 788), True),
    "piso": ("piso-ceramica", (0, 0, 1600, 1200), False),
}


def plain(name):
    text = unicodedata.normalize("NFD", name)
    return "".join(c for c in text if not unicodedata.combining(c))


def main():
    Image.MAX_IMAGE_PIXELS = None
    TARGET.mkdir(parents=True, exist_ok=True)
    files = {plain(p.stem): p for p in SOURCE.glob("*.png")}
    total = 0
    for stem, (name, size) in SPRITES.items():
        image = Image.open(files[stem]).convert("RGBA")
        image = image.crop(image.getbbox())
        image.thumbnail((size, size), Image.LANCZOS)
        image = image.quantize(96, method=Image.FASTOCTREE)
        path = TARGET / f"{name}.png"
        image.save(path, optimize=True)
        total += path.stat().st_size
    for stem, (name, box, mirrored) in FLOORS.items():
        if stem not in files:
            # Os dois pisos originais ficam fora do Git: sem eles, vale o que já foi gerado.
            print(f"sem imagens/{stem}.png: {name}.webp fica como está")
            continue
        image = Image.open(files[stem]).convert("RGB").crop(box)
        if mirrored:
            width, height = image.size
            sheet = Image.new("RGB", (width * 2, height * 2))
            for col, row in ((0, 0), (1, 0), (0, 1), (1, 1)):
                tile = image.transpose(Image.FLIP_TOP_BOTTOM) if row else image
                sheet.paste(tile, (col * width, row * height))
            image = sheet
        image = image.resize((1040, 780), Image.LANCZOS)
        path = TARGET / f"{name}.webp"
        image.save(path, quality=78, method=6)
        total += path.stat().st_size
    print(f"{total / 1024:.0f} KB gerados em {TARGET}")


if __name__ == "__main__":
    main()
