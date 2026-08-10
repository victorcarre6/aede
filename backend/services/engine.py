"""The spotdl engine: resolve queries, run downloads, stream progress.

spotdl is imported lazily and in two independent halves so the API degrades gracefully:
- **Spotify client** (metadata) powers resolve/search/library even without ffmpeg.
- **Downloader** (audio) needs ffmpeg; if it can't init, downloads are disabled but the
  rest of the app keeps working.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import (
    DOWNLOAD_DIR,
    SPOTIFY_CACHE,
    build_downloader_options,
    cookie_file,
    load_settings,
)
from events import EventBus
from services.store import Store

logger = logging.getLogger("aede.engine")


def _g(obj: Any, name: str, default: Any = None) -> Any:
    return getattr(obj, name, default)


class Engine:
    def __init__(self, bus: EventBus, store: Store) -> None:
        self.bus = bus
        self.store = store
        self.settings: Dict[str, Any] = load_settings()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

        self.downloader: Any = None
        self.spotify_ready = False
        self.downloader_ready = False
        self.version: Optional[str] = None
        self.init_error: Optional[str] = None

        self.jobs: Dict[str, Dict[str, Any]] = {}
        self._song_cache: Dict[str, Any] = {}  # url/query -> spotdl Song
        self._url_job: Dict[str, str] = {}  # song url -> job id
        self._recommendations: Any = None

    # --- lifecycle -------------------------------------------------------------

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self._init_spotify()
        self._init_downloader()

    def _init_spotify(self) -> None:
        try:
            from spotdl._version import __version__
            from spotdl.utils.config import SPOTIFY_OPTIONS
            from spotdl.utils.spotify import SpotifyClient

            self.version = __version__
            SpotifyClient.init(
                client_id=SPOTIFY_OPTIONS["client_id"],
                client_secret=SPOTIFY_OPTIONS["client_secret"],
                user_auth=False,
                cache_path=str(SPOTIFY_CACHE),
                no_cache=False,
                headless=False,
                use_official_api=False,
            )
            self.spotify_ready = True
            logger.info("Spotify client ready (spotdl %s)", self.version)
        except Exception as exc:  # noqa: BLE001 - degrade gracefully
            self.init_error = f"spotify: {exc}"
            logger.warning("Spotify client unavailable: %s", exc)

    def _build_downloader(self, settings: Dict[str, Any]) -> None:
        from spotdl.download.downloader import Downloader
        from spotdl.download.progress_handler import ProgressHandler

        opts = build_downloader_options(settings)
        self.downloader = Downloader(settings=opts, loop=self.loop)
        # Replace spotdl's TUI-less handler with one that streams to our SSE bus and
        # keeps finished songs in the tracker (web_ui=True).
        self.downloader.progress_handler = ProgressHandler(
            simple_tui=True, update_callback=self._on_progress, web_ui=True
        )
        self.downloader_ready = True

    def _init_downloader(self) -> None:
        try:
            self._build_downloader(self.settings)
            logger.info("Downloader ready")
        except Exception as exc:  # noqa: BLE001 - usually missing ffmpeg
            self.downloader = None
            self.downloader_ready = False
            self.init_error = f"downloader: {exc}"
            logger.warning("Downloader unavailable (downloads disabled): %s", exc)

    def reconfigure(self, new_settings: Dict[str, Any]) -> None:
        self.settings = new_settings
        if self.loop is None:
            return
        try:
            self._build_downloader(new_settings)
            logger.info("Downloader reconfigured")
        except Exception as exc:  # noqa: BLE001
            self.downloader = None
            self.downloader_ready = False
            self.init_error = f"reconfigure: {exc}"
            logger.warning("Reconfigure failed: %s", exc)

    def health(self) -> Dict[str, Any]:
        from services.media import ffmpeg_available

        return {
            "ok": True,
            "spotify_ready": self.spotify_ready,
            "downloader_ready": self.downloader_ready,
            "spotdl_version": self.version,
            # PATH ffmpeg, or spotdl's bundled one (implied when the downloader inits).
            "ffmpeg": ffmpeg_available() or self.downloader_ready,
            "download_dir": str(DOWNLOAD_DIR),
            "cookies_present": cookie_file() is not None,
            "reason": self.init_error,
        }

    # --- mapping ---------------------------------------------------------------

    def song_to_dto(self, song: Any) -> Dict[str, Any]:
        url = _g(song, "url", "")
        return {
            "url": url,
            "name": _g(song, "name", "") or "",
            "artist": _g(song, "artist", "") or "",
            "artists": _g(song, "artists", []) or [],
            "album": _g(song, "album_name", "") or "",
            "album_artist": _g(song, "album_artist", "") or "",
            "cover_url": _g(song, "cover_url"),
            "duration": int(_g(song, "duration", 0) or 0),
            "year": _g(song, "year"),
            "explicit": bool(_g(song, "explicit", False)),
            "genres": _g(song, "genres", []) or [],
            "track_number": _g(song, "track_number"),
            "tracks_count": _g(song, "tracks_count"),
            "popularity": _g(song, "popularity"),
            "isrc": _g(song, "isrc"),
            "list_name": _g(song, "list_name"),
            "list_position": _g(song, "list_position"),
            "downloaded": self.store.has_url(url) if url else False,
        }

    def song_to_record(self, song: Any, path: Any, size: int) -> Dict[str, Any]:
        return {
            "url": _g(song, "url"),
            "title": _g(song, "name", "") or "",
            "artist": _g(song, "artist", "") or "",
            "artists": _g(song, "artists", []) or [],
            "album": _g(song, "album_name", "") or "",
            "album_artist": _g(song, "album_artist", "") or "",
            "year": _g(song, "year"),
            "genres": _g(song, "genres", []) or [],
            "duration": int(_g(song, "duration", 0) or 0),
            "fmt": self.settings["format"],
            "bitrate": str(self.settings["bitrate"]),
            "size_bytes": size,
            "path": str(path),
            "cover_url": _g(song, "cover_url"),
        }

    # --- resolve / search ------------------------------------------------------

    async def resolve(self, queries: List[str]) -> List[Any]:
        """Resolve URLs / search terms to spotdl Song objects (cached by url)."""
        if not self.spotify_ready:
            raise RuntimeError("Spotify client is not ready")
        assert self.loop is not None

        to_fetch = [q for q in queries if q not in self._song_cache]
        fetched: List[Any] = []
        if to_fetch:
            from spotdl.utils.search import parse_query

            threads = int(self.settings["threads"])
            fetched = await self.loop.run_in_executor(
                None, lambda: parse_query(to_fetch, threads=threads)
            )
            for song in fetched:
                if _g(song, "url"):
                    self._song_cache[song.url] = song

        result: List[Any] = []
        seen: set = set()
        for query in queries:
            song = self._song_cache.get(query)
            if song is not None and song.url not in seen:
                seen.add(song.url)
                result.append(song)
        for song in fetched:
            if _g(song, "url") and song.url not in seen:
                seen.add(song.url)
                result.append(song)
        return result

    async def search(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Fast raw-Spotify track search (basic metadata, no full resolve)."""
        if not self.spotify_ready:
            raise RuntimeError("Spotify client is not ready")
        assert self.loop is not None

        def _do() -> List[Dict[str, Any]]:
            from spotdl.utils.spotify import SpotifyClient

            client = SpotifyClient()
            res = client.search(query, type="track", limit=limit)
            items = ((res or {}).get("tracks", {}) or {}).get("items", []) or []
            items = items[:limit]  # the free client can ignore `limit`; bound it here
            out: List[Dict[str, Any]] = []
            for it in items:
                if not it:
                    continue
                album = it.get("album", {}) or {}
                images = album.get("images", []) or []
                url = (it.get("external_urls", {}) or {}).get("spotify")
                release = album.get("release_date") or ""
                out.append(
                    {
                        "url": url,
                        "name": it.get("name", ""),
                        "artist": (it.get("artists") or [{}])[0].get("name", ""),
                        "artists": [a.get("name", "") for a in it.get("artists", [])],
                        "album": album.get("name", ""),
                        "album_artist": (album.get("artists") or [{}])[0].get(
                            "name", ""
                        ),
                        "cover_url": images[0]["url"] if images else None,
                        "duration": int(it.get("duration_ms", 0) / 1000),
                        "year": int(release[:4]) if release[:4].isdigit() else None,
                        "explicit": bool(it.get("explicit", False)),
                        "genres": [],
                        "popularity": it.get("popularity"),
                        "downloaded": self.store.has_url(url) if url else False,
                    }
                )
            return out

        return await self.loop.run_in_executor(None, _do)

    async def recommend(
        self, title: str, artist: str, album: str = ""
    ) -> Dict[str, Any]:
        """Discover related music with spotDL's existing anonymous YTMusic client."""
        assert self.loop is not None
        if self._recommendations is None:
            from spotdl.utils.search import get_ytm_client

            from services.recommendations import RecommendationService

            self._recommendations = RecommendationService(get_ytm_client)
        return await self.loop.run_in_executor(
            None, lambda: self._recommendations.get(title, artist, album)
        )

    # --- jobs ------------------------------------------------------------------

    async def start_job(
        self, queries: List[str], name: Optional[str] = None
    ) -> Dict[str, Any]:
        songs = await self.resolve(queries)
        job_id = uuid.uuid4().hex[:12]
        job = {
            "job_id": job_id,
            "name": name,
            "count": len(songs),
            "songs": [
                {
                    "url": _g(s, "url", ""),
                    "name": _g(s, "name", "") or "",
                    "artist": _g(s, "artist", "") or "",
                    "cover_url": _g(s, "cover_url"),
                    "progress": 0,
                    "status": "Queued",
                }
                for s in songs
            ],
        }
        self.jobs[job_id] = job
        for song in songs:
            if _g(song, "url"):
                self._url_job[song.url] = job_id

        assert self.loop is not None
        if songs:
            self.loop.create_task(self._run_job(job_id, songs))
        return job

    async def _run_job(self, job_id: str, songs: List[Any]) -> None:
        await asyncio.gather(
            *(self._download_one(job_id, s) for s in songs), return_exceptions=True
        )
        self.bus.publish_threadsafe(
            {"type": "job_update", "job_id": job_id, "status": "done"}
        )

    async def _download_one(self, job_id: str, song: Any) -> None:
        url = _g(song, "url", "")
        try:
            _, path = await self.downloader.pool_download(song)
        except Exception as exc:  # noqa: BLE001
            logger.error("Download failed for %s: %s", url, exc)
            self._emit_song(job_id, song, 100, "Error")
            return

        if path:
            try:
                size = Path(str(path)).stat().st_size
            except OSError:
                size = 0
            self.store.record_download(self.song_to_record(song, path, size))
            self._emit_song(job_id, song, 100, "Done")
            self.bus.publish_threadsafe({"type": "library_changed"})
            self.bus.publish_threadsafe(
                {
                    "type": "download_completed",
                    "url": url,
                    "title": _g(song, "name", "") or "",
                    "artist": _g(song, "artist", "") or "",
                    "album": _g(song, "album_name", "") or "",
                    "cover_url": _g(song, "cover_url"),
                }
            )
        else:
            self._emit_song(job_id, song, 100, "Failed")

    # --- progress --------------------------------------------------------------

    def _on_progress(self, tracker: Any, message: str) -> None:
        song = _g(tracker, "song")
        if song is None:
            return
        self._emit_song(
            self._url_job.get(_g(song, "url")),
            song,
            int(_g(tracker, "progress", 0) or 0),
            message or _g(tracker, "status", ""),
        )

    def _emit_song(
        self, job_id: Optional[str], song: Any, progress: int, status: str
    ) -> None:
        self.bus.publish_threadsafe(
            {
                "type": "song_update",
                "job_id": job_id,
                "url": _g(song, "url"),
                "name": _g(song, "name", ""),
                "artist": _g(song, "artist", ""),
                "cover_url": _g(song, "cover_url"),
                "progress": progress,
                "status": status,
            }
        )
