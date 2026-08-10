"""Media helpers: path-safety, embedded cover extraction, and ranged audio streaming."""

from __future__ import annotations

import mimetypes
import shutil
from pathlib import Path
from typing import Iterator, Optional, Tuple

from config import DOWNLOAD_DIR

_AUDIO_MIME = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
}

_CHUNK = 256 * 1024


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def safe_resolve(rel_or_abs: str) -> Path:
    """Resolve a user-supplied path and guarantee it stays inside ``DOWNLOAD_DIR``.

    Accepts either a path relative to the music dir or an absolute path within it.
    Raises ``ValueError`` on traversal / escape / missing file.
    """
    raw = Path(rel_or_abs)
    candidate = raw if raw.is_absolute() else (DOWNLOAD_DIR / raw)
    resolved = candidate.resolve()
    root = DOWNLOAD_DIR.resolve()
    if root != resolved and root not in resolved.parents:
        raise ValueError("Path escapes the music directory")
    if not resolved.is_file():
        raise ValueError("File not found")
    return resolved


def relpath(path: str) -> Optional[str]:
    """Best-effort path relative to ``DOWNLOAD_DIR`` (for API round-tripping)."""
    try:
        return str(Path(path).resolve().relative_to(DOWNLOAD_DIR.resolve()))
    except (ValueError, OSError):
        return None


def audio_mime(path: Path) -> str:
    return _AUDIO_MIME.get(path.suffix.lower()) or (
        mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    )


def extract_cover(path: Path) -> Optional[Tuple[bytes, str]]:
    """Return ``(image_bytes, mime)`` embedded in the audio file, or None.

    mutagen is imported lazily so the module stays importable without spotdl's deps.
    """
    try:
        from mutagen import File as MutagenFile  # type: ignore
        from mutagen.flac import FLAC, Picture  # type: ignore
        from mutagen.id3 import ID3  # type: ignore
        from mutagen.mp4 import MP4, MP4Cover  # type: ignore
    except ImportError:
        return None

    try:
        # ID3 (mp3): APIC frames
        if path.suffix.lower() == ".mp3":
            tags = ID3(path)
            for frame in tags.getall("APIC"):
                return frame.data, frame.mime or "image/jpeg"

        # FLAC pictures
        if path.suffix.lower() == ".flac":
            flac = FLAC(path)
            pics = list(flac.pictures)
            if pics:
                return pics[0].data, pics[0].mime or "image/jpeg"

        # MP4 / m4a covr atoms
        if path.suffix.lower() in (".m4a", ".mp4"):
            mp4 = MP4(path)
            covers = mp4.tags.get("covr") if mp4.tags else None
            if covers:
                cover = covers[0]
                is_png = getattr(cover, "imageformat", None) == MP4Cover.FORMAT_PNG
                return bytes(cover), "image/png" if is_png else "image/jpeg"

        # Generic fallback (e.g. Vorbis METADATA_BLOCK_PICTURE)
        generic = MutagenFile(path)
        if generic is not None:
            pics = getattr(generic, "pictures", None)
            if pics:
                return pics[0].data, getattr(pics[0], "mime", "image/jpeg")
            block = getattr(generic, "tags", None)
            if block and "metadata_block_picture" in block:
                import base64

                pic = Picture(base64.b64decode(block["metadata_block_picture"][0]))
                return pic.data, pic.mime or "image/jpeg"
    except Exception:
        return None
    return None


def iter_range(path: Path, start: int, end: int) -> Iterator[bytes]:
    """Yield ``[start, end]`` (inclusive) of the file in chunks."""
    remaining = end - start + 1
    with path.open("rb") as handle:
        handle.seek(start)
        while remaining > 0:
            chunk = handle.read(min(_CHUNK, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def parse_range(range_header: Optional[str], size: int) -> Tuple[int, int]:
    """Parse a single ``bytes=start-end`` header, clamped to the file size."""
    if not range_header or not range_header.startswith("bytes="):
        return 0, size - 1
    spec = range_header.split("=", 1)[1].split(",", 1)[0].strip()
    start_s, _, end_s = spec.partition("-")
    if start_s == "":  # suffix range: bytes=-N
        length = int(end_s or 0)
        start = max(0, size - length)
        return start, size - 1
    start = int(start_s)
    end = int(end_s) if end_s else size - 1
    start = max(0, min(start, size - 1))
    end = max(start, min(end, size - 1))
    return start, end
