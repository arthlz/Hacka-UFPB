"""Regras que existem nos dois lados: o backend e o frontend precisam dar a mesma resposta."""

from app.agents.room_reader import seat_grid
from app.db.seed import load_fixture


def test_seat_grid_matches_the_table_the_frontend_tests_use():
    # frontend/src/lib/__tests__/room.test.ts confere `seatGrid` contra a mesma tabela.
    table = load_fixture("seat_grid.json")
    assert list(table) == [str(count) for count in range(1, 61)]
    for count, expected in table.items():
        assert list(seat_grid(int(count))) == expected, count
