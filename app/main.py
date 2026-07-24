import asyncio
import hmac
import json
import logging
import threading
import time
import uuid
import warnings
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict, List, Optional

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Query, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from PIL import Image, UnidentifiedImageError
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.plugins.host import plugin_manager, router as plugins_router
from app.services.pipeline import SUPPORTED_RASTER_EXTENSIONS, process_job
from app.storage import JobStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("cad-automation")


class ApiSecurityMiddleware(BaseHTTPMiddleware):
    """Apply optional API-key access control, bounded request rates, and safe browser headers."""

    _EVICTION_INTERVAL = 300  # seconds between full eviction sweeps

    def __init__(self, app):
        super().__init__(app)
        self._requests: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_eviction = time.monotonic()

    def _is_rate_limited(self, request: Request) -> bool:
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return False
        if not request.url.path.startswith("/api/"):
            return False

        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            client = forwarded.split(",")[0].strip()
        else:
            client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with self._lock:
            # Periodic eviction of stale client entries to bound memory
            if now - self._last_eviction > self._EVICTION_INTERVAL:
                stale_keys = [k for k, v in self._requests.items() if not v or now - v[-1] >= 60]
                for key in stale_keys:
                    del self._requests[key]
                self._last_eviction = now

            window = self._requests[client]
            while window and now - window[0] >= 60:
                window.popleft()
            if len(window) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
                return True
            window.append(now)
        return False

    async def dispatch(self, request: Request, call_next):
        if (
            settings.API_AUTH_TOKEN
            and request.url.path.startswith("/api/")
            and request.url.path != "/api/health"
            and not hmac.compare_digest(request.headers.get("X-API-Key", ""), settings.API_AUTH_TOKEN)
        ):
            return JSONResponse(status_code=401, content={"detail": "Missing or invalid API key"})
        if self._is_rate_limited(request):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: blob:; "
            "connect-src 'self' ws: wss:; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

app = FastAPI(
    title="AI CAD Engineering Platform API",
    description="Backend API for blueprint reconstruction and CAD script generation.",
    version="1.1.0",
)
app.include_router(plugins_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.add_middleware(ApiSecurityMiddleware)

job_store = JobStore(settings.DATABASE_PATH)
interrupted_jobs = job_store.mark_interrupted_jobs_failed()
if interrupted_jobs:
    logger.warning("Marked %s interrupted jobs as failed during startup", interrupted_jobs)
job_semaphore = asyncio.Semaphore(max(settings.MAX_CONCURRENT_JOBS, 1))


class GenerationRequest(BaseModel):
    enable_vlm: bool = False


def validate_uploaded_image(file_path: Path) -> None:
    """Reject renamed files and decompression bombs before the CV pipeline reads them."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(file_path) as image:
                image.verify()
            with Image.open(file_path) as image:
                if image.format not in {"PNG", "JPEG"}:
                    raise ValueError("Only PNG and JPEG image data is supported")
                if image.width < 16 or image.height < 16:
                    raise ValueError("Image dimensions must be at least 16 by 16 pixels")
                if image.width * image.height > settings.MAX_IMAGE_PIXELS:
                    raise ValueError(f"Image exceeds the {settings.MAX_IMAGE_PIXELS:,} pixel limit")
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError) as exc:
        raise ValueError("The upload is not a readable PNG or JPEG image") from exc


async def process_and_broadcast(job_id: str, enable_vlm: bool) -> None:
    """Run CPU-bound reconstruction off the event loop, then notify live CAD bridges."""
    async with job_semaphore:
        await asyncio.to_thread(process_job, job_id, job_store, enable_vlm)
    job = job_store.get_job(job_id)
    if job and job["status"] == "completed":
        await plugin_manager.broadcast_model(
            {
                "job_id": job_id,
                "cad_code": job["cad_code"],
                "features": job["features"],
                "outputs": job["outputs"],
            }
        )


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "version": "1.1.0", "job_store": "sqlite"}


@app.post("/api/upload")
async def upload_blueprint(file: UploadFile = File(...)):
    """Store a raster blueprint without loading the complete upload into memory."""
    filename = file.filename or "blueprint"
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_RASTER_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_RASTER_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"Unsupported file format. Use: {supported}")

    job_id = str(uuid.uuid4())
    file_path = settings.UPLOAD_DIR / f"{job_id}{suffix}"
    bytes_written = 0
    try:
        with file_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > settings.max_upload_size_bytes:
                    destination.close()
                    file_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"Upload exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB limit",
                    )
                destination.write(chunk)
    except HTTPException:
        raise
    except OSError as exc:
        logger.exception("Could not store upload")
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Could not store the uploaded file") from exc
    finally:
        await file.close()

    try:
        validate_uploaded_image(file_path)
    except ValueError as exc:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    job_store.create_job(job_id, filename, file_path)
    logger.info("Uploaded %s as job %s", filename, job_id)
    return JSONResponse(
        status_code=201,
        content={"job_id": job_id, "filename": filename, "status": "uploaded"},
    )


@app.post("/api/generate/{job_id}")
async def start_generation(
    job_id: str, background_tasks: BackgroundTasks, options: GenerationRequest | None = None
):
    """Queue an idempotent reconstruction run and return immediately."""
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job ID not found")
    if job["status"] == "processing":
        return {"job_id": job_id, "status": "processing"}

    use_vlm = options.enable_vlm if options else False
    job_store.update_job(
        job_id,
        status="processing",
        features=[],
        cad_code="",
        outputs={},
        metadata={},
        error=None,
    )
    job_store.append_log(job_id, "Started CAD reconstruction pipeline.")
    background_tasks.add_task(process_and_broadcast, job_id, use_vlm)
    logger.info("Queued generation for job %s (VLM enabled: %s)", job_id, use_vlm)
    return JSONResponse(
        status_code=202,
        content={"job_id": job_id, "status": "processing", "enable_vlm": use_vlm},
    )


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str):
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job ID not found")
    return job


@app.get("/api/jobs")
def list_jobs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    return job_store.list_jobs(limit=limit, offset=offset)


@app.get("/api/export/{job_id}/{file_format}")
def export_file(job_id: str, file_format: str):
    """Download only a file created by the job; never manufacture placeholder CAD."""
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job ID not found")

    file_format = file_format.lower()
    output_path = job["outputs"].get(file_format)
    if not output_path:
        raise HTTPException(
            status_code=409,
            detail=f"{file_format.upper()} is not available for this job. Check completed job outputs.",
        )

    path = Path(output_path).resolve()
    # Guard against path traversal: the export must reside under OUTPUT_DIR
    try:
        path.relative_to(settings.OUTPUT_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc

    if not path.is_file():
        raise HTTPException(status_code=410, detail="The generated export is no longer available")

    media_type = "text/x-python" if file_format == "py" else "application/octet-stream"
    return FileResponse(path=path, filename=f"model_{job_id[:8]}.{file_format}", media_type=media_type)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        if len(self.active_connections) >= settings.MAX_WEBSOCKET_CONNECTIONS:
            await websocket.close(code=1008)
            raise WebSocketDisconnect()
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)


manager = ConnectionManager()


@app.websocket("/ws/chat")
async def websocket_chat_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await manager.send_personal_message(
            {
                "type": "chat",
                "sender": "assistant",
                "message": "Upload a PNG or JPEG blueprint to begin reconstruction. Cloud VLM analysis is optional per run.",
            },
            websocket,
        )
        while True:
            try:
                message_data = json.loads(await websocket.receive_text())
            except json.JSONDecodeError:
                await manager.send_personal_message(
                    {"type": "chat", "sender": "assistant", "message": "Please send a valid chat message."}, websocket
                )
                continue

            job_id = message_data.get("job_id", "")
            if job_id and (job := job_store.get_job(job_id)):
                last_log = job["logs"][-1] if job["logs"] else "No log entries yet."
                response = f"Job status: {job['status']}. {last_log}"
            else:
                response = "I can report progress for an uploaded job. Start by uploading a raster blueprint."
            await manager.send_personal_message(
                {"type": "chat", "sender": "assistant", "message": response, "job_id": job_id}, websocket
            )
    except WebSocketDisconnect:
        logger.info("Chat WebSocket disconnected")
    except Exception:
        logger.exception("Chat WebSocket error")
    finally:
        manager.disconnect(websocket)


static_path = settings.BASE_DIR / "app" / "static"
static_path.mkdir(parents=True, exist_ok=True)
app.mount("/", StaticFiles(directory=str(static_path), html=True), name="static")
