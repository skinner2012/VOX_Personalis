"""FastAPI app of the Dataset v2 recorder (S3-M1 T5): a thin HTTP layer over ``SessionStore``.

Why: the author records in a browser on the MacBook Pro, reaching this server on the Mac mini
through ``ssh -L``; the server binds 127.0.0.1 only (see ``commands.py``).

How: the page and its script are static files. Every other endpoint parses its input and calls
one ``SessionStore`` method; all rules (which take may be kept, what a resume refuses) live in
the store, and its ``SessionError`` is turned into the matching HTTP status here. One guard
middleware protects a server that changes files from other web pages in the author's browser:
a request carrying an ``Origin`` header must come from this very page (403 otherwise), and the
POST endpoints accept only their own content type (415), which a cross-site "simple" request
cannot send without a CORS preflight that this server never answers.

Endpoints:
  GET  /               the page
  GET  /static/...     its script and the AudioWorklet processor
  POST /session/start  JSON {track_settings, sample_rate} -> session id and next prompt;
                       on an open session it is a resume (409 if the settings differ)
  POST /take           ?prompt_id=&sample_rate=&elapsed_ms=, raw little-endian float32 body
                       (application/octet-stream) -> {take, check}
  POST /decision       JSON {prompt_id, take, decision} -> next prompt (409: keep on a fail,
                       skip on a pass or warn)
  POST /session/end    JSON {} ends the session, appends its sessions.csv row
"""

from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .session_store import Clock, SessionError, SessionStore, default_clock

STATIC_DIR = Path(__file__).parent / "static"

# 64 MiB is 5 minutes of 48 kHz float32; a take is at most 30 s before it fails its checks.
# The cap stops a runaway upload from filling memory; it is enforced while the body streams in.
MAX_BODY_BYTES = 64 * 1024 * 1024

# The content type each POST endpoint accepts.
_JSON = "application/json"
_REQUIRED_TYPE = {
    "/session/start": _JSON,
    "/decision": _JSON,
    "/session/end": _JSON,
    "/take": "application/octet-stream",
}
_LOCAL_HOSTS = {"localhost", "127.0.0.1"}


class _TooLargeError(SessionError):
    status = 413


class StartBody(BaseModel):
    track_settings: dict[str, Any]
    sample_rate: int


class DecisionBody(BaseModel):
    prompt_id: str
    take: int
    decision: Literal["keep", "rerecord", "skip"]


def _origin_allowed(origin: str, host: str) -> bool:
    """The page's own origin: http, a local name, and exactly the host:port it was loaded from.

    Comparing with the Host header (not a fixed port) keeps ``ssh -L 9000:localhost:8765``
    working, while another site's origin, or a rebinding host name, never matches.
    """
    parts = urlsplit(origin)
    return parts.scheme == "http" and parts.hostname in _LOCAL_HOSTS and parts.netloc == host


async def _read_body(request: Request) -> bytes:
    """Read the upload, stopping as soon as it passes the cap (not after reading it all)."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        raise _TooLargeError("body too large")
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > MAX_BODY_BYTES:
            raise _TooLargeError("body too large")
    return bytes(buf)


def create_app(
    sheet: Path,
    audio_root: Path,
    results_dir: Path,
    environment: str | None = None,
    threshold_overrides: dict[str, float] | None = None,
    clock: Clock = default_clock,
) -> FastAPI:
    """Build the app for one sheet; an open ``session.json`` of that sheet is resumed.

    Raises ``SessionError`` (before any server starts) when the sheet's session has ended, the
    sheet is unreadable, a prompt of the sheet is already kept elsewhere, or a given threshold or
    environment is invalid or differs from the stored one. The audio-root lock is the caller's
    (``commands.py``), so tests can build several apps over one root.
    """
    store = SessionStore.for_sheet(
        sheet, audio_root, results_dir, environment, threshold_overrides, clock
    )
    # No /docs, /redoc or /openapi.json: nothing but the recorder is served.
    app = FastAPI(title="VOX Personalis recorder", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store

    @app.exception_handler(SessionError)
    async def _session_error(_: Request, exc: SessionError) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @app.middleware("http")
    async def _guard(request: Request, call_next: Any) -> Response:
        origin = request.headers.get("origin")
        if origin is not None and not _origin_allowed(origin, request.headers.get("host", "")):
            return JSONResponse({"detail": "foreign origin refused"}, status_code=403)
        required = _REQUIRED_TYPE.get(request.url.path) if request.method == "POST" else None
        if required is not None:
            given = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if given != required:
                return JSONResponse({"detail": f"Content-Type must be {required}"}, status_code=415)
        response: Response = await call_next(request)
        # The page and script change between versions; never let the browser reuse old ones.
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html", media_type="text/html")

    @app.post("/session/start")
    async def session_start(body: StartBody) -> dict[str, Any]:
        return store.start(body.track_settings, body.sample_rate)

    @app.post("/take")
    async def take(
        request: Request, prompt_id: str, sample_rate: int, elapsed_ms: float
    ) -> dict[str, Any]:
        arrived = store.now()  # stamped before the body is read: start_ms is derived from it
        raw = await _read_body(request)
        return store.add_take(prompt_id, sample_rate, elapsed_ms, raw, arrived)

    @app.post("/decision")
    async def decision(body: DecisionBody) -> dict[str, Any]:
        return store.decide(body.prompt_id, body.take, body.decision)

    @app.post("/session/end")
    async def session_end() -> dict[str, Any]:
        return {"summary": store.end(), **store.status()}

    # Mounted last so that the explicit routes above win.
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
