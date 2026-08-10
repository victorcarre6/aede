"""
Configuration for spotdl-web.

Two layers:
- **Environment** (fixed at deploy time): where music/data/cookies live.
- **User settings** (editable at runtime from the Settings tab): a small, validated
  subset of spotdl's DownloaderOptions, persisted to ``settings.json``.

This module never imports spotdl, so the app and its tests stay importable even when
spotdl/ffmpeg are not installed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent


def _env_path(name: str, default: Path) -> Path:
    raw = os.environ.get(name)
    return (Path(raw).expanduser() if raw else default).resolve()


# --- Environment-derived paths -------------------------------------------------

DATA_DIR = _env_path("DATA_DIR", BASE_DIR.parent / "data")
DOWNLOAD_DIR = _env_path("DOWNLOAD_DIR", DATA_DIR / "music")
SETTINGS_FILE = DATA_DIR / "settings.json"
DB_PATH = DATA_DIR / "spotdl-web.db"
SPOTIFY_CACHE = DATA_DIR / ".spotipy"

# --- Choice lists (kept in sync with spotdl) -----------------------------------

FORMAT_CHOICES = ["mp3", "flac", "ogg", "opus", "m4a", "wav"]
BITRATE_CHOICES = ["auto", "disable", "96k", "128k", "160k", "192k", "256k", "320k"]
OVERWRITE_CHOICES = ["skip", "metadata", "force"]
AUDIO_PROVIDER_CHOICES = ["youtube-music", "youtube", "soundcloud", "bandcamp", "piped"]
LYRICS_PROVIDER_CHOICES = ["genius", "musixmatch", "azlyrics", "synced"]

DEFAULT_OUTPUT_TEMPLATE = "{artists} - {title}.{output-ext}"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "format": "mp3",
    "bitrate": "128k",
    "threads": int(os.environ.get("THREADS", "4")),
    "output_template": DEFAULT_OUTPUT_TEMPLATE,
    "audio_providers": ["youtube-music"],
    "lyrics_providers": ["genius", "azlyrics", "musixmatch"],
    "sponsor_block": False,
    "generate_lrc": False,
    "skip_explicit": False,
    "overwrite": "skip",
}


def ensure_dirs() -> None:
    """Create the data + music directories if missing (idempotent)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)


def cookie_file() -> Optional[str]:
    """Return the YouTube ``cookies.txt`` path if configured and present, else None."""
    raw = os.environ.get("SPOTDL_COOKIE_PATH")
    if not raw:
        return None
    path = Path(raw).expanduser()
    return str(path) if path.is_file() else None


def _coerce_settings(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Validate/clamp a settings dict against the defaults; drop unknown keys."""
    out = dict(DEFAULT_SETTINGS)
    if not isinstance(raw, dict):
        return out

    def _one_of(key: str, choices: list) -> None:
        val = raw.get(key)
        if isinstance(val, str) and val in choices:
            out[key] = val

    def _list_of(key: str, choices: list) -> None:
        val = raw.get(key)
        if isinstance(val, list):
            filtered = [v for v in val if v in choices]
            if filtered:
                out[key] = filtered

    def _bool(key: str) -> None:
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]

    _one_of("format", FORMAT_CHOICES)
    _one_of("bitrate", BITRATE_CHOICES)
    _one_of("overwrite", OVERWRITE_CHOICES)
    _list_of("audio_providers", AUDIO_PROVIDER_CHOICES)
    _list_of("lyrics_providers", LYRICS_PROVIDER_CHOICES)
    _bool("sponsor_block")
    _bool("generate_lrc")
    _bool("skip_explicit")

    threads = raw.get("threads")
    if isinstance(threads, int) and not isinstance(threads, bool):
        out["threads"] = max(1, min(16, threads))

    template = raw.get("output_template")
    if isinstance(template, str) and template.strip() and "{output-ext}" in template:
        out["output_template"] = template.strip()

    return out


def load_settings() -> Dict[str, Any]:
    """Load user settings, merged over defaults. Tolerant of a missing/corrupt file."""
    if SETTINGS_FILE.is_file():
        try:
            return _coerce_settings(json.loads(SETTINGS_FILE.read_text("utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_SETTINGS)


def save_settings(patch: Dict[str, Any]) -> Dict[str, Any]:
    """Merge ``patch`` onto current settings, validate, persist, and return the result."""
    merged = {**load_settings(), **(patch or {})}
    clean = _coerce_settings(merged)
    ensure_dirs()
    SETTINGS_FILE.write_text(json.dumps(clean, indent=2), "utf-8")
    return clean


def build_downloader_options(settings: Dict[str, Any]) -> Dict[str, Any]:
    """Map our editable settings to a spotdl DownloaderOptions patch.

    Only the keys we care about are set; spotdl fills the rest with its own defaults.
    ``simple_tui`` is forced on so spotdl never spawns a Rich live display on the server.
    """
    output = str(DOWNLOAD_DIR / settings["output_template"])
    return {
        "simple_tui": True,
        "load_config": False,
        "scan_for_songs": False,
        "output": output,
        "format": settings["format"],
        "bitrate": settings["bitrate"],
        "threads": settings["threads"],
        "audio_providers": settings["audio_providers"],
        "lyrics_providers": settings["lyrics_providers"],
        "sponsor_block": settings["sponsor_block"],
        "generate_lrc": settings["generate_lrc"],
        "skip_explicit": settings["skip_explicit"],
        "overwrite": settings["overwrite"],
        "cookie_file": cookie_file(),
        "log_level": "INFO",
    }
