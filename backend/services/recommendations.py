"""Listening recommendations built on spotDL's shared anonymous YTMusic client."""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Tuple


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _artist(item: Dict[str, Any]) -> str:
    artists = item.get("artists") or []
    if artists and isinstance(artists[0], dict):
        return _text(artists[0].get("name"))
    return _text(item.get("artist"))


def _cover(item: Dict[str, Any]) -> Optional[str]:
    images = item.get("thumbnails") or item.get("thumbnail") or []
    if isinstance(images, list) and images:
        image = images[-1]
        if isinstance(image, dict):
            return _text(image.get("url")) or None
    return None


def _song_item(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    title = _text(item.get("title"))
    artist = _artist(item)
    if not title or not artist or not item.get("videoId"):
        return None
    return {
        "kind": "song",
        "title": title,
        "subtitle": artist,
        "cover_url": _cover(item),
        "query": f"{artist} - {title}",
    }


def _unique(items: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen = set()
    for item in items:
        key = (item["kind"], item["title"].casefold(), item["subtitle"].casefold())
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
        if len(out) == limit:
            break
    return out


def build_recommendations(
    client: Any, title: str, artist: str, album: str = ""
) -> Dict[str, Any]:
    """Fetch and normalize one recommendation panel from YouTube Music."""
    results = client.search(f"{artist} {title}", filter="songs", limit=5) or []
    seed = next((item for item in results if item.get("videoId")), None)
    if seed is None:
        raise LookupError("Song not found on YouTube Music")

    watch = client.get_watch_playlist(
        videoId=seed["videoId"], limit=25, radio=True
    ) or {}
    radio = watch.get("tracks") or []
    sections: List[Dict[str, Any]] = []
    related_id = watch.get("related")
    related_fetch = getattr(client, "get_song_related", None)
    if related_id and callable(related_fetch):
        try:
            sections = related_fetch(related_id) or []
        except Exception:  # Radio tracks are a complete fallback for API drift.
            sections = []

    related_songs: List[Dict[str, Any]] = []
    related_artists: List[Dict[str, Any]] = []
    related_albums: List[Dict[str, Any]] = []
    for section in sections:
        heading = _text(section.get("title")).casefold()
        contents = section.get("contents") or []
        if "artist" in heading:
            related_artists.extend(contents)
        elif "album" in heading:
            related_albums.extend(contents)
        elif "like" in heading or "song" in heading or "track" in heading:
            related_songs.extend(contents)

    seed_key = (title.casefold(), artist.casefold())
    songs: List[Dict[str, Any]] = []
    source_tracks = related_songs + radio
    for raw in source_tracks:
        item = _song_item(raw)
        if item is None:
            continue
        if (item["title"].casefold(), item["subtitle"].casefold()) == seed_key:
            continue
        songs.append(item)

    artists: List[Dict[str, Any]] = []
    for raw in related_artists:
        name = _text(raw.get("title")) or _text(raw.get("name"))
        if name and name.casefold() != artist.casefold():
            artists.append(
                {
                    "kind": "artist",
                    "title": name,
                    "subtitle": "Artist",
                    "cover_url": _cover(raw),
                    "query": name,
                }
            )
    # Some tracks have no Related tab. Radio artists remain a useful fallback.
    for raw in source_tracks:
        name = _artist(raw)
        if name and name.casefold() != artist.casefold():
            artists.append(
                {
                    "kind": "artist",
                    "title": name,
                    "subtitle": "Artist",
                    "cover_url": _cover(raw),
                    "query": name,
                }
            )

    albums: List[Dict[str, Any]] = []
    for raw in related_albums + source_tracks:
        raw_album = raw.get("album")
        name = (
            _text(raw_album.get("name"))
            if isinstance(raw_album, dict)
            else _text(raw.get("title")) if raw in related_albums else ""
        )
        item_artist = _artist(raw)
        if not name or name.casefold() == album.casefold():
            continue
        albums.append(
            {
                "kind": "album",
                "title": name,
                "subtitle": item_artist or "Album",
                "cover_url": _cover(raw),
                "query": " ".join(part for part in (item_artist, name) if part),
            }
        )

    return {
        "seed_title": title,
        "seed_artist": artist,
        "songs": _unique(songs, 5),
        "artists": _unique(artists, 2),
        "albums": _unique(albums, 2),
    }


class RecommendationService:
    """Small TTL cache around the spotDL-owned YTMusic client."""

    def __init__(
        self, client_factory: Callable[[], Any], ttl_seconds: int = 6 * 60 * 60
    ) -> None:
        self._client_factory = client_factory
        self._ttl = ttl_seconds
        self._cache: Dict[Tuple[str, str, str], Tuple[float, Dict[str, Any]]] = {}

    def get(self, title: str, artist: str, album: str = "") -> Dict[str, Any]:
        key = (title.casefold(), artist.casefold(), album.casefold())
        cached = self._cache.get(key)
        now = time.monotonic()
        if cached and now - cached[0] < self._ttl:
            return cached[1]
        result = build_recommendations(self._client_factory(), title, artist, album)
        self._cache[key] = (now, result)
        return result
