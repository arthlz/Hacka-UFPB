"""Limita o corpo antes do parser multipart, mesmo quando chega sem Content-Length."""

from starlette.formparsers import MultiPartParser
from starlette.responses import JSONResponse

from app.common import new_id
from app.privacy_gate.pdf_extractor import MAX_BYTES
from app.schemas.common import ApiError

MAX_BODY = MAX_BYTES + 65536
# O parser não deve criar um arquivo temporário com o PDF bruto.
MultiPartParser.spool_max_size = MAX_BODY


class BodyLimit:
    def __init__(self, app, max_body=MAX_BODY, message="Reduza o arquivo para até 15 MB."):
        self.app = app
        self.max_body = max_body
        self.message = message

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(data) + len(chunk) > self.max_body:
                req_id = scope.get("state", {}).get("request_id") or new_id("req")
                body = ApiError(
                    code="PAYLOAD_TOO_LARGE",
                    message=self.message,
                    request_id=req_id,
                )
                return await JSONResponse(
                    body.model_dump(), 413, headers={"X-Request-ID": req_id}
                )(scope, receive, send)
            data.extend(chunk)
            if not message.get("more_body"):
                break
        sent = False

        async def buffered():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        return await self.app(scope, buffered, send)
