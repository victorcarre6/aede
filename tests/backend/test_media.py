import pytest

from config import DOWNLOAD_DIR
from services import media


def _make(name: str, data: bytes = b"data"):
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = DOWNLOAD_DIR / name
    path.write_bytes(data)
    return path


def test_safe_resolve_relative_and_absolute():
    path = _make("song.mp3")
    assert media.safe_resolve("song.mp3") == path.resolve()
    assert media.safe_resolve(str(path)) == path.resolve()


def test_safe_resolve_rejects_traversal():
    with pytest.raises(ValueError):
        media.safe_resolve("../../etc/passwd")


def test_safe_resolve_rejects_missing():
    with pytest.raises(ValueError):
        media.safe_resolve("nope.mp3")


def test_relpath():
    path = _make("nested.mp3")
    assert media.relpath(str(path)) == "nested.mp3"


def test_parse_range():
    assert media.parse_range(None, 1000) == (0, 999)
    assert media.parse_range("bytes=0-99", 1000) == (0, 99)
    assert media.parse_range("bytes=100-", 1000) == (100, 999)
    assert media.parse_range("bytes=-100", 1000) == (900, 999)
    assert media.parse_range("bytes=500-99999", 1000) == (500, 999)  # clamp end


def test_iter_range():
    path = _make("c.bin", b"0123456789")
    assert b"".join(media.iter_range(path, 2, 5)) == b"2345"


def test_audio_mime():
    assert media.audio_mime(DOWNLOAD_DIR / "x.mp3") == "audio/mpeg"
    assert media.audio_mime(DOWNLOAD_DIR / "x.flac") == "audio/flac"
