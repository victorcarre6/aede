"""SQLite-backed download history.

One row per downloaded track (keyed by Spotify URL). Powers the Library tab and the
Stats dashboard. Uses only the stdlib; a single lock keeps it safe across the event
loop + executor threads.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_SCHEMA = """
CREATE TABLE IF NOT EXISTS downloads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    url           TEXT UNIQUE,
    title         TEXT NOT NULL,
    artist        TEXT NOT NULL DEFAULT '',
    artists_json  TEXT NOT NULL DEFAULT '[]',
    album         TEXT NOT NULL DEFAULT '',
    album_artist  TEXT NOT NULL DEFAULT '',
    year          INTEGER,
    genres_json   TEXT NOT NULL DEFAULT '[]',
    duration      INTEGER NOT NULL DEFAULT 0,
    fmt           TEXT NOT NULL DEFAULT '',
    bitrate       TEXT NOT NULL DEFAULT '',
    size_bytes    INTEGER NOT NULL DEFAULT 0,
    path          TEXT NOT NULL,
    cover_url     TEXT,
    downloaded_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --- writes ----------------------------------------------------------------

    def record_download(self, track: Dict[str, Any]) -> None:
        """Insert or update one download (upsert on ``url``)."""
        row = {
            "url": track.get("url"),
            "title": track.get("title") or track.get("name") or "Unknown",
            "artist": track.get("artist") or "",
            "artists_json": json.dumps(track.get("artists") or []),
            "album": track.get("album") or "",
            "album_artist": track.get("album_artist") or "",
            "year": track.get("year"),
            "genres_json": json.dumps(track.get("genres") or []),
            "duration": int(track.get("duration") or 0),
            "fmt": track.get("fmt") or "",
            "bitrate": track.get("bitrate") or "",
            "size_bytes": int(track.get("size_bytes") or 0),
            "path": track.get("path") or "",
            "cover_url": track.get("cover_url"),
            "downloaded_at": _now(),
        }
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO downloads (url, title, artist, artists_json, album,
                    album_artist, year, genres_json, duration, fmt, bitrate,
                    size_bytes, path, cover_url, downloaded_at)
                VALUES (:url, :title, :artist, :artists_json, :album, :album_artist,
                    :year, :genres_json, :duration, :fmt, :bitrate, :size_bytes,
                    :path, :cover_url, :downloaded_at)
                ON CONFLICT(url) DO UPDATE SET
                    title=excluded.title, artist=excluded.artist,
                    artists_json=excluded.artists_json, album=excluded.album,
                    album_artist=excluded.album_artist, year=excluded.year,
                    genres_json=excluded.genres_json, duration=excluded.duration,
                    fmt=excluded.fmt, bitrate=excluded.bitrate,
                    size_bytes=excluded.size_bytes, path=excluded.path,
                    cover_url=excluded.cover_url, downloaded_at=excluded.downloaded_at
                """,
                row,
            )
            self._conn.commit()

    # --- reads -----------------------------------------------------------------

    def has_url(self, url: str) -> bool:
        with self._lock:
            cur = self._conn.execute("SELECT 1 FROM downloads WHERE url = ?", (url,))
            return cur.fetchone() is not None

    def known_urls(self) -> set:
        with self._lock:
            cur = self._conn.execute("SELECT url FROM downloads WHERE url IS NOT NULL")
            return {r["url"] for r in cur.fetchall()}

    def list_downloads(
        self, query: str = "", sort: str = "recent"
    ) -> List[Dict[str, Any]]:
        order = {
            "recent": "downloaded_at DESC",
            "title": "title COLLATE NOCASE ASC",
            "artist": "artist COLLATE NOCASE ASC, title COLLATE NOCASE ASC",
            "size": "size_bytes DESC",
        }.get(sort, "downloaded_at DESC")

        sql = "SELECT * FROM downloads"
        params: List[Any] = []
        if query:
            like = f"%{query.lower()}%"
            sql += (
                " WHERE lower(title) LIKE ? OR lower(artist) LIKE ?"
                " OR lower(album) LIKE ?"
            )
            params += [like, like, like]
        sql += f" ORDER BY {order}"

        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [self._row_to_track(r) for r in rows]

    @staticmethod
    def _row_to_track(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "url": row["url"],
            "title": row["title"],
            "artist": row["artist"],
            "artists": json.loads(row["artists_json"] or "[]"),
            "album": row["album"],
            "album_artist": row["album_artist"],
            "year": row["year"],
            "genres": json.loads(row["genres_json"] or "[]"),
            "duration": row["duration"],
            "fmt": row["fmt"],
            "bitrate": row["bitrate"],
            "size_bytes": row["size_bytes"],
            "path": row["path"],
            "cover_url": row["cover_url"],
            "downloaded_at": row["downloaded_at"],
        }

    def stats(self) -> Dict[str, Any]:
        """Aggregate counts + breakdowns for the dashboard."""
        with self._lock:
            total = self._conn.execute(
                "SELECT COUNT(*) c, COALESCE(SUM(size_bytes),0) s,"
                " COALESCE(SUM(duration),0) d FROM downloads"
            ).fetchone()
            by_format = self._conn.execute(
                "SELECT fmt AS key, COUNT(*) AS value FROM downloads"
                " GROUP BY fmt ORDER BY value DESC"
            ).fetchall()
            by_bitrate = self._conn.execute(
                "SELECT bitrate AS key, COUNT(*) AS value FROM downloads"
                " GROUP BY bitrate ORDER BY value DESC"
            ).fetchall()
            top_artists = self._conn.execute(
                "SELECT artist AS key, COUNT(*) AS value,"
                " COALESCE(SUM(size_bytes),0) AS bytes FROM downloads"
                " WHERE artist <> '' GROUP BY artist ORDER BY value DESC LIMIT 10"
            ).fetchall()
            top_albums = self._conn.execute(
                "SELECT album AS key, album_artist AS sub, COUNT(*) AS value"
                " FROM downloads WHERE album <> '' GROUP BY album, album_artist"
                " ORDER BY value DESC LIMIT 10"
            ).fetchall()
            timeline = self._conn.execute(
                "SELECT substr(downloaded_at,1,10) AS day, COUNT(*) AS value,"
                " COALESCE(SUM(size_bytes),0) AS bytes FROM downloads"
                " GROUP BY day ORDER BY day ASC"
            ).fetchall()

        return {
            "total_tracks": total["c"],
            "total_bytes": total["s"],
            "total_duration": total["d"],
            "by_format": [dict(r) for r in by_format],
            "by_bitrate": [dict(r) for r in by_bitrate],
            "top_artists": [dict(r) for r in top_artists],
            "top_albums": [dict(r) for r in top_albums],
            "timeline": [dict(r) for r in timeline],
        }

    def genre_counts(self) -> List[Dict[str, Any]]:
        """Genres are stored as JSON arrays, so tally them in Python."""
        with self._lock:
            rows = self._conn.execute("SELECT genres_json FROM downloads").fetchall()
        counts: Dict[str, int] = {}
        for row in rows:
            for genre in json.loads(row["genres_json"] or "[]"):
                counts[genre] = counts.get(genre, 0) + 1
        ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:12]
        return [{"key": k, "value": v} for k, v in ranked]

    def prune_missing(self, exists: Optional[Any] = None) -> int:
        """Drop rows whose files no longer exist. ``exists`` defaults to ``Path.exists``."""
        check = exists or (lambda p: Path(p).exists())
        with self._lock:
            rows = self._conn.execute("SELECT id, path FROM downloads").fetchall()
            stale = [r["id"] for r in rows if not check(r["path"])]
            for tid in stale:
                self._conn.execute("DELETE FROM downloads WHERE id = ?", (tid,))
            if stale:
                self._conn.commit()
        return len(stale)
