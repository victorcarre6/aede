"""Pydantic request/response models (spotdl-free, so importable everywhere)."""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SongDTO(BaseModel):
    """A resolved Spotify track, flattened for the frontend."""

    url: str
    name: str = ""
    artist: str = ""
    artists: List[str] = Field(default_factory=list)
    album: str = ""
    album_artist: str = ""
    cover_url: Optional[str] = None
    duration: int = 0
    year: Optional[int] = None
    explicit: bool = False
    genres: List[str] = Field(default_factory=list)
    track_number: Optional[int] = None
    tracks_count: Optional[int] = None
    popularity: Optional[int] = None
    isrc: Optional[str] = None
    list_name: Optional[str] = None
    list_position: Optional[int] = None
    downloaded: bool = False


class ResolveReq(BaseModel):
    query: str


class ResolveResp(BaseModel):
    query: str
    count: int
    songs: List[SongDTO]


class RecommendationItem(BaseModel):
    """A YouTube Music discovery result that can be searched through spotDL."""

    kind: Literal["song", "artist", "album"]
    title: str
    subtitle: str = ""
    cover_url: Optional[str] = None
    query: str


class RecommendationResp(BaseModel):
    seed_title: str
    seed_artist: str
    songs: List[RecommendationItem] = Field(default_factory=list)
    artists: List[RecommendationItem] = Field(default_factory=list)
    albums: List[RecommendationItem] = Field(default_factory=list)


class JobReq(BaseModel):
    """A download request: a list of Spotify URLs and/or free-text queries."""

    queries: List[str] = Field(default_factory=list)
    name: Optional[str] = None


class JobSong(BaseModel):
    url: str
    name: str = ""
    artist: str = ""
    cover_url: Optional[str] = None
    progress: int = 0
    status: str = "Queued"


class JobResp(BaseModel):
    job_id: str
    name: Optional[str] = None
    count: int
    songs: List[JobSong]


class ZipReq(BaseModel):
    """Paths (relative to the music dir) to bundle into a zip download."""

    paths: List[str] = Field(default_factory=list)


class LibraryTrack(BaseModel):
    id: int
    url: Optional[str] = None
    title: str
    artist: str
    artists: List[str] = Field(default_factory=list)
    album: str = ""
    album_artist: str = ""
    year: Optional[int] = None
    genres: List[str] = Field(default_factory=list)
    duration: int = 0
    fmt: str = ""
    bitrate: str = ""
    size_bytes: int = 0
    path: str
    cover_url: Optional[str] = None
    downloaded_at: str


class Settings(BaseModel):
    """The editable slice of spotdl's options exposed in the Settings tab.

    Choice validation is delegated to ``config._coerce_settings`` (single source of
    truth) so the accepted values never drift between here and persistence.
    """

    format: str = "mp3"
    bitrate: str = "128k"
    threads: int = Field(4, ge=1, le=16)
    output_template: str = "{artists} - {title}.{output-ext}"
    audio_providers: List[str] = Field(default_factory=lambda: ["youtube-music"])
    lyrics_providers: List[str] = Field(
        default_factory=lambda: ["genius", "azlyrics", "musixmatch"]
    )
    sponsor_block: bool = False
    generate_lrc: bool = False
    skip_explicit: bool = False
    overwrite: str = "skip"
