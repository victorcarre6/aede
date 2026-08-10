from services.store import Store


def _track(url="https://open.spotify.com/track/1", **kw):
    base = dict(
        url=url,
        title="Song",
        artist="Artist",
        artists=["Artist"],
        album="Album",
        album_artist="Artist",
        year=2020,
        genres=["pop", "rock"],
        duration=180,
        fmt="mp3",
        bitrate="128k",
        size_bytes=1000,
        path="/music/Song.mp3",
        cover_url=None,
    )
    base.update(kw)
    return base


def test_record_and_list(tmp_path):
    store = Store(tmp_path / "t.db")
    store.record_download(_track())
    rows = store.list_downloads()
    assert len(rows) == 1
    assert rows[0]["title"] == "Song"
    assert rows[0]["artists"] == ["Artist"]
    assert store.has_url("https://open.spotify.com/track/1")
    assert not store.has_url("https://open.spotify.com/track/999")


def test_upsert_dedupes_on_url(tmp_path):
    store = Store(tmp_path / "t.db")
    store.record_download(_track(size_bytes=1))
    store.record_download(_track(size_bytes=2, title="Song v2"))
    rows = store.list_downloads()
    assert len(rows) == 1
    assert rows[0]["size_bytes"] == 2
    assert rows[0]["title"] == "Song v2"


def test_stats_and_genres(tmp_path):
    store = Store(tmp_path / "t.db")
    store.record_download(_track(url="u1", fmt="mp3"))
    store.record_download(_track(url="u2", fmt="flac", artist="Other", genres=["jazz"]))
    stats = store.stats()
    assert stats["total_tracks"] == 2
    assert stats["total_bytes"] == 2000
    formats = {b["key"]: b["value"] for b in stats["by_format"]}
    assert formats == {"mp3": 1, "flac": 1}
    genres = {g["key"]: g["value"] for g in store.genre_counts()}
    assert genres.get("pop") == 1
    assert genres.get("jazz") == 1


def test_search_filter_and_sort(tmp_path):
    store = Store(tmp_path / "t.db")
    store.record_download(_track(url="u1", title="Alpha", size_bytes=10))
    store.record_download(_track(url="u2", title="Beta", size_bytes=99))
    assert len(store.list_downloads("alpha")) == 1
    by_size = store.list_downloads(sort="size")
    assert by_size[0]["title"] == "Beta"
