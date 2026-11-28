import asyncio
import json
from datetime import datetime

from app.common import new_id, now
from app.observability.logging import log_event
from app.observability.metrics import metrics
from app.schemas.common import SimulationEvent

TERMINAL = {"COMPLETED", "FAILED", "CANCELLED"}


def elapsed_ms(created_at):
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        return (datetime.now(created.tzinfo) - created).total_seconds() * 1000
    except Exception:
        return None


async def append_event(conn, body, kind, progress, message, agent=None, payload=None):
    event = SimulationEvent(
        event_id=new_id("evt"),
        simulation_id=body["id"],
        type=kind,
        status=body["status"],
        progress_pct=progress,
        message=message,
        agent=agent,
        payload=payload or {},
        emitted_at=now(),
    )
    await conn.execute(
        "INSERT INTO simulation_events(id,simulation_id,body) VALUES(?,?,?)",
        (event.event_id, body["id"], event.model_dump_json()),
    )


class Jobs:
    def __init__(self, db):
        self.db = db
        self.running = {}
        self.changed = asyncio.Condition()

    async def update(
        self,
        sid,
        status,
        progress,
        message,
        *,
        kind="STATUS_CHANGED",
        agent=None,
        patch=None,
        payload=None,
    ):
        # Persistir resultado, estado e evento na mesma transação antes de acordar os leitores.
        async with self.changed:
            async with self.db.connection() as conn:
                await conn.execute("BEGIN IMMEDIATE")
                rows = await conn.execute_fetchall(
                    "SELECT status,body FROM simulations WHERE id=?", (sid,)
                )
                if not rows or rows[0][0] in TERMINAL:
                    return False
                body = json.loads(rows[0][1])
                body.update(patch or {}, status=status)
                if status in TERMINAL:
                    body["finished_at"] = now()
                await conn.execute(
                    "UPDATE simulations SET status=?,body=? WHERE id=?",
                    (status, json.dumps(body, ensure_ascii=False), sid),
                )
                await append_event(conn, body, kind, progress, message, agent, payload)
            self.changed.notify_all()
        if status in TERMINAL:
            metrics.inc("simulation_status_total", {"status": status})
            duration = elapsed_ms(body.get("created_at", ""))
            if duration is not None:
                metrics.observe("simulation_duration_ms", duration)
        log_event(
            "simulation.status_changed",
            simulation_id=sid,
            status=status,
            progress_pct=progress,
            agent=agent,
            error_code=(body.get("error") or {}).get("code"),
        )
        return True

    def start(self, sid, coroutine):
        task = asyncio.create_task(coroutine)
        self.running[sid] = task
        task.add_done_callback(lambda _: self.running.pop(sid, None))

    async def stop(self):
        tasks = list(self.running.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def recover(self):
        async with self.db.connection() as conn:
            rows = await conn.execute_fetchall(
                "SELECT id FROM simulations WHERE status NOT IN ('COMPLETED','FAILED','CANCELLED')"
            )
        for row in rows:
            await self.update(
                row[0],
                "FAILED",
                100,
                "Processo reiniciado. Execute a simulação novamente.",
                kind="FAILED",
                patch={"error": {"code": "INTERRUPTED", "retryable": True}},
            )

    async def stream(self, sid, cursor):
        metrics.gauge_delta("sse_active_connections", 1)
        try:
            while True:
                async with self.changed:
                    async with self.db.connection() as conn:
                        rows = await conn.execute_fetchall(
                            "SELECT seq,body FROM simulation_events WHERE simulation_id=? AND seq>? ORDER BY seq",
                            (sid, cursor),
                        )
                        state = await conn.execute_fetchall(
                            "SELECT status FROM simulations WHERE id=?", (sid,)
                        )
                    if not rows and state[0][0] not in TERMINAL:
                        try:
                            await asyncio.wait_for(self.changed.wait(), timeout=15)
                            continue
                        except TimeoutError:
                            pass
                for seq, body in rows:
                    event = json.loads(body)
                    cursor = seq
                    yield f"id: {event['event_id']}\nevent: {event['type']}\ndata: {body}\n\n"
                    if event["status"] in TERMINAL:
                        return
                if not rows:
                    if state[0][0] in TERMINAL:
                        return
                    yield ": ping\n\n"
        finally:
            metrics.gauge_delta("sse_active_connections", -1)
