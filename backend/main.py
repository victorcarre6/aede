"""Aede FastAPI backend: resolve, download (with live SSE progress), library,
in-app audio streaming, analytics, and settings."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
import zipfile
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from starlette.background import BackgroundTask

from config import (
    AUDIO_PROVIDER_CHOICES,
    BITRATE_CHOICES,
    DB_PATH,
    FORMAT_CHOICES,
    LYRICS_PROVIDER_CHOICES,
    OVERWRITE_CHOICES,
    ensure_dirs,
    save_settings,
)
from events import EventBus
from models import (
    JobReq,
    JobResp,
    LibraryTrack,
    RecommendationResp,
    ResolveReq,
    ResolveResp,
    Settings,
    SongDTO,
    ZipReq,
)
from services.engine import Engine
from services.media import (
    audio_mime,
    extract_cover,
    iter_range,
    parse_range,
    relpath,
    safe_resolve,
)
from services.store import Store

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

bus = EventBus()
store = Store(DB_PATH)
engine = Engine(bus, store)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_dirs()
    loop = asyncio.get_event_loop()
    bus.bind_loop(loop)
    engine.start(loop)
    yield
    store.close()


app = FastAPI(title="Aede", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- meta ----------------------------------------------------------------------


@app.get("/api/health")
def health():
    return engine.health()


@app.get("/api/options")
def options():
    return {
        "format": FORMAT_CHOICES,
        "bitrate": BITRATE_CHOICES,
        "overwrite": OVERWRITE_CHOICES,
        "audio_providers": AUDIO_PROVIDER_CHOICES,
        "lyrics_providers": LYRICS_PROVIDER_CHOICES,
    }


# --- search / resolve ----------------------------------------------------------


@app.get("/api/search")
async def search(q: str):
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    if not q.strip():
        return []
    try:
        return await engine.search(q.strip())
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Search failed: {exc}") from exc


@app.post("/api/resolve", response_model=ResolveResp)
async def resolve(req: ResolveReq):
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    query = req.query.strip()
    if not query:
        raise HTTPException(400, "Empty query")
    try:
        songs = await engine.resolve([query])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Could not resolve: {exc}") from exc
    dtos = [SongDTO(**engine.song_to_dto(s)) for s in songs]
    return ResolveResp(query=query, count=len(dtos), songs=dtos)


@app.get("/api/recommendations", response_model=RecommendationResp)
async def recommendations(title: str, artist: str, album: str = ""):
    title = title.strip()
    artist = artist.strip()
    if not title or not artist:
        raise HTTPException(400, "Title and artist are required")
    try:
        return await engine.recommend(title, artist, album.strip())
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Recommendations unavailable: {exc}") from exc


# --- jobs ----------------------------------------------------------------------


@app.post("/api/jobs", response_model=JobResp)
async def create_job(req: JobReq):
    queries = [q for q in req.queries if q and q.strip()]
    if not queries:
        raise HTTPException(400, "No queries provided")
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    if not engine.downloader_ready:
        raise HTTPException(503, "Downloads disabled: ffmpeg not available")
    try:
        return await engine.start_job(queries, req.name)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Could not start job: {exc}") from exc


@app.get("/api/jobs")
def list_jobs():
    return list(engine.jobs.values())


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = engine.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return job


# --- live progress (SSE) -------------------------------------------------------


@app.get("/api/events")
async def events(request: Request):
    queue = await bus.subscribe()

    async def gen():
        try:
            yield 'data: {"type":"hello"}\n\n'
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            bus.unsubscribe(queue)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# --- library / media -----------------------------------------------------------


@app.get("/api/library", response_model=List[LibraryTrack])
def library(q: str = "", sort: str = "recent"):
    tracks = store.list_downloads(q, sort)
    for track in tracks:
        track["path"] = relpath(track["path"]) or track["path"]
    return tracks


@app.get("/api/library/cover")
def cover(path: str):
    try:
        resolved = safe_resolve(path)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    data = extract_cover(resolved)
    if data is None:
        raise HTTPException(404, "No embedded cover")
    return Response(
        content=data[0],
        media_type=data[1],
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/api/stream")
def stream(path: str, request: Request):
    try:
        resolved = safe_resolve(path)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc

    size = resolved.stat().st_size
    range_header = request.headers.get("range")
    start, end = parse_range(range_header, size)
    length = end - start + 1

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(length),
        "Cache-Control": "no-cache",
    }
    status = 200
    if range_header:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        status = 206

    return StreamingResponse(
        iter_range(resolved, start, end),
        status_code=status,
        headers=headers,
        media_type=audio_mime(resolved),
    )


@app.get("/api/download")
def download_file(path: str):
    """Serve one library file as a browser download (attachment)."""
    try:
        resolved = safe_resolve(path)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    return FileResponse(
        resolved, filename=resolved.name, media_type=audio_mime(resolved)
    )


@app.post("/api/library/zip")
def download_zip(req: ZipReq):
    """Bundle several library files into a single .zip download."""
    resolved = []
    for candidate in req.paths:
        try:
            resolved.append(safe_resolve(candidate))
        except ValueError:
            continue  # skip anything invalid rather than failing the whole batch
    if not resolved:
        raise HTTPException(404, "No valid files selected")

    tmp = tempfile.NamedTemporaryFile(prefix="aede-", suffix=".zip", delete=False)
    tmp.close()
    used: set = set()
    # ZIP_STORED: audio is already compressed, so skip the extra CPU.
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_STORED) as archive:
        for item in resolved:
            name = item.name
            if name in used:  # de-duplicate identical filenames from different folders
                stem, suffix = os.path.splitext(name)
                i = 1
                while f"{stem} ({i}){suffix}" in used:
                    i += 1
                name = f"{stem} ({i}){suffix}"
            used.add(name)
            archive.write(item, arcname=name)

    return FileResponse(
        tmp.name,
        filename="aede.zip",
        media_type="application/zip",
        background=BackgroundTask(os.unlink, tmp.name),
    )


# --- stats ---------------------------------------------------------------------


@app.get("/api/stats")
def stats():
    data = store.stats()
    data["genres"] = store.genre_counts()
    return data


# --- settings ------------------------------------------------------------------


@app.get("/api/settings")
def get_settings():
    return engine.settings


@app.put("/api/settings")
def put_settings(payload: Settings):
    clean = save_settings(payload.model_dump())
    engine.reconfigure(clean)
    return clean
