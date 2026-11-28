from time import time

from app.agents.practice import ITEMS, SUPPORT


async def purge_expired(conn):
    await conn.execute("DELETE FROM practice_links WHERE expires<=?", (int(time()),))


async def progress(conn, link):
    rows = await conn.execute_fetchall(
        "SELECT item,choice,correct FROM practice_attempts WHERE link_id=?",
        (link["id"],),
    )
    solved = {r["item"] for r in rows if r["correct"]}
    index = next((i for i in range(len(ITEMS)) if i not in solved), None)
    question = None
    if index is not None:
        item = ITEMS[index]
        question = {
            "index": index,
            "prompt": item.prompt,
            "options": item.options,
            "support": SUPPORT[link["support"]],
            "tried": [r["choice"] for r in rows if r["item"] == index],
        }
    return {
        "track": link["track"],
        "correct": len(solved),
        "errors": len(rows) - len(solved),
        "total": len(ITEMS),
        "xp": 10 * len(solved),
        "completed": index is None,
        "question": question,
    }
